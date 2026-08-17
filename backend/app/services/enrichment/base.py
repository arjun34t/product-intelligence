"""The enrichment seam.

`POST /upload` creates bare records in `status: "processing"` and returns
immediately; enrichment then runs behind this interface and replaces those
records with populated ones.

Two implementations are bound by the `ENRICHMENT_MODE` setting — never by
editing code or commenting things out:

* `mock`  — deterministic stand-in, so the whole UI flow is exercisable today.
* `real`  — the actual AI pipeline. Currently raises `NotImplementedError`.

Nothing outside `real.py` needs to change when the real pipeline is written.
"""

from typing import Protocol, runtime_checkable

from app.models.product import ProductRecord


@runtime_checkable
class EnrichmentService(Protocol):
    async def enrich(self, record: ProductRecord) -> ProductRecord:
        """Return a fully populated copy of `record`.

        Implementations must set `attributes`, `certifications`, `category`,
        `title`, `description`, `overall_confidence`, and move `status` off
        `"processing"` — the UI has no other signal that work finished.

        `id`, `sku` and `created_at` must be preserved as-is.
        """
        ...
