# Product Alchemy

App overview

Build a web app called Product Intelligence Console for an industrial B2B commerce company. It's an internal tool that lets a content-ops user turn limited product data (a bare SKU, a spec PDF, a thin catalog row) into rich, structured, commerce-ready product records using an AI enrichment pipeline. The backend is a separate FastAPI service — this app is the frontend only, and needs to talk to it over a clean REST/JSON contract.

The core workflow: upload products (bulk or single) → pipeline processes them in the background → user reviews a dashboard of results, ordered by confidence → user opens a product to see each field next to its source text and a confidence score → user edits/approves → user exports or pushes to the catalog.

Build in React + TypeScript + Vite, styled with Tailwind CSS and shadcn/ui components. Use TanStack Router for navigation (file-based routing under `src/routes/`, server-rendered via TanStack Start), TanStack Query for all server-state/data-fetching, and Zod to validate API responses at the boundary. Do not use Redux or other global state libraries — TanStack Query plus local component state is enough.

Pages / routes

/upload — Upload screen (default landing page)

/dashboard — Review dashboard (list of processed products)

/products/:id — Product detail / review view

/analytics — Batch stats summary

/preview/:id — (stretch) mocked storefront product-page preview

Screen specs

1. Upload (/upload)

Two clearly separated modes in one screen, e.g. tabs or a toggle:

Bulk mode: drag-and-drop file upload (CSV of SKUs, or multiple spec PDFs), a small table preview of what was parsed before submitting, a submit button that kicks off processing.

Single mode: a form with SKU, vendor name, and an optional file/URL field, submit button. On submit, show a toast/progress state and redirect to /dashboard. Assume the backend processes asynchronously — don't block the UI waiting for a synchronous response.

2. Review dashboard (/dashboard)

A table/grid of processed products. Each row shows: thumbnail placeholder, SKU, title, category, an overall confidence badge (color-coded: green ≥85%, amber 60–84%, red <60%), and a status pill (Approved, Needs review, Processing). Include:

Filter/sort controls: by status, by confidence, by category

Search by SKU or title

Bulk-select checkboxes with a bulk "Approve" action for high-confidence rows

Clicking a row goes to /products/:id

3. Product detail (/products/:id)

This is the most important screen — it's the "explainability" view. Layout: product summary header (title, SKU, category, overall confidence) at top. Below it, a list of fields (voltage, dimensions, material, certifications, description, etc.), each rendered as a card/row with:

Field name and current value (editable inline)

A confidence indicator (small percentage + color)

The source snippet the value was extracted from, shown as a quoted, visually distinct block — or a "Not found — please verify" state if there's no source

An edit icon that turns the value into an input field Bottom of the page: "Approve", "Reject/flag", and "Export" actions. Design this screen so a non-technical ops person immediately understands why the AI filled in each value — that's the product's core differentiator, treat it as the centerpiece, not a data dump.

4. Analytics (/analytics)

Simple stat cards + one or two charts (use recharts): total products processed, average confidence, % auto-approved vs needs-review vs not-found, and (if ground-truth data is available from the backend) an accuracy-vs-ground-truth number. This screen exists mainly to prove the pipeline works at batch scale — keep it lightweight.

5. Storefront preview (/preview/:id) — stretch goal

A simple mocked e-commerce product page (title, hero image placeholder, description, spec table, breadcrumb) rendered purely from the same product JSON — to visually show "this is what the shopper would see." Build this last, only if time allows.

Data contracts (define these first, as the single source of truth)

Create src/shared/types/product.ts with interfaces that mirror the backend's Pydantic schema field-for-field, including exact key names (the backend will send snake_case JSON — don't rename fields to camelCase on the way in, keep the wire format as-is to avoid silent mismatches):

ts

export interface ProductAttribute {
  value: string | number | null;
  confidence: number; // 0-1
  source_snippet: string | null;
  needs_review: boolean;
}

export interface ProductRecord {
  id: string;
  sku: string;
  category: string;
  title: string;
  description: string;
  attributes: Record<string, ProductAttribute>;
  certifications: string[];
  overall_confidence: number;
  status: "processing" | "needs_review" | "approved";
  created_at: string;
}

