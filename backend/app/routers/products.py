"""Product routes — backs the review dashboard and the product detail screen.

HTTP only: parse, delegate to `ProductService`, return. No business logic and no
`try/except` — domain errors are translated centrally by the handlers in
`app.errors`.

Dashboard and detail share this router because they are the same REST resource;
splitting per screen would scatter `/products/{id}` across two files.
"""

from fastapi import APIRouter

from app.deps import ProductServiceDep
from app.models.product import ProductPatchRequest, ProductRecord

router = APIRouter(tags=["products"])


@router.get("/products", response_model=list[ProductRecord])
async def list_products(service: ProductServiceDep) -> list[ProductRecord]:
    """Every record, newest first.

    Deliberately unpaginated and unfiltered: the dashboard does all searching,
    filtering and sorting client-side against the full set.
    """
    return await service.list_products()


@router.get("/products/{product_id}", response_model=ProductRecord)
async def get_product(product_id: str, service: ProductServiceDep) -> ProductRecord:
    return await service.get_product(product_id)


@router.patch("/products/{product_id}", response_model=ProductRecord)
async def patch_product(
    product_id: str, patch: ProductPatchRequest, service: ProductServiceDep
) -> ProductRecord:
    """Partial update; returns the full record.

    The frontend sends two shapes here: `{"status": "needs_review"}` when a user
    flags a record, and `{"attributes": {"<field>": {"value": ...}}}` when they
    edit one field inline.
    """
    return await service.patch_product(product_id, patch)


@router.post("/products/{product_id}/approve", response_model=ProductRecord)
async def approve_product(product_id: str, service: ProductServiceDep) -> ProductRecord:
    """Approve a record. Takes no body.

    Bulk approve on the dashboard fires these concurrently, one per selected
    row, so this must be safe to run in parallel.
    """
    return await service.approve_product(product_id)
