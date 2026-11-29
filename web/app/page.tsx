import Link from "next/link";
import { getScoreboard, getSummary } from "@/lib/data";
import { ESTIMATOR_LABELS, fmtInt, fmtPct, TOPIC_LABELS } from "@/lib/format";
import { WilsonCIBar } from "@/components/Badges";

export default function HomePage() {
  const summary = getSummary();
  const scoreboard = getScoreboard();
  const cb = summary.coverage_balance;

  const estimatorEntries = Object.entries(summary.by_estimator).sort(
    (a, b) =>
      Object.values(b[1]).reduce((s, v) => s + v, 0) -
      Object.values(a[1]).reduce((s, v) => s + v, 0)
  );
  const topicEntries = Object.entries(summary.by_topic).sort(
    (a, b) =>
      Object.values(b[1]).reduce((s, v) => s + v, 0) -
      Object.values(a[1]).reduce((s, v) => s + v, 0)
  );

  return (
    <div className="space-y-12">
      {/* Hero */}
      <section className="border-b border-rule pb-8">
        <div className="flex flex-wrap items-center gap-2">
          <span className="sc">Empirical Economic Policy Framework</span>
          <span className="text-faint">·</span>
          <span className="mono text-[11.5px] text-muted">
            snapshot {summary.snapshot_id}
          </span>
          {summary.reproduction.exact_match && (
            <span className="mono rounded border border-green/30 bg-green-soft px-2 py-0.5 text-[11px] font-semibold text-green">
              ✓ {fmtInt(summary.reproduction.matched)}/{fmtInt(summary.reproduction.checked)} EXACTLY REPRODUCED
            </span>
          )}
        </div>

        <h1 className="mt-3 max-w-3xl text-[28px] font-bold leading-tight tracking-tight text-ink sm:text-[34px]">
          Contested economic doctrines tested against {fmtInt(summary.lake.total_obs)} historical
          observations.
        </h1>

        <p className="mt-3 max-w-3xl text-[15.5px] leading-relaxed text-muted">
          IESET v{summary.engine_version} replaces narrative reviews and subjective scoring with
          content-addressed econometric specifications, mechanical validity gates, and strict
          economics-only contested prediction rules. Every number on this platform is exported
          directly from pinned DuckDB runs verified to <span className="mono">atol={summary.reproduction.atol}</span>.
        </p>

        <div className="mt-5 flex flex-wrap gap-2.5">
          <Link
            href="/scoreboard/"
            className="rounded border border-accent bg-accent px-4 py-2 text-[13.5px] font-medium text-white no-underline hover:bg-[#183e61] hover:no-underline"
          >
            Explore 16-School Scoreboard →
          </Link>
          <Link
            href="/quiz/"
            className="rounded border border-ink bg-ink px-4 py-2 text-[13.5px] font-semibold text-white no-underline hover:bg-[#333] hover:no-underline"
          >
            Take the Beliefs Stress-Test →
          </Link>
          <Link
            href="/hypotheses/"
            className="rounded border border-rule-strong bg-bg px-4 py-2 text-[13.5px] font-medium text-ink no-underline hover:bg-panel hover:no-underline"
          >
            Browse All {fmtInt(summary.total_runs)} Hypotheses
          </Link>
          <Link
            href="/policy-matrix/"
            className="rounded border border-rule-strong bg-bg px-4 py-2 text-[13.5px] font-medium text-ink no-underline hover:bg-panel hover:no-underline"
          >
            Audit Policy-to-School Matrix
          </Link>
        </div>
      </section>

      {/* Live Corpus KPIs */}
      <section className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <div className="rounded border border-rule bg-panel p-4">
          <div className="sc">Executed Hypotheses</div>
          <div className="mono tabular-nums mt-1 text-[26px] font-bold text-ink">
            {fmtInt(summary.total_runs)}
          </div>
          <div className="mt-1 text-[12px] text-muted">
            {summary.pass_rate}% cleared diagnostic gates ({fmtInt(summary.valid_graded_runs)} valid)
          </div>
        </div>

        <div className="rounded border border-rule bg-panel p-4">
          <div className="sc">Exact Reproduction</div>
          <div className="mono tabular-nums mt-1 text-[26px] font-bold text-green">
            {summary.reproduction.checked > 0
              ? `${((100 * summary.reproduction.matched) / summary.reproduction.checked).toFixed(0)}%`
              : "—"}
          </div>
          <div className="mt-1 text-[12px] text-muted">
            {fmtInt(summary.reproduction.matched)}/{fmtInt(summary.reproduction.checked)} match uncached
            {summary.reproduction.elapsed_seconds ? ` (${summary.reproduction.elapsed_seconds.toFixed(1)}s)` : ""}
          </div>
        </div>

        <div className="rounded border border-rule bg-panel p-4">
          <div className="sc">Two-Spec Cross-Check</div>
          <div className="mono tabular-nums mt-1 text-[26px] font-bold text-ink">
            {cb.two_spec_agreement_pct !== null ? `${cb.two_spec_agreement_pct}%` : "—"}
          </div>
          <div className="mt-1 text-[12px] text-muted">
            {cb.two_spec_sign_agreement} sign-consistent vs {cb.two_spec_sign_conflict} conflicting across{" "}
            {cb.multi_estimator_families} multi-estimator families
          </div>
        </div>

        <div className="rounded border border-rule bg-panel p-4">
          <div className="sc">Canonical Data Lake</div>
          <div className="mono tabular-nums mt-1 text-[26px] font-bold text-ink">
            {fmtInt(summary.lake.n_series)}
          </div>
          <div className="mt-1 text-[12px] text-muted">
            series · {summary.lake.n_publishers} publishers · {summary.lake.earliest_year}–
            {summary.lake.latest_year}
          </div>
        </div>
      </section>

      {/* Primary Scoreboard Overview */}
      <section>
        <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
          <div>
            <div className="sc">Primary Economic School Scoreboard</div>
            <h2 className="mt-1 text-[20px] font-semibold text-ink">
              All {cb.total_schools} Schools Ranked by Wilson 95% CI Lower Bound
            </h2>
          </div>
          <Link href="/scoreboard/" className="text-[13px] font-medium">
            Open interactive scoreboard &amp; 6-pillar heatmap →
          </Link>
        </div>

        <p className="mb-4 max-w-3xl text-[13.5px] text-muted">
          Economics-only outcome gate (zero physical emissions/climate accounting), genuinely
          contested predictions only ({fmtInt(cb.scoreboard_eligible_specs)} eligible specs;{" "}
          {fmtInt(cb.excluded_consensus_specs)} consensus calibration specs withheld), deduplicated
          strictly to 1 question = 1 family.
        </p>

        <div className="overflow-x-auto rounded border border-rule">
          <table className="ieset-table">
            <thead>
              <tr>
                <th className="w-10 text-center">#</th>
                <th>School of Thought</th>
                <th className="text-right">Fams</th>
                <th className="text-right">W</th>
                <th className="text-right">L</th>
                <th className="text-right">Net</th>
                <th className="text-right">Accuracy</th>
                <th>Wilson 95% CI (dashed = 50%)</th>
                <th className="text-right">Causal/QE</th>
              </tr>
            </thead>
            <tbody>
              {scoreboard.schools.map((s) => (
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
                  </td>
                  <td className="mono tabular-nums text-right text-muted">{s.unique_families}</td>
                  <td className="mono tabular-nums text-right font-semibold text-green">{s.wins}</td>
                  <td className="mono tabular-nums text-right font-semibold text-red">{s.losses}</td>
                  <td
                    className={`mono tabular-nums text-right font-semibold ${
                      s.net_score > 0 ? "text-green" : s.net_score < 0 ? "text-red" : "text-muted"
                    }`}
                  >
                    {s.net_score > 0 ? `+${s.net_score}` : s.net_score}
                  </td>
                  <td className="mono tabular-nums text-right font-semibold text-ink">
                    {fmtPct(s.directional_accuracy)}
                  </td>
                  <td className="whitespace-nowrap">
                    <WilsonCIBar accuracy={s.directional_accuracy} ci={s.accuracy_ci95} width={150} />
                    <span className="mono ml-2 text-[11px] text-muted">
                      [{(s.accuracy_ci95[0] * 100).toFixed(0)}%, {(s.accuracy_ci95[1] * 100).toFixed(0)}%]
                    </span>
                  </td>
                  <td className="mono whitespace-nowrap text-right text-[12px] text-muted">
                    <span className="text-green">{s.high_tier_wins}W</span>-
                    <span className="text-red">{s.high_tier_losses}L</span>-
                    <span>{s.high_tier_null_mixed}N</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Estimators & Topics Breakdown */}
      <section className="grid gap-8 md:grid-cols-2">
        <div>
          <div className="sc mb-2">9 Econometric Estimators</div>
          <div className="overflow-x-auto rounded border border-rule">
            <table className="ieset-table">
              <thead>
                <tr>
                  <th>Estimator</th>
                  <th className="text-right">Total</th>
                  <th className="text-right">Sup</th>
                  <th className="text-right">Ref</th>
                  <th className="text-right">Null</th>
                  <th className="text-right">Invalid</th>
                </tr>
              </thead>
              <tbody>
                {estimatorEntries.map(([est, vc]) => {
                  const tot = Object.values(vc).reduce((a, b) => a + b, 0);
                  return (
                    <tr key={est}>
                      <td className="font-medium text-ink">{ESTIMATOR_LABELS[est] || est}</td>
                      <td className="mono tabular-nums text-right font-semibold">{fmtInt(tot)}</td>
                      <td className="mono tabular-nums text-right text-green">
                        {vc.SUPPORTED || 0}
                      </td>
                      <td className="mono tabular-nums text-right text-red">{vc.REFUTED || 0}</td>
                      <td className="mono tabular-nums text-right text-muted">{vc.NULL || 0}</td>
                      <td className="mono tabular-nums text-right text-amber">
                        {(vc.INVALID_DESIGN || 0) + (vc.INSUFFICIENT_DATA || 0) + (vc.ERROR || 0)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        <div>
          <div className="sc mb-2">Corpus Coverage by Topic</div>
          <div className="overflow-x-auto rounded border border-rule">
            <table className="ieset-table">
              <thead>
                <tr>
                  <th>Topic</th>
                  <th className="text-right">Total</th>
                  <th className="text-right">Sup</th>
                  <th className="text-right">Ref</th>
                  <th className="text-right">Null</th>
                </tr>
              </thead>
              <tbody>
                {topicEntries.map(([topic, vc]) => {
                  const tot = Object.values(vc).reduce((a, b) => a + b, 0);
                  return (
                    <tr key={topic}>
                      <td className="font-medium text-ink">{TOPIC_LABELS[topic] || topic}</td>
                      <td className="mono tabular-nums text-right font-semibold">{fmtInt(tot)}</td>
                      <td className="mono tabular-nums text-right text-green">
                        {vc.SUPPORTED || 0}
                      </td>
                      <td className="mono tabular-nums text-right text-red">{vc.REFUTED || 0}</td>
                      <td className="mono tabular-nums text-right text-muted">{vc.NULL || 0}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
}
