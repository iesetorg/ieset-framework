"""Pure deterministic verdict grader with strict validity-gate separation.

Verdict semantics (zero prose parsing):
  - INSUFFICIENT_DATA : required series missing or sample below min_obs/min_entities
  - ERROR             : numerical / specification execution failure
  - INVALID_DESIGN    : estimation ran, but >=1 diagnostic gate failed (e.g. failed
                        pre-trend parallel test, weak IV F<10, poor synth pre-fit,
                        rank deficiency, unestimable SE). Never punishes a school.
  - SUPPORTED         : all gates pass, p < alpha, |est| >= min_abs_effect, sign matches
  - REFUTED           : all gates pass, p < alpha, |est| >= min_abs_effect, sign opposite
  - NULL              : all gates pass, but not statistically significant at alpha OR
                        below practical magnitude threshold min_abs_effect.
"""
from __future__ import annotations

import math

from .estimators import ESTIMATOR_MAX_TIER, TIER_RANK
from .schema import EstimationOutput, HypothesisSpec


def grade_estimation(spec: HypothesisSpec, out: EstimationOutput) -> tuple[str, str, str]:
    """Return (verdict, awarded_tier, verdict_reason)."""
    if out.status == "insufficient_data":
        return "INSUFFICIENT_DATA", "rejected", out.error or "Insufficient data"
    if out.status != "ok":
        return "ERROR", "rejected", out.error or "Estimation error"

    failed_gates = [g for g in out.gates if not g.passed]
    if failed_gates:
        names = ", ".join(f"{g.name}({g.value} vs {g.threshold})" for g in failed_gates)
        return "INVALID_DESIGN", "rejected", f"Failed diagnostic gates: {names}"

    est = out.estimate
    pval = out.p_value
    if est is None or pval is None or not (math.isfinite(est) and math.isfinite(pval)):
        return "INVALID_DESIGN", "rejected", "Non-finite estimate or p-value"

    # Cap awarded tier by the estimator's maximum identification capability
    max_tier = ESTIMATOR_MAX_TIER.get(spec.design.estimator, "descriptive")
    # Econometric hygiene invariant: lagged-regressor IVs violate exclusion via serial
    # correlation and are mechanically capped at 'associational'. Only genuine external
    # instruments (e.g. JST Trilemma IV, SF Fed monetary surprises) earn causal/QE credit.
    if spec.design.estimator == "iv_2sls":
        insts = [v for v in spec.variables if v.role == "instrument"]
        if any(v.transform.startswith("lag") for v in insts):
            max_tier = "associational"
    awarded_tier = (
        spec.claimed_tier
        if TIER_RANK[spec.claimed_tier] <= TIER_RANK[max_tier]
        else max_tier
    )

    rule = spec.decision_rule
    sig = pval < rule.alpha
    practical = abs(est) >= rule.min_abs_effect
    est_str = f"est={est:+.5g}, se={out.std_error:.4g}, p={pval:.4g}" if out.std_error else f"est={est:+.5g}, p={pval:.4g}"

    if not sig:
        return "NULL", awarded_tier, f"Not significant at alpha={rule.alpha} ({est_str})"
    if not practical:
        return (
            "NULL",
            awarded_tier,
            f"Below practical threshold |est|>={rule.min_abs_effect} ({est_str})",
        )

    if rule.expected_direction == "nonzero":
        return "SUPPORTED", awarded_tier, f"Significant nonzero effect ({est_str})"
    if rule.expected_direction == "+":
        if est > 0:
            return "SUPPORTED", awarded_tier, f"Positive effect confirmed ({est_str})"
        return "REFUTED", awarded_tier, f"Significant opposite (negative) effect ({est_str})"
    if rule.expected_direction == "-":
        if est < 0:
            return "SUPPORTED", awarded_tier, f"Negative effect confirmed ({est_str})"
        return "REFUTED", awarded_tier, f"Significant opposite (positive) effect ({est_str})"

    return "ERROR", "rejected", f"Unsupported direction {rule.expected_direction!r}"
