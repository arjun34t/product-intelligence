-- Product records for the Product Intelligence Console.
--
-- Column names match the API wire format one-for-one (see app/models/product.py
-- and src/shared/types/product.ts) so the repository layer stays a thin mapping
-- rather than a translation layer.
--
-- Two deliberate differences from the wire shape:
--
--   * created_at is a real timestamptz here so Postgres can index and order it.
--     SupabaseProductRepository normalises it back to the frontend's
--     `Z`-suffixed string form on read.
--   * version and updated_at are storage-only. They are projected away by
--     ProductRow.to_record() and must never reach the wire — the frontend
--     validates responses against a closed Zod key set.

create table if not exists public.products (
    id                 text primary key,
    sku                text        not null,
    category           text        not null default 'Uncategorised',
    title              text        not null default '',
    description        text        not null default '',

    -- Open map of attribute_name -> {value, confidence, source_snippet,
    -- needs_review}. Kept as jsonb rather than a child table because the
    -- attribute set is not fixed: it is whatever the pipeline extracts.
    attributes         jsonb       not null default '{}'::jsonb,

    -- Flat list of standard identifiers, e.g. ["IEC 60947-4-1", "UL 508"].
    -- Top-level on the record, not an attribute.
    certifications     jsonb       not null default '[]'::jsonb,

    overall_confidence double precision not null default 0,

    -- Mirrors the frontend's Zod enum exactly. A value outside this set fails
    -- validation for the entire product list and blanks the dashboard, so the
    -- constraint is enforced here rather than trusted.
    status             text        not null default 'processing'
                       check (status in ('processing', 'needs_review', 'approved')),

    created_at         timestamptz not null default now(),

    -- Storage-only. Drives the compare-and-swap in
    -- SupabaseProductRepository.mutate(): an UPDATE guarded on the version it
    -- read, so a concurrent writer loses the race and retries rather than
    -- silently overwriting the other writer's changes.
    version            bigint      not null default 1,

    -- Storage-only. Maintained by the trigger below, not by the application,
    -- so it stays honest even for writes that bypass the repository.
    updated_at         timestamptz not null default now()
);

-- The dashboard always reads newest-first, and the analytics screen reads the
-- full table; this covers the ordering for both.
--
-- id is a secondary key because create_batch stamps one created_at across an
-- entire upload, so a 200-file batch produces 200 exact ties. Without a
-- tiebreaker Postgres may return those rows in a different order on each call.
create index if not exists products_created_at_idx
    on public.products (created_at desc, id);

-- Status is the dashboard's primary filter.
create index if not exists products_status_idx
    on public.products (status);

-- Dashboard search matches on SKU.
create index if not exists products_sku_idx
    on public.products (sku);

-- Keep updated_at honest without the application having to remember it.
-- search_path is pinned empty so the function resolves nothing through a
-- caller-controlled path; every reference below must be schema-qualified.
-- Without this a role with a mutable search_path could shadow what runs here.
create or replace function public.products_touch_updated_at()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $$
begin
    new.updated_at = pg_catalog.now();
    return new;
end
$$;

drop trigger if exists products_touch_updated_at on public.products;
create trigger products_touch_updated_at
    before update on public.products
    for each row execute function public.products_touch_updated_at();

-- Row Level Security
--
-- The backend connects with the service-role key, which bypasses RLS. RLS is
-- still enabled so that a leaked anon key cannot read or write the table: with
-- RLS on and no permissive policy, anon access is denied by default.
--
-- If the frontend is ever pointed straight at Supabase, or per-user ownership
-- is introduced, add explicit policies here at that point.
alter table public.products enable row level security;

-- Belt and braces beyond RLS. Supabase grants table privileges to the
-- browser-facing roles by default; neither has any business reaching this
-- table, and revoking means a policy added by mistake still grants nothing.
revoke all on public.products from anon, authenticated;