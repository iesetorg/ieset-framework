"""Jordà Local Projections (LP) Estimator for dynamic impulse responses."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..schema import DiagnosticGate, EstimationOutput, HypothesisSpec
from .base import make_common_gates, ols_fit, two_way_demean


def run_local_proj(panel: pd.DataFrame, spec: HypothesisSpec) -> EstimationOutput:
    """Estimate cumulative or level impulse response y_{i,t+h} - y_{i,t-1} on shock x_{i,t}.

    design.params:
      - horizon: int (primary horizon h >= 0, default 3)
      - max_horizon: int (optional IR path 0..max_horizon, default max(horizon, 5))
      - cumulative: bool (default True: lhs = y_{t+h} - y_{t-1}; False: lhs = y_{t+h})
      - lags: int (number of lagged outcome & shock controls, default 2)
      - entity_fe: bool (default True)
      - time_fe: bool (default True)
    """
    params = spec.design.params
    h_primary = int(params.get("horizon", 3))
    max_h = max(h_primary, int(params.get("max_horizon", h_primary)))
    cumulative = bool(params.get("cumulative", True))
    n_lags = int(params.get("lags", 2))
    entity_fe = bool(params.get("entity_fe", True))
    time_fe = bool(params.get("time_fe", True))

    y_col = [v.name for v in spec.variables if v.role == "outcome"][0]
    t_col = [v.name for v in spec.variables if v.role == "treatment"][0]
    controls = [v.name for v in spec.variables if v.role == "control"]

    df = panel.sort_values(["entity_id", "year"], kind="mergesort").copy()

    # Build strict calendar-aligned lags/leads per entity (vectorized; works for 1 or N entities)
    def _shift_exact_col(frame: pd.DataFrame, col: str, k: int) -> np.ndarray:
        shifted_yr = frame.groupby("entity_id")["year"].shift(k)
        shifted_val = frame.groupby("entity_id")[col].shift(k)
        return np.where((frame["year"] - shifted_yr) == k, shifted_val, np.nan)

    lag_cols: list[str] = []
    for L in range(1, n_lags + 1):
        yc = f"_y_lag{L}"
        tc = f"_t_lag{L}"
        df[yc] = _shift_exact_col(df, y_col, L)
        df[tc] = _shift_exact_col(df, t_col, L)
        lag_cols.extend([yc, tc])

    if cumulative:
        df["_y_base"] = _shift_exact_col(df, y_col, 1)

    def _fit_horizon(h: int) -> dict | None:
        sub = df.copy()
        if h == 0:
            sub["_y_h"] = sub[y_col]
        else:
            sub["_y_h"] = _shift_exact_col(sub, y_col, -h)
        if cumulative:
            sub["_lhs"] = sub["_y_h"] - sub["_y_base"]
        else:
            sub["_lhs"] = sub["_y_h"]

        x_cols = [t_col] + controls + lag_cols
        sub = sub.dropna(subset=["_lhs"] + x_cols).reset_index(drop=True)
        n_ent = int(sub["entity_id"].nunique())
        n_per = int(sub["year"].nunique())
        if len(sub) < max(12, spec.sample.min_obs):
            return None

        use_efe = entity_fe and n_ent >= 2
        use_tfe = time_fe and n_ent >= 2 and n_per >= 2
        if use_efe:
            cnt = sub.groupby("entity_id")["year"].transform("count")
            sub = sub[cnt >= 2].reset_index(drop=True)
            n_ent = int(sub["entity_id"].nunique())
            n_per = int(sub["year"].nunique())
            if len(sub) < max(10, spec.sample.min_obs) or n_ent < 2:
                return None

        ent_codes = pd.Categorical(sub["entity_id"]).codes
        tim_codes = pd.Categorical(sub["year"]).codes
        y_raw = sub["_lhs"].to_numpy(dtype=np.float64)
        X_raw = sub[x_cols].to_numpy(dtype=np.float64)

        if use_efe or use_tfe:
            y_dm = two_way_demean(y_raw, ent_codes, tim_codes, entity_fe=use_efe, time_fe=use_tfe)
            X_dm = two_way_demean(X_raw, ent_codes, tim_codes, entity_fe=use_efe, time_fe=use_tfe)
            dof_absorb = (n_ent if use_efe else 0) + (n_per if use_tfe else 0) - (1 if (use_efe and use_tfe) else 0)
            res = ols_fit(y_dm, X_dm, clusters=ent_codes, dof_absorb=dof_absorb)
        else:
            X_int = np.column_stack([X_raw, np.ones(len(sub))])
            res = ols_fit(y_raw, X_int, hac_lags=max(h + 1, 2))

        return {
            "beta": float(res["beta"][0]),
            "se": float(res["se"][0]),
            "p": float(res["p_vals"][0]),
            "ci_low": float(res["ci_low"][0]),
            "ci_high": float(res["ci_high"][0]),
            "n_obs": len(sub),
            "n_entities": n_ent,
            "n_periods": n_per,
            "rank": res["rank"],
            "k": X_raw.shape[1] + (0 if (use_efe or use_tfe) else 1),
            "cond": res["cond"],
            "r2": res["r2"],
        }

    irf: dict[str, dict] = {}
    primary = None
    for h in range(0, max_h + 1):
        try:
            fh = _fit_horizon(h)
        except Exception:
            fh = None
        if fh is not None:
            irf[str(h)] = {
                "beta": round(fh["beta"], 6),
                "se": round(fh["se"], 6),
                "p": round(fh["p"], 4),
                "n_obs": fh["n_obs"],
            }
            if h == h_primary:
                primary = fh

    if primary is None:
        return EstimationOutput(
            estimator="local_proj",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=len(panel), n_entities=int(panel["entity_id"].nunique()) if len(panel) else 0,
            n_periods=int(panel["year"].nunique()) if len(panel) else 0,
            error=f"Local projection could not be estimated at horizon h={h_primary}",
        )

    se_ok = bool(np.isfinite(primary["se"]) and primary["se"] > 0 and np.isfinite(primary["p"]))
    gates = make_common_gates(
        n_obs=primary["n_obs"],
        min_obs=spec.sample.min_obs,
        n_entities=primary["n_entities"],
        min_entities=spec.sample.min_entities,
        rank_ok=(primary["rank"] == primary["k"]),
        se_ok=se_ok,
        cond=primary["cond"],
    )
    gates.append(
        DiagnosticGate("horizon_estimated", True, h_primary, f"h={h_primary}")
    )

    return EstimationOutput(
        estimator="local_proj",
        status="ok",
        estimate=primary["beta"],
        std_error=primary["se"],
        p_value=primary["p"],
        ci_low=primary["ci_low"],
        ci_high=primary["ci_high"],
        n_obs=primary["n_obs"],
        n_entities=primary["n_entities"],
        n_periods=primary["n_periods"],
        gates=tuple(gates),
        details={
            "primary_horizon": h_primary,
            "cumulative": cumulative,
            "lags": n_lags,
            "irf": irf,
            "r2": round(primary["r2"], 6),
        },
    )
