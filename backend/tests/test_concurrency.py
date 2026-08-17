"""Read-modify-write safety, at the service layer.

These run against the in-memory backend, which is the point: the lost updates
they cover were never Supabase-specific. `mutate` is what makes both backends
safe, so the guarantee is tested once, here, against the implementation every
test already uses.
"""

import asyncio

import pytest

from app.models.product import ProductAttribute, ProductPatchRequest, ProductRecord
from app.repository.memory import InMemoryProductRepository
from app.services.enrichment.mock import MockEnrichmentService
from app.services.product_service import ProductService
from app.utils.time import utc_now_iso


def make_record(**overrides) -> ProductRecord:
    base = {
        "id": "p-1",
        "sku": "SIE-3RT2015",
        "category": "Uncategorised",
        "title": "Awaiting enrichment",
        "description": "",
        "attributes": {},
        "certifications": [],
        "overall_confidence": 0.0,
        "status": "processing",
        "created_at": utc_now_iso(),
    }
    base.update(overrides)
    return ProductRecord(**base)


class SlowEnrichment:
    """Enrichment that takes long enough for a user edit to land mid-flight."""

    def __init__(self, delay: float = 0.05) -> None:
        self._delay = delay

    async def enrich(self, record: ProductRecord) -> ProductRecord:
        await asyncio.sleep(self._delay)
        return record.model_copy(
            update={
                "category": "Contactors & Relays",
                "title": "Enriched",
                "attributes": {
                    "voltage": ProductAttribute(
                        value="230 V AC", confidence=0.6, source_snippet="from spec", needs_review=True
                    )
                },
                "overall_confidence": 0.6,
                "status": "needs_review",
            }
        )


async def test_enrichment_does_not_clobber_an_edit_made_while_it_ran() -> None:
    """The regression this whole change exists for.

    Enrichment reads at t0 and finishes seconds later. A user editing the record
    in that window must not have their edit overwritten by the stale snapshot.
    """
    repository = InMemoryProductRepository(seed=[make_record()])
    service = ProductService(repository=repository, enrichment=SlowEnrichment())

    enriching = asyncio.create_task(service.enrich_product("p-1"))
    await asyncio.sleep(0)  # let enrichment take its snapshot first

    await service.patch_product(
        "p-1", ProductPatchRequest(attributes={"voltage": {"value": "24 V DC"}})
    )
    await enriching

    record = await repository.get("p-1")
    assert record is not None
    assert record.attributes["voltage"].value == "24 V DC", "the human edit was overwritten"
    assert record.attributes["voltage"].confidence == 1.0
    # Enrichment's other work still landed.
    assert record.category == "Contactors & Relays"


async def test_enrichment_respects_a_status_a_human_already_set() -> None:
    repository = InMemoryProductRepository(seed=[make_record()])
    service = ProductService(repository=repository, enrichment=SlowEnrichment())

    enriching = asyncio.create_task(service.enrich_product("p-1"))
    await asyncio.sleep(0)

    await service.patch_product("p-1", ProductPatchRequest(status="approved"))
    await enriching

    record = await repository.get("p-1")
    assert record is not None
    assert record.status == "approved", "enrichment undid a human decision"


async def test_concurrent_attribute_edits_do_not_lose_each_other() -> None:
    """Two fields patched at once; the second must not drop the first."""
    repository = InMemoryProductRepository(seed=[make_record()])
    service = ProductService(repository=repository, enrichment=MockEnrichmentService(0.0))

    await asyncio.gather(
        service.patch_product("p-1", ProductPatchRequest(attributes={"a": {"value": "1"}})),
        service.patch_product("p-1", ProductPatchRequest(attributes={"b": {"value": "2"}})),
    )

    record = await repository.get("p-1")
    assert record is not None
    assert record.attributes["a"].value == "1"
    assert record.attributes["b"].value == "2"


async def test_bulk_approve_is_atomic_per_record() -> None:
    seed = [make_record(id=f"p-{n}", sku=f"SKU-{n}") for n in range(5)]
    repository = InMemoryProductRepository(seed=seed)
    service = ProductService(repository=repository, enrichment=MockEnrichmentService(0.0))

    await asyncio.gather(*(service.approve_product(r.id) for r in seed))

    assert all(r.status == "approved" for r in await repository.list())


async def test_missing_record_still_raises_not_found() -> None:
    from app.errors import ProductNotFound

    service = ProductService(
        repository=InMemoryProductRepository(), enrichment=MockEnrichmentService(0.0)
    )
    with pytest.raises(ProductNotFound):
        await service.approve_product("p-nope")
    with pytest.raises(ProductNotFound):
        await service.patch_product("p-nope", ProductPatchRequest(status="approved"))
