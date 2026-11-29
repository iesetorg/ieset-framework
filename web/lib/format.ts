export function fmtNum(n: number | null | undefined, digits = 3): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  if (Math.abs(n) >= 1000) return n.toLocaleString("en-US", { maximumFractionDigits: 1 });
  if (Math.abs(n) > 0 && Math.abs(n) < 0.001) return n.toExponential(2);
  return n.toFixed(digits);
}

export function fmtPval(p: number | null | undefined): string {
  if (p === null || p === undefined || Number.isNaN(p)) return "—";
  if (p < 0.0001) return "<0.0001";
  if (p < 0.001) return p.toFixed(4);
  return p.toFixed(3);
}

export function fmtInt(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  return n.toLocaleString("en-US");
}

export function fmtPct(x: number | null | undefined, digits = 1): string {
  if (x === null || x === undefined || Number.isNaN(x)) return "—";
  return `${(x * 100).toFixed(digits)}%`;
}

export const ESTIMATOR_LABELS: Record<string, string> = {
  panel_twfe: "Panel TWFE",
  event_study: "Event Study",
  did_staggered: "Staggered DiD",
  synth_control: "Synthetic Control",
  local_proj: "Local Projections",
  iv_2sls: "2SLS IV",
  bilateral: "Bilateral Diff",
  period_growth: "Period Growth",
  time_series_break: "Time-Series Break",
};

export const TIER_LABELS: Record<string, string> = {
  causal_identified: "Causal Identified",
  quasi_experimental: "Quasi-Experimental",
  associational: "Associational",
  descriptive: "Descriptive",
  rejected: "Rejected",
};

export const TOPIC_LABELS: Record<string, string> = {
  growth: "Growth",
  trade: "Trade",
  institutional_quality: "Institutional Quality",
  regulatory: "Regulatory",
  monetary: "Monetary",
  fiscal: "Fiscal",
  labour: "Labour",
  housing: "Housing",
  housing_finance: "Housing & Finance",
  distribution: "Distribution",
  healthcare: "Healthcare",
  welfare_architecture: "Welfare Architecture",
  energy: "Energy",
};

export const PILLAR_SHORT: Record<string, string> = {
  growth_trade: "Growth/Trade",
  inst_markets: "Institutions",
  monetary_macro: "Monetary",
  fiscal_debt: "Fiscal/Debt",
  labour_housing: "Labour/Housing",
  living_standards: "Living Std.",
};
