"""Business logic for product records.

Routers hold no logic of their own — they parse the request, call one method
here, and serialise the result. Storage is reached only through
`ProductRepository`, and enrichment only through `EnrichmentService`.
"""

import logging
import uuid
from typing import Sequence

from app.errors import ProductNotFound
from app.models.product import (
    ProductAttribute,
    ProductPatchRequest,
    ProductRecord,
)
from app.repository.base import ProductRepository
from app.services.enrichment.base import EnrichmentService
from app.utils.time import utc_now_iso

logger = logging.getLogger(__name__)


def _new_product_id() -> str:
    return f"p-{uuid.uuid4().hex[:12]}"


def _is_human_edited(attribute: ProductAttribute) -> bool:
    """Whether a human typed this value, rather than the pipeline extracting it.

    `patch_product` is the only writer that produces this pair, and no pipeline
    should: an extractor that is certain still leaves evidence for review rather
    than claiming a perfect score. The mock stays inside 0.05-0.99 by
    construction.
    """
    return attribute.confidence == 1.0 and not attribute.needs_review


class ProductService:
    def __init__(self, repository: ProductRepository, enrichment: EnrichmentService) -> None:
        self._repository = repository
        self._enrichment = enrichment

    # --- reads ------------------------------------------------------------

    async def list_products(self) -> list[ProductRecord]:
        return await self._repository.list()

    async def get_product(self, product_id: str) -> ProductRecord:
        record = await self._repository.get(product_id)
        if record is None:
            raise ProductNotFound(product_id)
        return record

    # --- writes -----------------------------------------------------------

    async def approve_product(self, product_id: str) -> ProductRecord:
        updated = await self._repository.mutate(
            product_id, lambda record: record.model_copy(update={"status": "approved"})
        )
        if updated is None:
            raise ProductNotFound(product_id)
        return updated

    async def patch_product(
        self, product_id: str, patch: ProductPatchRequest
    ) -> ProductRecord:
        """Apply a partial update and return the whole record.

        The frontend sends two disjoint bodies to this one route: a status
        change (flagging for review) and a single-field attribute edit. Both are
        handled here; `exclude_unset` is what distinguishes "key absent" from
        "key explicitly null".
        """
        provided = patch.model_dump(exclude_unset=True)
        sets_status = "status" in provided and patch.status is not None
        sets_attributes = "attributes" in provided and patch.attributes is not None

        # Nothing to write. Still a read, so an unknown id is still a 404.
        if not sets_status and not sets_attributes:
            return await self.get_product(product_id)

        def apply(record: ProductRecord) -> ProductRecord:
            """Merge the patch into whatever the current record turns out to be.

            Runs inside the repository's atomic section and may be retried, so
            it reads only from `record` and holds no state of its own.
            """
            update: dict[str, object] = {}

            if sets_status:
                update["status"] = patch.status

            if sets_attributes:
                assert patch.attributes is not None
                merged = dict(record.attributes)
                for field, attribute_patch in patch.attributes.items():
                    existing = merged.get(field)
                    # A human typed this value, so it is authoritative: full
                    # confidence, no longer flagged. The original source snippet
                    # is kept so the detail view still shows what the model had
                    # read, which is the whole point of the explainability screen.
                    merged[field] = ProductAttribute(
                        value=attribute_patch.value,
                        confidence=1.0,
                        source_snippet=existing.source_snippet if existing else None,
                        needs_review=False,
                    )
                update["attributes"] = merged

            return record.model_copy(update=update)

        updated = await self._repository.mutate(product_id, apply)
        if updated is None:
            raise ProductNotFound(product_id)
        return updated

    # --- upload -----------------------------------------------------------

    async def create_batch(self, skus: Sequence[str]) -> list[ProductRecord]:
        """Create bare records in `processing`, ready for enrichment.

        Shape matches what the frontend expects a just-uploaded record to look
        like, so the dashboard renders it sensibly before enrichment finishes.
        """
        created_at = utc_now_iso()
        records = [
            ProductRecord(
                id=_new_product_id(),
                sku=sku,
                category="Uncategorised",
                title="Awaiting enrichment",
                description="",
                attributes={},
                certifications=[],
                overall_confidence=0.0,
                status="processing",
                created_at=created_at,
            )
            for sku in skus
        ]
        return await self._repository.create_many(records)

    async def enrich_product(self, product_id: str) -> None:
        """Run enrichment for one record and persist the result.

        Invoked as a background task after the upload response has been sent, so
        failures cannot surface to the caller — they are logged instead. The
        record stays in `processing`, which the dashboard renders correctly.

        Enrichment is awaited *outside* the mutation. It is the slowest thing
        the app does — seconds for the mock, longer for a real model — and a
        user can review the record while it runs. Writing the result back
        wholesale would silently discard those edits, so the merge below runs
        against whatever the record has become, not the snapshot enrichment saw.
        """
        try:
            snapshot = await self.get_product(product_id)
            enriched = await self._enrichment.enrich(snapshot)

            def apply(current: ProductRecord) -> ProductRecord:
                # Everything the pipeline produced, then human edits laid back
                # on top of it.
                merged = dict(enriched.attributes)
                for field, attribute in current.attributes.items():
                    if _is_human_edited(attribute):
                        merged[field] = attribute

                update: dict[str, object] = {"attributes": merged}
                # A human moving the record out of `processing` is a decision
                # about the record; enrichment finishing later does not undo it.
                if current.status != "processing":
                    update["status"] = current.status
                return enriched.model_copy(update=update)

            if await self._repository.mutate(product_id, apply) is None:
                logger.warning(
                    "Product %s disappeared before enrichment could be stored.", product_id
                )
        except NotImplementedError:
            logger.warning(
                "Enrichment is not implemented; product %s stays in 'processing'. "
                "Set ENRICHMENT_MODE=mock to use the deterministic stand-in.",
                product_id,
            )
        except Exception:  # noqa: BLE001 - background task must not crash the worker
            logger.exception("Enrichment failed for product %s", product_id)
