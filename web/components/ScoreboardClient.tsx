"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import type { ScoreboardData } from "@/lib/types";
import { fmtPct } from "@/lib/format";
import { WilsonCIBar } from "./Badges";

type Mode = "all" | "high_tier";
type SortKey = "rank" | "accuracy" | "ci_low" | "net" | "wins" | "families";

export function ScoreboardClient({ data }: { data: ScoreboardData }) {
  const [mode, setMode] = useState<Mode>("all");
  const [sortBy, setSortBy] = useState<SortKey>("rank");
  const [showPillars, setShowPillars] = useState(true);

  const sorted = useMemo(() => {
    const arr = [...data.schools];
    arr.sort((a, b) => {
      if (mode === "high_tier") {
        if (sortBy === "net") return b.high_tier_net - a.high_tier_net;
        if (sortBy === "wins") return b.high_tier_wins - a.high_tier_wins;
        if (sortBy === "families") return b.high_tier_families - a.high_tier_families;
        const aa = a.high_tier_accuracy ?? -1;
        const ba = b.high_tier_accuracy ?? -1;
        if (ba !== aa) return ba - aa;
        return b.high_tier_net - a.high_tier_net;
      }
      if (sortBy === "rank") {
        const ra = a.rank ?? 999;
        const rb = b.rank ?? 999;
        return ra - rb;
      }
      if (sortBy === "accuracy") return b.directional_accuracy - a.directional_accuracy;
      if (sortBy === "ci_low") return b.accuracy_ci95[0] - a.accuracy_ci95[0];
      if (sortBy === "net") return b.net_score - a.net_score;
      if (sortBy === "wins") return b.wins - a.wins;
      return b.unique_families - a.unique_families;
    });
    return arr;
  }, [data.schools, mode, sortBy]);

  return (
    <div className="space-y-6">
      {/* Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded border border-rule bg-panel p-3.5">
        <div className="flex flex-wrap items-center gap-2">
          <span className="sc mr-1">Evidence Scope:</span>
          <button
            type="button"
            onClick={() => setMode("all")}
            className={`rounded border px-3 py-1 text-[12.5px] font-medium ${
              mode === "all"
                ? "border-accent bg-accent text-white"
                : "border-rule-strong bg-bg text-ink hover:bg-panel"
            }`}
          >
            All Contested Families
          </button>
          <button
            type="button"
            onClick={() => setMode("high_tier")}
            className={`rounded border px-3 py-1 text-[12.5px] font-medium ${
              mode === "high_tier"
                ? "border-accent bg-accent text-white"
                : "border-rule-strong bg-bg text-ink hover:bg-panel"
            }`}
          >
            Causal &amp; Quasi-Experimental Only
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-3 text-[12.5px]">
          <label className="flex items-center gap-1.5 text-muted">
            <span>Sort:</span>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as SortKey)}
              className="rounded border border-rule-strong bg-bg px-2 py-1 text-ink"
            >
              <option value="rank">Official Rank (Wilson 95% CI Lower)</option>
              <option value="accuracy">Directional Accuracy</option>
              <option value="net">Net Score (W − L)</option>
              <option value="wins">Total Wins</option>
              <option value="families">Unique Families Tested</option>
            </select>
          </label>
          <label className="flex cursor-pointer items-center gap-1.5 text-muted">
            <input
              type="checkbox"
              checked={showPillars}
              onChange={(e) => setShowPillars(e.target.checked)}
              className="accent-accent"
            />
            <span>Show 6-Pillar Matrix</span>
          </label>
        </div>
      </div>

      {/* Main Scoreboard Table */}
      <div className="overflow-x-auto rounded border border-rule">
        <table className="ieset-table">
          <thead>
            <tr>
              <th className="w-12 text-center">#</th>
              <th>Economic School</th>
              <th className="text-right">Fams</th>
              <th className="text-right">W</th>
              <th className="text-right">L</th>
              <th className="text-right">Null</th>
              <th className="text-right">Net</th>
              <th className="text-right">Dir. Acc.</th>
              {mode === "all" && <th>Wilson 95% CI</th>}
              <th className="text-right">Causal/QE</th>
              <th className="text-right">Pillars</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((s) => {
              const wins = mode === "all" ? s.wins : s.high_tier_wins;
              const losses = mode === "all" ? s.losses : s.high_tier_losses;
              const nulls = mode === "all" ? s.null : s.high_tier_null_mixed;
              const net = mode === "all" ? s.net_score : s.high_tier_net;
              const fams = mode === "all" ? s.unique_families : s.high_tier_families;
              const acc = mode === "all" ? s.directional_accuracy : s.high_tier_accuracy;

              return (
                <tr key={s.school_id}>
                  <td className="mono text-center text-muted">
                    {s.ranked ? (
                      <span className="font-semibold text-ink">{s.rank}</span>
                    ) : (
                      <span className="text-[11px] text-faint">UNR</span>
                    )}
                  </td>
                  <td>
                    <Link
                      href={`/schools/${s.school_id}/`}
                      className="font-semibold text-ink hover:text-accent"
                    >
                      {s.name}
                    </Link>
                    <div className="mono text-[11px] text-faint">{s.school_id}</div>
                  </td>
                  <td className="mono tabular-nums text-right text-muted">{fams}</td>
                  <td className="mono tabular-nums text-right font-semibold text-green">{wins}</td>
                  <td className="mono tabular-nums text-right font-semibold text-red">{losses}</td>
                  <td className="mono tabular-nums text-right text-muted">{nulls}</td>
                  <td
                    className={`mono tabular-nums text-right font-semibold ${
                      net > 0 ? "text-green" : net < 0 ? "text-red" : "text-muted"
                    }`}
                  >
                    {net > 0 ? `+${net}` : net}
                  </td>
                  <td className="mono tabular-nums text-right font-semibold text-ink">
                    {fmtPct(acc)}
                  </td>
                  {mode === "all" && (
                    <td className="whitespace-nowrap">
                      <WilsonCIBar accuracy={s.directional_accuracy} ci={s.accuracy_ci95} width={140} />
                      <span className="mono ml-2 text-[11px] text-muted">
                        [{(s.accuracy_ci95[0] * 100).toFixed(0)}%, {(s.accuracy_ci95[1] * 100).toFixed(0)}%]
                      </span>
                    </td>
                  )}
                  <td className="mono whitespace-nowrap text-right text-[12px] text-muted">
                    <span className="text-green">{s.high_tier_wins}W</span>-
                    <span className="text-red">{s.high_tier_losses}L</span>-
                    <span>{s.high_tier_null_mixed}N</span>
                  </td>
                  <td className="mono text-right text-muted">{s.pillars_covered}/6</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Optional 6-Pillar Coverage Heatmap */}
      {showPillars && (
        <div>
          <div className="mb-2 flex items-baseline justify-between">
            <h2 className="sc m-0">6-Pillar Economic Coverage Heatmap (Unique Contested Families)</h2>
            <span className="text-[12px] text-muted">
              Ranking requires ≥{data.min_ranked_decisive} decisive families across ≥{data.min_ranked_pillars} pillars
            </span>
          </div>
          <div className="overflow-x-auto rounded border border-rule">
            <table className="ieset-table">
              <thead>
                <tr>
                  <th>School</th>
                  {data.pillars.map((p) => (
                    <th key={p.id} className="text-center" title={p.description}>
                      {p.short}
                    </th>
                  ))}
                  <th className="text-right">Total</th>
                </tr>
              </thead>
              <tbody>
                {sorted.map((s) => (
                  <tr key={s.school_id}>
                    <td>
                      <Link href={`/schools/${s.school_id}/`} className="font-medium text-ink">
                        {s.short_name}
                      </Link>
                    </td>
                    {data.pillars.map((p) => {
                      const c = s.pillar_counts[p.id] || 0;
                      const bg =
                        c === 0
                          ? "bg-panel text-faint"
                          : c >= 15
                          ? "bg-accent text-white font-semibold"
                          : c >= 8
                          ? "bg-accent-soft text-accent font-semibold"
                          : "bg-[#f1f6fa] text-ink";
                      return (
                        <td key={p.id} className="p-1.5 text-center">
                          <span className={`mono inline-block w-10 rounded py-0.5 text-[12px] ${bg}`}>
                            {c}
                          </span>
                        </td>
                      );
                    })}
                    <td className="mono text-right font-semibold text-ink">{s.unique_families}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
