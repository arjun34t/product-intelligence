"""Wire model for the upload screen.

Mirrors `uploadResponseSchema` in `src/shared/types/product.ts`.
"""

from pydantic import BaseModel, ConfigDict


class UploadResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    #: Correlates the accepted records. Required by the frontend's Zod schema,
    #: though nothing in the UI reads it yet — there is no batch-status route.
    batch_id: str
    accepted_count: int
