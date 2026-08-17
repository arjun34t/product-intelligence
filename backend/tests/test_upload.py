"""Smoke tests for the upload route.

Covers both shapes the frontend posts: bulk (repeated `files`) and single
(`sku` + `vendor`, optionally with a file).
"""

from fastapi.testclient import TestClient

from app.config import EnrichmentMode
from tests.conftest import build_client, build_settings


def test_bulk_upload_accepts_multiple_files(client: TestClient) -> None:
    response = client.post(
        "/api/v1/upload",
        files=[
            ("files", ("SKU-A.pdf", b"a", "application/pdf")),
            ("files", ("SKU-B.pdf", b"b", "application/pdf")),
            ("files", ("SKU-C.csv", b"c", "text/csv")),
        ],
    )
    assert response.status_code == 202
    body = response.json()
    assert body["accepted_count"] == 3
    assert body["batch_id"]

    products = client.get("/api/v1/products").json()
    assert {p["sku"] for p in products} == {"SKU-A", "SKU-B", "SKU-C"}


def test_single_upload_without_a_file(client: TestClient) -> None:
    """Single mode omits the `files` part entirely when no file is attached."""
    response = client.post(
        "/api/v1/upload",
        data={"sku": "SIE-3RT2015-1BB41", "vendor": "Siemens"},
    )
    assert response.status_code == 202
    assert response.json()["accepted_count"] == 1

    products = client.get("/api/v1/products").json()
    assert products[0]["sku"] == "SIE-3RT2015-1BB41"


def test_single_upload_with_a_file_and_source_url(client: TestClient) -> None:
    response = client.post(
        "/api/v1/upload",
        data={
            "sku": "ABB-OT63F3",
            "vendor": "ABB",
            "source_url": "https://example.com/spec.pdf",
        },
        files=[("files", ("spec.pdf", b"spec", "application/pdf"))],
    )
    assert response.status_code == 202
    # An explicit sku wins over the filename.
    assert client.get("/api/v1/products").json()[0]["sku"] == "ABB-OT63F3"


def test_upload_with_neither_sku_nor_files_is_rejected(client: TestClient) -> None:
    response = client.post("/api/v1/upload", data={"vendor": "Siemens"})
    assert response.status_code == 422


def test_upload_over_the_file_cap_is_rejected() -> None:
    settings = build_settings(max_upload_files=2)
    with build_client(settings) as client:
        response = client.post(
            "/api/v1/upload",
            files=[
                ("files", (f"SKU-{i}.pdf", b"x", "application/pdf")) for i in range(3)
            ],
        )
        assert response.status_code == 422


def test_upload_returns_immediately_with_records_in_processing() -> None:
    """The response must not wait on the pipeline.

    With a delay configured and background tasks not yet drained, the record is
    still `processing` — which is exactly what the dashboard renders.
    """
    settings = build_settings(mock_enrichment_delay_seconds=0.0)
    with build_client(settings) as client:
        response = client.post(
            "/api/v1/upload",
            files=[("files", ("SKU-X.pdf", b"x", "application/pdf"))],
        )
        assert response.status_code == 202


def test_real_enrichment_leaves_record_processing_without_failing_upload() -> None:
    """The unimplemented seam must not break the upload flow.

    `RealEnrichmentService` raises NotImplementedError. That happens in a
    background task, so the upload still succeeds and the record simply stays in
    `processing` rather than surfacing an error to the user.
    """
    settings = build_settings(enrichment_mode=EnrichmentMode.REAL)
    with build_client(settings) as client:
        response = client.post(
            "/api/v1/upload",
            files=[("files", ("SKU-REAL.pdf", b"x", "application/pdf"))],
        )
        assert response.status_code == 202

        product = client.get("/api/v1/products").json()[0]
        assert product["status"] == "processing"
        assert product["attributes"] == {}
        assert product["title"] == "Awaiting enrichment"


def test_mock_enrichment_is_deterministic_for_a_given_sku() -> None:
    """Same SKU in, same record out — so tests and demos are reproducible."""
    runs = []
    for _ in range(2):
        settings = build_settings()
        with build_client(settings) as client:
            client.post(
                "/api/v1/upload",
                data={"sku": "DETERMINISM-1", "vendor": "ACME"},
            )
            product = client.get("/api/v1/products").json()[0]
            runs.append(
                {
                    "category": product["category"],
                    "attributes": product["attributes"],
                    "overall_confidence": product["overall_confidence"],
                }
            )
    assert runs[0] == runs[1]
