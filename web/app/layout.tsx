import type { Metadata } from "next";
import "./globals.css";
import { getSummary } from "@/lib/data";
import { Topbar } from "@/components/Topbar";
import { Footer } from "@/components/Footer";

export const metadata: Metadata = {
  title: {
    default: "IESET v3 — Empirical Study of Economic Thought",
    template: "%s · IESET v3",
  },
  description:
    "Deterministic, pre-registered empirical evaluation engine testing contested economic policy mechanisms across thousands of reproducible econometric specifications.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const summary = getSummary();

  return (
    <html lang="en">
      <body>
        <Topbar snapshotId={summary.snapshot_id} engineVersion={summary.engine_version} />
        <main className="mx-auto max-w-content px-5 py-8">{children}</main>
        <Footer summary={summary} />
      </body>
    </html>
  );
}
