import { createFileRoute, Link } from "@tanstack/react-router";
import { ImageIcon } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";
import { useProduct } from "@/shared/hooks/use-products";
import { attributeLabel } from "@/shared/lib/confidence";

export const Route = createFileRoute("/preview/$id")({
  head: () => ({
    meta: [
      { title: "Storefront preview — Product Intelligence Console" },
      {
        name: "description",
        content: "Preview how an enriched product record renders on the storefront.",
      },
      { property: "og:title", content: "Storefront preview — Product Intelligence Console" },
      {
        property: "og:description",
        content: "Shopper-facing preview generated from the enriched product JSON.",
      },
    ],
  }),
  component: PreviewRoute,
});

function PreviewRoute() {
  const { id } = Route.useParams();
  const { data: product, isLoading } = useProduct(id);

  if (isLoading) return <Skeleton className="h-96 w-full" />;
  if (!product) return <p className="text-sm text-muted-foreground">Product not found.</p>;

  return (
    <div className="mx-auto max-w-5xl">
      <div className="mb-4 flex items-center gap-2 text-xs text-muted-foreground">
        <Link to="/dashboard" className="hover:underline">
          Catalog
        </Link>
        <span>/</span>
        <span>{product.category}</span>
        <span>/</span>
        <span className="text-foreground">{product.sku}</span>
      </div>

      <div className="grid gap-8 rounded-lg border border-border bg-surface p-6 md:grid-cols-2">
        <div className="grid aspect-square place-items-center rounded-md border border-border bg-muted">
          <ImageIcon className="size-10 text-muted-foreground" />
        </div>
        <div>
          <h1 className="text-2xl font-semibold">{product.title}</h1>
          <p className="mt-1 font-mono text-xs text-muted-foreground">SKU {product.sku}</p>
          <p className="mt-4 text-sm leading-relaxed text-foreground/80">{product.description}</p>
          {product.certifications.length > 0 && (
            <div className="mt-4 flex flex-wrap gap-1.5">
              {product.certifications.map((cert) => (
                <span
                  key={cert}
                  className="rounded border border-border bg-secondary px-2 py-0.5 text-[11px]"
                >
                  {cert}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="mt-6 overflow-hidden rounded-lg border border-border bg-surface">
        <h2 className="border-b border-border px-4 py-3 text-sm font-semibold">Specifications</h2>
        <dl>
          {Object.entries(product.attributes).map(([name, attribute]) => (
            <div
              key={name}
              className="flex items-center justify-between border-b border-border px-4 py-2.5 text-sm last:border-0"
            >
              <dt className="text-muted-foreground">{attributeLabel(name)}</dt>
              <dd className="font-medium">
                {attribute.value === null ? "—" : String(attribute.value)}
              </dd>
            </div>
          ))}
        </dl>
      </div>
    </div>
  );
}
