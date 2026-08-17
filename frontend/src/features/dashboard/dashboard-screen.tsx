import { useMemo, useState } from "react";
import { Link } from "@tanstack/react-router";
import { toast } from "sonner";
import { CheckCheck, ImageIcon, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ConfidencePill } from "@/shared/components/confidence-pill";
import { StatusPill } from "@/shared/components/status-pill";
import { isBulkApprovable } from "@/shared/lib/confidence";
import { useApproveProducts, useProducts } from "@/shared/hooks/use-products";
import type { ProductRecord } from "@/shared/types/product";

type SortKey = "confidence_asc" | "confidence_desc" | "recent";

export function DashboardScreen() {
  const { data, isLoading } = useProducts();
  const approveMany = useApproveProducts();

  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<string>("all");
  const [category, setCategory] = useState<string>("all");
  const [sort, setSort] = useState<SortKey>("confidence_asc");
  const [selected, setSelected] = useState<string[]>([]);

  const products = useMemo(() => data ?? [], [data]);

  const categories = useMemo(
    () => Array.from(new Set(products.map((p) => p.category))).sort(),
    [products],
  );

  const rows = useMemo(() => {
    const term = search.trim().toLowerCase();
    const filtered = products.filter((p) => {
      if (status !== "all" && p.status !== status) return false;
      if (category !== "all" && p.category !== category) return false;
      if (!term) return true;
      return p.sku.toLowerCase().includes(term) || p.title.toLowerCase().includes(term);
    });
    return [...filtered].sort((a, b) => {
      if (sort === "recent") return b.created_at.localeCompare(a.created_at);
      if (sort === "confidence_desc") return b.overall_confidence - a.overall_confidence;
      return a.overall_confidence - b.overall_confidence;
    });
  }, [products, search, status, category, sort]);

  const selectable = rows.filter(isBulkApprovable).map((p) => p.id);
  const allSelected = selectable.length > 0 && selectable.every((id) => selected.includes(id));

  const toggle = (id: string) =>
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));

  const bulkApprove = () => {
    const ids = selected.filter((id) => selectable.includes(id));
    if (ids.length === 0) return;
    approveMany.mutate(ids, {
      onSuccess: () => {
        toast.success(`${ids.length} product${ids.length > 1 ? "s" : ""} approved`);
        setSelected([]);
      },
      onError: () => toast.error("Bulk approve failed"),
    });
  };

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Review queue</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Lowest-confidence records first — those need a human the most.
          </p>
        </div>
        <div className="text-sm text-muted-foreground tabular-nums">
          {rows.length} of {products.length} products
        </div>
      </header>

      <div className="flex flex-wrap items-center gap-2 rounded-lg border border-border bg-surface p-3">
        <div className="relative min-w-56 flex-1">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            className="pl-8"
            placeholder="Search SKU or title"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <Select value={status} onValueChange={setStatus}>
          <SelectTrigger className="w-44">
            <SelectValue placeholder="Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            <SelectItem value="needs_review">Needs review</SelectItem>
            <SelectItem value="approved">Approved</SelectItem>
            <SelectItem value="processing">Processing</SelectItem>
          </SelectContent>
        </Select>
        <Select value={category} onValueChange={setCategory}>
          <SelectTrigger className="w-52">
            <SelectValue placeholder="Category" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All categories</SelectItem>
            {categories.map((c) => (
              <SelectItem key={c} value={c}>
                {c}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={sort} onValueChange={(value) => setSort(value as SortKey)}>
          <SelectTrigger className="w-52">
            <SelectValue placeholder="Sort" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="confidence_asc">Confidence: low to high</SelectItem>
            <SelectItem value="confidence_desc">Confidence: high to low</SelectItem>
            <SelectItem value="recent">Most recent</SelectItem>
          </SelectContent>
        </Select>
        <Button
          variant="outline"
          onClick={bulkApprove}
          disabled={selected.length === 0 || approveMany.isPending}
        >
          <CheckCheck className="size-4" />
          Approve selected ({selected.length})
        </Button>
      </div>

      <div className="overflow-hidden rounded-lg border border-border bg-surface">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-10">
                <Checkbox
                  checked={allSelected}
                  aria-label="Select all high-confidence rows"
                  onCheckedChange={(checked) => setSelected(checked ? selectable : [])}
                />
              </TableHead>
              <TableHead className="w-14" />
              <TableHead>SKU</TableHead>
              <TableHead>Title</TableHead>
              <TableHead>Category</TableHead>
              <TableHead>Confidence</TableHead>
              <TableHead>Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading &&
              Array.from({ length: 5 }).map((_, i) => (
                <TableRow key={i}>
                  <TableCell colSpan={7}>
                    <Skeleton className="h-6 w-full" />
                  </TableCell>
                </TableRow>
              ))}

            {!isLoading && rows.length === 0 && (
              <TableRow>
                <TableCell colSpan={7} className="py-10 text-center text-sm text-muted-foreground">
                  No products match these filters.
                </TableCell>
              </TableRow>
            )}

            {rows.map((product: ProductRecord) => (
              <TableRow key={product.id} className="group">
                <TableCell onClick={(e) => e.stopPropagation()}>
                  <Checkbox
                    checked={selected.includes(product.id)}
                    disabled={!isBulkApprovable(product)}
                    aria-label={`Select ${product.sku}`}
                    onCheckedChange={() => toggle(product.id)}
                  />
                </TableCell>
                <TableCell>
                  <div className="grid size-9 place-items-center rounded border border-border bg-muted">
                    <ImageIcon className="size-4 text-muted-foreground" />
                  </div>
                </TableCell>
                <TableCell className="font-mono text-xs">
                  <Link to="/products/$id" params={{ id: product.id }} className="hover:underline">
                    {product.sku}
                  </Link>
                </TableCell>
                <TableCell className="max-w-md">
                  <Link
                    to="/products/$id"
                    params={{ id: product.id }}
                    className="block truncate font-medium hover:underline"
                  >
                    {product.title}
                  </Link>
                </TableCell>
                <TableCell className="text-muted-foreground">{product.category}</TableCell>
                <TableCell>
                  <ConfidencePill value={product.overall_confidence} />
                </TableCell>
                <TableCell>
                  <StatusPill status={product.status} />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}
