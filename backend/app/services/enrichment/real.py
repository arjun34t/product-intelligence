"""The real AI enrichment pipeline. Not implemented.

This is the single place the extraction logic belongs. It is bound by setting
`ENRICHMENT_MODE=real`; everything upstream (routers, services, repository) is
already wired and needs no change when the body below is filled in.
"""

from app.models.product import ProductRecord


class RealEnrichmentService:
    """Enriches a product record from its source documents using an LLM."""

    async def enrich(self, record: ProductRecord) -> ProductRecord:
        # What belongs here, in order:
        #
        # 1. Resolve sources for `record.sku` — the uploaded file(s) held against
        #    this record, and/or a vendor lookup by SKU. Parse PDF/CSV/XLSX into
        #    text, keeping byte offsets so snippets can be quoted verbatim.
        #
        # 2. Call the LLM to extract structured attributes. For every attribute
        #    it must return:
        #      - value          the extracted value, or None if genuinely absent
        #      - confidence     0-1 float, NOT a percentage
        #      - source_snippet the *verbatim* substring of the source document
        #                       the value came from, or None. The detail screen
        #                       renders this as a quoted evidence block, so a
        #                       paraphrase or a hallucinated quote defeats the
        #                       entire point of the product. Validate that the
        #                       snippet actually occurs in the source text.
        #      - needs_review   convention elsewhere is `confidence < 0.85`
        #                       (CONFIDENCE_HIGH in src/shared/lib/confidence.ts)
        #
        # 3. Classify `category`, and generate `title` and `description`.
        #
        # 4. Extract `certifications` as a flat list of standard identifiers
        #    (e.g. "IEC 60947-4-1", "UL 508"). Note this is a top-level field,
        #    not an attribute.
        #
        # 5. Set `overall_confidence` (0-1) and set `status` to "approved" or
        #    "needs_review" — never leave it "processing", and never introduce a
        #    fourth status value: the frontend's Zod enum rejects the entire
        #    product list if one record carries an unknown status.
        #
        # 6. Preserve `id`, `sku` and `created_at` unchanged.
        #
        # Use an async LLM client — this runs on the request event loop and must
        # not block. Model configuration belongs in app/config.py, not here.
        raise NotImplementedError(
            "Real enrichment pipeline is not implemented yet. "
            "Set ENRICHMENT_MODE=mock to run against the deterministic stand-in."
        )
