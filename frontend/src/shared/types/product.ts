import { z } from "zod";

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

/* ---- Runtime validation at the API boundary (wire format = snake_case) ---- */

export const productAttributeSchema: z.ZodType<ProductAttribute> = z.object({
  value: z.union([z.string(), z.number(), z.null()]),
  confidence: z.number(),
  source_snippet: z.string().nullable(),
  needs_review: z.boolean(),
});

export const productRecordSchema: z.ZodType<ProductRecord> = z.object({
  id: z.string(),
  sku: z.string(),
  category: z.string(),
  title: z.string(),
  description: z.string(),
  attributes: z.record(productAttributeSchema),
  certifications: z.array(z.string()),
  overall_confidence: z.number(),
  status: z.enum(["processing", "needs_review", "approved"]),
  created_at: z.string(),
});

export const productListSchema = z.array(productRecordSchema);

export const batchStatsSchema: z.ZodType<BatchStats> = z.object({
  total_processed: z.number(),
  average_confidence: z.number(),
  approved_count: z.number(),
  needs_review_count: z.number(),
  not_found_count: z.number(),
  accuracy_vs_ground_truth: z.number().nullable(),
});

export const uploadResponseSchema = z.object({
  batch_id: z.string(),
  accepted_count: z.number(),
});

export type UploadResponse = z.infer<typeof uploadResponseSchema>;
