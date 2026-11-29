import { TIER_LABELS } from "@/lib/format";

export function VerdictBadge({ verdict }: { verdict: string }) {
  const styles: Record<string, string> = {
    SUPPORTED: "bg-green-soft text-green border-green/20",
    REFUTED: "bg-red-soft text-red border-red/20",
    NULL: "bg-code-bg text-muted border-rule-strong",
    INVALID_DESIGN: "bg-amber-soft text-amber border-amber/25",
    INSUFFICIENT_DATA: "bg-amber-soft text-amber border-amber/25",
    ERROR: "bg-red-soft text-red border-red/25",
  };
  return (
    <span
      className={`mono inline-block rounded border px-1.5 py-0.5 text-[11px] font-semibold ${
        styles[verdict] || "bg-code-bg text-muted border-rule"
      }`}
    >
      {verdict}
    </span>
  );
}

export function TierBadge({ tier }: { tier: string }) {
  const styles: Record<string, string> = {
    causal_identified: "bg-accent-soft text-accent border-accent/25",
    quasi_experimental: "bg-[#e8f0f6] text-accent border-accent/20",
    associational: "bg-panel text-ink border-rule-strong",
    descriptive: "bg-panel text-muted border-rule",
    rejected: "bg-red-soft/60 text-red border-red/20",
  };
  return (
    <span
      className={`inline-block rounded border px-1.5 py-0.5 text-[11px] font-medium ${
        styles[tier] || "bg-panel text-muted border-rule"
      }`}
    >
      {TIER_LABELS[tier] || tier}
    </span>
  );
}

export function OutcomeBadge({ outcome }: { outcome: string }) {
  const styles: Record<string, string> = {
    win: "bg-green-soft text-green border-green/25",
    loss: "bg-red-soft text-red border-red/25",
    mixed: "bg-amber-soft text-amber border-amber/25",
    null: "bg-code-bg text-muted border-rule-strong",
    invalid: "bg-panel text-faint border-rule",
  };
  return (
    <span
      className={`mono inline-block rounded border px-1.5 py-0.5 text-[11px] font-semibold uppercase ${
        styles[outcome] || "bg-panel text-muted border-rule"
      }`}
    >
      {outcome}
    </span>
  );
}

export function WilsonCIBar({
  accuracy,
  ci,
  width = 160,
}: {
  accuracy: number;
  ci: [number, number];
  width?: number;
}) {
  const h = 18;
  const pad = 4;
  const innerW = width - pad * 2;
  const xLo = pad + Math.max(0, Math.min(1, ci[0])) * innerW;
  const xHi = pad + Math.max(0, Math.min(1, ci[1])) * innerW;
  const xPt = pad + Math.max(0, Math.min(1, accuracy)) * innerW;
  const xMid = pad + 0.5 * innerW;
  const color = accuracy >= 0.65 ? "#2c7a4f" : accuracy <= 0.4 ? "#9e2f2f" : "#1f4e79";

  return (
    <svg
      width={width}
      height={h}
      viewBox={`0 0 ${width} ${h}`}
      className="inline-block align-middle"
      aria-label={`Accuracy ${(accuracy * 100).toFixed(1)}%, 95% CI ${(ci[0] * 100).toFixed(0)}% to ${(ci[1] * 100).toFixed(0)}%`}
    >
      {/* Background track */}
      <line x1={pad} y1={h / 2} x2={width - pad} y2={h / 2} stroke="#ececec" strokeWidth={2} />
      {/* 50% coin-flip reference */}
      <line
        x1={xMid}
        y1={2}
        x2={xMid}
        y2={h - 2}
        stroke="#b8b8b8"
        strokeWidth={1}
        strokeDasharray="2 2"
      />
      {/* Wilson 95% CI whisker */}
      <line x1={xLo} y1={h / 2} x2={xHi} y2={h / 2} stroke={color} strokeWidth={3} strokeLinecap="round" opacity={0.45} />
      {/* End caps */}
      <line x1={xLo} y1={h / 2 - 3.5} x2={xLo} y2={h / 2 + 3.5} stroke={color} strokeWidth={1.2} />
      <line x1={xHi} y1={h / 2 - 3.5} x2={xHi} y2={h / 2 + 3.5} stroke={color} strokeWidth={1.2} />
      {/* Point estimate */}
      <circle cx={xPt} cy={h / 2} r={3.5} fill={color} />
    </svg>
  );
}
