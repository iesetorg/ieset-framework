"""Single-Entity Interrupted Time Series / Structural Break Estimator with HAC SEs."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..schema import DiagnosticGate, EstimationOutput, HypothesisSpec
from .base import make_common_gates, ols_fit


def run_time_series_break(panel: pd.DataFrame, spec: HypothesisSpec) -> EstimationOutput:
    """Test pre/post level or slope change for a single country around a structural break year.

    design.params:
      - break_year: int (required)
      - mode: "level_shift" | "slope_change" (default "level_shift")
      - include_trend: bool (default True)
      - hac_lags: int (default 3)
    """
    params = spec.design.params
    if "break_year" not in params:
        return EstimationOutput(
            estimator="time_series_break",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=len(panel), n_entities=int(panel["entity_id"].nunique()) if len(panel) else 0,
            n_periods=int(panel["year"].nunique()) if len(panel) else 0,
            error="time_series_break requires params.break_year",
        )

    break_year = int(params["break_year"])
    mode = str(params.get("mode", "level_shift"))
    include_trend = bool(params.get("include_trend", True))
    hac_lags = int(params.get("hac_lags", 3))

    y_col = [v.name for v in spec.variables if v.role == "outcome"][0]
    controls = [v.name for v in spec.variables if v.role == "control"]

    # Collapse to single annual time series (if single entity, identity)
    ts = panel.groupby("year", as_index=False)[[y_col] + controls].mean().sort_values("year")
    n_obs = len(ts)
    n_pre = int((ts["year"] < break_year).sum())
    n_post = int((ts["year"] >= break_year).sum())

    if n_obs < max(8, spec.sample.min_obs) or n_pre < 4 or n_post < 3:
        return EstimationOutput(
            estimator="time_series_break",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=int(panel["entity_id"].nunique()) if len(panel) else 0,
            n_periods=n_obs,
            error=f"Insufficient pre/post observations around {break_year}: pre={n_pre}, post={n_post}",
        )

    yr = ts["year"].to_numpy(dtype=np.float64)
    post = (yr >= break_year).astype(np.float64)
    rel = yr - break_year
    y = ts[y_col].to_numpy(dtype=np.float64)

    cols: list[np.ndarray] = []
    if mode == "slope_change":
        cols.append(post * rel)  # primary coefficient: post-break slope change
        cols.append(post)
        cols.append(rel)
    else:
        cols.append(post)        # primary coefficient: post-break mean/level shift
        if include_trend:
            cols.append(rel)
    if controls:
        cols.append(ts[controls].to_numpy(dtype=np.float64))
    cols.append(np.ones(n_obs, dtype=np.float64))
    X = np.column_stack(cols)

    try:
        res = ols_fit(y, X, hac_lags=min(hac_lags, max(1, n_obs // 4)))
    except Exception as exc:
        return EstimationOutput(
            estimator="time_series_break",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=int(panel["entity_id"].nunique()) if len(panel) else 0,
            n_periods=n_obs,
            error=str(exc),
        )

    est = float(res["beta"][0])
    se = float(res["se"][0])
    pval = float(res["p_vals"][0])
    se_ok = bool(np.isfinite(se) and se > 0 and np.isfinite(pval))

    gates = make_common_gates(
        n_obs=n_obs,
        min_obs=min(spec.sample.min_obs, 8),
        n_entities=int(panel["entity_id"].nunique()) if len(panel) else 1,
        min_entities=1,
        rank_ok=(res["rank"] == X.shape[1]),
        se_ok=se_ok,
        cond=res["cond"],
    )
    gates.append(
        DiagnosticGate("balanced_break_window", n_pre >= 4 and n_post >= 3, f"{n_pre}/{n_post}", "pre>=4,post>=3")
    )

    return EstimationOutput(
        estimator="time_series_break",
        status="ok",
        estimate=est,
        std_error=se,
        p_value=pval,
        ci_low=float(res["ci_low"][0]),
        ci_high=float(res["ci_high"][0]),
        n_obs=n_obs,
        n_entities=int(panel["entity_id"].nunique()) if len(panel) else 1,
        n_periods=n_obs,
        gates=tuple(gates),
        details={
            "break_year": break_year,
            "mode": mode,
            "n_pre": n_pre,
            "n_post": n_post,
            "pre_mean": round(float(y[yr < break_year].mean()), 6),
            "post_mean": round(float(y[yr >= break_year].mean()), 6),
            "r2": round(res["r2"], 6),
            "hac_lags": hac_lags,
        },
    )
