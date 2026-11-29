"use client";

import { useEffect, useMemo, useState } from "react";
import type { HypothesisIndexItem } from "@/lib/types";
import { ESTIMATOR_LABELS, fmtInt, fmtNum, fmtPval, TIER_LABELS, TOPIC_LABELS } from "@/lib/format";
import { TierBadge, VerdictBadge } from "./Badges";
import { HypothesisInspectorModal } from "./HypothesisInspectorModal";

const PAGE_SIZE = 50;

export function HypothesesExplorerClient({
  totalCount,
  topics,
  estimators,
}: {
  totalCount: number;
  topics: string[];
  estimators: string[];
}) {
  const [items, setItems] = useState<HypothesisIndexItem[] | null>(null);
  const [loadErr, setLoadErr] = useState<string | null>(null);

  const [query, setQuery] = useState("");
  const [topic, setTopic] = useState("ALL");
  const [estimator, setEstimator] = useState("ALL");
  const [verdict, setVerdict] = useState("ALL");
  const [tier, setTier] = useState("ALL");
  const [scoreboardOnly, setScoreboardOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [inspectTarget, setInspectTarget] = useState<{ id: string; topic: string } | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch("/api/v3/hypotheses_index.json")
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((data: HypothesisIndexItem[]) => {
        if (!cancelled) setItems(data);
      })
      .catch((e) => {
        if (!cancelled) setLoadErr(String(e));
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const filtered = useMemo(() => {
    if (!items) return [];
    const q = query.trim().toLowerCase();
    return items.filter((h) => {
      if (topic !== "ALL" && h.topic !== topic) return false;
      if (estimator !== "ALL" && h.estimator !== estimator) return false;
      if (verdict !== "ALL" && h.verdict !== verdict) return false;
      if (tier !== "ALL" && h.awarded_tier !== tier) return false;
      if (scoreboardOnly && !h.scoreboard_eligible) return false;
      if (q) {
        const hay = `${h.id} ${h.family_id} ${h.claim} ${h.topic} ${h.estimator} ${h.tags.join(" ")}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [items, query, topic, estimator, verdict, tier, scoreboardOnly]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const slice = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  return (
    <div className="space-y-4">
      {/* Multi-facet Filter Bar */}
      <div className="rounded border border-rule bg-panel p-4 space-y-3">
        <div className="grid gap-3 md:grid-cols-5">
          <input
            type="search"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(1);
            }}
            placeholder={`Search ${fmtInt(totalCount)} hypotheses, IDs, claims…`}
            className="rounded border border-rule-strong bg-bg px-3 py-1.5 text-[13px] text-ink placeholder:text-faint md:col-span-2"
          />

          <select
            value={topic}
            onChange={(e) => {
              setTopic(e.target.value);
              setPage(1);
            }}
            className="rounded border border-rule-strong bg-bg px-2.5 py-1.5 text-[13px] text-ink"
          >
            <option value="ALL">All Topics ({topics.length})</option>
            {topics.map((t) => (
              <option key={t} value={t}>
                {TOPIC_LABELS[t] || t}
              </option>
            ))}
          </select>

          <select
            value={estimator}
            onChange={(e) => {
              setEstimator(e.target.value);
              setPage(1);
            }}
            className="rounded border border-rule-strong bg-bg px-2.5 py-1.5 text-[13px] text-ink"
          >
            <option value="ALL">All Estimators ({estimators.length})</option>
            {estimators.map((e) => (
              <option key={e} value={e}>
                {ESTIMATOR_LABELS[e] || e}
              </option>
            ))}
          </select>

          <select
            value={verdict}
            onChange={(e) => {
              setVerdict(e.target.value);
              setPage(1);
            }}
            className="rounded border border-rule-strong bg-bg px-2.5 py-1.5 text-[13px] text-ink"
          >
            <option value="ALL">All Verdicts</option>
            <option value="SUPPORTED">SUPPORTED</option>
            <option value="REFUTED">REFUTED</option>
            <option value="NULL">NULL</option>
            <option value="INVALID_DESIGN">INVALID_DESIGN</option>
            <option value="INSUFFICIENT_DATA">INSUFFICIENT_DATA</option>
            <option value="ERROR">ERROR</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 text-[12.5px]">
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={tier}
              onChange={(e) => {
                setTier(e.target.value);
                setPage(1);
              }}
              className="rounded border border-rule-strong bg-bg px-2.5 py-1 text-ink"
            >
              <option value="ALL">All Awarded Tiers</option>
              {Object.entries(TIER_LABELS).map(([k, lbl]) => (
                <option key={k} value={k}>
                  {lbl}
                </option>
              ))}
            </select>

            <label className="flex cursor-pointer items-center gap-1.5 text-muted">
              <input
                type="checkbox"
                checked={scoreboardOnly}
                onChange={(e) => {
                  setScoreboardOnly(e.target.checked);
                  setPage(1);
                }}
                className="accent-accent"
              />
              <span>Contested Scoreboard-Eligible Only</span>
            </label>
          </div>

          <div className="mono text-[12px] text-muted">
            {items ? (
              <>
                Showing <strong className="text-ink">{fmtInt(filtered.length)}</strong> of{" "}
                {fmtInt(items.length)} hypotheses · Click any row to inspect replication record
              </>
            ) : (
              "Loading index…"
            )}
          </div>
        </div>
      </div>

      {loadErr && (
        <div className="rounded border border-red/30 bg-red-soft p-3 text-sm text-red">
          Failed to load hypotheses index: {loadErr}
        </div>
      )}

      {/* Results Table */}
      <div className="overflow-x-auto rounded border border-rule">
        <table className="ieset-table">
          <thead>
            <tr>
              <th>Hypothesis &amp; Claim</th>
              <th>Topic</th>
              <th>Estimator</th>
              <th>Verdict</th>
              <th>Awarded Tier</th>
              <th className="text-right">Estimate</th>
              <th className="text-right">SE</th>
              <th className="text-right">p-val</th>
              <th className="text-right">N obs</th>
            </tr>
          </thead>
          <tbody>
            {!items && !loadErr && (
              <tr>
                <td colSpan={9} className="py-10 text-center text-muted">
                  Loading {fmtInt(totalCount)} deterministic hypothesis records…
                </td>
              </tr>
            )}
            {items &&
              slice.map((h) => (
                <tr
                  key={h.id}
                  onClick={() => setInspectTarget({ id: h.id, topic: h.topic })}
                  className="cursor-pointer"
                >
                  <td className="max-w-md">
                    <div className="font-medium text-ink leading-snug">{h.claim}</div>
                    <div className="mono mt-0.5 flex flex-wrap items-center gap-2 text-[11px] text-faint">
                      <span>{h.id}</span>
                      {h.scoreboard_eligible && (
                        <span className="rounded bg-green-soft/60 px-1 text-[10px] text-green">
                          scoreboard
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="whitespace-nowrap text-[12px] text-muted">
                    {TOPIC_LABELS[h.topic] || h.topic}
                  </td>
                  <td className="whitespace-nowrap text-[12px] text-muted">
                    {ESTIMATOR_LABELS[h.estimator] || h.estimator}
                  </td>
                  <td>
                    <VerdictBadge verdict={h.verdict} />
                  </td>
                  <td>
                    <TierBadge tier={h.awarded_tier} />
                  </td>
                  <td className="mono tabular-nums text-right text-[12px]">{fmtNum(h.estimate, 3)}</td>
                  <td className="mono tabular-nums text-right text-[12px] text-muted">
                    {fmtNum(h.std_error, 3)}
                  </td>
                  <td className="mono tabular-nums text-right text-[12px] text-muted">
                    {fmtPval(h.p_value)}
                  </td>
                  <td className="mono tabular-nums text-right text-[12px] text-muted">
                    {fmtInt(h.n_obs)}
                  </td>
                </tr>
              ))}
            {items && slice.length === 0 && (
              <tr>
                <td colSpan={9} className="py-10 text-center text-muted">
                  No hypotheses match the current search and filter criteria.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {items && filtered.length > PAGE_SIZE && (
        <div className="flex items-center justify-between text-[13px] text-muted">
          <div>
            Page <strong className="text-ink">{safePage}</strong> of{" "}
            <strong className="text-ink">{totalPages}</strong> ({fmtInt(filtered.length)} matches)
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={safePage <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="rounded border border-rule-strong bg-bg px-3 py-1 text-ink disabled:opacity-40"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={safePage >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="rounded border border-rule-strong bg-bg px-3 py-1 text-ink disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      )}

      <HypothesisInspectorModal target={inspectTarget} onClose={() => setInspectTarget(null)} />
    </div>
  );
}
