"""The `public.products` row shape.

`ProductRecord` is the *wire* contract and sets `extra="forbid"`, so validating a
database row against it directly couples the two: the table could never carry a
column the frontend does not know about without every read raising
`ValidationError`. This model owns the storage shape instead, and projects down
to the wire shape on the way out.

`ProductRow` deliberately does **not** subclass `ProductRecord`. A subclass
would satisfy every `ProductRecord` type hint above the repository and FastAPI
would happily serialise `version` onto the wire — exactly the drift
`tests/test_contract.py` exists to catch. The duplicated field declarations are
the price of that separation, and `tests/test_row.py` guards them.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict

from app.models.product import ProductAttribute, ProductRecord, ProductStatus
from app.utils.time import to_wire_iso


class ProductRow(BaseModel):
    """One row of `public.products`. Never crosses the repository boundary."""

    # Unknown columns are ignored rather than rejected, so a migration that adds
    # one does not have to ship in lockstep with a backend deploy.
    model_config = ConfigDict(extra="ignore")

    # --- wire fields, mirroring ProductRecord ----------------------------
    id: str
    sku: str
    category: str
    title: str
    description: str
    attributes: dict[str, ProductAttribute]
    certifications: list[str]
    overall_confidence: float
    status: ProductStatus
    #: PostgREST hands `timestamptz` back as a string, in `+00:00` form.
    created_at: str

    # --- storage-only ----------------------------------------------------
    #: Compare-and-swap token. See `SupabaseProductRepository.mutate`.
    version: int = 1
    #: Maintained by a Postgres trigger, never written by the application.
    updated_at: str | None = None

    @classmethod
    def from_record(cls, record: ProductRecord, *, version: int = 1) -> "ProductRow":
        return cls(**record.model_dump(mode="json"), version=version)

    def to_record(self) -> ProductRecord:
        """Project down to the wire shape, dropping every storage-only column."""
        data = self.model_dump(mode="json", include=set(ProductRecord.model_fields))
        # Postgres returns `+00:00`, which sorts incorrectly against the `Z` form
        # the dashboard compares with localeCompare.
        data["created_at"] = to_wire_iso(self.created_at)
        return ProductRecord.model_validate(data)

    def to_row(self) -> dict[str, Any]:
        """The dict to hand PostgREST. `updated_at` is the trigger's job."""
        return self.model_dump(mode="json", exclude={"updated_at"})


#: Explicit projections. Reads that do not need the CAS token do not fetch it,
#: and PostgREST fails loudly at the storage boundary if a column is renamed or
#: dropped — better than a ValidationError surfacing much further up.
WIRE_COLUMNS = ",".join(ProductRecord.model_fields)
ROW_COLUMNS = ",".join(ProductRow.model_fields)