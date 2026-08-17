import type { z } from "zod";

/** The ONLY place an API URL is defined. */
export const API_BASE_URL: string =
  (import.meta.env["VITE_API_BASE_URL"] as string | undefined) ?? "http://localhost:8000";

export const USE_MOCKS: boolean =
  (import.meta.env["VITE_USE_MOCKS"] as string | undefined) !== "false";

export const ENDPOINTS = {
  upload: "/upload",
  products: "/products",
  product: (id: string) => `/products/${id}`,
  approve: (id: string) => `/products/${id}/approve`,
  analytics: "/analytics",
} as const;

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

type RequestOptions = {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  body?: unknown;
  formData?: FormData;
  signal?: AbortSignal;
};

export async function apiRequest<T>(
  path: string,
  schema: z.ZodType<T>,
  options: RequestOptions = {},
): Promise<T> {
  const { method = "GET", body, formData, signal } = options;

  const init: RequestInit = {
    method,
    body: formData ?? (body === undefined ? null : JSON.stringify(body)),
  };
  if (!formData) init.headers = { "Content-Type": "application/json" };
  if (signal) init.signal = signal;

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, init);
  } catch {
    throw new ApiError("Could not reach the enrichment service.", 0);
  }

  if (!response.ok) {
    throw new ApiError(`Request to ${path} failed (${response.status}).`, response.status);
  }

  const json: unknown = await response.json();
  const parsed = schema.safeParse(json);
  if (!parsed.success) {
    throw new ApiError(`Unexpected response shape from ${path}.`, 500);
  }
  return parsed.data;
}
