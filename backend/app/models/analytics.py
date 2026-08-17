"""Wire model for the analytics screen.

Mirrors the `BatchStats` interface in `src/shared/types/product.ts`.
"""

from pydantic import BaseModel, ConfigDict


class BatchStats(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_processed: int
    #: Mean of `overall_confidence` across all records, 0-1.
    average_confidence: float
    approved_count: int
    needs_review_count: int
    #: Records with at least one attribute whose value came back null. See the
    #: note in backend/README.md — this deliberately differs from the frontend
    #: mock's formula, which is not comparable to the two counts beside it.
    not_found_count: int
    #: Null until ground-truth data exists to score against.
    accuracy_vs_ground_truth: float | None = None
