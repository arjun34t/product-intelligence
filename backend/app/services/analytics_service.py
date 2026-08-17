"""Batch statistics for the analytics screen."""

from app.models.analytics import BatchStats
from app.repository.base import ProductRepository


class AnalyticsService:
    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    async def get_stats(self) -> BatchStats:
        products = await self._repository.list()
        total = len(products)

        if total == 0:
            return BatchStats(
                total_processed=0,
                average_confidence=0.0,
                approved_count=0,
                needs_review_count=0,
                not_found_count=0,
                accuracy_vs_ground_truth=None,
            )

        # Records where the pipeline failed to find at least one value. The
        # analytics screen charts this as a peer of the two status counts, so it
        # is counted per-record rather than per-attribute — see the note in
        # backend/README.md about the deviation from the frontend mock.
        not_found = sum(
            1
            for product in products
            if any(attribute.value is None for attribute in product.attributes.values())
        )

        return BatchStats(
            total_processed=total,
            average_confidence=sum(p.overall_confidence for p in products) / total,
            approved_count=sum(1 for p in products if p.status == "approved"),
            needs_review_count=sum(1 for p in products if p.status == "needs_review"),
            not_found_count=not_found,
            # Null until there is a labelled ground-truth set to score against.
            # The UI renders "—" for null, so this is a supported state.
            accuracy_vs_ground_truth=None,
        )
