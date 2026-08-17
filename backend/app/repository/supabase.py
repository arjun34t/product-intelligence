"""Supabase-backed `ProductRepository`.

Uses supabase-py's async client so no request handler blocks the event loop.

Row shape is owned by `ProductRow` (see `app/repository/row.py`), not by the
wire model: the table carries storage-only columns that must never reach the
frontend, and `created_at` is a real `timestamptz` in Postgres so it can be
indexed and ordered by the database. Adapting storage types to the wire format
is this layer's job — nothing above it should know the difference.
"""

import logging
from typing import Callable, Sequence

from supabase import AsyncClient, create_async_client

from app.config import Settings
from app.errors import ConcurrentUpdate, StorageUnavailable
from app.models.product import ProductRecord
from app.repository.row import ROW_COLUMNS, WIRE_COLUMNS, ProductRow

logger = logging.getLogger(__name__)

#: Attempts before a contended row is reported as a conflict. Each retry re-reads
#: and re-applies, so this only exhausts under sustained contention on one row.
_MAX_CAS_ATTEMPTS = 5


class SupabaseProductRepository:
    def __init__(self, settings: Settings, client: AsyncClient | None = None) -> None:
        self._settings = settings
        self._table = settings.supabase_products_table
        # Injectable so tests can drive a real client over a mock transport.
        self._client = client

    async def _get_client(self) -> AsyncClient:
        """Create the client lazily so importing this module needs no network."""
        if self._client is None:
            url, key = self._settings.require_supabase()
            self._client = await create_async_client(url, key)
        return self._client

    # --- ProductRepository ------------------------------------------------

    async def list(self) -> list[ProductRecord]:
        client = await self._get_client()
        try:
            response = await (
                client.table(self._table)
                .select(WIRE_COLUMNS)
                .order("created_at", desc=True)
                # create_batch stamps one created_at across an entire upload, so
                # a large batch is all ties. Without this the order of those rows
                # is not stable between calls.
                .order("id", desc=True)
                .execute()
            )
        except Exception as exc:  # noqa: BLE001 - re-raised as a domain error
            raise StorageUnavailable(f"Could not read products from Supabase: {exc}") from exc
        return [ProductRow.model_validate(row).to_record() for row in (response.data or [])]

    async def get(self, product_id: str) -> ProductRecord | None:
        client = await self._get_client()
        try:
            response = await (
                client.table(self._table)
                .select(WIRE_COLUMNS)
                .eq("id", product_id)
                .limit(1)
                .execute()
            )
        except Exception as exc:  # noqa: BLE001
            raise StorageUnavailable(f"Could not read product {product_id}: {exc}") from exc
        rows = response.data or []
        return ProductRow.model_validate(rows[0]).to_record() if rows else None

    async def create_many(self, records: Sequence[ProductRecord]) -> list[ProductRecord]:
        if not records:
            return []
        client = await self._get_client()
        rows = [ProductRow.from_record(r).to_row() for r in records]
        try:
            response = await client.table(self._table).insert(rows).execute()
        except Exception as exc:  # noqa: BLE001
            raise StorageUnavailable(f"Could not insert products: {exc}") from exc
        # Fall back to what we sent if the client is configured not to return rows.
        if not response.data:
            return list(records)
        return [ProductRow.model_validate(row).to_record() for row in response.data]

    async def mutate(
        self, product_id: str, apply: Callable[[ProductRecord], ProductRecord]
    ) -> ProductRecord | None:
        """Read-modify-write guarded by a compare-and-swap on `version`.

        The UPDATE is filtered on the version that was read, so a writer whose
        row changed underneath it matches zero rows and retries against the
        fresh state rather than overwriting the other writer's change.
        """
        client = await self._get_client()

        for _ in range(_MAX_CAS_ATTEMPTS):
            try:
                read = await (
                    client.table(self._table)
                    .select(ROW_COLUMNS)
                    .eq("id", product_id)
                    .limit(1)
                    .execute()
                )
            except Exception as exc:  # noqa: BLE001
                raise StorageUnavailable(f"Could not read product {product_id}: {exc}") from exc

            rows = read.data or []
            if not rows:
                return None

            current = ProductRow.model_validate(rows[0])
            updated = ProductRow.from_record(
                apply(current.to_record()), version=current.version + 1
            )

            try:
                written = await (
                    client.table(self._table)
                    .update(updated.to_row())
                    .eq("id", product_id)
                    # The compare half of the compare-and-swap. Also means a row
                    # deleted since the read is not silently resurrected, which
                    # a blind upsert would do.
                    .eq("version", current.version)
                    .execute()
                )
            except Exception as exc:  # noqa: BLE001
                raise StorageUnavailable(f"Could not update product {product_id}: {exc}") from exc

            # A lost CAS is *not* an exception: PostgREST returns 200 with an
            # empty list when the filter matched nothing. Checking this outside
            # the except block is what stops a lost update reading as success.
            if written.data:
                return ProductRow.model_validate(written.data[0]).to_record()

            logger.debug("CAS retry for product %s at version %s", product_id, current.version)

        raise ConcurrentUpdate(
            f"Product {product_id!r} is being updated concurrently; please retry."
        )