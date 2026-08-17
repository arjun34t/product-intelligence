import { useRef, useState } from "react";
import { useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { FileUp, Loader2, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useUploadBatch, useUploadSingle } from "@/shared/hooks/use-products";
import { cn } from "@/lib/utils";

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function guessRows(file: File) {
  return file.name.toLowerCase().endsWith(".csv") ? "CSV of SKUs" : "Spec document";
}

export function UploadScreen() {
  const navigate = useNavigate();
  const [files, setFiles] = useState<File[]>([]);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const [sku, setSku] = useState("");
  const [vendor, setVendor] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [singleFile, setSingleFile] = useState<File | null>(null);

  const batchUpload = useUploadBatch();
  const singleUpload = useUploadSingle();

  const addFiles = (list: FileList | null) => {
    if (!list) return;
    setFiles((prev) => [...prev, ...Array.from(list)]);
  };

  const submitBatch = () => {
    if (files.length === 0) return;
    batchUpload.mutate(files, {
      onSuccess: (res) => {
        toast.success(`${res.accepted_count} items queued`, {
          description: "Enrichment runs in the background — results appear as they finish.",
        });
        setFiles([]);
        void navigate({ to: "/dashboard" });
      },
      onError: () => toast.error("Upload failed. Check the enrichment service."),
    });
  };

  const submitSingle = (event: React.FormEvent) => {
    event.preventDefault();
    if (!sku.trim() || !vendor.trim()) return;
    singleUpload.mutate(
      { sku: sku.trim(), vendor: vendor.trim(), source_url: sourceUrl.trim(), file: singleFile },
      {
        onSuccess: () => {
          toast.success(`${sku.trim()} queued for enrichment`, {
            description: "Processing asynchronously — track it on the review dashboard.",
          });
          setSku("");
          setVendor("");
          setSourceUrl("");
          setSingleFile(null);
          void navigate({ to: "/dashboard" });
        },
        onError: () => toast.error("Upload failed. Check the enrichment service."),
      },
    );
  };

  return (
    <div className="mx-auto max-w-4xl">
      <header className="mb-6">
        <h1 className="text-xl font-semibold">Ingest products</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Feed bare SKUs, catalog rows or spec sheets into the enrichment pipeline.
        </p>
      </header>

      <Tabs defaultValue="bulk">
        <TabsList>
          <TabsTrigger value="bulk">Bulk upload</TabsTrigger>
          <TabsTrigger value="single">Single product</TabsTrigger>
        </TabsList>

        <TabsContent value="bulk" className="mt-5 space-y-4">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              addFiles(e.dataTransfer.files);
            }}
            className={cn(
              "rounded-lg border border-dashed border-border bg-surface p-10 text-center transition-colors",
              dragging && "border-primary bg-accent",
            )}
          >
            <FileUp className="mx-auto size-7 text-muted-foreground" />
            <p className="mt-3 text-sm font-medium">Drag & drop a SKU CSV or spec PDFs</p>
            <p className="mt-1 text-xs text-muted-foreground">CSV, PDF, XLSX — up to 200 files</p>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="mt-4"
              onClick={() => inputRef.current?.click()}
            >
              Browse files
            </Button>
            <input
              ref={inputRef}
              type="file"
              multiple
              accept=".csv,.pdf,.xlsx,.txt"
              className="hidden"
              onChange={(e) => addFiles(e.target.files)}
            />
          </div>

          {files.length > 0 && (
            <div className="overflow-hidden rounded-lg border border-border bg-surface">
              <div className="border-b border-border px-4 py-2.5 text-xs font-medium text-muted-foreground">
                Parsed preview — {files.length} file{files.length > 1 ? "s" : ""}
              </div>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>File</TableHead>
                    <TableHead>Detected as</TableHead>
                    <TableHead>Size</TableHead>
                    <TableHead className="w-10" />
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {files.map((file, index) => (
                    <TableRow key={`${file.name}-${index}`}>
                      <TableCell className="font-medium">{file.name}</TableCell>
                      <TableCell className="text-muted-foreground">{guessRows(file)}</TableCell>
                      <TableCell className="tabular-nums text-muted-foreground">
                        {formatSize(file.size)}
                      </TableCell>
                      <TableCell>
                        <button
                          type="button"
                          aria-label={`Remove ${file.name}`}
                          className="text-muted-foreground hover:text-danger"
                          onClick={() => setFiles((prev) => prev.filter((_, i) => i !== index))}
                        >
                          <Trash2 className="size-4" />
                        </button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}

          <div className="flex justify-end">
            <Button onClick={submitBatch} disabled={files.length === 0 || batchUpload.isPending}>
              {batchUpload.isPending && <Loader2 className="size-4 animate-spin" />}
              Start enrichment
            </Button>
          </div>
        </TabsContent>

        <TabsContent value="single" className="mt-5">
          <form
            onSubmit={submitSingle}
            className="space-y-5 rounded-lg border border-border bg-surface p-6"
          >
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="sku">SKU</Label>
                <Input
                  id="sku"
                  required
                  placeholder="SIE-3RT2015-1BB41"
                  value={sku}
                  onChange={(e) => setSku(e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="vendor">Vendor name</Label>
                <Input
                  id="vendor"
                  required
                  placeholder="Siemens"
                  value={vendor}
                  onChange={(e) => setVendor(e.target.value)}
                />
              </div>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="url">Spec URL (optional)</Label>
              <Input
                id="url"
                type="url"
                placeholder="https://vendor.com/datasheet.pdf"
                value={sourceUrl}
                onChange={(e) => setSourceUrl(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="file">Spec file (optional)</Label>
              <Input
                id="file"
                type="file"
                accept=".pdf,.csv,.txt"
                onChange={(e) => setSingleFile(e.target.files?.[0] ?? null)}
              />
            </div>
            <div className="flex justify-end">
              <Button type="submit" disabled={singleUpload.isPending}>
                {singleUpload.isPending && <Loader2 className="size-4 animate-spin" />}
                Enrich product
              </Button>
            </div>
          </form>
        </TabsContent>
      </Tabs>
    </div>
  );
}
