"""Dependency wiring.

The only place that decides *which* repository and *which* enrichment
implementation the app runs with. Both choices come from settings, so switching
storage or turning on the real pipeline is an environment change.
"""

from typing import Annotated

from fastapi import Depends

from app.config import EnrichmentMode, Settings, StorageBackend, get_settings
from app.repository.base import ProductRepository
from app.repository.memory import InMemoryProductRepository
from app.services.analytics_service import AnalyticsService
from app.services.enrichment.base import EnrichmentService
from app.services.enrichment.mock import MockEnrichmentService
from app.services.enrichment.real import RealEnrichmentService
from app.services.product_service import ProductService

SettingsDep = Annotated[Settings, Depends(get_settings)]

#: Process-wide repository. The in-memory implementation keeps its records here,
#: so it must not be rebuilt per request.
_repository: ProductRepository | None = None


def get_repository(settings: SettingsDep) -> ProductRepository:
    global _repository
    if _repository is None:
        if settings.storage_backend is StorageBackend.SUPABASE:
            # Imported lazily so running with STORAGE_BACKEND=memory never
            # requires the supabase package or any network configuration.
            from app.repository.supabase import SupabaseProductRepository

            _repository = SupabaseProductRepository(settings)
        else:
            _repository = InMemoryProductRepository()
    return _repository


def reset_repository() -> None:
    """Drop the cached repository. Used by tests to isolate state."""
    global _repository
    _repository = None


def get_enrichment_service(settings: SettingsDep) -> EnrichmentService:
    if settings.enrichment_mode is EnrichmentMode.REAL:
        return RealEnrichmentService()
    return MockEnrichmentService(delay_seconds=settings.mock_enrichment_delay_seconds)


RepositoryDep = Annotated[ProductRepository, Depends(get_repository)]
EnrichmentDep = Annotated[EnrichmentService, Depends(get_enrichment_service)]


def get_product_service(
    repository: RepositoryDep, enrichment: EnrichmentDep
) -> ProductService:
    return ProductService(repository=repository, enrichment=enrichment)


def get_analytics_service(repository: RepositoryDep) -> AnalyticsService:
    return AnalyticsService(repository=repository)


ProductServiceDep = Annotated[ProductService, Depends(get_product_service)]
AnalyticsServiceDep = Annotated[AnalyticsService, Depends(get_analytics_service)]
