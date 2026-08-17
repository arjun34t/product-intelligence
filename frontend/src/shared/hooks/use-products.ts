import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  approveProduct,
  flagProduct,
  getBatchStats,
  getProduct,
  getProducts,
  updateProductField,
  uploadBatch,
  uploadSingle,
} from "@/shared/api/products";

export const productKeys = {
  all: ["products"] as const,
  detail: (id: string) => ["products", id] as const,
  stats: ["analytics"] as const,
};

export function useProducts() {
  return useQuery({ queryKey: productKeys.all, queryFn: getProducts });
}

export function useProduct(id: string) {
  return useQuery({ queryKey: productKeys.detail(id), queryFn: () => getProduct(id) });
}

export function useBatchStats() {
  return useQuery({ queryKey: productKeys.stats, queryFn: getBatchStats });
}

function useInvalidateProducts() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: productKeys.all });
    void queryClient.invalidateQueries({ queryKey: productKeys.stats });
  };
}

export function useApproveProduct() {
  const invalidate = useInvalidateProducts();
  return useMutation({ mutationFn: approveProduct, onSuccess: invalidate });
}

export function useApproveProducts() {
  const invalidate = useInvalidateProducts();
  return useMutation({
    mutationFn: (ids: string[]) => Promise.all(ids.map(approveProduct)),
    onSuccess: invalidate,
  });
}

export function useFlagProduct() {
  const invalidate = useInvalidateProducts();
  return useMutation({ mutationFn: flagProduct, onSuccess: invalidate });
}

export function useUpdateProductField(id: string) {
  const invalidate = useInvalidateProducts();
  return useMutation({
    mutationFn: (input: { field: string; value: string | number | null }) =>
      updateProductField(id, input.field, input.value),
    onSuccess: invalidate,
  });
}

export function useUploadBatch() {
  const invalidate = useInvalidateProducts();
  return useMutation({ mutationFn: (files: File[]) => uploadBatch(files), onSuccess: invalidate });
}

export function useUploadSingle() {
  const invalidate = useInvalidateProducts();
  return useMutation({ mutationFn: uploadSingle, onSuccess: invalidate });
}
