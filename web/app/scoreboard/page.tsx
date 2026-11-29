import type { Metadata } from "next";
import Link from "next/link";
import { getScoreboard, getSummary } from "@/lib/data";
import { fmtInt } from "@/lib/format";
import { ScoreboardClient } from "@/components/ScoreboardClient";

export const metadata: Metadata = {
  title: "Economic School Scoreboard",
  description:
    "Contested, family-deduplicated empirical scoreboard ranking 16 economic schools of thought with Wilson 95% confidence intervals and 6-pillar coverage.",
};

export default function ScoreboardPage() {
  const data = getScoreboard();
  const summary = getSummary();
  const cb = summary.coverage_balance;

  return (
    <div className="space-y-6">
      <header className="border-b border-rule pb-5">
        <div className="sc">Primary Economic Scoreboard</div>
        <h1 className="mt-1 text-[26px] font-bold tracking-tight text-ink">
          16 Economic Schools Evaluated Across {fmtInt(cb.scoreboard_eligible_specs)} Contested Runs
        </h1>
        <p className="mt-2 max-w-3xl text-[14.5px] text-muted">
          Ranked strictly by the lower bound of the Wilson 95% confidence interval on decisive
          family-deduplicated directional accuracy. Click any school name to audit every single
          winning, losing, mixed, null, and invalid family behind its score, or inspect the{" "}
          <Link href="/policy-matrix/">Policy-to-School Matrix</Link>.
        </p>
      </header>

      <ScoreboardClient data={data} />

      <section className="rounded border border-rule bg-panel p-5 text-[13px] text-muted">
        <div className="sc mb-2">Five Hard Scoreboard Invariants</div>
        <ul className="m-0 grid gap-2 pl-5 md:grid-cols-2">
          <li>
            <strong className="text-ink">Economics-Only Outcome Gate:</strong> Physical emissions
            and climate-accounting series (CO₂, GHG, renewable generation share) are barred from
            economic school rankings.
          </li>
          <li>
            <strong className="text-ink">Contested-Prediction Gate:</strong> Only genuinely
            contested mechanisms (≥1 school predicting supported and ≥1 predicting refuted) enter
            the scoreboard; {fmtInt(cb.excluded_consensus_specs)} consensus calibration runs are
            withheld.
          </li>
          <li>
            <strong className="text-ink">Zero Denominator Leakage:</strong> GDP-ratio fiscal
            treatments (G/GDP, Tax/GDP) regressed on GDP outcomes are mechanically blocked from the
            scoreboard in favour of denominator-free real-level series.
          </li>
          <li>
            <strong className="text-ink">1 Question = 1 Family Deduplication:</strong> Multi-estimator
            or multi-window robustness checks on the same economic question collapse into a single
            family vote.
          </li>
        </ul>
      </section>
    </div>
  );
}
