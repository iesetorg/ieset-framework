"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import type { PolicyMatrixData } from "@/lib/types";
import { PILLAR_SHORT } from "@/lib/format";

export function PolicyMatrixClient({ data }: { data: PolicyMatrixData }) {
  const [pillar, setPillar] = useState("ALL");
  const [onlyContested, setOnlyContested] = useState(false);

  const filtered = useMemo(() => {
    return data.policies.filter((p) => {
      if (pillar !== "ALL" && p.pillar !== pillar) return false;
      if (onlyContested && !p.contested) return false;
      return true;
    });
  }, [data.policies, pillar, onlyContested]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded border border-rule bg-panel p-3.5 text-[13px]">
        <div className="flex flex-wrap items-center gap-2">
          <span className="sc mr-1">Pillar:</span>
          <button
            type="button"
            onClick={() => setPillar("ALL")}
            className={`rounded border px-2.5 py-1 text-[12px] ${
              pillar === "ALL"
                ? "border-accent bg-accent text-white font-semibold"
                : "border-rule-strong bg-bg text-muted hover:text-ink"
            }`}
          >
            All ({data.policies.length})
          </button>
          {data.pillars.map((pl) => (
            <button
              key={pl.id}
              type="button"
              onClick={() => setPillar(pl.id)}
              className={`rounded border px-2.5 py-1 text-[12px] ${
                pillar === pl.id
                  ? "border-accent bg-accent text-white font-semibold"
                  : "border-rule-strong bg-bg text-muted hover:text-ink"
              }`}
            >
              {pl.short}
            </button>
          ))}
        </div>

        <label className="flex cursor-pointer items-center gap-1.5 text-[12.5px] text-muted">
          <input
            type="checkbox"
            checked={onlyContested}
            onChange={(e) => setOnlyContested(e.target.checked)}
            className="accent-accent"
          />
          <span>Contested Mechanisms Only</span>
        </label>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap items-center gap-4 text-[12px] text-muted">
        <span className="inline-flex items-center gap-1.5">
          <span className="mono rounded bg-green-soft px-1.5 py-0.5 text-[11px] font-semibold text-green">
            SUP
          </span>
          School predicts hypothesis is SUPPORTED
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="mono rounded bg-red-soft px-1.5 py-0.5 text-[11px] font-semibold text-red">
            REF
          </span>
          School predicts hypothesis is REFUTED
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="mono rounded bg-panel px-1.5 py-0.5 text-[11px] text-faint">·</span>
          School makes no partisan claim on this mechanism
        </span>
      </div>

      {/* Full Grid */}
      <div className="overflow-x-auto rounded border border-rule">
        <table className="ieset-table">
          <thead>
            <tr>
              <th className="min-w-[260px]">Canonical Policy Mechanism</th>
              <th className="text-right">Empirical Runs</th>
              {data.school_order.map((sid) => (
                <th key={sid} className="px-1.5 text-center" title={data.school_names[sid] || sid}>
                  <Link
                    href={`/schools/${sid}/`}
                    className="block max-w-[74px] truncate text-[10px] text-ink hover:text-accent"
                  >
                    {data.school_names[sid] || sid}
                  </Link>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.map((row) => {
              const supSet = new Set(row.supported_schools);
              const refSet = new Set(row.refuted_schools);
              return (
                <tr key={row.policy_key}>
                  <td className="align-top">
                    <div className="font-semibold text-ink">{row.label}</div>
                    <p className="m-0 mt-0.5 text-[12px] text-muted leading-snug">
                      {row.description}
                    </p>
                    <div className="mono mt-1 flex flex-wrap gap-2 text-[10.5px] text-faint">
                      <span>{row.policy_key}</span>
                      <span>· {PILLAR_SHORT[row.pillar] || row.pillar}</span>
                      {!row.contested && (
                        <span className="rounded bg-code-bg px-1 text-muted">uncontested</span>
                      )}
                    </div>
                  </td>
                  <td className="mono whitespace-nowrap text-right text-[11.5px]">
                    <div className="font-semibold text-ink">
                      {row.empirical.total_specs} specs ({row.empirical.unique_families} fam)
                    </div>
                    <div className="mt-0.5 text-[11px]">
                      <span className="text-green">{row.empirical.supported}S</span> /{" "}
                      <span className="text-red">{row.empirical.refuted}R</span> /{" "}
                      <span className="text-muted">{row.empirical.null}N</span>
                    </div>
                  </td>
                  {data.school_order.map((sid) => {
                    const isSup = supSet.has(sid);
                    const isRef = refSet.has(sid);
                    return (
                      <td key={sid} className="px-1 text-center">
                        {isSup ? (
                          <span className="mono inline-block rounded bg-green-soft px-1.5 py-0.5 text-[10.5px] font-semibold text-green">
                            SUP
                          </span>
                        ) : isRef ? (
                          <span className="mono inline-block rounded bg-red-soft px-1.5 py-0.5 text-[10.5px] font-semibold text-red">
                            REF
                          </span>
                        ) : (
                          <span className="text-faint">·</span>
                        )}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
