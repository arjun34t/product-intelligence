"""Smoke tests for the analytics route."""

from fastapi.testclient import TestClient


def test_analytics_with_no_products(client: TestClient) -> None:
    response = client.get("/api/v1/analytics")
    assert response.status_code == 200
    assert response.json() == {
        "total_processed": 0,
        "average_confidence": 0.0,
        "approved_count": 0,
        "needs_review_count": 0,
        "not_found_count": 0,
        "accuracy_vs_ground_truth": None,
    }


def test_analytics_counts_reflect_products(client: TestClient) -> None:
    for index in range(4):
        client.post(
            "/api/v1/upload",
            files=[("files", (f"SKU-{index}.pdf", b"x", "application/pdf"))],
        )
    products = client.get("/api/v1/products").json()
    client.post(f"/api/v1/products/{products[0]['id']}/approve")

    stats = client.get("/api/v1/analytics").json()
    assert stats["total_processed"] == 4
    assert 0.0 <= stats["average_confidence"] <= 1.0
    assert stats["approved_count"] >= 1
    assert stats["approved_count"] + stats["needs_review_count"] <= 4


def test_analytics_reflects_a_status_change(client: TestClient) -> None:
    """The frontend invalidates ["analytics"] after every mutation, so the
    numbers must actually move when a record's status changes."""
    client.post("/api/v1/upload", data={"sku": "STATS-1", "vendor": "ACME"})
    product = client.get("/api/v1/products").json()[0]

    client.post(f"/api/v1/products/{product['id']}/approve")
    approved = client.get("/api/v1/analytics").json()
    assert approved["approved_count"] == 1
    assert approved["needs_review_count"] == 0

    client.patch(f"/api/v1/products/{product['id']}", json={"status": "needs_review"})
    flagged = client.get("/api/v1/analytics").json()
    assert flagged["approved_count"] == 0
    assert flagged["needs_review_count"] == 1


def test_health(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
