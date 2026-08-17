"""Shared test fixtures.

Tests run against the in-memory repository and the mock enrichment service with
no artificial delay, so the suite needs no Supabase project and no network.
"""

import pytest
from fastapi.testclient import TestClient

from app.config import EnrichmentMode, Settings, StorageBackend, get_settings
from app.deps import reset_repository
from app.main import create_app


def build_settings(**overrides: object) -> Settings:
    """Settings isolated from any local .env file."""
    defaults: dict[str, object] = {
        "storage_backend": StorageBackend.MEMORY,
        "enrichment_mode": EnrichmentMode.MOCK,
        "mock_enrichment_delay_seconds": 0.0,
    }
    defaults.update(overrides)
    return Settings(_env_file=None, **defaults)  # type: ignore[arg-type]


def build_client(settings: Settings) -> TestClient:
    # The in-memory repository is a process-wide singleton, so it has to be
    # dropped between tests or records leak across them.
    reset_repository()
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    return TestClient(app)


@pytest.fixture
def settings() -> Settings:
    return build_settings()


@pytest.fixture
def client(settings: Settings):
    with build_client(settings) as test_client:
        yield test_client
    reset_repository()


@pytest.fixture
def uploaded_product(client: TestClient) -> dict:
    """One enriched product, via the real upload path.

    TestClient runs background tasks before returning, so enrichment has already
    completed by the time this returns.
    """
    response = client.post(
        "/api/v1/upload",
        files=[("files", ("SIE-3RT2015.pdf", b"spec sheet", "application/pdf"))],
    )
    assert response.status_code == 202
    products = client.get("/api/v1/products").json()
    assert len(products) == 1
    return products[0]
