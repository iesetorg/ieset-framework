"""Two-Way Fixed Effects (TWFE) Panel Estimator with entity-clustered SEs."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..schema import DiagnosticGate, EstimationOutput, HypothesisSpec
from .base import make_common_gates, ols_fit, two_way_demean


def run_panel_twfe(panel: pd.DataFrame, spec: HypothesisSpec) -> EstimationOutput:
    params = spec.design.params
    entity_fe = bool(params.get("entity_fe", True))
    time_fe = bool(params.get("time_fe", True))
    cluster_by = str(params.get("cluster", "entity"))

    outcomes = [v.name for v in spec.variables if v.role == "outcome"]
    treatments = [v.name for v in spec.variables if v.role == "treatment"]
    controls = [v.name for v in spec.variables if v.role == "control"]
    y_col = outcomes[0]
    t_col = treatments[0]
    x_cols = [t_col] + controls

    n_obs = len(panel)
    n_entities = int(panel["entity_id"].nunique()) if n_obs else 0
    n_periods = int(panel["year"].nunique()) if n_obs else 0

    if n_obs < spec.sample.min_obs or n_entities < max(2, spec.sample.min_entities):
        return EstimationOutput(
            estimator="panel_twfe",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error=f"Insufficient sample: n_obs={n_obs} (min {spec.sample.min_obs}), n_entities={n_entities}",
        )

    # Drop singleton entities when entity_fe is enabled
    df = panel.copy()
    if entity_fe:
        ent_counts = df.groupby("entity_id")["year"].transform("count")
        df = df[ent_counts >= 2].reset_index(drop=True)
    n_obs = len(df)
    n_entities = int(df["entity_id"].nunique()) if n_obs else 0
    n_periods = int(df["year"].nunique()) if n_obs else 0
    if n_obs < spec.sample.min_obs or n_entities < max(2, spec.sample.min_entities):
        return EstimationOutput(
            estimator="panel_twfe",
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error="Insufficient non-singleton panel observations",
        )

    ent_codes = pd.Categorical(df["entity_id"]).codes
    tim_codes = pd.Categorical(df["year"]).codes

    y_raw = df[y_col].to_numpy(dtype=np.float64)
    X_raw = df[x_cols].to_numpy(dtype=np.float64)

    y_dm = two_way_demean(y_raw, ent_codes, tim_codes, entity_fe=entity_fe, time_fe=time_fe)
    X_dm = two_way_demean(X_raw, ent_codes, tim_codes, entity_fe=entity_fe, time_fe=time_fe)

    # Check within-variation of primary treatment regressor
    t_within_sd = float(np.std(X_dm[:, 0]))
    if t_within_sd < 1e-12:
        return EstimationOutput(
            estimator="panel_twfe",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            gates=(
                DiagnosticGate("treatment_within_variation", False, t_within_sd, ">1e-12"),
            ),
            error="Treatment has zero within-variation after fixed-effects absorption",
        )

    dof_absorb = 0
    if entity_fe:
        dof_absorb += n_entities
    if time_fe:
        dof_absorb += n_periods - (1 if entity_fe else 0)
    if not entity_fe and not time_fe:
        dof_absorb += 1

    clusters = ent_codes if cluster_by == "entity" else (tim_codes if cluster_by == "year" else None)

    try:
        res = ols_fit(y_dm, X_dm, clusters=clusters, dof_absorb=dof_absorb)
    except Exception as exc:
        return EstimationOutput(
            estimator="panel_twfe",
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=n_obs, n_entities=n_entities, n_periods=n_periods,
            error=str(exc),
        )

    est = float(res["beta"][0])
    se = float(res["se"][0])
    pval = float(res["p_vals"][0])
    ci_lo = float(res["ci_low"][0])
    ci_hi = float(res["ci_high"][0])
    se_ok = bool(np.isfinite(se) and se > 0 and np.isfinite(pval))

    gates = make_common_gates(
        n_obs=n_obs,
        min_obs=spec.sample.min_obs,
        n_entities=n_entities,
        min_entities=max(2, spec.sample.min_entities),
        rank_ok=(res["rank"] == len(x_cols)),
        se_ok=se_ok,
        cond=res["cond"],
    )
    gates.append(
        DiagnosticGate(
            name="treatment_within_variation",
            passed=t_within_sd > 1e-9,
            value=round(t_within_sd, 6),
            threshold=">1e-9",
        )
    )

    return EstimationOutput(
        estimator="panel_twfe",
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
            "entity_fe": entity_fe,
            "time_fe": time_fe,
            "cluster": cluster_by,
            "within_r2": round(res["r2"], 6),
            "df_t": res["df_t"],
            "t_stat": round(float(res["t_stats"][0]), 4),
            "controls": {
                col: {"beta": round(float(res["beta"][i + 1]), 6), "p": round(float(res["p_vals"][i + 1]), 4)}
                for i, col in enumerate(controls)
            },
        },
    )
