"""Contract tests against the frontend's Zod schemas.

`src/shared/types/product.ts` validates every response at the boundary. Zod
rejects a response with a missing key, and rejects the *entire* product array if
one record carries an unknown `status`. These tests encode the exact key sets so
that drift fails here rather than silently blanking a screen in the browser.
"""

import re

from fastapi.testclient import TestClient

# Mirrors productRecordSchema in src/shared/types/product.ts.
PRODUCT_RECORD_KEYS = {
    "id",
    "sku",
    "category",
    "title",
    "description",
    "attributes",
    "certifications",
    "overall_confidence",
    "status",
    "created_at",
}

# Mirrors productAttributeSchema.
PRODUCT_ATTRIBUTE_KEYS = {"value", "confidence", "source_snippet", "needs_review"}

# Mirrors batchStatsSchema.
BATCH_STATS_KEYS = {
    "total_processed",
    "average_confidence",
    "approved_count",
    "needs_review_count",
    "not_found_count",
    "accuracy_vs_ground_truth",
}

# Mirrors uploadResponseSchema.
UPLOAD_RESPONSE_KEYS = {"batch_id", "accepted_count"}

VALID_STATUSES = {"processing", "needs_review", "approved"}

# The dashboard sorts created_at as a string, so the format must be fixed-width
# UTC with a literal Z — 2026-08-12T10:00:00.000Z.
ISO_Z = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")


def assert_valid_product(product: dict) -> None:
    assert set(product) == PRODUCT_RECORD_KEYS, "product key set drifted from the Zod schema"
    assert product["status"] in VALID_STATUSES
    assert isinstance(product["certifications"], list)
    assert all(isinstance(c, str) for c in product["certifications"])
    assert isinstance(product["overall_confidence"], (int, float))
    assert 0.0 <= product["overall_confidence"] <= 1.0
    assert ISO_Z.match(product["created_at"]), f"bad created_at: {product['created_at']}"

    for name, attribute in product["attributes"].items():
        assert set(attribute) == PRODUCT_ATTRIBUTE_KEYS, f"attribute {name} key set drifted"
        assert isinstance(attribute["value"], (str, int, float, type(None)))
        assert isinstance(attribute["confidence"], (int, float))
        assert 0.0 <= attribute["confidence"] <= 1.0
        assert isinstance(attribute["source_snippet"], (str, type(None)))
        assert isinstance(attribute["needs_review"], bool)


def test_product_list_matches_schema(client: TestClient, uploaded_product: dict) -> None:
    response = client.get("/api/v1/products")
    assert response.status_code == 200
    products = response.json()
    assert isinstance(products, list)
    for product in products:
        assert_valid_product(product)


def test_product_detail_matches_schema(client: TestClient, uploaded_product: dict) -> None:
    response = client.get(f"/api/v1/products/{uploaded_product['id']}")
    assert response.status_code == 200
    assert_valid_product(response.json())


def test_analytics_matches_schema(client: TestClient, uploaded_product: dict) -> None:
    response = client.get("/api/v1/analytics")
    assert response.status_code == 200
    stats = response.json()
    assert set(stats) == BATCH_STATS_KEYS, "BatchStats key set drifted from the Zod schema"
    assert isinstance(stats["accuracy_vs_ground_truth"], (int, float, type(None)))
    for key in BATCH_STATS_KEYS - {"accuracy_vs_ground_truth", "average_confidence"}:
        assert isinstance(stats[key], int), f"{key} should be an integer count"


def test_nullable_fields_are_emitted_not_dropped(client: TestClient) -> None:
    """Zod requires the key to be present; null is fine, absent is not."""
    client.post(
        "/api/v1/upload",
        files=[("files", ("NULLCHECK-1.pdf", b"x", "application/pdf"))],
    )
    stats = client.get("/api/v1/analytics").json()
    assert "accuracy_vs_ground_truth" in stats

    product = client.get("/api/v1/products").json()[0]
    for attribute in product["attributes"].values():
        assert "source_snippet" in attribute
        assert "value" in attribute


def test_created_at_is_lexicographically_sortable(client: TestClient) -> None:
    """Newest-first ordering relies on string comparison, not date parsing."""
    for index in range(3):
        client.post(
            "/api/v1/upload",
            files=[("files", (f"SKU-{index}.pdf", b"x", "application/pdf"))],
        )
    products = client.get("/api/v1/products").json()
    timestamps = [p["created_at"] for p in products]
    assert timestamps == sorted(timestamps, reverse=True)
    assert len({len(t) for t in timestamps}) == 1, "created_at must be fixed width"
