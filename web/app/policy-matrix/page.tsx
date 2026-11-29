import type { Metadata } from "next";
import { getPolicyMatrix } from "@/lib/data";
import { PolicyMatrixClient } from "@/components/PolicyMatrixClient";

export const metadata: Metadata = {
  title: "Policy-to-School Doctrine Matrix",
  description:
    "Single-source-of-truth mapping of 22 canonical economic policy mechanisms across 16 schools of thought, wired to live empirical outcomes.",
};

export default function PolicyMatrixPage() {
  const data = getPolicyMatrix();

  return (
    <div className="space-y-6">
      <header className="border-b border-rule pb-5">
        <div className="sc">Single Source of Truth · ieset/policy_map.py</div>
        <h1 className="mt-1 text-[26px] font-bold tracking-tight text-ink">
          Policy-to-School Doctrine Matrix ({data.policies.length} Mechanisms ×{" "}
          {data.school_order.length} Schools)
        </h1>
        <p className="mt-2 max-w-3xl text-[14.5px] text-muted">
          Every scoreboard attribution flows transparently from this single doctrinal mapping,
          derived strictly from each school&apos;s documented steelman and falsifiable claims.
          Uncontested accounting mechanisms (such as first-order tax/transfer Gini arithmetic) are
          retained as calibration tests and excluded from partisan rankings.
        </p>
      </header>

      <PolicyMatrixClient data={data} />
    </div>
  );
}
