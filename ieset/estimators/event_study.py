"""Dynamic Event-Study Estimator with explicit joint pre-trend Wald test gate."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from ..schema import DiagnosticGate, EstimationOutput, HypothesisSpec
from .base import make_common_gates, ols_fit, two_way_demean


def run_event_study(panel: pd.DataFrame, spec: HypothesisSpec) -> EstimationOutput:
    """Estimate dynamic event-time leads/lags around explicit treated-unit event years.

    Required design.params:
      - events: dict[iso3, event_year] (e.g. {"POL": 1990, "EST": 1992, ...})
        OR treated_entities: list[iso3] + event_year: int
      - pre_window: int (default 4, leads -pre_window .. -2; -1 is reference omitted period)
      - post_window: int (default 6, lags 0 .. post_window)
      - bin_endpoints: bool (default True)
    """
    params = spec.design.params
    events: dict[str, int] = {}
    if "events" in params and isinstance(params["events"], dict):
        events = {str(k).upper(): int(v) for k, v in params["events"].items()}
    elif "treated_entities" in params and "event_year" in params:
        yr = int(params["event_year"])
        events = {str(e).upper(): yr for e in params["treated_entities"]}
    else:
        return EstimationOutput(
            estimator="event_study",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=len(panel), n_entities=int(panel["entity_id"].nunique()) if len(panel) else 0,
            n_periods=int(panel["year"].nunique()) if len(panel) else 0,
            error="event_study requires explicit params.events or params.treated_entities + event_year",
        )

    pre_win = int(params.get("pre_window", 4))
    post_win = int(params.get("post_window", 6))
    bin_end = bool(params.get("bin_endpoints", True))

    y_col = [v.name for v in spec.variables if v.role == "outcome"][0]
    controls = [v.name for v in spec.variables if v.role == "control"]

    df = panel.copy()
    ent_counts = df.groupby("entity_id")["year"].transform("count")
    df = df[ent_counts >= 3].reset_index(drop=True)

    n_obs = len(df)
    n_entities = int(df["entity_id"].nunique()) if n_obs else 0
    n_periods = int(df["year"].nunique()) if n_obs else 0
    treated_present = sorted(set(df["entity_id"]).intersection(events.keys()))

    if n_obs < spec.sample.min_obs or len(treated_present) < 1 or n_entities < max(3, spec.sample.min_entities):
        return EstimationOutput(
            estimator="event_study",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error=f"Insufficient event-study panel: treated_present={len(treated_present)}, n_entities={n_entities}",
        )

    # Build event-time dummy matrix (omitting k = -1)
    rel_k = df.apply(
        lambda r: int(r["year"]) - events[r["entity_id"]] if r["entity_id"] in events else None,
        axis=1,
    )
    pre_ks = list(range(-pre_win, -1))
    post_ks = list(range(0, post_win + 1))
    all_ks = pre_ks + post_ks

    dummy_cols: list[np.ndarray] = []
    kept_ks: list[int] = []
    for k in all_ks:
        if bin_end and k == -pre_win:
            col = ((rel_k.notna()) & (rel_k <= -pre_win)).to_numpy(dtype=np.float64)
        elif bin_end and k == post_win:
            col = ((rel_k.notna()) & (rel_k >= post_win)).to_numpy(dtype=np.float64)
        else:
            col = (rel_k == k).to_numpy(dtype=np.float64)
        if col.sum() >= 1:
            dummy_cols.append(col)
            kept_ks.append(k)

    kept_pre_idx = [i for i, k in enumerate(kept_ks) if k < -1]
    kept_post_idx = [i for i, k in enumerate(kept_ks) if k >= 0]
    if not kept_post_idx:
        return EstimationOutput(
            estimator="event_study",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error="No post-event observations found for treated units",
        )

    X_parts = [np.column_stack(dummy_cols)]
    if controls:
        X_parts.append(df[controls].to_numpy(dtype=np.float64))
    X_raw = np.hstack(X_parts)
    y_raw = df[y_col].to_numpy(dtype=np.float64)

    ent_codes = pd.Categorical(df["entity_id"]).codes
    tim_codes = pd.Categorical(df["year"]).codes

    y_dm = two_way_demean(y_raw, ent_codes, tim_codes, entity_fe=True, time_fe=True)
    X_dm = two_way_demean(X_raw, ent_codes, tim_codes, entity_fe=True, time_fe=True)

    # Drop any zero-variance event columns after FE absorption
    keep_mask = np.std(X_dm, axis=0) > 1e-10
    if not np.any(keep_mask[: len(kept_ks)]):
        return EstimationOutput(
            estimator="event_study",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error="All event-time indicators collinear with fixed effects",
        )

    active_idx = np.where(keep_mask)[0].tolist()
    X_dm = X_dm[:, active_idx]
    active_map = {orig_i: new_i for new_i, orig_i in enumerate(active_idx)}
    post_new_idx = [active_map[i] for i in kept_post_idx if i in active_map]
    pre_new_idx = [active_map[i] for i in kept_pre_idx if i in active_map]

    if not post_new_idx:
        return EstimationOutput(
            estimator="event_study",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error="Post-event indicators collinear with fixed effects",
        )

    dof_absorb = n_entities + n_periods - 1
    try:
        res = ols_fit(y_dm, X_dm, clusters=ent_codes, dof_absorb=dof_absorb)
    except Exception as exc:
        return EstimationOutput(
            estimator="event_study",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error=str(exc),
        )

    # Average post-treatment effect: w' beta where w puts 1/len(post) on post leads
    w = np.zeros(X_dm.shape[1], dtype=np.float64)
    w[post_new_idx] = 1.0 / len(post_new_idx)
    att = float(w @ res["beta"])
    att_var = float(w @ res["vcov"] @ w)
    att_se = float(np.sqrt(max(att_var, 0.0)))
    df_t = max(res["df_t"], 1)
    att_t = att / att_se if att_se > 0 else float("nan")
    att_p = float(2.0 * stats.t.sf(abs(att_t), df=df_t)) if np.isfinite(att_t) else float("nan")
    t_crit = float(stats.t.ppf(0.975, df=df_t))
    ci_lo = att - t_crit * att_se
    ci_hi = att + t_crit * att_se

    # Joint pre-trend Wald test: H0: beta_pre = 0
    pretrend_p: float | None = None
    pretrend_ok = False
    if pre_new_idx:
        b_pre = res["beta"][pre_new_idx]
        V_pre = res["vcov"][np.ix_(pre_new_idx, pre_new_idx)]
        try:
            wald = float(b_pre @ np.linalg.pinv(V_pre) @ b_pre)
            q = len(pre_new_idx)
            f_stat = wald / q
            pretrend_p = float(stats.f.sf(max(f_stat, 0.0), q, df_t))
            pretrend_ok = bool(np.isfinite(pretrend_p) and pretrend_p >= spec.decision_rule.min_pretrend_p)
        except Exception:
            pretrend_p = None
            pretrend_ok = False

    se_ok = bool(np.isfinite(att_se) and att_se > 0 and np.isfinite(att_p))
    gates = make_common_gates(
        n_obs=n_obs,
        min_obs=spec.sample.min_obs,
        n_entities=n_entities,
        min_entities=max(3, spec.sample.min_entities),
        rank_ok=(res["rank"] == X_dm.shape[1]),
        se_ok=se_ok,
        cond=res["cond"],
    )
    gates.append(
        DiagnosticGate(
            name="pretrend_parallel",
            passed=pretrend_ok,
            value=round(pretrend_p, 4) if pretrend_p is not None else None,
            threshold=f"p>={spec.decision_rule.min_pretrend_p}",
            detail=f"Joint F-test across {len(pre_new_idx)} pre-treatment leads",
        )
    )

    event_profile = {}
    for orig_i, k in enumerate(kept_ks):
        if orig_i in active_map:
            ni = active_map[orig_i]
            event_profile[str(k)] = {
                "beta": round(float(res["beta"][ni]), 6),
                "se": round(float(res["se"][ni]), 6),
                "p": round(float(res["p_vals"][ni]), 4),
            }

    return EstimationOutput(
        estimator="event_study",
        status="ok",
        estimate=att,
        std_error=att_se,
        p_value=att_p,
        ci_low=ci_lo,
        ci_high=ci_hi,
        n_obs=n_obs,
        n_entities=n_entities,
        n_periods=n_periods,
        gates=tuple(gates),
        details={
            "treated_entities": treated_present,
            "n_treated": len(treated_present),
            "pretrend_p": round(pretrend_p, 4) if pretrend_p is not None else None,
            "event_profile": event_profile,
        },
    )
