import { apiRequest, ENDPOINTS, USE_MOCKS } from "./client";
import { mockDb, mockStats } from "./mocks";
import {
  batchStatsSchema,
  productListSchema,
  productRecordSchema,
  uploadResponseSchema,
  type BatchStats,
  type ProductRecord,
  type UploadResponse,
} from "@/shared/types/product";

const delay = (ms = 350) => new Promise((resolve) => setTimeout(resolve, ms));

export async function getProducts(): Promise<ProductRecord[]> {
  if (USE_MOCKS) {
    await delay();
    return mockDb.list();
  }
  return apiRequest(ENDPOINTS.products, productListSchema);
}

export async function getProduct(id: string): Promise<ProductRecord> {
  if (USE_MOCKS) {
    await delay();
    const product = mockDb.get(id);
    if (!product) throw new Error("Product not found");
    return product;
  }
  return apiRequest(ENDPOINTS.product(id), productRecordSchema);
}

export async function approveProduct(id: string): Promise<ProductRecord> {
  if (USE_MOCKS) {
    await delay(200);
    return mockDb.update(id, { status: "approved" });
  }
  return apiRequest(ENDPOINTS.approve(id), productRecordSchema, { method: "POST" });
}

export async function flagProduct(id: string): Promise<ProductRecord> {
  if (USE_MOCKS) {
    await delay(200);
    return mockDb.update(id, { status: "needs_review" });
  }
  return apiRequest(ENDPOINTS.product(id), productRecordSchema, {
    method: "PATCH",
    body: { status: "needs_review" },
  });
}

export async function updateProductField(
  id: string,
  field: string,
  value: string | number | null,
): Promise<ProductRecord> {
  if (USE_MOCKS) {
    await delay(200);
    return mockDb.updateField(id, field, value);
  }
  return apiRequest(ENDPOINTS.product(id), productRecordSchema, {
    method: "PATCH",
    body: { attributes: { [field]: { value } } },
  });
}

export async function uploadBatch(
  files: File[],
  meta?: Record<string, string>,
): Promise<UploadResponse> {
  if (USE_MOCKS) {
    await delay(600);
    mockDb.addBatch(Math.max(files.length, 1));
    return { batch_id: `batch-${Date.now()}`, accepted_count: Math.max(files.length, 1) };
  }
  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));
  Object.entries(meta ?? {}).forEach(([key, value]) => formData.append(key, value));
  return apiRequest(ENDPOINTS.upload, uploadResponseSchema, { method: "POST", formData });
}

export async function uploadSingle(input: {
  sku: string;
  vendor: string;
  source_url?: string;
  file?: File | null;
}): Promise<UploadResponse> {
  if (USE_MOCKS) {
    await delay(500);
    mockDb.addBatch(1);
    return { batch_id: `batch-${Date.now()}`, accepted_count: 1 };
  }
  const formData = new FormData();
  formData.append("sku", input.sku);
  formData.append("vendor", input.vendor);
  if (input.source_url) formData.append("source_url", input.source_url);
  if (input.file) formData.append("files", input.file);
  return apiRequest(ENDPOINTS.upload, uploadResponseSchema, { method: "POST", formData });
}

export async function getBatchStats(): Promise<BatchStats> {
  if (USE_MOCKS) {
    await delay();
    return mockStats();
  }
  return apiRequest(ENDPOINTS.analytics, batchStatsSchema);
}
