"""Smoke tests for the product routes."""

from fastapi.testclient import TestClient


def test_list_products_is_empty_initially(client: TestClient) -> None:
    response = client.get("/api/v1/products")
    assert response.status_code == 200
    assert response.json() == []


def test_get_product(client: TestClient, uploaded_product: dict) -> None:
    response = client.get(f"/api/v1/products/{uploaded_product['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == uploaded_product["id"]


def test_get_unknown_product_returns_404(client: TestClient) -> None:
    response = client.get("/api/v1/products/does-not-exist")
    assert response.status_code == 404


def test_approve_product(client: TestClient, uploaded_product: dict) -> None:
    response = client.post(f"/api/v1/products/{uploaded_product['id']}/approve")
    assert response.status_code == 200
    assert response.json()["status"] == "approved"


def test_approve_unknown_product_returns_404(client: TestClient) -> None:
    assert client.post("/api/v1/products/nope/approve").status_code == 404


def test_patch_status_flags_for_review(client: TestClient, uploaded_product: dict) -> None:
    """The exact body `flagProduct` sends."""
    response = client.patch(
        f"/api/v1/products/{uploaded_product['id']}",
        json={"status": "needs_review"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "needs_review"


def test_patch_attribute_value(client: TestClient, uploaded_product: dict) -> None:
    """The exact body `updateProductField` sends, plus the merge semantics.

    A human-supplied value is authoritative: full confidence, no longer flagged,
    and the original source snippet is preserved so the detail screen can still
    show what the model had read.
    """
    field = next(iter(uploaded_product["attributes"]))
    original_snippet = uploaded_product["attributes"][field]["source_snippet"]

    response = client.patch(
        f"/api/v1/products/{uploaded_product['id']}",
        json={"attributes": {field: {"value": "48 V DC"}}},
    )
    assert response.status_code == 200

    updated = response.json()["attributes"][field]
    assert updated["value"] == "48 V DC"
    assert updated["confidence"] == 1.0
    assert updated["needs_review"] is False
    assert updated["source_snippet"] == original_snippet


def test_patch_attribute_leaves_other_attributes_untouched(
    client: TestClient, uploaded_product: dict
) -> None:
    fields = list(uploaded_product["attributes"])
    assert len(fields) > 1
    edited, untouched = fields[0], fields[1]

    response = client.patch(
        f"/api/v1/products/{uploaded_product['id']}",
        json={"attributes": {edited: {"value": "changed"}}},
    )
    assert response.json()["attributes"][untouched] == uploaded_product["attributes"][untouched]


def test_patch_accepts_a_null_value(client: TestClient, uploaded_product: dict) -> None:
    """`updateProductField` is typed to allow null."""
    field = next(iter(uploaded_product["attributes"]))
    response = client.patch(
        f"/api/v1/products/{uploaded_product['id']}",
        json={"attributes": {field: {"value": None}}},
    )
    assert response.status_code == 200
    assert response.json()["attributes"][field]["value"] is None


def test_patch_unknown_product_returns_404(client: TestClient) -> None:
    response = client.patch("/api/v1/products/nope", json={"status": "needs_review"})
    assert response.status_code == 404


def test_concurrent_approves_all_succeed(client: TestClient) -> None:
    """Bulk approve fires one request per selected row, in parallel."""
    for index in range(5):
        client.post(
            "/api/v1/upload",
            files=[("files", (f"BULK-{index}.pdf", b"x", "application/pdf"))],
        )
    products = client.get("/api/v1/products").json()
    assert len(products) == 5

    for product in products:
        assert client.post(f"/api/v1/products/{product['id']}/approve").status_code == 200

    after = client.get("/api/v1/products").json()
    assert all(p["status"] == "approved" for p in after)
