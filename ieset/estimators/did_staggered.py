"""Cohort-Time Staggered Difference-in-Differences (Callaway-Sant'Anna style)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from ..schema import DiagnosticGate, EstimationOutput, HypothesisSpec
from .base import make_common_gates


def run_did_staggered(panel: pd.DataFrame, spec: HypothesisSpec) -> EstimationOutput:
    """Group-time ATT(g, t) estimator using never-treated and not-yet-treated controls.

    Required design.params:
      - cohorts: dict[iso3, first_treated_year] (only treated units; others are never-treated)
      - control_group: "not_yet_treated" | "never_treated" (default "not_yet_treated")
      - max_horizon: int (default 8)
      - pre_periods: int (default 4, used for pre-trend test)
    """
    params = spec.design.params
    raw_cohorts = params.get("cohorts") or params.get("events")
    if not isinstance(raw_cohorts, dict) or not raw_cohorts:
        return EstimationOutput(
            estimator="did_staggered",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=len(panel), n_entities=int(panel["entity_id"].nunique()) if len(panel) else 0,
            n_periods=int(panel["year"].nunique()) if len(panel) else 0,
            error="did_staggered requires non-empty params.cohorts mapping {iso3: first_treated_year}",
        )

    cohorts = {str(k).upper(): int(v) for k, v in raw_cohorts.items()}
    control_group = str(params.get("control_group", "not_yet_treated"))
    max_h = int(params.get("max_horizon", 8))
    pre_k = int(params.get("pre_periods", 4))

    y_col = [v.name for v in spec.variables if v.role == "outcome"][0]
    wide = panel.pivot_table(index="entity_id", columns="year", values=y_col, aggfunc="mean")
    entities = list(wide.index)
    years = sorted(int(c) for c in wide.columns)
    n_obs = int(wide.notna().sum().sum())
    n_entities = len(entities)
    n_periods = len(years)

    treated_ents = [e for e in entities if e in cohorts]
    never_ents = [e for e in entities if e not in cohorts]

    if n_obs < spec.sample.min_obs or len(treated_ents) < 2 or len(never_ents) < 2:
        return EstimationOutput(
            estimator="did_staggered",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error=f"Insufficient staggered DiD sample: treated={len(treated_ents)}, never_treated={len(never_ents)}",
        )

    # Group entities by cohort year g
    cohort_groups: dict[int, list[str]] = {}
    for e in treated_ents:
        g = cohorts[e]
        cohort_groups.setdefault(g, []).append(e)

    def _compute_att_gt(g: int, t: int, base: int) -> tuple[float, dict[str, float], int] | None:
        if t not in wide.columns or base not in wide.columns:
            return None
        g_ents = [e for e in cohort_groups[g] if pd.notna(wide.at[e, t]) and pd.notna(wide.at[e, base])]
        if control_group == "never_treated":
            c_pool = never_ents
        else:
            c_pool = [e for e in entities if (e not in cohorts) or (cohorts[e] > max(t, g))]
        c_ents = [e for e in c_pool if pd.notna(wide.at[e, t]) and pd.notna(wide.at[e, base])]
        if len(g_ents) < 1 or len(c_ents) < 2:
            return None
        dy_g = (wide.loc[g_ents, t] - wide.loc[g_ents, base]).to_numpy(dtype=np.float64)
        dy_c = (wide.loc[c_ents, t] - wide.loc[c_ents, base]).to_numpy(dtype=np.float64)
        mu_g = float(np.mean(dy_g))
        mu_c = float(np.mean(dy_c))
        att_gt = mu_g - mu_c
        # Entity-level influence function contributions for clustered variance
        infl: dict[str, float] = {}
        for e, val in zip(g_ents, dy_g):
            infl[e] = (val - mu_g) / len(g_ents)
        for e, val in zip(c_ents, dy_c):
            infl[e] = infl.get(e, 0.0) - (val - mu_c) / len(c_ents)
        return att_gt, infl, len(g_ents)

    post_cells: list[tuple[float, dict[str, float], int, int, int]] = []
    pre_cells: list[tuple[float, dict[str, float], int, int, int]] = []

    for g in sorted(cohort_groups.keys()):
        base = g - 1
        for h in range(0, max_h + 1):
            t = g + h
            out = _compute_att_gt(g, t, base)
            if out is not None:
                att_gt, infl, n_g = out
                post_cells.append((att_gt, infl, n_g, g, t))
        # Pre-treatment placebo checks: delta from t-1 to t for t in [g - pre_k, g - 1]
        for k in range(1, pre_k + 1):
            t = g - k
            prev = t - 1
            out = _compute_att_gt(g, t, prev)
            if out is not None:
                att_gt, infl, n_g = out
                pre_cells.append((att_gt, infl, n_g, g, t))

    if not post_cells:
        return EstimationOutput(
            estimator="did_staggered",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error="No valid post-treatment (cohort, time) cells found",
        )

    def _aggregate_cells(cells: list[tuple[float, dict[str, float], int, int, int]]) -> tuple[float, float, float, int]:
        total_w = float(sum(c[2] for c in cells))
        est = sum(c[0] * c[2] for c in cells) / total_w
        agg_infl: dict[str, float] = {}
        for _, infl, n_g, _, _ in cells:
            w = n_g / total_w
            for e, val in infl.items():
                agg_infl[e] = agg_infl.get(e, 0.0) + w * val
        n_cl = len(agg_infl)
        if n_cl < 2:
            return est, float("nan"), float("nan"), n_cl
        vec = np.array(list(agg_infl.values()), dtype=np.float64)
        # Small-sample cluster correction
        var = float(np.sum(vec ** 2)) * (n_cl / (n_cl - 1.0))
        se = float(np.sqrt(max(var, 0.0)))
        t_stat = est / se if se > 0 else float("nan")
        pval = float(2.0 * stats.t.sf(abs(t_stat), df=n_cl - 1)) if np.isfinite(t_stat) else float("nan")
        return est, se, pval, n_cl

    att, se, pval, n_cl = _aggregate_cells(post_cells)
    t_crit = float(stats.t.ppf(0.975, df=max(n_cl - 1, 1)))
    ci_lo = att - t_crit * se if np.isfinite(se) else None
    ci_hi = att + t_crit * se if np.isfinite(se) else None

    pre_est, pre_se, pre_p, _ = _aggregate_cells(pre_cells) if pre_cells else (None, None, None, 0)
    pretrend_ok = bool(pre_p is not None and np.isfinite(pre_p) and pre_p >= spec.decision_rule.min_pretrend_p)

    se_ok = bool(np.isfinite(se) and se > 0 and np.isfinite(pval))
    gates = make_common_gates(
        n_obs=n_obs,
        min_obs=spec.sample.min_obs,
        n_entities=n_entities,
        min_entities=max(4, spec.sample.min_entities),
        rank_ok=True,
        se_ok=se_ok,
    )
    gates.append(
        DiagnosticGate(
            name="pretrend_parallel",
            passed=pretrend_ok,
            value=round(pre_p, 4) if (pre_p is not None and np.isfinite(pre_p)) else None,
            threshold=f"p>={spec.decision_rule.min_pretrend_p}",
            detail=f"Aggregated pre-treatment ATT(g,t<g) across {len(pre_cells)} cells",
        )
    )

    return EstimationOutput(
        estimator="did_staggered",
        status="ok",
        estimate=float(att),
        std_error=float(se) if np.isfinite(se) else None,
        p_value=float(pval) if np.isfinite(pval) else None,
        ci_low=float(ci_lo) if ci_lo is not None else None,
        ci_high=float(ci_hi) if ci_hi is not None else None,
        n_obs=n_obs,
        n_entities=n_entities,
        n_periods=n_periods,
        gates=tuple(gates),
        details={
            "n_cohorts": len(cohort_groups),
            "n_treated": len(treated_ents),
            "n_never_treated": len(never_ents),
            "n_post_cells": len(post_cells),
            "n_pre_cells": len(pre_cells),
            "pretrend_att": round(float(pre_est), 6) if pre_est is not None else None,
            "pretrend_p": round(float(pre_p), 4) if (pre_p is not None and np.isfinite(pre_p)) else None,
            "control_group": control_group,
        },
    )
