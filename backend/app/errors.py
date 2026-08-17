"""Domain exceptions and the shared handlers that translate them to HTTP.

Routers raise these; nothing catches them locally. `register_exception_handlers`
maps each to a status code once, in one place, so error behaviour stays
consistent instead of drifting per route.

The frontend never reads an error body — `apiRequest` only inspects
`response.ok` and `response.status` — so the envelope below is for humans and
`/docs`, while the status code is the part that is contractually load-bearing.
"""

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class DomainError(Exception):
    """Base for errors that map to a known HTTP response."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ProductNotFound(DomainError):
    status_code = status.HTTP_404_NOT_FOUND

    def __init__(self, product_id: str) -> None:
        super().__init__(f"No product with id {product_id!r}.")
        self.product_id = product_id


class UploadRejected(DomainError):
    """The upload payload was well-formed HTTP but unusable as a request."""

    # Spelled numerically: Starlette renamed this constant, and the literal
    # works across versions.
    status_code = 422


class StorageUnavailable(DomainError):
    """The configured storage backend could not be reached or configured."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE


class ConcurrentUpdate(DomainError):
    """A record was contended by another writer for the whole retry budget.

    Distinct from `StorageUnavailable`: storage is healthy and the request was
    valid, it just lost every compare-and-swap. 409 says retrying may succeed,
    which is true here and is not what 503 communicates.
    """

    status_code = status.HTTP_409_CONFLICT


def register_exception_handlers(app: FastAPI) -> None:
    """Attach the shared handlers. Called once from the app factory."""

    @app.exception_handler(DomainError)
    async def _handle_domain_error(_: Request, exc: DomainError) -> JSONResponse:
        if exc.status_code >= status.HTTP_500_INTERNAL_SERVER_ERROR:
            logger.error("%s: %s", type(exc).__name__, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "error": type(exc).__name__},
        )

    @app.exception_handler(NotImplementedError)
    async def _handle_not_implemented(_: Request, exc: NotImplementedError) -> JSONResponse:
        # The real enrichment pipeline is an explicit seam. Until it is filled
        # in, surface a 501 rather than an opaque 500 so it is obvious that the
        # cause is unimplemented logic and not a crash.
        logger.warning("Unimplemented seam reached: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            content={"detail": str(exc) or "Not implemented.", "error": "NotImplementedError"},
        )
