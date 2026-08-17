"""FastAPI application factory."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.errors import register_exception_handlers
from app.routers import analytics, products, upload

logging.basicConfig(level=logging.INFO)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    app = FastAPI(
        title=settings.project_name,
        version="0.1.0",
        summary="Backend for the Product Intelligence Console.",
    )

    # The frontend sends no cookies, tokens or auth headers, so credentials stay
    # off and a plain origin allowlist is enough.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    # Routes are versioned. The frontend points VITE_API_BASE_URL at this
    # prefix, so its own paths stay bare (`/products`, `/analytics`).
    for router in (upload.router, products.router, analytics.router):
        app.include_router(router, prefix=settings.api_v1_prefix)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
