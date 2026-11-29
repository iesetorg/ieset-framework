import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getScoreboard } from "@/lib/data";
import { fmtPct } from "@/lib/format";
import { WilsonCIBar } from "@/components/Badges";
import { SchoolDetailClient } from "@/components/SchoolDetailClient";

export function generateStaticParams() {
  const data = getScoreboard();
  return data.schools.map((s) => ({ id: s.school_id }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string }>;
}): Promise<Metadata> {
  const { id } = await params;
  const school = getScoreboard().schools.find((s) => s.school_id === id);
  if (!school) return { title: "School Not Found" };
  return {
    title: `${school.name} — Empirical Audit`,
    description: `Full family-by-family empirical audit for ${school.name}: ${school.wins}W-${school.losses}L (${fmtPct(school.directional_accuracy)}).`,
  };
}

export default async function SchoolPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const scoreboard = getScoreboard();
  const school = scoreboard.schools.find((s) => s.school_id === id);
  if (!school) notFound();

  return (
    <div className="space-y-8">
      <header className="border-b border-rule pb-6">
        <div className="flex flex-wrap items-center gap-2 text-[12px] text-muted">
          <Link href="/scoreboard/">← Back to Scoreboard</Link>
          <span className="text-faint">/</span>
          <span className="mono">{school.school_id}</span>
          {school.origin_year && (
            <>
              <span className="text-faint">·</span>
              <span>origin c. {school.origin_year}</span>
            </>
          )}
        </div>

        <div className="mt-2 flex flex-wrap items-baseline justify-between gap-4">
          <h1 className="text-[28px] font-bold tracking-tight text-ink">{school.name}</h1>
          <div className="flex items-center gap-2">
            {school.ranked ? (
              <span className="mono rounded border border-accent/30 bg-accent-soft px-2.5 py-1 text-[12px] font-semibold text-accent">
                RANK #{school.rank} of {scoreboard.schools.filter((x) => x.ranked).length}
              </span>
            ) : (
              <span className="mono rounded border border-rule-strong bg-panel px-2.5 py-1 text-[12px] text-muted">
                UNRANKED
              </span>
            )}
          </div>
        </div>

        {/* Summary KPI Bar */}
        <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-5">
          <div className="rounded border border-rule bg-panel p-3.5">
            <div className="sc">Directional Acc.</div>
            <div className="mono mt-1 text-[22px] font-bold text-ink">
              {fmtPct(school.directional_accuracy)}
            </div>
            <div className="mt-1">
              <WilsonCIBar
                accuracy={school.directional_accuracy}
                ci={school.accuracy_ci95}
                width={120}
              />
            </div>
          </div>

          <div className="rounded border border-rule bg-panel p-3.5">
            <div className="sc">Record (Families)</div>
            <div className="mono mt-1 text-[20px] font-bold">
              <span className="text-green">{school.wins}W</span>{" "}
              <span className="text-red">{school.losses}L</span>{" "}
              <span className="text-muted text-[15px]">{school.null}N</span>
            </div>
            <div className="mono mt-1 text-[11.5px] text-muted">
              Net {school.net_score > 0 ? `+${school.net_score}` : school.net_score} ·{" "}
              {school.unique_families} unique families
            </div>
          </div>

          <div className="rounded border border-rule bg-panel p-3.5">
            <div className="sc">Wilson 95% CI</div>
            <div className="mono mt-1 text-[18px] font-semibold text-ink">
              [{(school.accuracy_ci95[0] * 100).toFixed(1)}%,{" "}
              {(school.accuracy_ci95[1] * 100).toFixed(1)}%]
            </div>
            <div className="mt-1 text-[11.5px] text-muted">
              {school.decisive} decisive families
            </div>
          </div>

          <div className="rounded border border-rule bg-panel p-3.5">
            <div className="sc">Causal / QE Subset</div>
            <div className="mono mt-1 text-[18px] font-semibold">
              <span className="text-green">{school.high_tier_wins}W</span>-
              <span className="text-red">{school.high_tier_losses}L</span>-
              <span className="text-muted">{school.high_tier_null_mixed}N</span>
            </div>
            <div className="mono mt-1 text-[11.5px] text-muted">
              Acc: {fmtPct(school.high_tier_accuracy)}
            </div>
          </div>

          <div className="rounded border border-rule bg-panel p-3.5">
            <div className="sc">Pillar Breadth</div>
            <div className="mono mt-1 text-[20px] font-bold text-ink">
              {school.pillars_covered}/6
            </div>
            <div className="mt-1 text-[11.5px] text-muted">
              {school.spec_wins}W-{school.spec_losses}L across raw specs
            </div>
          </div>
        </div>
      </header>

      {/* Steelman & Canonical References */}
      <section className="grid gap-6 md:grid-cols-3">
        <div className="rounded border border-rule bg-panel p-5 md:col-span-2">
          <div className="sc mb-2">Canonical Doctrinal Steelman</div>
          <p className="m-0 text-[14px] leading-relaxed text-ink">
            {school.steelman || "No doctrinal steelman recorded."}
          </p>
          <div className="mt-4 grid grid-cols-3 gap-2 border-t border-rule pt-3 sm:grid-cols-6">
            {scoreboard.pillars.map((p) => (
              <div key={p.id} className="text-center">
                <div className="text-[10.5px] text-muted">{p.short}</div>
                <div className="mono mt-0.5 text-[14px] font-semibold text-ink">
                  {school.pillar_counts[p.id] || 0}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded border border-rule bg-panel p-5 space-y-4">
          {school.proponents.length > 0 && (
            <div>
              <div className="sc mb-1.5">Key Proponents</div>
              <div className="flex flex-wrap gap-1.5">
                {school.proponents.map((p) => (
                  <span
                    key={p}
                    className="rounded border border-rule bg-bg px-2 py-0.5 text-[12px] text-ink"
                  >
                    {p}
                  </span>
                ))}
              </div>
            </div>
          )}
          {school.key_texts.length > 0 && (
            <div>
              <div className="sc mb-1.5">Foundational Texts</div>
              <ul className="m-0 space-y-1 pl-4 text-[12.5px] text-muted">
                {school.key_texts.map((t) => (
                  <li key={t}>{t}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </section>

      {/* Complete Family-by-Family Audit Table */}
      <section>
        <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
          <div>
            <div className="sc">Complete Empirical Audit Trail</div>
            <h2 className="mt-1 text-[19px] font-semibold text-ink">
              Every Scored Family for {school.short_name} ({school.families.length})
            </h2>
          </div>
          <span className="text-[12.5px] text-muted">
            Click any row to open the full diagnostic &amp; SHA256 replication inspector
          </span>
        </div>
        <SchoolDetailClient families={school.families} />
      </section>
    </div>
  );
}
