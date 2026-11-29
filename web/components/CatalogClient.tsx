"use client";

import { useEffect, useMemo, useState } from "react";
import type { CatalogData, CatalogPublisher, CatalogSeries } from "@/lib/types";
import { fmtInt } from "@/lib/format";

const PAGE_SIZE = 50;

export function CatalogClient({
  publishers,
  totalSeries,
}: {
  publishers: CatalogPublisher[];
  totalSeries: number;
}) {
  const [series, setSeries] = useState<CatalogSeries[] | null>(null);
  const [publisher, setPublisher] = useState("ALL");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => {
    let cancelled = false;
    fetch("/api/v3/catalog.json")
      .then((r) => r.json())
      .then((d: CatalogData) => {
        if (!cancelled) setSeries(d.series);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  const filtered = useMemo(() => {
    if (!series) return [];
    const q = query.trim().toLowerCase();
    return series.filter((s) => {
      if (publisher !== "ALL" && s.publisher !== publisher) return false;
      if (q && !s.series_id.toLowerCase().includes(q) && !s.data_sha256.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });
  }, [series, publisher, query]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const slice = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded border border-rule bg-panel p-3.5">
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="search"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(1);
            }}
            placeholder={`Search ${fmtInt(totalSeries)} canonical series IDs or SHA256…`}
            className="w-72 rounded border border-rule-strong bg-bg px-3 py-1.5 text-[13px] text-ink placeholder:text-faint"
          />
          <select
            value={publisher}
            onChange={(e) => {
              setPublisher(e.target.value);
              setPage(1);
            }}
            className="rounded border border-rule-strong bg-bg px-2.5 py-1.5 text-[13px] text-ink"
          >
            <option value="ALL">All Publishers ({publishers.length})</option>
            {publishers.map((p) => (
              <option key={p.publisher} value={p.publisher}>
                {p.publisher} ({p.n_series})
              </option>
            ))}
          </select>
        </div>
        <div className="mono text-[12px] text-muted">
          {series ? `${fmtInt(filtered.length)} matching series` : "Loading series catalog…"}
        </div>
      </div>

      <div className="overflow-x-auto rounded border border-rule">
        <table className="ieset-table">
          <thead>
            <tr>
              <th>Canonical Series ID</th>
              <th>Publisher</th>
              <th className="text-right">Entities</th>
              <th className="text-right">Observations</th>
              <th className="text-right">Span</th>
              <th>Content SHA256</th>
            </tr>
          </thead>
          <tbody>
            {!series && (
              <tr>
                <td colSpan={6} className="py-8 text-center text-muted">
                  Loading {fmtInt(totalSeries)} canonical series…
                </td>
              </tr>
            )}
            {series &&
              slice.map((s) => (
                <tr key={s.series_id}>
                  <td className="mono text-[12.5px] font-medium text-ink">{s.series_id}</td>
                  <td className="mono text-[12px] text-muted">{s.publisher}</td>
                  <td className="mono tabular-nums text-right text-[12px]">{fmtInt(s.n_entities)}</td>
                  <td className="mono tabular-nums text-right text-[12px]">{fmtInt(s.n_obs)}</td>
                  <td className="mono tabular-nums text-right text-[12px] text-muted">
                    {s.min_year ?? "—"}–{s.max_year ?? "—"}
                  </td>
                  <td className="mono text-[11.5px] text-faint">{s.data_sha256.slice(0, 16)}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>

      {series && filtered.length > PAGE_SIZE && (
        <div className="flex items-center justify-between text-[13px] text-muted">
          <span>
            Page <strong className="text-ink">{safePage}</strong> of{" "}
            <strong className="text-ink">{totalPages}</strong>
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={safePage <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="rounded border border-rule-strong bg-bg px-3 py-1 text-ink disabled:opacity-40"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={safePage >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="rounded border border-rule-strong bg-bg px-3 py-1 text-ink disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
