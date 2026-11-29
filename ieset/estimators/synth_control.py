"""Simplex-constrained Synthetic Control & Demeaned Synth-DiD with RMSPE-ratio placebo inference."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from ..schema import DiagnosticGate, EstimationOutput, HypothesisSpec
from .base import make_common_gates


def _solve_simplex_weights(X: np.ndarray, y: np.ndarray, reg_l2: float = 1e-4) -> np.ndarray:
    """Solve min_w ||y - X w||^2 + reg_l2 * ||w||^2  s.t.  w >= 0, sum(w) = 1."""
    k = X.shape[1]
    w0 = np.full(k, 1.0 / k, dtype=np.float64)
    # Standardize scale for numerical conditioning
    scale = float(np.std(y))
    if scale < 1e-12:
        scale = 1.0
    Xs = X / scale
    ys = y / scale

    def obj(w: np.ndarray) -> float:
        r = ys - Xs @ w
        return float(np.dot(r, r) + reg_l2 * np.dot(w, w))

    def grad(w: np.ndarray) -> np.ndarray:
        r = ys - Xs @ w
        return -2.0 * (Xs.T @ r) + 2.0 * reg_l2 * w

    res = minimize(
        obj,
        w0,
        jac=grad,
        method="SLSQP",
        bounds=[(0.0, 1.0)] * k,
        constraints=[{"type": "eq", "fun": lambda w: float(np.sum(w) - 1.0)}],
        options={"ftol": 1e-12, "maxiter": 500},
    )
    w = np.clip(res.x, 0.0, 1.0)
    s = float(w.sum())
    return w / s if s > 0 else w0


def run_synth_control(panel: pd.DataFrame, spec: HypothesisSpec) -> EstimationOutput:
    """Estimate treatment gap via simplex-constrained synthetic control.

    Required design.params:
      - treated_entity: str (ISO3)
      - event_year: int
      - demean: bool (default False; True = intercept-shifted synthetic DiD)
      - reg_l2: float (default 1e-4, small ridge penalty for unique weights)
      - min_pre_years: int (default 5)
      - min_post_years: int (default 3)
      - max_pre_rmspe_ratio: float (default 0.35 — pre_rmspe / pre_sd ceiling)
    """
    params = spec.design.params
    treated = str(params.get("treated_entity", "")).upper()
    if not treated or "event_year" not in params:
        return EstimationOutput(
            estimator="synth_control",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=len(panel), n_entities=int(panel["entity_id"].nunique()) if len(panel) else 0,
            n_periods=int(panel["year"].nunique()) if len(panel) else 0,
            error="synth_control requires explicit params.treated_entity and params.event_year",
        )

    event_year = int(params["event_year"])
    demean = bool(params.get("demean", False))
    reg_l2 = float(params.get("reg_l2", 1e-4))
    min_pre = int(params.get("min_pre_years", 5))
    min_post = int(params.get("min_post_years", 3))
    max_ratio = (
        spec.decision_rule.max_pre_rmspe_ratio
        if spec.decision_rule.max_pre_rmspe_ratio is not None
        else float(params.get("max_pre_rmspe_ratio", 0.35))
    )

    y_col = [v.name for v in spec.variables if v.role == "outcome"][0]
    wide = panel.pivot_table(index="year", columns="entity_id", values=y_col, aggfunc="mean").sort_index()
    n_obs = int(wide.notna().sum().sum())
    n_entities = int(wide.shape[1])
    n_periods = int(wide.shape[0])

    if treated not in wide.columns:
        return EstimationOutput(
            estimator="synth_control",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error=f"Treated entity {treated} missing from panel",
        )

    pre = wide[wide.index < event_year]
    post = wide[wide.index >= event_year]
    pre_t = pre[treated].dropna()
    post_t = post[treated].dropna()

    if len(pre_t) < min_pre or len(post_t) < min_post:
        return EstimationOutput(
            estimator="synth_control",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error=f"Insufficient pre/post years for {treated}: pre={len(pre_t)}, post={len(post_t)}",
        )

    # Donors must have complete observations over treated unit's pre & post years
    req_years = pre_t.index.union(post_t.index)
    donor_cols = [
        c for c in wide.columns
        if c != treated and wide.loc[req_years, c].notna().all()
    ]
    if len(donor_cols) < 4:
        return EstimationOutput(
            estimator="synth_control",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error=f"Need >=4 complete donors for placebo inference, found {len(donor_cols)}",
        )

    Y_pre = wide.loc[pre_t.index, treated].to_numpy(dtype=np.float64)
    X_pre = wide.loc[pre_t.index, donor_cols].to_numpy(dtype=np.float64)
    Y_post = wide.loc[post_t.index, treated].to_numpy(dtype=np.float64)
    X_post = wide.loc[post_t.index, donor_cols].to_numpy(dtype=np.float64)

    def _fit_unit(y_pr: np.ndarray, X_pr: np.ndarray, y_po: np.ndarray, X_po: np.ndarray) -> tuple[np.ndarray, float, float, float, float]:
        if demean:
            y_shift = float(np.mean(y_pr))
            X_shift = np.mean(X_pr, axis=0)
            w = _solve_simplex_weights(X_pr - X_shift, y_pr - y_shift, reg_l2=reg_l2)
            pre_gap = (y_pr - y_shift) - (X_pr - X_shift) @ w
            post_gap = (y_po - y_shift) - (X_po - X_shift) @ w
        else:
            w = _solve_simplex_weights(X_pr, y_pr, reg_l2=reg_l2)
            pre_gap = y_pr - X_pr @ w
            post_gap = y_po - X_po @ w
        pre_rmspe = float(np.sqrt(np.mean(pre_gap ** 2)))
        post_rmspe = float(np.sqrt(np.mean(post_gap ** 2)))
        mean_gap = float(np.mean(post_gap))
        rmspe_ratio = post_rmspe / max(pre_rmspe, 1e-9)
        return w, mean_gap, pre_rmspe, post_rmspe, rmspe_ratio

    w, mean_gap, pre_rmspe, post_rmspe, rmspe_ratio = _fit_unit(Y_pre, X_pre, Y_post, X_post)
    pre_sd = float(np.std(Y_pre, ddof=1)) if len(Y_pre) > 1 else 0.0
    fit_ratio = pre_rmspe / pre_sd if pre_sd > 1e-12 else float("inf")

    # In-space placebo distribution (Abadie, Diamond & Hainmueller 2010 RMSPE-ratio test)
    placebo_gaps: list[float] = []
    placebo_ratios: list[float] = []
    for idx, d in enumerate(donor_cols):
        other_idx = [j for j in range(len(donor_cols)) if j != idx]
        _, p_gap, p_pre, _, p_ratio = _fit_unit(
            X_pre[:, idx], X_pre[:, other_idx], X_post[:, idx], X_post[:, other_idx]
        )
        # Filter extreme ill-fitting placebos (>5x treated pre_rmspe) per ADH (2010)
        if pre_rmspe > 0 and p_pre <= 5.0 * pre_rmspe:
            placebo_gaps.append(p_gap)
            placebo_ratios.append(p_ratio)

    if len(placebo_ratios) < 3:
        # Use all placebos if filtering was too tight
        placebo_gaps = []
        placebo_ratios = []
        for idx in range(len(donor_cols)):
            other_idx = [j for j in range(len(donor_cols)) if j != idx]
            _, p_gap, _, _, p_ratio = _fit_unit(
                X_pre[:, idx], X_pre[:, other_idx], X_post[:, idx], X_post[:, other_idx]
            )
            placebo_gaps.append(p_gap)
            placebo_ratios.append(p_ratio)

    # Exact permutation p-value based on post/pre RMSPE ratio
    p_perm = (1.0 + sum(1 for r in placebo_ratios if r >= rmspe_ratio)) / (1.0 + len(placebo_ratios))
    placebo_sd = float(np.std(placebo_gaps, ddof=1)) if len(placebo_gaps) > 1 else None
    ci_lo = mean_gap - 1.96 * placebo_sd if placebo_sd is not None else None
    ci_hi = mean_gap + 1.96 * placebo_sd if placebo_sd is not None else None

    top_weights = {
        d: round(float(wt), 4)
        for d, wt in sorted(zip(donor_cols, w), key=lambda kv: kv[1], reverse=True)
        if wt >= 0.01
    }

    pre_fit_ok = bool(np.isfinite(fit_ratio) and fit_ratio <= max_ratio)
    gates = make_common_gates(
        n_obs=len(req_years) * (1 + len(donor_cols)),
        min_obs=spec.sample.min_obs,
        n_entities=1 + len(donor_cols),
        min_entities=max(5, spec.sample.min_entities),
        rank_ok=True,
        se_ok=bool(placebo_sd is not None and np.isfinite(p_perm)),
    )
    gates.append(
        DiagnosticGate(
            name="pre_fit_quality",
            passed=pre_fit_ok,
            value=round(fit_ratio, 4) if np.isfinite(fit_ratio) else "inf",
            threshold=f"<={max_ratio}",
            detail=f"pre_rmspe={pre_rmspe:.4g}, pre_sd={pre_sd:.4g}",
        )
    )
    gates.append(
        DiagnosticGate(
            name="placebo_pool_size",
            passed=len(placebo_ratios) >= 4,
            value=len(placebo_ratios),
            threshold=">=4",
        )
    )

    return EstimationOutput(
        estimator="synth_control",
        status="ok",
        estimate=mean_gap,
        std_error=placebo_sd,
        p_value=float(p_perm),
        ci_low=ci_lo,
        ci_high=ci_hi,
        n_obs=len(req_years) * (1 + len(donor_cols)),
        n_entities=1 + len(donor_cols),
        n_periods=len(req_years),
        gates=tuple(gates),
        details={
            "treated_entity": treated,
            "event_year": event_year,
            "demean": demean,
            "n_donors": len(donor_cols),
            "n_pre_years": len(pre_t),
            "n_post_years": len(post_t),
            "pre_rmspe": round(pre_rmspe, 6),
            "post_rmspe": round(post_rmspe, 6),
            "rmspe_ratio": round(rmspe_ratio, 4),
            "pre_fit_ratio": round(fit_ratio, 4) if np.isfinite(fit_ratio) else None,
            "top_weights": top_weights,
        },
    )
