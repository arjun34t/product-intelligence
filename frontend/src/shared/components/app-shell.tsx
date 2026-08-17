import { Link } from "@tanstack/react-router";
import { BarChart3, LayoutList, Upload } from "lucide-react";
import type { ReactNode } from "react";
import { USE_MOCKS } from "@/shared/api/client";

const NAV = [
  { to: "/upload", label: "Upload", icon: Upload },
  { to: "/dashboard", label: "Review", icon: LayoutList },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
] as const;

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-30 border-b border-border bg-surface/85 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-[1400px] items-center gap-6 px-5">
          <Link to="/upload" className="flex items-center gap-2">
            <span className="grid size-6 place-items-center rounded bg-primary text-[11px] font-bold text-primary-foreground">
              PI
            </span>
            <span className="text-sm font-semibold tracking-tight">Product Intelligence</span>
          </Link>

          <nav className="flex items-center gap-1">
            {NAV.map(({ to, label, icon: Icon }) => (
              <Link
                key={to}
                to={to}
                className="flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-sm text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground"
                activeProps={{ className: "bg-secondary text-foreground font-medium" }}
              >
                <Icon className="size-4" />
                {label}
              </Link>
            ))}
          </nav>

          <div className="ml-auto flex items-center gap-3">
            {USE_MOCKS && (
              <span className="rounded-md border border-warning/25 bg-warning-soft px-2 py-0.5 text-[11px] font-medium text-warning">
                Mock data
              </span>
            )}
            <span className="text-xs text-muted-foreground">Content Ops</span>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-[1400px] px-5 py-6">{children}</main>
    </div>
  );
}
