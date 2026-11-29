import type { Metadata } from "next";
import { getSummary } from "@/lib/data";
import { fmtInt } from "@/lib/format";
import { HypothesesExplorerClient } from "@/components/HypothesesExplorerClient";

export const metadata: Metadata = {
  title: "Hypotheses Explorer",
  description:
    "Search, filter, and inspect every pre-registered econometric hypothesis in IESET v3 with full diagnostic gates and SHA256 data provenance.",
};

export default function HypothesesPage() {
  const summary = getSummary();
  const topics = Object.keys(summary.by_topic).sort();
  const estimators = Object.keys(summary.by_estimator).sort();

  return (
    <div className="space-y-6">
      <header className="border-b border-rule pb-5">
        <div className="sc">Complete Empirical Corpus</div>
        <h1 className="mt-1 text-[26px] font-bold tracking-tight text-ink">
          All {fmtInt(summary.total_runs)} Pre-Registered Hypotheses
        </h1>
        <p className="mt-2 max-w-3xl text-[14.5px] text-muted">
          Filter across {topics.length} economic topics, {estimators.length} econometric estimators,
          mechanical verdicts, and awarded evidence tiers. Click any row to inspect its exact{" "}
          <span className="mono">run_id</span>, diagnostic gate values, canonical series SHA256
          hashes, and CLI reproduction command.
        </p>
      </header>

      <HypothesesExplorerClient
        totalCount={summary.total_runs}
        topics={topics}
        estimators={estimators}
      />
    </div>
  );
}
