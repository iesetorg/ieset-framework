"""Bilateral Natural-Experiment Trajectory & Between-Unit Period-Mean Estimators."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from ..schema import DiagnosticGate, EstimationOutput, HypothesisSpec
from .base import make_common_gates, ols_fit


def run_bilateral(panel: pd.DataFrame, spec: HypothesisSpec) -> EstimationOutput:
    """Compare cumulative trajectory change of treated entity(ies) vs comparator entity(ies).

    design.params:
      - treated_entities: list[iso3] (or treated_entity: str)
      - comparator_entities: list[iso3] (if omitted, all other entities in panel)
      - mode: "cumulative_diff" | "mean_diff" (default "cumulative_diff")
      - window_years: int (average first/last k years to smooth endpoint noise, default 3)
    """
    params = spec.design.params
    if "treated_entities" in params:
        treated = [str(x).upper() for x in params["treated_entities"]]
    elif "treated_entity" in params:
        treated = [str(params["treated_entity"]).upper()]
    else:
        return EstimationOutput(
            estimator="bilateral",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=len(panel), n_entities=int(panel["entity_id"].nunique()) if len(panel) else 0,
            n_periods=int(panel["year"].nunique()) if len(panel) else 0,
            error="bilateral requires params.treated_entity or params.treated_entities",
        )

    y_col = [v.name for v in spec.variables if v.role == "outcome"][0]
    mode = str(params.get("mode", "cumulative_diff"))
    win = max(1, int(params.get("window_years", 3)))

    comp = (
        [str(x).upper() for x in params["comparator_entities"]]
        if "comparator_entities" in params
        else sorted(set(panel["entity_id"]) - set(treated))
    )

    sub = panel[panel["entity_id"].isin(set(treated) | set(comp))].copy()
    wide = sub.pivot_table(index="year", columns="entity_id", values=y_col, aggfunc="mean").sort_index()
    t_cols = [c for c in treated if c in wide.columns]
    c_cols = [c for c in comp if c in wide.columns]

    if not t_cols or not c_cols or len(wide) < 4:
        return EstimationOutput(
            estimator="bilateral",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=len(sub), n_entities=int(sub["entity_id"].nunique()) if len(sub) else 0,
            n_periods=len(wide),
            error=f"Insufficient bilateral coverage: treated={t_cols}, comparators={len(c_cols)}",
        )

    t_series = wide[t_cols].mean(axis=1)
    c_series = wide[c_cols].mean(axis=1)
    both = pd.DataFrame({"t": t_series, "c": c_series}).dropna()
    if len(both) < max(4, 2 * win):
        return EstimationOutput(
            estimator="bilateral",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=len(sub), n_entities=len(t_cols) + len(c_cols), n_periods=len(both),
            error="Insufficient overlapping years between treated and comparator groups",
        )

    gap_series = (both["t"] - both["c"]).to_numpy(dtype=np.float64)
    if mode == "mean_diff":
        est = float(np.mean(gap_series))
        # Newey-West HAC SE on the annual gap series
        X = np.ones((len(gap_series), 1), dtype=np.float64)
        res = ols_fit(gap_series, X, hac_lags=min(3, max(1, len(gap_series) // 5)))
        se = float(res["se"][0])
        pval = float(res["p_vals"][0])
        ci_lo = float(res["ci_low"][0])
        ci_hi = float(res["ci_high"][0])
    else:
        # Cumulative divergence: (end window gap) - (start window gap)
        start_gap = float(np.mean(gap_series[:win]))
        end_gap = float(np.mean(gap_series[-win:]))
        est = end_gap - start_gap
        # Trend-slope inference on gap_t = a + b * time_t (HAC) to assess statistical reliability
        t_idx = np.arange(len(gap_series), dtype=np.float64)
        X = np.column_stack([t_idx, np.ones(len(gap_series))])
        res = ols_fit(gap_series, X, hac_lags=min(3, max(1, len(gap_series) // 5)))
        span = float(max(len(gap_series) - win, 1))
        se = float(res["se"][0] * span)
        pval = float(res["p_vals"][0])
        ci_lo = est - 1.96 * se
        ci_hi = est + 1.96 * se

    se_ok = bool(np.isfinite(se) and se > 0 and np.isfinite(pval))
    gates = make_common_gates(
        n_obs=len(both),
        min_obs=min(spec.sample.min_obs, len(both)),
        n_entities=len(t_cols) + len(c_cols),
        min_entities=2,
        rank_ok=True,
        se_ok=se_ok,
    )

    return EstimationOutput(
        estimator="bilateral",
        status="ok",
        estimate=est,
        std_error=se,
        p_value=pval,
        ci_low=ci_lo,
        ci_high=ci_hi,
        n_obs=len(both) * (len(t_cols) + len(c_cols)),
        n_entities=len(t_cols) + len(c_cols),
        n_periods=len(both),
        gates=tuple(gates),
        details={
            "mode": mode,
            "treated_entities": t_cols,
            "n_comparators": len(c_cols),
            "start_year_obs": int(both.index[0]),
            "end_year_obs": int(both.index[-1]),
            "start_gap": round(float(np.mean(gap_series[:win])), 6),
            "end_gap": round(float(np.mean(gap_series[-win:])), 6),
        },
    )


def run_period_growth(panel: pd.DataFrame, spec: HypothesisSpec) -> EstimationOutput:
    """Between-unit cross-country period-mean regression with HC3 SEs.

    Collapses each country to ONE analytical observation (preventing pseudo-replication
    of country-years in long-run cross-country associations like Friedman's long-run
    money-growth vs inflation or Solow convergence).
    """
    params = spec.design.params
    min_years_per_unit = int(params.get("min_years_per_unit", 8))

    y_col = [v.name for v in spec.variables if v.role == "outcome"][0]
    t_col = [v.name for v in spec.variables if v.role == "treatment"][0]
    controls = [v.name for v in spec.variables if v.role == "control"]
    all_cols = [y_col, t_col] + controls

    counts = panel.groupby("entity_id")["year"].count()
    valid_ents = counts[counts >= min_years_per_unit].index
    sub = panel[panel["entity_id"].isin(valid_ents)]
    means = sub.groupby("entity_id", as_index=False)[all_cols].mean().dropna()

    n_units = len(means)
    n_input_obs = len(sub)
    n_periods = int(sub["year"].nunique()) if len(sub) else 0

    if n_units < max(8, spec.sample.min_entities):
        return EstimationOutput(
            estimator="period_growth",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_units, n_entities=n_units, n_periods=n_periods,
            error=f"Insufficient countries with >={min_years_per_unit} yrs: found {n_units}",
        )

    y = means[y_col].to_numpy(dtype=np.float64)
    X = np.column_stack([means[[t_col] + controls].to_numpy(dtype=np.float64), np.ones(n_units)])
    try:
        res = ols_fit(y, X, clusters=None)  # HC3 robust
    except Exception as exc:
        return EstimationOutput(
            estimator="period_growth",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_units, n_entities=n_units, n_periods=n_periods,
            error=str(exc),
        )

    est = float(res["beta"][0])
    se = float(res["se"][0])
    pval = float(res["p_vals"][0])
    se_ok = bool(np.isfinite(se) and se > 0 and np.isfinite(pval))

    gates = make_common_gates(
        n_obs=n_units,
        min_obs=min(spec.sample.min_obs, max(8, spec.sample.min_entities)),
        n_entities=n_units,
        min_entities=max(8, spec.sample.min_entities),
        rank_ok=(res["rank"] == X.shape[1]),
        se_ok=se_ok,
        cond=res["cond"],
    )

    return EstimationOutput(
        estimator="period_growth",
        status="ok",
        estimate=est,
        std_error=se,
        p_value=pval,
        ci_low=float(res["ci_low"][0]),
        ci_high=float(res["ci_high"][0]),
        n_obs=n_units,
        n_entities=n_units,
        n_periods=n_periods,
        gates=tuple(gates),
        details={
            "input_entity_years": n_input_obs,
            "min_years_per_unit": min_years_per_unit,
            "r2": round(res["r2"], 6),
            "se_type": "HC3",
        },
    )
