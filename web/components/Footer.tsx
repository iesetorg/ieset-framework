import Link from "next/link";
import type { SiteSummary } from "@/lib/types";
import { fmtInt } from "@/lib/format";

export function Footer({ summary }: { summary: SiteSummary }) {
  return (
    <footer className="mt-20 border-t border-rule bg-panel">
      <div className="mx-auto max-w-content px-5 py-10 text-[13px] text-muted">
        <div className="grid gap-8 md:grid-cols-3">
          <div>
            <div className="sc mb-2">IESET v{summary.engine_version}</div>
            <p className="m-0 leading-relaxed">
              Deterministic, pre-registered empirical evaluation engine for contested economic policy
              mechanisms. Every statistic on this site is exported directly from pinned DuckDB runs
              with zero manual overrides.
            </p>
          </div>
          <div>
            <div className="sc mb-2">Pinned Build Provenance</div>
            <ul className="m-0 list-none space-y-1 p-0 mono text-[12px]">
              <li>snapshot: {summary.snapshot_id}</li>
              <li>hypotheses: {fmtInt(summary.total_runs)} executed</li>
              <li>
                reproduction: {fmtInt(summary.reproduction.matched)}/{fmtInt(summary.reproduction.checked)}{" "}
                ({summary.reproduction.exact_match ? "100% EXACT" : "PENDING"}, atol={summary.reproduction.atol})
              </li>
              <li>
                lake: {fmtInt(summary.lake.n_series)} series / {fmtInt(summary.lake.total_obs)} obs
              </li>
            </ul>
          </div>
          <div>
            <div className="sc mb-2">Open Machine-Readable JSON</div>
            <ul className="m-0 list-none space-y-1 p-0 text-[12.5px]">
              <li>
                <a href="/api/v3/summary.json" className="mono">
                  /api/v3/summary.json
                </a>
              </li>
              <li>
                <a href="/api/v3/scoreboard.json" className="mono">
                  /api/v3/scoreboard.json
                </a>
              </li>
              <li>
                <a href="/api/v3/policy_matrix.json" className="mono">
                  /api/v3/policy_matrix.json
                </a>
              </li>
              <li>
                <a href="/api/v3/hypotheses_index.json" className="mono">
                  /api/v3/hypotheses_index.json
                </a>
              </li>
              <li>
                <a href="/api/v3/reproduction.json" className="mono">
                  /api/v3/reproduction.json
                </a>
              </li>
              <li>
                <a href="/api/v3/quiz.json" className="mono">
                  /api/v3/quiz.json
                </a>
              </li>
            </ul>
          </div>
        </div>
        <div className="mt-8 flex flex-wrap items-center justify-between gap-2 border-t border-rule pt-4 text-[12px] text-faint">
          <span>Institute for Empirical Study of Economic Thought · Open Reproducible Research</span>
          <div className="flex flex-wrap gap-4">
            <Link href="/scoreboard/">Scoreboard</Link>
            <Link href="/hypotheses/">Hypotheses</Link>
            <Link href="/policy-matrix/">Policy Matrix</Link>
            <Link href="/methodology/">Methodology</Link>
            <a
              href="https://github.com/iesetorg/ieset-framework"
              target="_blank"
              rel="noreferrer"
            >
              GitHub
            </a>
          </div>
        </div>
      </div>
    </footer>
  );
}
