import { cn } from "@/lib/utils";
import { STATUS_LABEL } from "@/shared/lib/confidence";
import type { ProductRecord } from "@/shared/types/product";

const STATUS_CLASS: Record<ProductRecord["status"], string> = {
  approved: "bg-success-soft text-success border-success/25",
  needs_review: "bg-warning-soft text-warning border-warning/25",
  processing: "bg-muted text-muted-foreground border-border",
};

export function StatusPill({
  status,
  className,
}: {
  status: ProductRecord["status"];
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-xs font-medium",
        STATUS_CLASS[status],
        className,
      )}
    >
      <span
        className={cn(
          "size-1.5 rounded-full bg-current",
          status === "processing" && "animate-pulse",
        )}
      />
      {STATUS_LABEL[status]}
    </span>
  );
}
