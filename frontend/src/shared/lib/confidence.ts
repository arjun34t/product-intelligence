import type { ProductRecord } from "@/shared/types/product";

/** Single source of truth for confidence thresholds. */
export const CONFIDENCE_HIGH = 0.85;
export const CONFIDENCE_LOW = 0.6;

export type ConfidenceLevel = "high" | "medium" | "low";

export function confidenceLevel(value: number): ConfidenceLevel {
  if (value >= CONFIDENCE_HIGH) return "high";
  if (value >= CONFIDENCE_LOW) return "medium";
  return "low";
}

export function formatConfidence(value: number): string {
  return `${Math.round(value * 100)}%`;
}

export function isBulkApprovable(product: ProductRecord): boolean {
  return product.status !== "processing" && product.overall_confidence >= CONFIDENCE_HIGH;
}

export const STATUS_LABEL: Record<ProductRecord["status"], string> = {
  approved: "Approved",
  needs_review: "Needs review",
  processing: "Processing",
};

export function attributeLabel(key: string): string {
  return key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}
