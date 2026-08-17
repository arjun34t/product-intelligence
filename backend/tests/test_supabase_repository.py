"""Tests for the Supabase repository, with no network and no project.

These drive a *real* `supabase.AsyncClient` over an `httpx.MockTransport`. A
hand-rolled fake client would only assert against its own recording of `.eq()`
calls and prove nothing about the request PostgREST actually emits; the mock
transport sits underneath the whole builder chain, so the URL, query params,
`Prefer` headers and response parsing are all genuinely exercised.

The client is constructed directly rather than via `create_async_client`, which
calls `auth.get_session()`. Sub-clients are lazy properties, so nothing here
opens a socket.
"""

import httpx
import pytest
from supabase import AsyncClient, AsyncClientOptions

from app.errors import ConcurrentUpdate, StorageUnavailable
from app.repository.row import ProductRow
from app.repository.supabase import SupabaseProductRepository
from tests.conftest import build_settings
from tests.test_contract import ISO_Z, PRODUCT_RECORD_KEYS

# A row as Postgres actually returns it: offset-form timestamps, plus the two
# storage-only columns the frontend must never see.
STORED_ROW = {
    "id": "p-abc123",
    "sku": "SIE-3RT2015",
    "category": "Contactors & Relays",
    "title": "SIE-3RT2015 — Contactor",
    "description": "A contactor.",
    "attributes": {
        "voltage": {
            "value": "24 V DC",
            "confidence": 0.91,
            "source_snippet": "Rated control supply voltage Us: 24 V DC",
            "needs_review": False,
        }
    },
    "certifications": ["IEC 60947-4-1"],
    "overall_confidence": 0.91,
    "status": "needs_review",
    "created_at": "2026-08-12T10:00:00+00:00",
    "version": 7,
    "updated_at": "2026-08-13T09:30:00+00:00",
}


def build_repository(handler):
    """A repository whose client talks to `handler` instead of the network."""
    requests: list[httpx.Request] = []

    def recording(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return handler(request)

    http = httpx.AsyncClient(transport=httpx.MockTransport(recording))
    client = AsyncClient("http://local.test", "test-key", AsyncClientOptions(httpx_client=http))
    return SupabaseProductRepository(build_settings(), client=client), requests


def responds(*payloads):
    """Return each payload in turn, one per request."""
    remaining = list(payloads)

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=remaining.pop(0) if remaining else [])

    return handler


# --- reads ----------------------------------------------------------------


async def test_list_drops_storage_columns_and_normalises_created_at() -> None:
    repo, requests = build_repository(responds([STORED_ROW]))

    [record] = await repo.list()

    # The contract set is imported from test_contract, which makes this a
    # contract test for the Supabase path rather than a mapping test.
    assert set(record.model_dump()) == PRODUCT_RECORD_KEYS
    assert record.created_at == "2026-08-12T10:00:00.000Z"
    assert ISO_Z.match(record.created_at)

    url = str(requests[0].url)
    assert "order=created_at.desc%2Cid.desc" in url, f"missing stable ordering: {url}"
    assert "version" not in url, "reads that do not need the CAS token should not fetch it"


async def test_list_tolerates_a_column_the_model_does_not_know() -> None:
    repo, _ = build_repository(responds([{**STORED_ROW, "batch_id": "batch-1"}]))
    [record] = await repo.list()
    assert set(record.model_dump()) == PRODUCT_RECORD_KEYS


async def test_get_returns_none_when_absent() -> None:
    repo, _ = build_repository(responds([]))
    assert await repo.get("p-nope") is None


async def test_read_failure_becomes_storage_unavailable() -> None:
    def boom(_: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"message": "boom"})

    repo, _ = build_repository(boom)
    with pytest.raises(StorageUnavailable):
        await repo.list()


# --- compare-and-swap -----------------------------------------------------


async def test_mutate_guards_the_update_on_the_version_it_read() -> None:
    repo, requests = build_repository(
        responds([STORED_ROW], [{**STORED_ROW, "status": "approved", "version": 8}])
    )

    record = await repo.mutate("p-abc123", lambda r: r.model_copy(update={"status": "approved"}))

    assert record is not None and record.status == "approved"
    assert set(record.model_dump()) == PRODUCT_RECORD_KEYS

    update_url = str(requests[1].url)
    assert "id=eq.p-abc123" in update_url
    assert "version=eq.7" in update_url, f"CAS filter missing: {update_url}"
    assert requests[1].method == "PATCH", "must UPDATE, not upsert a deleted row back into existence"


async def test_mutate_retries_after_losing_a_race_then_succeeds() -> None:
    # read -> update misses (someone else won) -> re-read at v8 -> update lands.
    repo, requests = build_repository(
        responds(
            [STORED_ROW],
            [],
            [{**STORED_ROW, "version": 8}],
            [{**STORED_ROW, "status": "approved", "version": 9}],
        )
    )

    applied: list[str] = []

    def apply(record):
        applied.append(record.id)
        return record.model_copy(update={"status": "approved"})

    record = await repo.mutate("p-abc123", apply)

    assert record is not None and record.status == "approved"
    assert len(applied) == 2, "apply must be re-run against the fresh record, not replayed blind"
    assert "version=eq.8" in str(requests[3].url), "retry must use the re-read version"


async def test_lost_cas_is_not_mistaken_for_success() -> None:
    """PostgREST signals a CAS miss as 200 + [], not an exception.

    Treating that as success is exactly the silent lost update this design
    exists to prevent, so it must exhaust the retries and raise.
    """
    repo, _ = build_repository(responds(*([[STORED_ROW], []] * 5)))

    with pytest.raises(ConcurrentUpdate):
        await repo.mutate("p-abc123", lambda r: r.model_copy(update={"status": "approved"}))


async def test_mutate_returns_none_for_an_unknown_id() -> None:
    repo, _ = build_repository(responds([]))
    assert await repo.mutate("p-nope", lambda r: r) is None


# --- writes ---------------------------------------------------------------


async def test_create_many_does_not_send_updated_at() -> None:
    repo, requests = build_repository(responds([STORED_ROW]))

    await repo.create_many([ProductRow.model_validate(STORED_ROW).to_record()])

    body = requests[0].content.decode()
    assert '"updated_at"' not in body, "updated_at belongs to the trigger, not the app"
    assert '"version"' in body


async def test_create_many_short_circuits_on_an_empty_batch() -> None:
    repo, requests = build_repository(responds([STORED_ROW]))
    assert await repo.create_many([]) == []
    assert not requests, "an empty insert should not reach the network"
