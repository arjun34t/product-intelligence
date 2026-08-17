import { cn } from "@/lib/utils";
import { confidenceLevel, formatConfidence } from "@/shared/lib/confidence";

const LEVEL_CLASS = {
  high: "bg-success-soft text-success border-success/25",
  medium: "bg-warning-soft text-warning border-warning/25",
  low: "bg-danger-soft text-danger border-danger/25",
} as const;

export function ConfidencePill({
  value,
  className,
  size = "md",
}: {
  value: number;
  className?: string;
  size?: "sm" | "md";
}) {
  const level = confidenceLevel(value);
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-md border font-medium tabular-nums",
        size === "sm" ? "px-1.5 py-0.5 text-[11px]" : "px-2 py-0.5 text-xs",
        LEVEL_CLASS[level],
        className,
      )}
    >
      <span className="size-1.5 rounded-full bg-current" />
      {formatConfidence(value)}
    </span>
  );
}

export function ConfidenceBar({ value, className }: { value: number; className?: string }) {
  const level = confidenceLevel(value);
  const barColor =
    level === "high" ? "bg-success" : level === "medium" ? "bg-warning" : "bg-danger";
  return (
    <div className={cn("h-1.5 w-full overflow-hidden rounded-full bg-muted", className)}>
      <div
        className={cn("h-full rounded-full", barColor)}
        style={{ width: `${Math.round(value * 100)}%` }}
      />
    </div>
  );
}
