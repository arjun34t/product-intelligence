import { createFileRoute } from "@tanstack/react-router";
import { UploadScreen } from "@/features/upload/upload-screen";

export const Route = createFileRoute("/upload")({
  head: () => ({
    meta: [
      { title: "Upload products — Product Intelligence Console" },
      {
        name: "description",
        content:
          "Ingest SKUs, catalog rows and spec sheets into the AI product enrichment pipeline.",
      },
      { property: "og:title", content: "Upload products — Product Intelligence Console" },
      {
        property: "og:description",
        content: "Bulk or single product ingestion for the enrichment pipeline.",
      },
    ],
  }),
  component: UploadScreen,
});
