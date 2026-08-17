# Enrichment pipeline — phase-wise execution plan

Single-PDF upload → extracted, evidenced product data persisted in Postgres.
Batch is explicitly out of scope until Phase 8.

Scope of this document: `backend/`. The frontend contract is frozen (see
[Contract constraints](#contract-constraints)) — no `src/shared/types/product.ts`
change is planned, and any phase that would require one is called out.

---

## Where we are today

```mermaid
flowchart LR
    UI[Upload screen] -->|POST /upload<br/>multipart| R[routers/upload.py]
    R -->|SKU strings only| S[ProductService.create_batch]
    S --> Repo[(products table)]
    R -.BackgroundTasks.-> E[ProductService.enrich_product]
    E --> Seam{{EnrichmentService.enrich record}}
    Seam --> Mock[MockEnrichmentService]
    Seam --> Real[RealEnrichmentService<br/>NotImplementedError]
    E --> Repo
    R x-.->|file bytes<br/>DISCARDED| X[ ]
    style X fill:none,stroke:none
    style Real stroke-dasharray: 5 5
```

Everything from `POST /upload` to `products` is wired and tested. Two things are
missing, and they are the reason this plan starts where it does:

| Gap | Evidence | Consequence |
|---|---|---|
| File bytes are discarded | `backend/app/routers/upload.py:83` — only `Path(f.filename).stem` is used | The pipeline has no input |
| The seam has no document input | `backend/app/services/enrichment/base.py:23` — `enrich(record)` only | `real.py` step 1 is unimplementable as specified |

A third, subtler one: `BackgroundTasks` run *after* the response is sent, at
which point Starlette has closed the `UploadFile` spooled temp file. Reading
bytes lazily inside `enrich_product` will fail. Bytes must be read in the
request handler.

---

## Target architecture

```mermaid
flowchart TD
    UI[Upload screen] -->|POST /upload| R[routers/upload.py]
    R -->|read bytes in-handler| DR[DocumentRepository.put]
    DR --> Blob[(Supabase Storage<br/>or in-memory)]
    R --> S[ProductService.create_batch<br/>sku + document refs]
    S --> P[(products)]
    R -.BackgroundTasks.-> EP[ProductService.enrich_product]
    EP -->|load refs| DR
    EP --> Seam{{EnrichmentService.enrich<br/>record, sources}}
    Seam --> Mock[MockEnrichmentService<br/>ignores sources]
    Seam --> Real[RealEnrichmentService]
    Real --> Parse[parse: PDF to PageText]
    Parse --> LLM[Claude Opus 5<br/>structured output]
    LLM --> Verify[snippet verification<br/>+ confidence + status]
    Verify --> EP
    EP -->|merge, human edits win| P
```

Layering is unchanged: routers hold no logic, services own business rules, both
storage seams sit behind Protocols in `app/repository/`.

---

## Contract constraints

These are load-bearing and constrain every phase below.

- **`ProductRecord` is closed.** `model_config = ConfigDict(extra="forbid")` on
  both sides, and the frontend validates with a closed Zod key set
  (`frontend/src/shared/types/product.ts:41`). A new wire field is a frontend PR,
  not a backend one. Everything the pipeline needs to track internally
  (document refs, error state, page numbers, token cost) goes in **storage-only
  columns** projected away by `ProductRow.to_record()`
  (`backend/app/repository/row.py:55`), exactly as `version` and `updated_at` are today.
- **`status` is a three-value enum.** A fourth value fails Zod validation for the
  *entire* `GET /products` array and blanks the dashboard. A failed enrichment
  therefore cannot surface as `status: "failed"` — see Phase 6.
- **`confidence` is 0–1, never a percentage.** `needs_review` convention is
  `confidence < 0.85` (`CONFIDENCE_HIGH`, mirrored from
  `frontend/src/shared/lib/confidence.ts`).
- **`source_snippet` must be verbatim.** The detail screen renders it as a quoted
  evidence block. A paraphrase or hallucinated quote defeats the product's whole
  premise — hence Phase 5 is a hard gate, not a nicety.
- **`created_at` is `Z`-suffixed ISO-8601** built via `app.utils.time.utc_now_iso`.

---

## Decisions needed from you

Three points where I've picked a default rather than block. Each is cheap to
reverse *before* the phase that depends on it, and expensive after.

| # | Question | Default I'll take | Blocks |
|---|---|---|---|
| D1 | Where do uploaded PDFs live? | Supabase Storage bucket `product-documents`, private, service-role access only. Mirrors the existing `STORAGE_BACKEND` toggle: `memory` keeps bytes in-process. | Phase 1 |
| D2 | A single PDF's true SKU is usually *inside* the document, not the filename. Today `datasheet.pdf` → SKU `"datasheet"`. May the pipeline overwrite `sku`? | Yes — the pipeline may replace a **filename-derived** SKU when it extracts one with confidence ≥ 0.85. A user-typed SKU (single-upload mode) is authoritative and never overwritten. Tracked by a storage-only `sku_source` column (`user` \| `filename` \| `extracted`). | Phase 4 |
| D3 | Feed the model extracted text, or the PDF natively? | Text first (deterministic, cheap, and snippet validation needs local text regardless). Native PDF document blocks are a Phase 4.5 upgrade behind `ENRICHMENT_PDF_MODE`, because industrial datasheets are table-heavy and vision reads tables materially better. | Phase 4 |

If D2 is "no", Phase 4 loses the SKU-extraction step and the single-PDF flow
produces records keyed by filename — usable, but the dashboard's SKU search
becomes near-useless for PDF-first ingestion.

---

## Phase 1 — Capture and persist the source document

**Goal:** the bytes a user uploads survive the request and are addressable later.
No enrichment logic yet.

**New seam** — `app/repository/documents.py`:

```python
class DocumentRepository(Protocol):
    async def put(self, upload: UploadedDocument) -> DocumentRef: ...
    async def get(self, ref: DocumentRef) -> bytes: ...
    async def list_for_product(self, product_id: str) -> list[DocumentRef]: ...
```

Two implementations, bound in `app/deps.py` off the existing `STORAGE_BACKEND`
setting — same pattern as `ProductRepository`, so no new toggle:
`InMemoryDocumentRepository` and `SupabaseDocumentRepository` (Storage bucket).

**Files**

- `app/models/document.py` — `DocumentRef`, `UploadedDocument` (Pydantic, internal-only; these never touch the wire)
- `app/repository/documents.py` — Protocol
- `app/repository/memory_documents.py`, `app/repository/supabase_documents.py`
- `app/deps.py` — bind `DocumentRepositoryDep`
- `app/routers/upload.py` — read `await file.read()` **inside the handler**, before returning
- `app/services/product_service.py` — `create_batch` takes `(sku, document_refs)` pairs
- `app/config.py` + `.env.example` — `SUPABASE_DOCUMENTS_BUCKET`, `MAX_UPLOAD_BYTES` (default 25 MB), `ALLOWED_UPLOAD_TYPES`

**Also in this phase:** `vendor` and `source_url` stop being discarded
(`upload.py:81` currently does `del vendor, source_url`). They persist as
storage-only columns and become pipeline inputs in Phase 4.

**Migration:** `backend/supabase/migrations/<ts>_product_documents.sql` — a
`product_documents` table (`id`, `product_id` FK, `storage_path`, `filename`,
`content_type`, `size_bytes`, `sha256`, `created_at`), RLS enabled with no
policies and privileges revoked from `anon`/`authenticated`, mirroring the
`products` migration. Plus the storage bucket, created private.

**Risk to close here:** untrusted file input. Enforce `MAX_UPLOAD_BYTES` *while*
reading (not after), reject on declared content-type **and** magic-byte sniff
(`%PDF-`), and store under a generated UUID path — never the user-supplied
filename. Deduplicate on `sha256` so a re-upload doesn't re-store bytes.

**Exit criteria**

- `POST /upload` with a PDF returns 202, and the bytes round-trip through `DocumentRepository.get`
- Oversized upload → 422 `UploadRejected`; non-PDF → 422; both without buffering the whole body
- `GET /products` response bytes are byte-identical to today (contract test still green)
- Full suite green under both `STORAGE_BACKEND=memory` and `=supabase`

---

## Phase 2 — PDF → text, with offsets

**Goal:** a deterministic, dependency-light parser. Pure function, no I/O, no LLM
— which makes it the easiest thing in the pipeline to test exhaustively.

**Files**

- `app/services/enrichment/parsing.py` — `parse_pdf(data: bytes) -> ParsedDocument`
- `ParsedDocument` = ordered `list[PageText]`, each carrying `page_number`, `text`, and character offsets into a concatenated full-text buffer

Offsets are what let Phase 5 answer "does this snippet actually occur in the
source, and on which page" without a second parse.

**Dependency:** `pypdf` for text extraction. Add `pdfplumber` only if Phase 4
evaluation shows table-heavy datasheets losing structure — and prefer resolving
that with D3's native-PDF path instead of a second parser.

**Runtime:** parsing is CPU-bound and blocking. Per the async rule, wrap it in
`anyio.to_thread.run_sync` so it never stalls the event loop.

**Guardrails:** page-count cap (`MAX_PDF_PAGES`, default 200), extraction
timeout, and an explicit `UnparseableDocument` domain error for encrypted or
image-only PDFs — those need OCR, which is out of scope and should fail loudly
rather than silently yield empty text.

**Exit criteria**

- Fixture PDFs (a clean text datasheet, a scanned/image-only one, an encrypted one, a 0-byte file) all produce either correct output or a typed error
- Snippet lookup by offset returns the right page number
- No blocking call on the event loop (assert via a concurrency test in the style of `tests/test_concurrency.py`)

---

## Phase 3 — Widen the enrichment seam

**Goal:** give `real.py` access to its inputs. This is the deviation from the
"nothing outside the seam changes" rule, so it is deliberately isolated to one
Protocol and one call site.

```python
# app/services/enrichment/base.py
class EnrichmentService(Protocol):
    async def enrich(
        self,
        record: ProductRecord,
        sources: Sequence[SourceDocument],   # new
    ) -> EnrichmentResult:                   # new
        ...
```

Two changes, each justified:

1. **`sources`** — a sequence of handles with `filename`, `content_type`, and an
   async `read() -> bytes`. Lazy, so the mock never touches storage.
   `ProductService.enrich_product` resolves refs via `DocumentRepository` and
   passes them in. `MockEnrichmentService` accepts and ignores the parameter —
   its existing SKU-seeded behaviour and every test asserting on it stay valid.

2. **`EnrichmentResult`** wraps the `ProductRecord` alongside pipeline metadata
   that must **not** reach the wire: model id, token usage, per-attribute page
   numbers, extraction warnings, proposed `sku`. Returning a bare `ProductRecord`
   would force this metadata either onto the wire (contract break) or into a
   side channel (hidden coupling). `ProductService` writes the record to the
   wire columns and the metadata to storage-only columns.

**Files:** `base.py`, `mock.py`, `real.py` signatures; `product_service.py`
call site; `deps.py` unchanged.

**Exit criteria**

- `ENRICHMENT_MODE=mock` behaves identically to today — `tests/test_products.py` and `tests/test_analytics.py` unchanged and green
- `ENRICHMENT_MODE=real` still returns 501 via the existing `NotImplementedError` handler
- `tests/test_contract.py` proves `EnrichmentResult` metadata cannot reach the wire

---

## Phase 4 — LLM extraction

**Goal:** fill in `RealEnrichmentService.enrich`. This is the only phase that
calls a model.

**Model:** `claude-opus-5` via the async SDK (`AsyncAnthropic`) — the pipeline is
I/O-bound and must not block the request loop. Thinking is on by default on this
model; `output_config.effort` is the cost/latency lever, defaulting to `high`.

**Output shaping:** structured outputs (`output_config.format` with a JSON
schema), *not* prompt-instructed JSON. Assistant prefill returns a 400 on this
model, and schema-constrained decoding removes the whole parse-retry loop.

**Prompt caching:** the system prompt and the attribute-taxonomy block are
stable across every SKU — put the `cache_control` breakpoint at the end of that
prefix and the volatile document text after it. On Opus 5 the minimum cacheable
prefix is 512 tokens, so the taxonomy alone will cache.

**What the model returns**, per the schema:

- `attributes` — a map of `{value, confidence, source_snippet, page}` — snippets must be verbatim substrings
- `certifications` — flat list of standard identifiers (`"IEC 60947-4-1"`), top-level, **not** an attribute
- `category`, `title`, `description`
- `extracted_sku` + its confidence (D2)

**Files**

- `app/services/enrichment/real.py` — orchestration
- `app/services/enrichment/prompts.py` — system prompt, taxonomy, few-shot
- `app/services/enrichment/schema.py` — the extraction JSON schema
- `app/services/enrichment/client.py` — thin `AsyncAnthropic` wrapper: timeout, retry on 429/5xx via SDK `max_retries`, typed errors
- `app/config.py` + `.env.example` — `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` (default `claude-opus-5`), `ANTHROPIC_MAX_TOKENS` (16000), `ANTHROPIC_EFFORT`, `ANTHROPIC_TIMEOUT_SECONDS`, `ENRICHMENT_PDF_MODE`

**Attribute taxonomy:** seed it from the keys the frontend already renders
(`voltage`, `current_rating`, `dimensions`, `material`, `mounting`, `weight`,
`ip_rating`, `poles`, `wire_range`, `color`, `contact_config`,
`sensing_distance`, `output_type` — see `mock.py:37-140`). The map is open by
design (`attributes: dict[str, ProductAttribute]`, jsonb in Postgres), so the
model may add keys, but the taxonomy anchors the common ones so the dashboard's
columns stay populated.

**Never do:** put the API key in the prompt, log the key, or log full document
text at INFO. Log the model id, token usage, and duration.

**Phase 4.5 (conditional on D3):** add native PDF document blocks for
layout-heavy datasheets, gated by `ENRICHMENT_PDF_MODE=native`. Text extraction
still runs, because Phase 5 needs it.

**Exit criteria**

- A real datasheet PDF produces a populated `ProductRecord` end to end
- Zero raw `dict` on any boundary — every LLM response validated into a Pydantic model
- Cache hits confirmed via `usage.cache_read_input_tokens` > 0 on the second call
- API-key-absent → typed startup error naming the missing variable, in the style of `Settings.require_supabase`

---

## Phase 5 — Evidence verification and scoring

**Goal:** guarantee that every rendered snippet is real. Treat the model's
`source_snippet` as a *claim* to be checked against Phase 2's parsed text, not
as trusted output.

**Files:** `app/services/enrichment/verification.py`

**Rules**

1. Normalize whitespace and Unicode (NFKC) on both sides, then require the
   snippet to occur in the page text. Exact-after-normalization only — no fuzzy
   matching, since a near-match is exactly the failure mode this guards against.
2. Snippet not found → drop the snippet to `None` **and** cap that attribute's
   confidence below `CONFIDENCE_HIGH`, forcing `needs_review = True`. The value
   survives (it may still be right); the false evidence does not.
3. `needs_review = confidence < CONFIDENCE_HIGH` (0.85), computed here — never
   trusted from the model.
4. `overall_confidence` = mean of per-attribute confidences, rounded to 2dp,
   matching the mock's convention so the analytics screen stays coherent.
5. `status` = `approved` if `overall_confidence >= CONFIDENCE_HIGH` else
   `needs_review`. Never `processing`, never a fourth value.
6. Never emit `confidence == 1.0` with `needs_review == False` — that pair is the
   marker `ProductService._is_human_edited` uses to protect human edits during
   the post-enrichment merge (`product_service.py:29`). A pipeline that claims it
   would make its own output un-overwritable.
7. Record the verification outcome per attribute in `EnrichmentResult` metadata:
   `verified` / `unverified` / `absent`. This is what makes hallucination rate
   measurable later.

**Exit criteria**

- Adversarial test: a stubbed model returning a plausible-but-absent snippet results in `source_snippet is None` and `needs_review is True`
- Property test: no output ever carries `confidence == 1.0 and not needs_review`
- Verified-snippet rate logged per record

---

## Phase 6 — Failure handling and observability

**Goal:** a failed enrichment must be visible and retryable without breaking the
frontend's closed status enum.

Today, any failure is caught and logged (`product_service.py:181-188`) and the
record sits in `processing` forever. The dashboard renders that as a spinner
that never resolves.

**Approach — storage-only failure state:**

- New storage-only columns: `enrichment_state` (`pending` \| `running` \| `succeeded` \| `failed`), `enrichment_error`, `enrichment_attempts`, `enrichment_last_attempt_at`
- On terminal failure: set `enrichment_state = 'failed'` **and** move the wire `status` to `needs_review` with a `description` explaining a human needs to look. This keeps the record actionable in the existing UI without widening the enum.
- Retry with bounded exponential backoff for transient classes only (429, 5xx, timeouts). Never retry a 400 or a refusal.
- `stop_reason == "refusal"` is a distinct, non-retryable outcome — check it **before** reading `response.content`, since a refusal returns HTTP 200 with empty or partial content. Record the category in `enrichment_error`.

**Files:** `app/errors.py` (`EnrichmentFailed`, `UnparseableDocument`,
`DocumentUnavailable`), `app/repository/row.py`, `app/services/product_service.py`,
migration for the new columns.

**Contract note:** exposing enrichment failure *properly* in the UI needs a
frontend change (a fourth status, or a separate error field). That's a
deliberately deferred, separately-scoped PR — flagged, not smuggled in.

**Exit criteria**

- Simulated API outage → record lands in `needs_review` with `enrichment_state='failed'` and a readable error, not stuck in `processing`
- Transient error retries; 400 and refusal do not
- The existing "product disappeared mid-enrichment" path (`product_service.py:177`) still logs and does not raise

---

## Phase 7 — Verification, docs, and cost

**Goal:** the thing is provably working before it's called done.

**Tests** (`TestClient`-based, matching the existing suite's shape):

- `tests/test_enrichment_real.py` — full pipeline against a stubbed Anthropic client; no network in CI
- `tests/test_parsing.py` — the PDF fixture matrix from Phase 2
- `tests/test_verification.py` — the adversarial and property tests from Phase 5
- `tests/test_documents.py` — both `DocumentRepository` implementations against one shared conformance suite
- `tests/test_upload.py` — extended for size, type, and byte round-trip
- `tests/test_contract.py` — extended to prove no new storage-only column leaks to the wire

**A live smoke run** against one real datasheet with `ENRICHMENT_MODE=real`,
executed and its output inspected — not just the mocked suite. Per the repo
rule: never hand back code that hasn't been run.

**Docs:** `backend/README.md` gains a pipeline section; `.env.example` stays
current with every new variable (it is the config contract).

**Cost baseline:** measure tokens per document with `count_tokens` on
representative datasheets, record cost per record, and confirm the cache is
actually hitting. This is the number that decides whether batch is affordable.

---

## Phase 8 — Batch (deferred)

Not in scope. Recorded so the earlier phases don't accidentally foreclose it.

Single-PDF works with `BackgroundTasks` because there is exactly one in-process
task. At 200 files it does not: `BackgroundTasks` is in-process, unbounded, and
lost on restart — 200 concurrent Anthropic calls will hit rate limits and the
event loop will be saturated.

What Phase 8 adds:

- A bounded worker pool with a concurrency semaphore (`ENRICHMENT_CONCURRENCY`), replacing raw `BackgroundTasks`
- CSV/XLSX fan-out — one record per row, which `_derive_skus` today explicitly defers to the pipeline (`upload.py:36-41`)
- Per-batch progress. `UploadResponse.batch_id` already exists and nothing reads it; a batch-status route is a frontend contract addition
- The Message Batches API for non-latency-sensitive runs — 50% cost reduction, which is likely the deciding factor at 200-file scale

Nothing in Phases 1–7 should need rework to get here: the document seam is
already many-per-product, and `create_batch` is already plural.

---

## Sequencing summary

| Phase | Deliverable | Depends on | Frontend change? |
|---|---|---|---|
| 1 | Document capture + storage seam | D1 | No |
| 2 | PDF → text with offsets | — | No |
| 3 | Widened enrichment seam | 1, 2 | No |
| 4 | LLM extraction | 3, D2, D3 | No |
| 4.5 | Native PDF for layout | 4, D3 | No |
| 5 | Snippet verification + scoring | 2, 4 | No |
| 6 | Failure handling | 4, 5 | Deferred PR for a true failed state |
| 7 | Tests, docs, cost baseline | 1–6 | No |
| 8 | Batch | 7 | Yes — batch-status route |

Phases 1 and 2 are independent and can land in either order. Phase 4 is the only
phase that requires an API key, so 1–3 and 5's test scaffolding are all
developable and testable offline.
