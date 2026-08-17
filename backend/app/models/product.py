"""Wire models for product records.

Field names and casing mirror `src/shared/types/product.ts` exactly. The
frontend validates every response with Zod at the boundary, so this module is a
hard contract, not a convenience:

* No alias generator. Names stay snake_case on the wire.
* Nothing is omitted. Pydantic serializes every field, and a missing key fails
  Zod validation. Emit `null`, never drop the key.
* `status` is a closed set. A fourth value fails validation for the *entire*
  `GET /products` array and blanks the dashboard, so internal-only states must
  never leak into it.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

#: Mirrors the Zod enum. Widening this requires a matching frontend change.
ProductStatus = Literal["processing", "needs_review", "approved"]

#: Zod accepts `z.union([z.string(), z.number(), z.null()])` here.
AttributeValue = str | float | None


class ProductAttribute(BaseModel):
    """One extracted field, carried alongside the evidence for it."""

    model_config = ConfigDict(extra="forbid")

    value: AttributeValue = None
    #: 0-1, not a percentage. The UI multiplies by 100 for display.
    confidence: float = Field(ge=0.0, le=1.0)
    #: The verbatim source text the value came from; null when nothing backed it.
    source_snippet: str | None = None
    needs_review: bool


class ProductRecord(BaseModel):
    """A full product record, as every product-returning endpoint responds."""

    model_config = ConfigDict(extra="forbid")

    id: str
    sku: str
    category: str
    title: str
    description: str
    attributes: dict[str, ProductAttribute]
    certifications: list[str]
    overall_confidence: float = Field(ge=0.0, le=1.0)
    status: ProductStatus
    #: ISO-8601 UTC with a literal `Z`. The dashboard sorts these with
    #: `localeCompare`, so the format must be fixed-width and lexicographically
    #: sortable — an offset like `+00:00` would sort incorrectly against `Z`.
    #: Built via `app.utils.time.utc_now_iso`, never `datetime.isoformat()`.
    created_at: str


class ProductAttributePatch(BaseModel):
    """The attribute half of a PATCH body.

    The frontend sends only `value` — never confidence, source_snippet or
    needs_review. See `updateProductField` in src/shared/api/products.ts.
    """

    model_config = ConfigDict(extra="forbid")

    value: AttributeValue = None


class ProductPatchRequest(BaseModel):
    """PATCH /products/{id}.

    The frontend sends two disjoint partial bodies to this one route:
    `{"status": "needs_review"}` to flag a record, and
    `{"attributes": {"<field>": {"value": ...}}}` to edit a single field.
    Both keys are optional; `exclude_unset` distinguishes "absent" from "null".
    """

    model_config = ConfigDict(extra="forbid")

    status: ProductStatus | None = None
    attributes: dict[str, ProductAttributePatch] | None = None
