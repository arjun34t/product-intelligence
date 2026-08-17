import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Skeleton } from "@/components/ui/skeleton";
import { formatConfidence } from "@/shared/lib/confidence";
import { useBatchStats, useProducts } from "@/shared/hooks/use-products";

function StatCard({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-lg border border-border bg-surface p-4">
      <div className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
        {label}
      </div>
      <div className="mt-2 text-2xl font-semibold tabular-nums">{value}</div>
      {hint && <div className="mt-1 text-xs text-muted-foreground">{hint}</div>}
    </div>
  );
}

export function AnalyticsScreen() {
  const { data: stats, isLoading } = useBatchStats();
  const { data: products } = useProducts();

  if (isLoading || !stats) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} className="h-24 w-full" />
        ))}
      </div>
    );
  }

  const outcomeData = [
    { name: "Auto-approved", value: stats.approved_count, color: "var(--success)" },
    { name: "Needs review", value: stats.needs_review_count, color: "var(--warning)" },
    { name: "Fields not found", value: stats.not_found_count, color: "var(--danger)" },
  ];

  const byCategory = Object.entries(
    (products ?? []).reduce<Record<string, { total: number; count: number }>>((acc, p) => {
      const bucket = acc[p.category] ?? { total: 0, count: 0 };
      bucket.total += p.overall_confidence;
      bucket.count += 1;
      acc[p.category] = bucket;
      return acc;
    }, {}),
  ).map(([category, { total, count }]) => ({
    category,
    confidence: Math.round((total / count) * 100),
  }));

  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-xl font-semibold">Batch analytics</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Pipeline health across every processed record.
        </p>
      </header>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Products processed" value={String(stats.total_processed)} />
        <StatCard
          label="Average confidence"
          value={formatConfidence(stats.average_confidence)}
          hint="Across all extracted fields"
        />
        <StatCard
          label="Auto-approved"
          value={`${Math.round((stats.approved_count / Math.max(stats.total_processed, 1)) * 100)}%`}
          hint={`${stats.approved_count} of ${stats.total_processed} records`}
        />
        <StatCard
          label="Accuracy vs ground truth"
          value={
            stats.accuracy_vs_ground_truth === null
              ? "—"
              : formatConfidence(stats.accuracy_vs_ground_truth)
          }
          hint={
            stats.accuracy_vs_ground_truth === null ? "No labelled set loaded" : "Labelled sample"
          }
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-lg border border-border bg-surface p-4">
          <h2 className="text-sm font-semibold">Outcome split</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={outcomeData}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={60}
                  outerRadius={95}
                >
                  {outcomeData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 flex flex-wrap gap-4">
            {outcomeData.map((entry) => (
              <div
                key={entry.name}
                className="flex items-center gap-1.5 text-xs text-muted-foreground"
              >
                <span className="size-2 rounded-full" style={{ backgroundColor: entry.color }} />
                {entry.name} ({entry.value})
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-lg border border-border bg-surface p-4">
          <h2 className="text-sm font-semibold">Average confidence by category</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={byCategory} margin={{ left: -20 }}>
                <XAxis
                  dataKey="category"
                  tick={{ fontSize: 11 }}
                  interval={0}
                  angle={-15}
                  textAnchor="end"
                  height={60}
                />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(value: number) => `${value}%`} />
                <Bar dataKey="confidence" fill="var(--primary)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
