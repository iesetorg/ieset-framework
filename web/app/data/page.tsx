import type { Metadata } from "next";
import { getCatalog, getSummary } from "@/lib/data";
import { fmtInt } from "@/lib/format";
import { CatalogClient } from "@/components/CatalogClient";

export const metadata: Metadata = {
  title: "Canonical Data Lake & Reproducibility Audit",
  description:
    "Inspect all 26 publishers, 2,307 SHA256-hashed canonical series, immutable snapshot manifest, and the 100% bit-exact reproduction receipt.",
};

export default function DataAuditPage() {
  const summary = getSummary();
  const catalog = getCatalog();

  return (
    <div className="space-y-10">
      <header className="border-b border-rule pb-5">
        <div className="sc">Immutable Data Lake &amp; Verification Receipt</div>
        <h1 className="mt-1 text-[26px] font-bold tracking-tight text-ink">
          Canonical Data Catalog &amp; 100% Exact Reproduction
        </h1>
        <p className="mt-2 max-w-3xl text-[14.5px] text-muted">
          All {fmtInt(catalog.total_series)} series ({fmtInt(catalog.total_obs)} observations across{" "}
          {catalog.n_publishers} institutional publishers) are normalised into a single canonical
          DuckDB schema and frozen under content-addressed snapshot{" "}
          <span className="mono font-semibold text-ink">{catalog.snapshot_id}</span>.
        </p>
      </header>

      {/* Reproduction Receipt Card */}
      <section className="rounded border border-green/30 bg-green-soft/35 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="sc text-green">Verified Uncached Reproduction Receipt</div>
          <span className="mono rounded bg-green px-2 py-0.5 text-[11px] font-semibold text-white">
            {summary.reproduction.exact_match ? "PASS · 100% EXACT MATCH" : "PENDING"}
          </span>
        </div>
        <div className="mt-3 grid gap-4 sm:grid-cols-4">
          <div>
            <div className="text-[11.5px] text-muted">Matched / Checked</div>
            <div className="mono text-[20px] font-bold text-ink">
              {fmtInt(summary.reproduction.matched)} / {fmtInt(summary.reproduction.checked)}
            </div>
          </div>
          <div>
            <div className="text-[11.5px] text-muted">Mismatches</div>
            <div className="mono text-[20px] font-bold text-green">
              {summary.reproduction.mismatch_count}
            </div>
          </div>
          <div>
            <div className="text-[11.5px] text-muted">Numerical Tolerance</div>
            <div className="mono text-[20px] font-bold text-ink">
              atol={summary.reproduction.atol}
            </div>
          </div>
          <div>
            <div className="text-[11.5px] text-muted">Full Re-Execution Time</div>
            <div className="mono text-[20px] font-bold text-ink">
              {summary.reproduction.elapsed_seconds
                ? `${summary.reproduction.elapsed_seconds.toFixed(2)}s`
                : "—"}
            </div>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-green/20 pt-3 text-[12px] text-muted">
          <span className="mono">
            CLI: python -m ieset reproduce --snapshot {summary.snapshot_id} --workers 4
          </span>
          <a href="/api/v3/reproduction.json" className="mono font-medium">
            Download reproduction.json →
          </a>
        </div>
      </section>

      {/* Publisher Coverage Table */}
      <section>
        <div className="sc mb-2">Active Institutional Publishers ({catalog.n_publishers})</div>
        <div className="overflow-x-auto rounded border border-rule">
          <table className="ieset-table">
            <thead>
              <tr>
                <th>Publisher</th>
                <th className="text-right">Series</th>
                <th className="text-right">Observations</th>
                <th className="text-right">Earliest Year</th>
                <th className="text-right">Latest Year</th>
              </tr>
            </thead>
            <tbody>
              {catalog.publishers.map((p) => (
                <tr key={p.publisher}>
                  <td className="mono font-semibold text-ink">{p.publisher}</td>
                  <td className="mono tabular-nums text-right">{fmtInt(p.n_series)}</td>
                  <td className="mono tabular-nums text-right text-muted">
                    {fmtInt(p.total_obs)}
                  </td>
                  <td className="mono tabular-nums text-right text-muted">
                    {p.earliest_year ?? "—"}
                  </td>
                  <td className="mono tabular-nums text-right text-muted">
                    {p.latest_year ?? "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Searchable Series Catalog */}
      <section>
        <div className="sc mb-2">
          Searchable Series Registry ({fmtInt(catalog.total_series)} Canonical Series)
        </div>
        <CatalogClient publishers={catalog.publishers} totalSeries={catalog.total_series} />
      </section>
    </div>
  );
}
