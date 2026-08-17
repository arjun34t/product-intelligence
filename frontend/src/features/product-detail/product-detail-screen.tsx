import { Link } from "@tanstack/react-router";
import { toast } from "sonner";
import { ArrowLeft, CheckCircle2, Download, Eye, Flag } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ConfidenceBar, ConfidencePill } from "@/shared/components/confidence-pill";
import { StatusPill } from "@/shared/components/status-pill";
import { FieldCard } from "./field-card";
import {
  useApproveProduct,
  useFlagProduct,
  useProduct,
  useUpdateProductField,
} from "@/shared/hooks/use-products";

export function ProductDetailScreen({ id }: { id: string }) {
  const { data: product, isLoading, isError } = useProduct(id);
  const approve = useApproveProduct();
  const flag = useFlagProduct();
  const updateField = useUpdateProductField(id);

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-28 w-full" />
        <Skeleton className="h-24 w-full" />
        <Skeleton className="h-24 w-full" />
      </div>
    );
  }

  if (isError || !product) {
    return (
      <div className="rounded-lg border border-border bg-surface p-10 text-center">
        <p className="text-sm text-muted-foreground">This product could not be loaded.</p>
        <Button asChild variant="outline" size="sm" className="mt-4">
          <Link to="/dashboard">Back to review queue</Link>
        </Button>
      </div>
    );
  }

  const attributes = Object.entries(product.attributes);
  const missingCount = attributes.filter(([, a]) => a.value === null).length;
  const reviewCount = attributes.filter(([, a]) => a.needs_review && a.value !== null).length;

  const exportJson = () => {
    const blob = new Blob([JSON.stringify(product, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${product.sku}.json`;
    anchor.click();
    URL.revokeObjectURL(url);
    toast.success("Exported product JSON");
  };

  return (
    <div className="space-y-5 pb-24">
      <Link
        to="/dashboard"
        className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" /> Review queue
      </Link>

      <header className="rounded-lg border border-border bg-surface p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <span className="font-mono">{product.sku}</span>
              <span>•</span>
              <span>{product.category}</span>
            </div>
            <h1 className="mt-1.5 text-xl font-semibold">{product.title}</h1>
            <p className="mt-2 max-w-3xl text-sm text-muted-foreground">{product.description}</p>
            {product.certifications.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-1.5">
                {product.certifications.map((cert) => (
                  <span
                    key={cert}
                    className="rounded border border-border bg-secondary px-2 py-0.5 text-[11px] font-medium text-secondary-foreground"
                  >
                    {cert}
                  </span>
                ))}
              </div>
            )}
          </div>

          <div className="w-56 shrink-0 space-y-2 rounded-md border border-border bg-background p-3">
            <div className="flex items-center justify-between">
              <span className="text-xs text-muted-foreground">Overall confidence</span>
              <ConfidencePill value={product.overall_confidence} size="sm" />
            </div>
            <ConfidenceBar value={product.overall_confidence} />
            <div className="flex items-center justify-between pt-1">
              <span className="text-xs text-muted-foreground">Status</span>
              <StatusPill status={product.status} />
            </div>
            <div className="pt-1 text-xs text-muted-foreground">
              {attributes.length} fields · {reviewCount} to verify · {missingCount} not found
            </div>
          </div>
        </div>
      </header>

      <section className="space-y-3">
        <div className="flex items-baseline justify-between">
          <h2 className="text-sm font-semibold">Extracted fields</h2>
          <p className="text-xs text-muted-foreground">
            Each value is shown next to the exact source text it came from.
          </p>
        </div>
        <div className="grid gap-3">
          {attributes.map(([name, attribute]) => (
            <div key={name} className="group">
              <FieldCard
                name={name}
                attribute={attribute}
                saving={updateField.isPending}
                onSave={(value) =>
                  updateField.mutate(
                    { field: name, value },
                    {
                      onSuccess: () => toast.success(`${name} updated`),
                      onError: () => toast.error("Could not save the change"),
                    },
                  )
                }
              />
            </div>
          ))}
          {attributes.length === 0 && (
            <div className="rounded-lg border border-dashed border-border p-8 text-center text-sm text-muted-foreground">
              No fields extracted yet — this record is still processing.
            </div>
          )}
        </div>
      </section>

      <div className="fixed inset-x-0 bottom-0 z-20 border-t border-border bg-surface/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1400px] items-center justify-between gap-3 px-5 py-3">
          <p className="text-xs text-muted-foreground">
            Approving pushes this record to the catalog feed.
          </p>
          <div className="flex flex-wrap gap-2">
            <Button variant="ghost" asChild>
              <Link to="/preview/$id" params={{ id: product.id }}>
                <Eye className="size-4" /> Storefront preview
              </Link>
            </Button>
            <Button variant="outline" onClick={exportJson}>
              <Download className="size-4" /> Export
            </Button>
            <Button
              variant="outline"
              onClick={() =>
                flag.mutate(product.id, { onSuccess: () => toast("Flagged for review") })
              }
              disabled={flag.isPending}
            >
              <Flag className="size-4" /> Flag
            </Button>
            <Button
              onClick={() =>
                approve.mutate(product.id, { onSuccess: () => toast.success("Product approved") })
              }
              disabled={approve.isPending || product.status === "approved"}
            >
              <CheckCircle2 className="size-4" />
              {product.status === "approved" ? "Approved" : "Approve"}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
