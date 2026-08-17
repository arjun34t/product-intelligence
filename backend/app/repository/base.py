"""The storage seam.

Everything above this line works against `ProductRepository` and never touches a
database client directly, so swapping storage means adding one implementation
and changing one binding in `app/deps.py` — no service or router changes.

Methods are async because the Supabase implementation is network-bound; the
in-memory one satisfies the same signature so callers cannot tell them apart.
"""

from typing import Callable, Protocol, Sequence, runtime_checkable

from app.models.product import ProductRecord


@runtime_checkable
class ProductRepository(Protocol):
    async def list(self) -> list[ProductRecord]:
        """All records, newest `created_at` first.

        Deliberately unpaginated: the dashboard does all filtering, searching
        and sorting client-side and expects the complete set.
        """
        ...

    async def get(self, product_id: str) -> ProductRecord | None:
        """One record, or None if it does not exist."""
        ...

    async def create_many(self, records: Sequence[ProductRecord]) -> list[ProductRecord]:
        """Insert records and return them as persisted."""
        ...

    async def mutate(
        self, product_id: str, apply: Callable[[ProductRecord], ProductRecord]
    ) -> ProductRecord | None:
        """Atomically read-modify-write one record. None if it does not exist.

        The caller supplies *what* the change is; the backend owns *atomicity*.
        That split is deliberate: a plain `replace(record)` forces callers to
        read, modify and write as three separate steps, and a concurrent writer
        landing between the read and the write is then silently lost. Each
        backend enforces this with its native mechanism — a lock in memory, a
        compare-and-swap in Postgres.

        `apply` must be pure: it may be called more than once if the backend
        retries after losing a race.
        """
        ...
