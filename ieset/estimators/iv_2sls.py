"""Two-Stage Least Squares (2SLS / IV) with FE and first-stage F-stat gate."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from ..schema import DiagnosticGate, EstimationOutput, HypothesisSpec
from .base import make_common_gates, ols_fit, two_way_demean


def run_iv_2sls(panel: pd.DataFrame, spec: HypothesisSpec) -> EstimationOutput:
    params = spec.design.params
    entity_fe = bool(params.get("entity_fe", True))
    time_fe = bool(params.get("time_fe", True))

    y_col = [v.name for v in spec.variables if v.role == "outcome"][0]
    t_col = [v.name for v in spec.variables if v.role == "treatment"][0]
    z_cols = [v.name for v in spec.variables if v.role == "instrument"]
    c_cols = [v.name for v in spec.variables if v.role == "control"]

    df = panel.copy()
    if entity_fe:
        cnt = df.groupby("entity_id")["year"].transform("count")
        df = df[cnt >= 2].reset_index(drop=True)

    n_obs = len(df)
    n_entities = int(df["entity_id"].nunique()) if n_obs else 0
    n_periods = int(df["year"].nunique()) if n_obs else 0

    if n_obs < spec.sample.min_obs or n_entities < max(2, spec.sample.min_entities) or not z_cols:
        return EstimationOutput(
            estimator="iv_2sls",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error="Insufficient observations or missing instrument for 2SLS",
        )

    ent_codes = pd.Categorical(df["entity_id"]).codes
    tim_codes = pd.Categorical(df["year"]).codes

    y_raw = df[y_col].to_numpy(dtype=np.float64)
    d_raw = df[t_col].to_numpy(dtype=np.float64)
    Z_excl = df[z_cols].to_numpy(dtype=np.float64)
    C_raw = df[c_cols].to_numpy(dtype=np.float64) if c_cols else np.empty((n_obs, 0))

    y = two_way_demean(y_raw, ent_codes, tim_codes, entity_fe=entity_fe, time_fe=time_fe)
    d = two_way_demean(d_raw, ent_codes, tim_codes, entity_fe=entity_fe, time_fe=time_fe)
    Z_e = two_way_demean(Z_excl, ent_codes, tim_codes, entity_fe=entity_fe, time_fe=time_fe)
    C = two_way_demean(C_raw, ent_codes, tim_codes, entity_fe=entity_fe, time_fe=time_fe) if c_cols else C_raw

    dof_absorb = (
        (n_entities if entity_fe else 0)
        + (n_periods if time_fe else 0)
        - (1 if (entity_fe and time_fe) else 0)
        + (1 if (not entity_fe and not time_fe) else 0)
    )

    # First stage: d = Z_e pi + C gamma + v
    Z_all = np.hstack([Z_e, C]) if c_cols else Z_e
    try:
        fs = ols_fit(d, Z_all, clusters=ent_codes, dof_absorb=dof_absorb)
    except Exception as exc:
        return EstimationOutput(
            estimator="iv_2sls",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error=f"First-stage failure: {exc}",
        )

    q = len(z_cols)
    pi_hat = fs["beta"][:q]
    V_pi = fs["vcov"][:q, :q]
    try:
        first_stage_f = float(pi_hat @ np.linalg.pinv(V_pi) @ pi_hat) / q
    except Exception:
        first_stage_f = 0.0

    # 2SLS projection: X = [d, C], X_hat = P_Z X
    X = np.hstack([d[:, None], C]) if c_cols else d[:, None]
    d_hat = Z_all @ fs["beta"]
    X_hat = np.hstack([d_hat[:, None], C]) if c_cols else d_hat[:, None]

    try:
        XhXh_inv = np.linalg.inv(X_hat.T @ X_hat)
        beta = XhXh_inv @ (X_hat.T @ y)
        # Structural residuals use ACTUAL X, not X_hat!
        resid = y - X @ beta
    except Exception as exc:
        return EstimationOutput(
            estimator="iv_2sls",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error=f"Second-stage failure: {exc}",
        )

    # Entity-clustered sandwich VCOV for 2SLS
    uniq_c, inv_c = np.unique(ent_codes, return_inverse=True)
    G = len(uniq_c)
    k = X.shape[1]
    scores = np.zeros((G, k), dtype=np.float64)
    for j in range(k):
        scores[:, j] = np.bincount(inv_c, weights=X_hat[:, j] * resid, minlength=G)
    meat = scores.T @ scores
    df_resid = max(n_obs - k - dof_absorb, 1)
    scale = (G / max(G - 1.0, 1.0)) * ((n_obs - 1.0) / df_resid)
    vcov = scale * (XhXh_inv @ meat @ XhXh_inv)

    est = float(beta[0])
    se = float(np.sqrt(max(vcov[0, 0], 0.0)))
    df_t = max(G - 1, 1)
    t_stat = est / se if se > 0 else float("nan")
    pval = float(2.0 * stats.t.sf(abs(t_stat), df=df_t)) if np.isfinite(t_stat) else float("nan")
    t_crit = float(stats.t.ppf(0.975, df=df_t))
    ci_lo = est - t_crit * se
    ci_hi = est + t_crit * se

    se_ok = bool(np.isfinite(se) and se > 0 and np.isfinite(pval))
    fs_ok = bool(np.isfinite(first_stage_f) and first_stage_f >= spec.decision_rule.min_first_stage_f)

    gates = make_common_gates(
        n_obs=n_obs,
        min_obs=spec.sample.min_obs,
        n_entities=n_entities,
        min_entities=max(2, spec.sample.min_entities),
        rank_ok=True,
        se_ok=se_ok,
    )
    gates.append(
        DiagnosticGate(
            name="first_stage_strength",
            passed=fs_ok,
            value=round(first_stage_f, 3),
            threshold=f"F>={spec.decision_rule.min_first_stage_f}",
            detail="Cluster-robust first-stage Wald F-statistic",
        )
    )

    return EstimationOutput(
        estimator="iv_2sls",
        status="ok",
        estimate=est,
        std_error=se,
        p_value=pval,
        ci_low=ci_lo,
        ci_high=ci_hi,
        n_obs=n_obs,
        n_entities=n_entities,
        n_periods=n_periods,
        gates=tuple(gates),
        details={
            "first_stage_f": round(first_stage_f, 4),
            "first_stage_r2": round(fs["r2"], 6),
            "n_instruments": q,
            "df_t": df_t,
        },
    )
