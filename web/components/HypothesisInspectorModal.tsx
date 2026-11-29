"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import type { HypothesisDetail } from "@/lib/types";
import { ESTIMATOR_LABELS, fmtInt, fmtNum, fmtPval, TOPIC_LABELS } from "@/lib/format";
import { OutcomeBadge, TierBadge, VerdictBadge } from "./Badges";

const topicCache = new Map<string, Record<string, HypothesisDetail>>();

async function loadHypothesisDetail(topic: string, id: string): Promise<HypothesisDetail | null> {
  if (!topicCache.has(topic)) {
    const res = await fetch(`/api/v3/hypotheses_by_topic/${encodeURIComponent(topic)}.json`);
    if (!res.ok) return null;
    const data = (await res.json()) as Record<string, HypothesisDetail>;
    topicCache.set(topic, data);
  }
  return topicCache.get(topic)?.[id] ?? null;
}

export function HypothesisInspectorModal({
  target,
  onClose,
}: {
  target: { id: string; topic: string } | null;
  onClose: () => void;
}) {
  const [detail, setDetail] = useState<HypothesisDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!target) {
      setDetail(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    setCopied(false);

    loadHypothesisDetail(target.topic, target.id)
      .then((d) => {
        if (cancelled) return;
        if (!d) setError(`Record ${target.id} not found in topic ${target.topic}`);
        else setDetail(d);
      })
      .catch((e) => {
        if (!cancelled) setError(String(e));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      cancelled = true;
      window.removeEventListener("keydown", onKey);
    };
  }, [target, onClose]);

  if (!target) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/35 backdrop-blur-[1px]"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label="Hypothesis Replication Inspector"
    >
      <div
        className="h-full w-full max-w-2xl overflow-y-auto border-l border-rule-strong bg-bg px-6 py-6 text-ink shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4 border-b border-rule pb-4">
          <div>
            <div className="sc">Replication Record Inspector</div>
            <h2 className="mono mt-1 text-[16px] font-semibold text-ink break-all">{target.id}</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded border border-rule-strong px-2.5 py-1 text-xs font-medium text-muted hover:bg-panel hover:text-ink"
          >
            Close (Esc)
          </button>
        </div>

        {loading && (
          <div className="py-12 text-center text-sm text-muted">
            Loading deterministic replication payload…
          </div>
        )}

        {error && (
          <div className="mt-4 rounded border border-red/30 bg-red-soft p-3 text-sm text-red">
            {error}
          </div>
        )}

        {detail && !loading && (
          <div className="mt-5 space-y-6 text-[13.5px]">
            {/* Claim & Status */}
            <div>
              <p className="m-0 text-[15px] font-medium leading-snug text-ink">{detail.claim}</p>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <VerdictBadge verdict={detail.verdict} />
                <TierBadge tier={detail.awarded_tier} />
                <span className="rounded border border-rule bg-panel px-2 py-0.5 text-[11px] text-muted">
                  {ESTIMATOR_LABELS[detail.design.estimator] || detail.design.estimator}
                </span>
                <span className="rounded border border-rule bg-panel px-2 py-0.5 text-[11px] text-muted">
                  {TOPIC_LABELS[detail.topic] || detail.topic}
                </span>
                {detail.scoreboard_eligible ? (
                  <span className="rounded border border-green/25 bg-green-soft/60 px-2 py-0.5 text-[11px] font-medium text-green">
                    Scoreboard Contested
                  </span>
                ) : (
                  <span className="rounded border border-rule bg-code-bg px-2 py-0.5 text-[11px] text-muted">
                    Calibration / Non-Scoreboard
                  </span>
                )}
              </div>
              <p className="mt-2.5 text-[12.5px] text-muted">{detail.verdict_reason}</p>
            </div>

            {/* Key Estimates */}
            <div className="grid grid-cols-2 gap-3 rounded border border-rule bg-panel p-4 sm:grid-cols-4">
              <div>
                <div className="sc">Estimate (β)</div>
                <div className="mono tabular-nums mt-0.5 text-[15px] font-semibold text-ink">
                  {fmtNum(detail.estimate, 4)}
                </div>
              </div>
              <div>
                <div className="sc">Std. Error</div>
                <div className="mono tabular-nums mt-0.5 text-[15px] text-ink">
                  {fmtNum(detail.std_error, 4)}
                </div>
              </div>
              <div>
                <div className="sc">p-value</div>
                <div className="mono tabular-nums mt-0.5 text-[15px] text-ink">
                  {fmtPval(detail.p_value)}
                </div>
              </div>
              <div>
                <div className="sc">Sample</div>
                <div className="mono tabular-nums mt-0.5 text-[13px] text-ink">
                  {fmtInt(detail.n_obs)} obs · {fmtInt(detail.n_entities)} ent
                </div>
              </div>
            </div>

            {/* Diagnostic Gates */}
            <div>
              <div className="sc mb-2">Mechanical Diagnostic Gates ({detail.gates.length})</div>
              {detail.gates.length === 0 ? (
                <p className="text-xs text-muted">No diagnostic gates emitted for this run.</p>
              ) : (
                <div className="overflow-x-auto rounded border border-rule">
                  <table className="ieset-table">
                    <thead>
                      <tr>
                        <th>Gate</th>
                        <th>Status</th>
                        <th>Observed</th>
                        <th>Threshold</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detail.gates.map((g, idx) => (
                        <tr key={`${g.name}-${idx}`}>
                          <td className="mono text-[12px]">{g.name}</td>
                          <td>
                            <span
                              className={`mono rounded px-1.5 py-0.5 text-[11px] font-semibold ${
                                g.passed
                                  ? "bg-green-soft text-green"
                                  : "bg-red-soft text-red"
                              }`}
                            >
                              {g.passed ? "PASS" : "FAIL"}
                            </span>
                          </td>
                          <td className="mono text-[12px]">
                            {typeof g.value === "number" ? fmtNum(g.value, 4) : String(g.value ?? "—")}
                          </td>
                          <td className="mono text-[12px] text-muted">{g.threshold}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            {/* School Predictions */}
            {detail.school_predictions.length > 0 && (
              <div>
                <div className="sc mb-2">
                  Pre-Registered School Predictions ({detail.school_predictions.length})
                </div>
                <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                  {detail.school_predictions.map((sp) => (
                    <div
                      key={sp.school_id}
                      className="flex items-center justify-between rounded border border-rule px-2.5 py-1.5 text-[12.5px]"
                    >
                      <Link
                        href={`/schools/${sp.school_id}/`}
                        onClick={onClose}
                        className="font-medium text-accent"
                      >
                        {sp.school_id}
                      </Link>
                      <div className="flex items-center gap-2">
                        <span className="mono text-[11px] text-muted">
                          pred: {sp.expected_verdict}
                        </span>
                        <OutcomeBadge outcome={sp.outcome} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Variable Bindings & SHA256 Data Provenance */}
            <div>
              <div className="sc mb-2">Canonical Series & SHA256 Provenance</div>
              <div className="overflow-x-auto rounded border border-rule">
                <table className="ieset-table">
                  <thead>
                    <tr>
                      <th>Role</th>
                      <th>Series ID</th>
                      <th>Transform</th>
                      <th>Data SHA256</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detail.variables.map((v) => (
                      <tr key={v.name}>
                        <td className="mono text-[11.5px] uppercase text-muted">{v.role}</td>
                        <td className="mono text-[12px] text-ink">{v.series_id}</td>
                        <td className="mono text-[12px] text-muted">{v.transform}</td>
                        <td className="mono text-[11px] text-faint">
                          {v.data_sha256 ? v.data_sha256.slice(0, 14) : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Content-Addressed Provenance & CLI Reproduce */}
            <div className="rounded border border-rule bg-panel p-4">
              <div className="sc mb-2">Content-Addressed Run Receipt</div>
              <dl className="m-0 grid grid-cols-1 gap-1.5 mono text-[11.5px] text-muted">
                <div>
                  <span className="text-faint">run_id: </span>
                  <span className="text-ink">{detail.run_id}</span>
                </div>
                <div>
                  <span className="text-faint">spec_sha256: </span>
                  <span className="text-ink break-all">{detail.spec_sha256}</span>
                </div>
                <div>
                  <span className="text-faint">snapshot_id: </span>
                  <span className="text-ink">{detail.snapshot_id}</span>
                </div>
                <div>
                  <span className="text-faint">family_id: </span>
                  <span className="text-ink">{detail.family_id}</span>
                </div>
                <div>
                  <span className="text-faint">window: </span>
                  <span className="text-ink">
                    {detail.sample.start_year}–{detail.sample.end_year} ({detail.sample.frequency}) · expected direction:{" "}
                    {detail.decision_rule.expected_direction} (α={detail.decision_rule.alpha})
                  </span>
                </div>
              </dl>
              <div className="mt-3 flex items-center justify-between gap-2 rounded bg-code-bg px-3 py-2">
                <code className="text-[11.5px] text-ink">{detail.reproduce_cmd}</code>
                <button
                  type="button"
                  onClick={() => {
                    navigator.clipboard?.writeText(detail.reproduce_cmd);
                    setCopied(true);
                  }}
                  className="shrink-0 rounded border border-rule-strong bg-bg px-2 py-0.5 text-[11px] font-medium text-ink hover:bg-panel"
                >
                  {copied ? "Copied" : "Copy"}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
