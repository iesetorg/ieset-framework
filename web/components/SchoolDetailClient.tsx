"use client";

import { useMemo, useState } from "react";
import type { SchoolFamilyAudit } from "@/lib/types";
import { ESTIMATOR_LABELS, fmtNum, fmtPval, PILLAR_SHORT } from "@/lib/format";
import { OutcomeBadge, TierBadge, VerdictBadge } from "./Badges";
import { HypothesisInspectorModal } from "./HypothesisInspectorModal";

export function SchoolDetailClient({ families }: { families: SchoolFamilyAudit[] }) {
  const [outcomeFilter, setOutcomeFilter] = useState<string>("ALL");
  const [pillarFilter, setPillarFilter] = useState<string>("ALL");
  const [query, setQuery] = useState("");
  const [inspectTarget, setInspectTarget] = useState<{ id: string; topic: string } | null>(null);

  const counts = useMemo(() => {
    const c: Record<string, number> = { ALL: families.length, win: 0, loss: 0, null: 0, mixed: 0, invalid: 0 };
    for (const f of families) c[f.outcome] = (c[f.outcome] || 0) + 1;
    return c;
  }, [families]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return families.filter((f) => {
      if (outcomeFilter !== "ALL" && f.outcome !== outcomeFilter) return false;
      if (pillarFilter !== "ALL" && f.pillar !== pillarFilter) return false;
      if (q) {
        const hay = `${f.family_id} ${f.claim} ${f.topic} ${f.estimator}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [families, outcomeFilter, pillarFilter, query]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded border border-rule bg-panel p-3.5">
        <div className="flex flex-wrap gap-1.5">
          {(["ALL", "win", "loss", "null", "mixed", "invalid"] as const).map((k) => (
            <button
              key={k}
              type="button"
              onClick={() => setOutcomeFilter(k)}
              className={`mono rounded border px-2.5 py-1 text-[11.5px] uppercase ${
                outcomeFilter === k
                  ? "border-accent bg-accent text-white font-semibold"
                  : "border-rule-strong bg-bg text-muted hover:text-ink"
              }`}
            >
              {k} ({counts[k] || 0})
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2 text-[12.5px]">
          <select
            value={pillarFilter}
            onChange={(e) => setPillarFilter(e.target.value)}
            className="rounded border border-rule-strong bg-bg px-2.5 py-1 text-ink"
          >
            <option value="ALL">All 6 Pillars</option>
            {Object.entries(PILLAR_SHORT).map(([k, lbl]) => (
              <option key={k} value={k}>
                {lbl}
              </option>
            ))}
          </select>
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter claims or family ID…"
            className="w-56 rounded border border-rule-strong bg-bg px-2.5 py-1 text-ink placeholder:text-faint"
          />
        </div>
      </div>

      <div className="overflow-x-auto rounded border border-rule">
        <table className="ieset-table">
          <thead>
            <tr>
              <th>Outcome</th>
              <th>Claim &amp; Family</th>
              <th>Pillar</th>
              <th>Pred</th>
              <th>Verdict</th>
              <th>Tier</th>
              <th className="text-right">Estimate</th>
              <th className="text-right">p-val</th>
              <th className="text-right">Specs</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((f) => (
              <tr
                key={f.family_id}
                onClick={() => setInspectTarget({ id: f.representative_hypothesis_id, topic: f.topic })}
                className="cursor-pointer"
              >
                <td>
                  <OutcomeBadge outcome={f.outcome} />
                </td>
                <td className="max-w-md">
                  <div className="font-medium text-ink leading-snug">{f.claim}</div>
                  <div className="mono mt-0.5 text-[11px] text-faint">
                    {f.family_id} · {ESTIMATOR_LABELS[f.estimator] || f.estimator}
                  </div>
                </td>
                <td className="whitespace-nowrap text-[12px] text-muted">
                  {PILLAR_SHORT[f.pillar] || f.pillar}
                </td>
                <td className="mono text-[11.5px] text-muted">{f.expected_verdict}</td>
                <td>
                  <VerdictBadge verdict={f.verdict} />
                </td>
                <td>
                  <TierBadge tier={f.awarded_tier} />
                </td>
                <td className="mono tabular-nums text-right text-[12px]">{fmtNum(f.estimate, 3)}</td>
                <td className="mono tabular-nums text-right text-[12px] text-muted">
                  {fmtPval(f.p_value)}
                </td>
                <td className="mono tabular-nums text-right text-[12px] text-muted">{f.n_specs}</td>
              </tr>
            ))}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={9} className="py-8 text-center text-muted">
                  No scored families match the active filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <HypothesisInspectorModal target={inspectTarget} onClose={() => setInspectTarget(null)} />
    </div>
  );
}
