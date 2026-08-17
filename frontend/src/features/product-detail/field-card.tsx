import { useState } from "react";
import { Check, Pencil, Quote, TriangleAlert, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ConfidencePill } from "@/shared/components/confidence-pill";
import { attributeLabel, confidenceLevel } from "@/shared/lib/confidence";
import type { ProductAttribute } from "@/shared/types/product";
import { cn } from "@/lib/utils";

export function FieldCard({
  name,
  attribute,
  onSave,
  saving,
}: {
  name: string;
  attribute: ProductAttribute;
  onSave: (value: string) => void;
  saving: boolean;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(String(attribute.value ?? ""));

  const missing = attribute.value === null || attribute.value === "";
  const level = confidenceLevel(attribute.confidence);

  const commit = () => {
    onSave(draft);
    setEditing(false);
  };

  return (
    <div
      className={cn(
        "rounded-lg border bg-surface p-4",
        missing ? "border-danger/30" : "border-border",
      )}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
            {attributeLabel(name)}
          </div>

          {editing ? (
            <div className="mt-2 flex items-center gap-2">
              <Input
                autoFocus
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") commit();
                  if (e.key === "Escape") setEditing(false);
                }}
                className="h-9 max-w-sm"
              />
              <Button size="sm" onClick={commit} disabled={saving}>
                <Check className="size-4" />
                Save
              </Button>
              <Button size="sm" variant="ghost" onClick={() => setEditing(false)}>
                <X className="size-4" />
              </Button>
            </div>
          ) : (
            <div className="mt-1 flex items-center gap-2">
              <span className={cn("text-[15px] font-medium", missing && "text-danger")}>
                {missing ? "Not found — please verify" : String(attribute.value)}
              </span>
              <button
                type="button"
                aria-label={`Edit ${attributeLabel(name)}`}
                onClick={() => {
                  setDraft(String(attribute.value ?? ""));
                  setEditing(true);
                }}
                className="rounded p-1 text-muted-foreground opacity-0 transition-opacity hover:bg-secondary hover:text-foreground focus:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100"
              >
                <Pencil className="size-3.5" />
              </button>
            </div>
          )}
        </div>

        <ConfidencePill value={attribute.confidence} />
      </div>

      <div className="mt-3">
        {attribute.source_snippet ? (
          <figure className="rounded-md border-l-2 border-primary/40 bg-accent/50 px-3 py-2">
            <div className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
              <Quote className="size-3" /> Extracted from source
            </div>
            <blockquote className="mt-1 font-mono text-xs leading-relaxed text-foreground/80">
              “{attribute.source_snippet}”
            </blockquote>
          </figure>
        ) : (
          <div className="flex items-center gap-2 rounded-md border border-dashed border-danger/30 bg-danger-soft/60 px-3 py-2 text-xs text-danger">
            <TriangleAlert className="size-3.5" />
            No supporting text found in the source documents — value needs manual verification.
          </div>
        )}
      </div>

      {level !== "high" && !missing && (
        <p className="mt-2 text-xs text-muted-foreground">
          {level === "medium"
            ? "Partial match — the source text supports this loosely."
            : "Weak evidence — the model inferred this rather than reading it."}
        </p>
      )}
    </div>
  );
}
