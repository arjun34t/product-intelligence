"""In-memory `ProductRepository`.

Backs the test suite and lets the API run with no Supabase project configured.
State lives for the life of the process only.

The lock matters: the dashboard's bulk-approve fires N concurrent
`POST /products/{id}/approve` requests (`Promise.all` in use-products.ts), and
enrichment runs as a background task that can overlap a user's edit of the same
record. `mutate` holds the lock across the whole read-modify-write cycle, which
is what makes those safe — a per-method lock would not, since a concurrent
writer could land between the read and the write.
"""

import asyncio
from typing import Callable, Sequence

from app.models.product import ProductRecord


class InMemoryProductRepository:
    def __init__(self, seed: Sequence[ProductRecord] | None = None) -> None:
        self._records: dict[str, ProductRecord] = {r.id: r for r in (seed or [])}
        self._lock = asyncio.Lock()

    async def list(self) -> list[ProductRecord]:
        async with self._lock:
            records = list(self._records.values())
        # id breaks ties: create_batch stamps one created_at across a whole
        # upload. Mirrors the (created_at desc, id) ordering the Supabase
        # backend uses, so the two agree on the order of a batch.
        return sorted(records, key=lambda r: (r.created_at, r.id), reverse=True)

    async def get(self, product_id: str) -> ProductRecord | None:
        async with self._lock:
            return self._records.get(product_id)

    async def create_many(self, records: Sequence[ProductRecord]) -> list[ProductRecord]:
        async with self._lock:
            for record in records:
                self._records[record.id] = record
        return list(records)

    async def mutate(
        self, product_id: str, apply: Callable[[ProductRecord], ProductRecord]
    ) -> ProductRecord | None:
        async with self._lock:
            record = self._records.get(product_id)
            if record is None:
                return None
            updated = apply(record)
            self._records[product_id] = updated
            return updated