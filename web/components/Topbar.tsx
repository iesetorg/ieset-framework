"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { href: "/", label: "Overview" },
  { href: "/scoreboard/", label: "Scoreboard" },
  { href: "/quiz/", label: "Beliefs Quiz", highlight: true },
  { href: "/hypotheses/", label: "Hypotheses" },
  { href: "/policy-matrix/", label: "Policy Matrix" },
  { href: "/data/", label: "Data & Audit" },
  { href: "/methodology/", label: "Methodology" },
];

export function Topbar({ snapshotId, engineVersion }: { snapshotId: string; engineVersion: string }) {
  const pathname = usePathname() || "/";

  return (
    <header className="sticky top-0 z-30 border-b border-rule bg-bg/95 backdrop-blur">
      <div className="mx-auto flex max-w-content flex-wrap items-center justify-between gap-4 px-5 py-3">
        <div className="flex items-center gap-3">
          <Link href="/" className="flex items-baseline gap-2 no-underline hover:no-underline">
            <span className="text-[17px] font-bold tracking-tight text-ink">IESET</span>
            <span className="mono rounded bg-accent-soft px-1.5 py-0.5 text-[11px] font-semibold text-accent">
              v{engineVersion}
            </span>
          </Link>
          <span className="hidden text-xs text-faint sm:inline">|</span>
          <span className="hidden text-xs text-muted sm:inline">
            Empirical Study of Economic Thought
          </span>
        </div>

        <nav className="flex flex-wrap items-center gap-1 sm:gap-2" aria-label="Primary">
          {NAV_ITEMS.map((item) => {
            const active =
              item.href === "/"
                ? pathname === "/"
                : pathname.startsWith(item.href.replace(/\/$/, ""));
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`rounded px-2.5 py-1 text-[13px] font-medium transition-colors no-underline hover:no-underline ${
                  active
                    ? "bg-accent-soft text-accent"
                    : "highlight" in item && item.highlight
                    ? "border border-ink bg-ink text-white hover:bg-[#333]"
                    : "text-muted hover:bg-panel hover:text-ink"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
          <Link
            href="/data/"
            title="Pinned immutable data snapshot"
            className="ml-1 hidden items-center gap-1.5 rounded border border-rule bg-panel px-2 py-0.5 text-[11px] text-muted no-underline hover:border-rule-strong hover:no-underline md:inline-flex"
          >
            <span className="h-1.5 w-1.5 rounded-full bg-green" />
            <span className="mono">{snapshotId.slice(0, 10)}</span>
          </Link>
        </nav>
      </div>
    </header>
  );
}
