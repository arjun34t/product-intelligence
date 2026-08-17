# Product Intelligence — backend

FastAPI service behind the Product Intelligence Console frontend. This is a
skeleton: all the plumbing is real, the AI enrichment logic is not written yet
and sits behind an explicit seam.

## Running it

```sh
python -m venv .venv
.venv/Scripts/activate          # Windows; .venv/bin/activate elsewhere
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Interactive docs at http://localhost:8000/docs, health check at `/health`.

Out of the box it runs on the in-memory store with the mock pipeline, so no
Supabase project is needed to bring it up.

```sh
pytest
```

## The contract

Routes are mounted under `/api/v1`. The frontend keeps its own paths bare and
carries the prefix in `VITE_API_BASE_URL` instead.

| Method + path | Request | Response |
|---|---|---|
| `GET /products` | — | `ProductRecord[]`, newest first |
| `GET /products/{id}` | — | `ProductRecord` |
| `POST /products/{id}/approve` | no body | `ProductRecord` |
| `PATCH /products/{id}` | `{"status": "needs_review"}` | `ProductRecord` |
| `PATCH /products/{id}` | `{"attributes": {"<field>": {"value": ...}}}` | `ProductRecord` |
| `POST /upload` | multipart, see below | `{batch_id, accepted_count}` (202) |
| `GET /analytics` | — | `BatchStats` |

`POST /upload` serves both upload modes. Bulk sends repeated `files` parts;
single sends `sku` + `vendor` with an optional `source_url` and an optional
single `files` part. Every field is optional because the browser omits `files`
entirely when no file is attached.

### Why the models are rigid

`src/shared/types/product.ts` validates every response with Zod at the boundary,
so the response shape is a hard contract, not a suggestion:

- **Field names are snake_case and never aliased.** There is no transformation
  layer on either side.
- **Every key must be present.** Zod rejects a missing key; emit `null` instead
  of dropping it. Only `source_snippet` and `accuracy_vs_ground_truth` are
  nullable, plus `value` via its union.
- **`status` is a closed set** — `processing` | `needs_review` | `approved`. A
  fourth value fails validation for the *entire* `GET /products` array and
  blanks the dashboard, so internal states must never leak into it. The database
  enforces this with a check constraint too.
- **`created_at` must be fixed-width ISO-8601 UTC ending in `Z`.** The dashboard
  sorts it with `localeCompare`, i.e. string comparison. Everything goes through
  `app/utils/time.py`; `datetime.isoformat()` is not used because it emits
  `+00:00` and drops zero microseconds.
- **Confidences are 0–1 floats**, not percentages. The UI multiplies by 100.
- Extra fields are silently stripped by Zod, so additive changes are safe.

`tests/test_contract.py` encodes these key sets, so drift fails the suite rather
than a screen in the browser.

### `not_found_count`

Defined here as **the number of records with at least one attribute whose value
came back null**.

This deliberately differs from the frontend mock, which computes
`round(null_attributes / total_attributes * product_count)` — a per-attribute
ratio scaled by a record count. The analytics screen charts `not_found_count` as
a pie slice beside `approved_count` and `needs_review_count`, which are both
per-record, so a per-record definition is the one that makes the chart coherent.

## Layout

```
app/
├── main.py          app factory: CORS, exception handlers, router mounting
├── config.py        all settings, from the environment
├── deps.py          the only place implementations are chosen
├── errors.py        domain exceptions + the shared handlers
├── models/          Pydantic wire models — the contract
├── routers/         HTTP only; no business logic
├── services/        business logic
│   └── enrichment/  the pipeline seam
├── repository/      the storage seam
└── utils/
supabase/migrations/ schema
tests/
```

Dashboard and product-detail share `routers/products.py` rather than getting one
router each: they are the same REST resource, and splitting them would scatter
`/products/{id}` across two files. Upload and analytics have their own.

## The two seams

**Storage** — everything talks to the `ProductRepository` protocol
(`repository/base.py`). `InMemoryProductRepository` backs the tests and lets the
API run with no Supabase project; `SupabaseProductRepository` persists. Switching
is `STORAGE_BACKEND=memory|supabase`, and adding a third backend means one new
file plus one line in `deps.py`.

**Enrichment** — `EnrichmentService` (`services/enrichment/base.py`), selected by
`ENRICHMENT_MODE=mock|real`.

- `mock.py` fabricates plausible attributes seeded by the SKU, so the same input
  always yields the same record. It exists so the whole UI flow — upload,
  dashboard, field review, approve, analytics — is exercisable before any model
  is wired up.
- `real.py` is **the place the AI logic goes**. It currently raises
  `NotImplementedError` and carries a step-by-step comment describing what
  belongs there. Nothing outside that file needs to change when it is filled in.

`POST /upload` creates records in `processing` and returns immediately; the
pipeline runs as a background task, matching the UI's "enrichment runs in the
background" copy. If enrichment raises, it is logged and the record stays in
`processing` — a failed pipeline never breaks the upload response.

## Supabase

Apply `supabase/migrations/`, then set `STORAGE_BACKEND=supabase` with
`SUPABASE_URL` and `SUPABASE_KEY` in `.env`. `memory` stays the committed
default, so a fresh clone runs with no credentials.

Use the **service-role** key. RLS is enabled on the table with no permissive
policy and the browser-facing roles have had their grants revoked, so a leaked
anon key cannot read or write it; the service role bypasses RLS. If the frontend
is ever pointed straight at Supabase, or per-user ownership is introduced,
explicit policies need adding at that point.

### The row is not the wire record

`ProductRecord` is the frontend contract and sets `extra="forbid"`. The table
carries columns it must never see, so `repository/row.py` owns the row shape and
projects down to the wire shape on read. Two storage-only columns today:

- `version` — the compare-and-swap token (below).
- `updated_at` — maintained by a Postgres trigger, never written by the app.

`created_at` is a real `timestamptz` so it can be indexed and ordered by the
database; the repository converts it back to the wire format on read. Adapting
storage types to the wire format is that layer's job.

`ProductRow` deliberately does not subclass `ProductRecord` — a subclass would
satisfy every `ProductRecord` type hint and FastAPI would serialise `version`
onto the wire, which is the drift `tests/test_contract.py` exists to catch.

### Concurrent writes

`ProductRepository.mutate(id, apply)` is the only write path for existing
records. The caller supplies *what* changes; the backend owns *atomicity* — a
lock in memory, `update ... where id = ? and version = ?` in Postgres, retrying
on a lost race. `apply` must therefore be pure.

This matters most for enrichment, which awaits a model for seconds while the
user can be editing the same record. The result is merged against the current
record rather than written back wholesale, so a human edit (`confidence == 1.0`,
`needs_review == False`) and a human-set status both survive. See
`tests/test_concurrency.py`.

A PostgREST update that matches no rows returns `200` with an empty list, not an
error — so a lost compare-and-swap looks like success unless it is checked
explicitly. Exhausting the retry budget raises `ConcurrentUpdate` (409).

## Known gap

The frontend has no `refetchInterval` anywhere, so a record created in
`processing` does not auto-refresh when enrichment finishes — the page has to be
reloaded. That is a frontend change, noted here so it is not mistaken for a
backend bug.
