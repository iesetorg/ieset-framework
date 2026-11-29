"""Estimator registry and dispatch."""
from __future__ import annotations

from typing import Callable
import pandas as pd

from ..schema import EstimationOutput, HypothesisSpec
from .bilateral import run_bilateral, run_period_growth
from .did_staggered import run_did_staggered
from .event_study import run_event_study
from .iv_2sls import run_iv_2sls
from .local_proj import run_local_proj
from .panel_twfe import run_panel_twfe
from .synth_control import run_synth_control
from .time_series import run_time_series_break

EstimatorFn = Callable[[pd.DataFrame, HypothesisSpec], EstimationOutput]

ESTIMATOR_REGISTRY: dict[str, EstimatorFn] = {
    "panel_twfe": run_panel_twfe,
    "event_study": run_event_study,
    "did_staggered": run_did_staggered,
    "synth_control": run_synth_control,
    "local_proj": run_local_proj,
    "iv_2sls": run_iv_2sls,
    "bilateral": run_bilateral,
    "period_growth": run_period_growth,
    "time_series_break": run_time_series_break,
}

# Maximum evidence tier mechanically achievable by each estimator design
ESTIMATOR_MAX_TIER: dict[str, str] = {
    "iv_2sls": "causal_identified",
    "did_staggered": "causal_identified",
    "synth_control": "quasi_experimental",
    "event_study": "quasi_experimental",
    "local_proj": "associational",
    "panel_twfe": "associational",
    "period_growth": "associational",
    "time_series_break": "descriptive",
    "bilateral": "descriptive",
}

TIER_RANK: dict[str, int] = {
    "rejected": 0,
    "descriptive": 1,
    "associational": 2,
    "quasi_experimental": 3,
    "causal_identified": 4,
}


def dispatch_estimator(panel: pd.DataFrame, spec: HypothesisSpec) -> EstimationOutput:
    fn = ESTIMATOR_REGISTRY.get(spec.design.estimator)
    if fn is None:
        return EstimationOutput(
            estimator=spec.design.estimator,
            status="estimation_error",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=len(panel), n_entities=0, n_periods=0,
            error=f"Unknown estimator: {spec.design.estimator}",
        )
    return fn(panel, spec)
