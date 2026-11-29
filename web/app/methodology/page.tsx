import type { Metadata } from "next";
import { getSummary } from "@/lib/data";
import { fmtInt } from "@/lib/format";

export const metadata: Metadata = {
  title: "Methodology & Architecture",
  description:
    "How IESET v3 guarantees deterministic econometric execution, mechanical diagnostic gating, and unrigged school scoring.",
};

export default function MethodologyPage() {
  const summary = getSummary();

  return (
    <div className="max-w-3xl space-y-10">
      <header className="border-b border-rule pb-5">
        <div className="sc">Architecture &amp; Scientific Protocol</div>
        <h1 className="mt-1 text-[28px] font-bold tracking-tight text-ink">
          IESET v{summary.engine_version} Methodology
        </h1>
        <p className="mt-2 text-[15px] text-muted">
          Built around one core rule: zero prose parsing, zero manual score overrides, and 100%
          bit-exact numerical reproducibility across every executed hypothesis.
        </p>
      </header>

      <section className="space-y-3">
        <h2 className="sc border-b border-rule pb-2">1. Content-Addressed Deterministic Execution</h2>
        <p className="text-[14.5px] leading-relaxed text-ink">
          Every hypothesis is defined as a strictly typed YAML specification validated against{" "}
          <span className="mono">ieset/schema.py</span>. Each run is uniquely addressed by{" "}
          <span className="mono">run_id = sha256(spec_sha256 + snapshot_id + engine_version)[:24]</span>
          . Re-executing the entire {fmtInt(summary.total_runs)}-hypothesis corpus from scratch
          without cache reproduces every point estimate, standard error, p-value, diagnostic gate,
          and verdict to <span className="mono">atol={summary.reproduction.atol}</span>.
        </p>
      </section>

      <section className="space-y-3">
        <h2 className="sc border-b border-rule pb-2">2. Nine Verified Econometric Estimators</h2>
        <ul className="space-y-2 pl-5 text-[14.5px] text-ink">
          <li>
            <strong>Panel TWFE (<span className="mono">panel_twfe</span>):</strong> Exact FWL
            two-way fixed effects via alternating projections with entity-clustered standard errors
            and SVD rank/conditioning checks.
          </li>
          <li>
            <strong>Dynamic Event Study (<span className="mono">event_study</span>):</strong>{" "}
            Lead/lag relative-time indicators gated by a joint pre-trend Wald/F-test (
            <span className="mono">p ≥ 0.10</span>).
          </li>
          <li>
            <strong>Staggered DiD (<span className="mono">did_staggered</span>):</strong>{" "}
            Callaway–Sant&apos;Anna cohort-time <span className="mono">ATT(g,t)</span> avoiding
            forbidden already-treated comparisons, gated by a joint pre-trend check.
          </li>
          <li>
            <strong>Synthetic Control (<span className="mono">synth_control</span>):</strong>{" "}
            Simplex-constrained SLSQP donor weights with Abadie–Diamond–Hainmueller RMSPE-ratio
            permutation p-values and pre-fit quality gates.
          </li>
          <li>
            <strong>Local Projections (<span className="mono">local_proj</span>):</strong>{" "}
            Jordà horizon-specific impulse responses with calendar-aligned panel shifts and
            entity-clustered / Newey–West HAC SEs.
          </li>
          <li>
            <strong>Instrumental Variables (<span className="mono">iv_2sls</span>):</strong>{" "}
            Cluster-robust 2SLS gated by first-stage <span className="mono">F ≥ 10</span>. Only
            external instruments (e.g. Jordà–Schularick–Taylor trilemma IV, SF Fed orthogonalized
            monetary shocks) can earn causal/quasi-experimental tiers; lagged-regressor IVs are
            mechanically capped at <span className="mono">associational</span>.
          </li>
          <li>
            <strong>Bilateral, Period Growth &amp; Time-Series Break:</strong> HC3 cross-sectional
            long-difference growth, bilateral reform differentials, and HAC structural-break tests.
          </li>
        </ul>
      </section>

      <section className="space-y-3">
        <h2 className="sc border-b border-rule pb-2">3. Five Hard Scoreboard Invariants</h2>
        <ol className="space-y-2 pl-5 text-[14.5px] text-ink">
          <li>
            <strong>Economics-Only Outcome Gate:</strong> Physical emissions and climate-accounting
            metrics (<span className="mono">CO2</span>, <span className="mono">GHG</span>, renewable
            generation share) are excluded from economic school rankings.
          </li>
          <li>
            <strong>Contested-Prediction Gate:</strong> Only mechanisms where at least one school
            predicts <span className="mono">SUPPORTED</span> and at least one school predicts{" "}
            <span className="mono">REFUTED</span> enter the scoreboard. Consensus calibration facts
            stay in the corpus but earn zero partisan points.
          </li>
          <li>
            <strong>Denominator-Free Fiscal Series:</strong> Ratio treatments of the form{" "}
            <span className="mono">X/GDP</span> are blocked from GDP-outcome regressions on the
            scoreboard to eliminate mechanical cyclical denominator bias.
          </li>
          <li>
            <strong>1 Question = 1 Family Deduplication:</strong> Multiple robustness specs testing
            the same underlying mechanism collapse into one family vote per school.
          </li>
          <li>
            <strong>Wilson 95% CI Lower-Bound Ranking &amp; Breadth Floor:</strong> Schools must
            clear ≥{summary.coverage_balance.min_ranked_decisive} decisive families across ≥
            {summary.coverage_balance.min_ranked_pillars} of 6 economic pillars to earn an official
            rank, sorted conservatively by the Wilson 95% CI lower bound.
          </li>
        </ol>
      </section>

      <section className="space-y-3">
        <h2 className="sc border-b border-rule pb-2">4. Reproduce Everything Locally in 1 Minute</h2>
        <pre className="mono overflow-x-auto rounded border border-rule bg-code-bg p-4 text-[12.5px] leading-relaxed text-ink">
{`# 1. Validate all typed YAML specs
python -m ieset validate

# 2. Execute all hypotheses against the pinned snapshot
python -m ieset run --workers 4

# 3. Verify 100% bit-exact uncached numerical reproduction
python -m ieset reproduce --workers 4

# 4. Regenerate report and static site JSON exports
python -m ieset report
python -m ieset export-site --out web/public/api/v3`}
        </pre>
      </section>
    </div>
  );
}