export interface BatchStats {
  total_processed: number;
  average_confidence: number;
  approved_count: number;
  needs_review_count: number;
  not_found_count: number;
  accuracy_vs_ground_truth: number | null;
}

Everyone on the team builds against these types. If the backend changes a field, this is the one file that needs updating.

API integration

Put all HTTP calls behind a single service layer, never call fetch directly from components:

src/shared/api/client.ts — a thin wrapper around fetch (or axios) reading the base URL from import.meta.env.VITE_API_BASE_URL, with shared error handling

src/shared/api/products.ts — functions like getProducts(), getProduct(id), approveProduct(id), updateProductField(id, field, value), uploadBatch(files), getBatchStats() — each one typed with the interfaces above and wrapped in a TanStack Query hook (useProducts(), useProduct(id), etc.)

Assume REST endpoints roughly matching: POST /upload, GET /products, GET /products/{id}, PATCH /products/{id}, POST /products/{id}/approve, GET /analytics. Make the base paths easy to change in one place.

Critical for parallel development: build a mock mode. Add a src/shared/api/mocks.ts with realistic fake data matching the exact interfaces, and an env flag (VITE_USE_MOCKS=true) that makes the query hooks return mock data instead of calling the real API. This lets frontend devs build and demo every screen before the FastAPI backend is ready, and lets backend devs build against the same typed contract independently.

Folder structure (for splitting work across the team)

src/
  routes/               # file-based routes + __root.tsx (layout, providers)
  router.tsx            # router construction, QueryClient context
  features/
    upload/             # owns: upload screen, file parsing UI, upload form
    dashboard/          # owns: product table, filters, bulk actions
    product-detail/     # owns: field cards, source-highlight UI, edit/approve flow
    analytics/          # owns: stat cards, charts
  shared/
    api/                # client.ts, products.ts, mocks.ts  <-- the contract, touched by everyone but owned by no single feature
    types/               # product.ts
    components/          # shared UI (badges, confidence pill, layout shell)
    hooks/

Each features/* folder should be self-contained (its own components, minimal cross-imports from other feature folders) so two or three people can each own one folder and integrate through shared/api and shared/types without stepping on each other's files.

Design direction

Clean, professional B2B SaaS aesthetic — this is an internal tool for ops staff, not a consumer storefront. Neutral background, one accent color for primary actions, confidence conveyed through color (green/amber/red) used consistently everywhere it appears. Dense but readable tables. Avoid generic AI-template look (no purple gradients, no giant hero sections) — favor a Linear/Notion-style utilitarian interface with clear hierarchy.

Constraints

TypeScript strict mode on

No hardcoded API URLs outside client.ts

No business logic (validation, confidence thresholds) duplicated across components — keep it in shared/

Every screen must work against mock data with zero backend running

---

## Repository layout

```
.
├── frontend/     # React + TanStack Start UI
└── backend/      # FastAPI + Supabase service
```

Each side is self-contained: its own dependencies, config and `.env`. Nothing but this
README, `.gitignore` and the engineering rules lives at the root.

## Frontend

Requires Node.js 20+ and npm.

```sh
cd frontend
npm install
npm run dev       # dev server on http://localhost:8080
npm run build     # production build into .output/
npm run lint
```

The frontend runs standalone against mock data by default — every screen works with no
backend running. To point it at the real backend, copy `frontend/.env.example` to
`frontend/.env`:

```
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_USE_MOCKS=false
```

`VITE_USE_MOCKS` is treated as **on** unless the value is exactly the string `false`. When
mocks are active the header shows an amber "Mock data" badge, so it's always visible which
mode you're in.

## Backend

Requires Python 3.11+.

```sh
cd backend
python -m venv .venv && .venv/Scripts/activate   # Windows; use .venv/bin/activate elsewhere
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload --port 8000
pytest
```

See [backend/README.md](backend/README.md) for the endpoint contract, the Supabase schema,
and where the enrichment logic plugs in.
