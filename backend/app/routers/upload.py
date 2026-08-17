"""Upload route — backs the upload screen.

One endpoint serves both of the screen's modes, because the frontend posts both
to `POST /upload`:

* **Bulk**   — repeated `files` parts (a SKU CSV, or a set of spec PDFs).
* **Single** — `sku` + `vendor`, with an optional `source_url` and an optional
  single `files` part. When no file is attached the `files` key is absent
  entirely, which is why every field below is optional.

Responds as soon as the records are created. The UI explicitly tells the user
"enrichment runs in the background", so this must not block on the pipeline.
"""

import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, Form, UploadFile, status

from app.config import Settings
from app.deps import ProductServiceDep, SettingsDep
from app.errors import UploadRejected
from app.models.upload import UploadResponse

router = APIRouter(tags=["upload"])


def _derive_skus(
    files: list[UploadFile] | None,
    sku: str | None,
    settings: Settings,
) -> list[str]:
    """Work out which SKUs this upload represents.

    Single mode is identified by the presence of an explicit `sku`. Otherwise
    each uploaded file becomes one record, keyed by its filename — matching the
    frontend's own accounting, where `accepted_count` equals the file count.

    Expanding a SKU CSV into one record per *row* belongs with the document
    parsing in the enrichment seam, not here; until then a CSV yields a single
    record that the pipeline is responsible for fanning out.
    """
    if sku and sku.strip():
        return [sku.strip()]

    uploaded = files or []
    if not uploaded:
        raise UploadRejected(
            "Provide either a 'sku' field (single mode) or at least one 'files' "
            "part (bulk mode)."
        )
    if len(uploaded) > settings.max_upload_files:
        raise UploadRejected(
            f"{len(uploaded)} files exceeds the limit of {settings.max_upload_files}."
        )

    return [
        Path(item.filename).stem if item.filename else f"UNTITLED-{index + 1}"
        for index, item in enumerate(uploaded)
    ]


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def upload(
    background_tasks: BackgroundTasks,
    service: ProductServiceDep,
    settings: SettingsDep,
    files: list[UploadFile] | None = File(None),
    sku: str | None = Form(None),
    vendor: str | None = Form(None),
    source_url: str | None = Form(None),
) -> UploadResponse:
    # `vendor` and `source_url` are accepted so the single-mode form posts
    # cleanly and the values are available to the pipeline later. Persisting
    # them needs a column on the record, which is a contract change the frontend
    # types would have to agree to first.
    del vendor, source_url

    skus = _derive_skus(files, sku, settings)
    created = await service.create_batch(skus)

    # Runs after the response is sent, so the caller is never held up.
    for record in created:
        background_tasks.add_task(service.enrich_product, record.id)

    return UploadResponse(batch_id=f"batch-{uuid.uuid4().hex[:12]}", accepted_count=len(created))
