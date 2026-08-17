"""Application settings, sourced entirely from the environment.

Nothing here is hardcoded at a call site: every knob the app reads goes through
`Settings` so behaviour is changed by environment, not by editing code.
"""

from enum import Enum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class StorageBackend(str, Enum):
    """Which `ProductRepository` implementation to bind."""

    SUPABASE = "supabase"
    MEMORY = "memory"


class EnrichmentMode(str, Enum):
    """Which `EnrichmentService` implementation to bind.

    `REAL` is the not-yet-implemented AI pipeline; `MOCK` is the deterministic
    stand-in that lets the full UI flow be exercised before it exists.
    """

    MOCK = "mock"
    REAL = "real"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- HTTP -------------------------------------------------------------
    api_v1_prefix: str = "/api/v1"
    project_name: str = "Product Intelligence API"

    # Origins allowed by CORS. The frontend sends no cookies or auth headers,
    # so credentials stay off.
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8080",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:8080",
    ]

    # --- Storage ----------------------------------------------------------
    storage_backend: StorageBackend = StorageBackend.MEMORY

    supabase_url: str | None = None
    # Service-role key: this is a trusted server-side process, and the products
    # table has no per-user RLS policy to satisfy.
    supabase_key: str | None = None
    supabase_products_table: str = "products"

    # --- Enrichment pipeline ---------------------------------------------
    enrichment_mode: EnrichmentMode = EnrichmentMode.MOCK

    # Artificial lag in the mock pipeline, so records are observably in the
    # "processing" state for a moment rather than completing instantly.
    mock_enrichment_delay_seconds: float = 2.0

    # Rejected beyond this count on a single upload. The UI advertises a 200
    # file cap but does not enforce it, so it is enforced here.
    max_upload_files: int = 200

    def require_supabase(self) -> tuple[str, str]:
        """Return Supabase credentials, or explain precisely what is missing."""
        missing = [
            name
            for name, value in (
                ("SUPABASE_URL", self.supabase_url),
                ("SUPABASE_KEY", self.supabase_key),
            )
            if not value
        ]
        if missing:
            raise RuntimeError(
                f"STORAGE_BACKEND=supabase requires {' and '.join(missing)} to be set. "
                "Set them in backend/.env, or use STORAGE_BACKEND=memory to run "
                "without a Supabase project."
            )
        assert self.supabase_url is not None and self.supabase_key is not None
        return self.supabase_url, self.supabase_key


@lru_cache
def get_settings() -> Settings:
    """Cached accessor so the environment is read once per process."""
    return Settings()
