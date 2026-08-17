import { createFileRoute } from "@tanstack/react-router";
import { ProductDetailScreen } from "@/features/product-detail/product-detail-screen";

export const Route = createFileRoute("/products/$id")({
  head: () => ({
    meta: [
      { title: "Product review — Product Intelligence Console" },
      {
        name: "description",
        content: "Field-by-field review of an AI-enriched product with source evidence.",
      },
      { property: "og:title", content: "Product review — Product Intelligence Console" },
      {
        property: "og:description",
        content: "See every extracted value next to the source text it came from.",
      },
    ],
  }),
  component: ProductDetailRoute,
});

function ProductDetailRoute() {
  const { id } = Route.useParams();
  return <ProductDetailScreen id={id} />;
}
