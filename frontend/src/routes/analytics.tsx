import { createFileRoute } from "@tanstack/react-router";
import { AnalyticsScreen } from "@/features/analytics/analytics-screen";

export const Route = createFileRoute("/analytics")({
  head: () => ({
    meta: [
      { title: "Batch analytics — Product Intelligence Console" },
      {
        name: "description",
        content: "Confidence, approval and accuracy metrics across the enrichment pipeline.",
      },
      { property: "og:title", content: "Batch analytics — Product Intelligence Console" },
      {
        property: "og:description",
        content: "Pipeline health metrics for AI-enriched product data at batch scale.",
      },
    ],
  }),
  component: AnalyticsScreen,
});
