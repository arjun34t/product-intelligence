import { createFileRoute } from "@tanstack/react-router";
import { DashboardScreen } from "@/features/dashboard/dashboard-screen";

export const Route = createFileRoute("/dashboard")({
  head: () => ({
    meta: [
      { title: "Review queue — Product Intelligence Console" },
      {
        name: "description",
        content: "Review enriched product records ordered by extraction confidence.",
      },
      { property: "og:title", content: "Review queue — Product Intelligence Console" },
      {
        property: "og:description",
        content: "Filter, search and bulk-approve AI-enriched product records.",
      },
    ],
  }),
  component: DashboardScreen,
});
