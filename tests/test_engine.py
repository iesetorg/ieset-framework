"""Mathematical & end-to-end verification tests for IESET v3.

Tests every estimator on synthetic Data Generating Processes (DGPs) with known
ground-truth parameters, verifying BOTH unbiased recovery AND diagnostic gate
rejection when identifying assumptions are violated.
"""
from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from ieset.estimators import dispatch_estimator
from ieset.grader import grade_estimation
from ieset.lake import DataLake
from ieset.runner import reproduce_and_verify, run_batch
from ieset.schema import DecisionRule, DesignSpec, HypothesisSpec, SampleSpec, VariableSpec


def _make_spec(
    hid: str,
    estimator: str,
    variables: list[VariableSpec],
    *,
    claimed_tier: str = "associational",
    params: dict | None = None,
    expected_direction: str = "+",
    min_abs_effect: float = 0.0,
    alpha: float = 0.05,
    start_year: int = 1990,
    end_year: int = 2020,
    entities: tuple[str, ...] = ("GLOBAL",),
    min_obs: int = 20,
    min_entities: int = 2,
    min_pretrend_p: float = 0.10,
    min_first_stage_f: float = 10.0,
    max_pre_rmspe_ratio: float | None = None,
) -> HypothesisSpec:
    return HypothesisSpec(
        schema_version="ieset-v3",
        hypothesis_id=hid,
        topic="test",
        family_id=hid,
        claim=f"Synthetic test {hid}",
        claimed_tier=claimed_tier,
        design=DesignSpec(estimator=estimator, params=params or {}),
        sample=SampleSpec(
            entities=entities,
            start_year=start_year,
            end_year=end_year,
            min_obs=min_obs,
            min_entities=min_entities,
        ),
        variables=tuple(variables),
        decision_rule=DecisionRule(
            expected_direction=expected_direction,
            min_abs_effect=min_abs_effect,
            alpha=alpha,
            min_pretrend_p=min_pretrend_p,
            min_first_stage_f=min_first_stage_f,
            max_pre_rmspe_ratio=max_pre_rmspe_ratio,
        ),
    )


class TestEstimatorsSyntheticDGP(unittest.TestCase):
    def test_panel_twfe_recovers_true_beta_and_caps_tier(self) -> None:
        rng = np.random.default_rng(42)
        ents = [f"E{i:02d}" for i in range(40)]
        years = list(range(1990, 2020))
        ent_fe = {e: rng.normal(0, 3.0) for e in ents}
        yr_fe = {y: rng.normal(0, 1.5) for y in years}
        rows = []
        for e in ents:
            for y in years:
                x = rng.normal(0, 1.0) + 0.5 * ent_fe[e]
                c = rng.normal(0, 1.0)
                out = ent_fe[e] + yr_fe[y] + 2.5 * x - 1.0 * c + rng.normal(0, 0.5)
                rows.append({"entity_id": e, "year": y, "y": out, "x": x, "c": c})
        panel = pd.DataFrame(rows)
        spec = _make_spec(
            "twfe_true",
            "panel_twfe",
            [
                VariableSpec("y", "outcome", "sim:y"),
                VariableSpec("x", "treatment", "sim:x"),
                VariableSpec("c", "control", "sim:c"),
            ],
            claimed_tier="causal_identified",  # must be capped to associational!
            expected_direction="+",
        )
        out = dispatch_estimator(panel, spec)
        self.assertEqual(out.status, "ok")
        self.assertAlmostEqual(out.estimate, 2.5, delta=0.12)
        verdict, tier, _ = grade_estimation(spec, out)
        self.assertEqual(verdict, "SUPPORTED")
        self.assertEqual(tier, "associational")

    def test_event_study_passes_clean_and_rejects_pretrend_violation(self) -> None:
        rng = np.random.default_rng(123)
        ents = [f"C{i:02d}" for i in range(30)]
        treated = {f"C{i:02d}": 2005 for i in range(8)}
        years = list(range(1995, 2016))

        def _build(pretrend_slope: float) -> pd.DataFrame:
            rows = []
            for i, e in enumerate(ents):
                fe = i * 0.2
                for y in years:
                    eff = 3.0 if (e in treated and y >= 2005) else 0.0
                    drift = pretrend_slope * (y - 2004) if (e in treated and y < 2005) else 0.0
                    rows.append({
                        "entity_id": e,
                        "year": y,
                        "y": fe + 0.1 * (y - 1995) + eff + drift + rng.normal(0, 0.4),
                    })
            return pd.DataFrame(rows)

        spec = _make_spec(
            "es_test",
            "event_study",
            [VariableSpec("y", "outcome", "sim:y")],
            claimed_tier="quasi_experimental",
            params={"events": treated, "pre_window": 4, "post_window": 5},
            expected_direction="+",
        )

        clean_out = dispatch_estimator(_build(0.0), spec)
        v_clean, tier_clean, _ = grade_estimation(spec, clean_out)
        self.assertEqual(v_clean, "SUPPORTED")
        self.assertEqual(tier_clean, "quasi_experimental")
        self.assertAlmostEqual(clean_out.estimate, 3.0, delta=0.35)

        bad_out = dispatch_estimator(_build(1.2), spec)
        v_bad, tier_bad, reason = grade_estimation(spec, bad_out)
        self.assertEqual(v_bad, "INVALID_DESIGN")
        self.assertEqual(tier_bad, "rejected")
        self.assertIn("pretrend_parallel", reason)

    def test_did_staggered_recovers_heterogeneous_cohorts(self) -> None:
        rng = np.random.default_rng(7)
        ents = [f"S{i:02d}" for i in range(40)]
        cohorts = {f"S{i:02d}": 2002 for i in range(8)}
        cohorts.update({f"S{i:02d}": 2008 for i in range(8, 16)})
        years = list(range(1996, 2016))
        rows = []
        for i, e in enumerate(ents):
            for y in years:
                g = cohorts.get(e)
                eff = 2.0 if (g is not None and y >= g) else 0.0
                rows.append({
                    "entity_id": e,
                    "year": y,
                    "y": 0.3 * i + 0.2 * (y - 1996) + eff + rng.normal(0, 0.4),
                })
        spec = _make_spec(
            "cs_did",
            "did_staggered",
            [VariableSpec("y", "outcome", "sim:y")],
            claimed_tier="causal_identified",
            params={"cohorts": cohorts, "max_horizon": 5, "pre_periods": 3},
            expected_direction="+",
        )
        out = dispatch_estimator(pd.DataFrame(rows), spec)
        v, tier, _ = grade_estimation(spec, out)
        self.assertEqual(v, "SUPPORTED")
        self.assertEqual(tier, "causal_identified")
        self.assertAlmostEqual(out.estimate, 2.0, delta=0.25)

    def test_synth_control_recovers_gap_and_placebo_p(self) -> None:
        rng = np.random.default_rng(99)
        years = list(range(1990, 2015))
        n_t = len(years)
        f1 = np.linspace(0, 5, n_t) + rng.normal(0, 0.15, n_t)
        f2 = np.sin(np.linspace(0, 4, n_t)) * 1.5
        rows = []
        donors = [f"D{i:02d}" for i in range(12)]
        # Donors span convex hull of factors
        donor_series = {}
        for i, d in enumerate(donors):
            a = (i % 4) / 3.0
            b = ((i // 4) % 3) / 2.0
            s = 10.0 + a * f1 + b * f2 + rng.normal(0, 0.03, n_t)
            donor_series[d] = s
            for y, val in zip(years, s):
                rows.append({"entity_id": d, "year": y, "y": val})
        # Treated is exact convex combo of D01 & D06 + post-2005 shock of -2.5
        t_series = 0.5 * donor_series["D01"] + 0.5 * donor_series["D06"]
        for idx, y in enumerate(years):
            shock = -2.5 if y >= 2005 else 0.0
            rows.append({"entity_id": "TRT", "year": y, "y": t_series[idx] + shock})

        spec = _make_spec(
            "sc_test",
            "synth_control",
            [VariableSpec("y", "outcome", "sim:y")],
            claimed_tier="quasi_experimental",
            params={"treated_entity": "TRT", "event_year": 2005, "max_pre_rmspe_ratio": 0.25},
            expected_direction="-",
            alpha=0.10,
        )
        out = dispatch_estimator(pd.DataFrame(rows), spec)
        v, tier, _ = grade_estimation(spec, out)
        self.assertEqual(v, "SUPPORTED")
        self.assertEqual(tier, "quasi_experimental")
        self.assertAlmostEqual(out.estimate, -2.5, delta=0.15)

    def test_iv_2sls_passes_strong_iv_and_rejects_weak_iv(self) -> None:
        rng = np.random.default_rng(11)
        ents = [f"I{i:02d}" for i in range(35)]
        years = list(range(1995, 2020))

        def _make_panel(first_stage_strength: float) -> pd.DataFrame:
            rows = []
            for i, e in enumerate(ents):
                for y in years:
                    u = rng.normal(0, 1.0)
                    z = rng.normal(0, 1.0)
                    d = first_stage_strength * z + 0.8 * u + rng.normal(0, 0.5)
                    y_val = 0.2 * i + 1.8 * d + 1.2 * u + rng.normal(0, 0.5)
                    rows.append({"entity_id": e, "year": y, "y": y_val, "d": d, "z": z})
            return pd.DataFrame(rows)

        spec = _make_spec(
            "iv_test",
            "iv_2sls",
            [
                VariableSpec("y", "outcome", "sim:y"),
                VariableSpec("d", "treatment", "sim:d"),
                VariableSpec("z", "instrument", "sim:z"),
            ],
            claimed_tier="causal_identified",
            expected_direction="+",
        )
        strong = dispatch_estimator(_make_panel(1.2), spec)
        v_s, tier_s, _ = grade_estimation(spec, strong)
        self.assertEqual(v_s, "SUPPORTED")
        self.assertEqual(tier_s, "causal_identified")
        self.assertAlmostEqual(strong.estimate, 1.8, delta=0.2)

        weak = dispatch_estimator(_make_panel(0.01), spec)
        v_w, tier_w, reason = grade_estimation(spec, weak)
        self.assertEqual(v_w, "INVALID_DESIGN")
        self.assertEqual(tier_w, "rejected")
        self.assertIn("first_stage_strength", reason)

    def test_local_proj_bilateral_period_growth_and_time_series(self) -> None:
        rng = np.random.default_rng(55)
        # Local projection with 2-year delayed effect
        rows = []
        for i in range(25):
            e = f"L{i:02d}"
            shocks = rng.normal(0, 1.0, 30)
            y = np.zeros(30)
            for t in range(30):
                y[t] = (y[t - 1] if t > 0 else 0.0) + (1.5 * shocks[t - 2] if t >= 2 else 0.0) + rng.normal(0, 0.3)
                rows.append({"entity_id": e, "year": 1990 + t, "y": y[t], "x": shocks[t]})
        lp_spec = _make_spec(
            "lp_test",
            "local_proj",
            [VariableSpec("y", "outcome", "sim:y"), VariableSpec("x", "treatment", "sim:x")],
            params={"horizon": 2, "cumulative": True, "lags": 1},
            expected_direction="+",
        )
        lp_out = dispatch_estimator(pd.DataFrame(rows), lp_spec)
        self.assertEqual(grade_estimation(lp_spec, lp_out)[0], "SUPPORTED")
        self.assertAlmostEqual(lp_out.estimate, 1.5, delta=0.25)

        # Period growth cross-section
        pg_rows = []
        for i in range(40):
            x_mean = rng.normal(0, 2.0)
            for y in range(2000, 2015):
                pg_rows.append({
                    "entity_id": f"P{i:02d}",
                    "year": y,
                    "x": x_mean + rng.normal(0, 0.2),
                    "y": -1.2 * x_mean + rng.normal(0, 0.5),
                })
        pg_spec = _make_spec(
            "pg_test",
            "period_growth",
            [VariableSpec("y", "outcome", "sim:y"), VariableSpec("x", "treatment", "sim:x")],
            params={"min_years_per_unit": 10},
            expected_direction="-",
            start_year=2000,
            end_year=2014,
        )
        pg_out = dispatch_estimator(pd.DataFrame(pg_rows), pg_spec)
        self.assertEqual(grade_estimation(pg_spec, pg_out)[0], "SUPPORTED")
        self.assertAlmostEqual(pg_out.estimate, -1.2, delta=0.2)

        # Time-series break
        ts_rows = [
            {"entity_id": "USA", "year": y, "y": (5.0 if y >= 2005 else 1.0) + rng.normal(0, 0.2)}
            for y in range(1990, 2020)
        ]
        ts_spec = _make_spec(
            "ts_test",
            "time_series_break",
            [VariableSpec("y", "outcome", "sim:y")],
            claimed_tier="descriptive",
            params={"break_year": 2005, "include_trend": False},
            expected_direction="+",
            entities=("USA",),
            min_entities=1,
        )
        ts_out = dispatch_estimator(pd.DataFrame(ts_rows), ts_spec)
        self.assertEqual(grade_estimation(ts_spec, ts_out)[0], "SUPPORTED")
        self.assertAlmostEqual(ts_out.estimate, 4.0, delta=0.35)


class TestEndToEndReproducibility(unittest.TestCase):
    def test_lake_snapshot_run_and_exact_reproduce(self) -> None:
        rng = np.random.default_rng(2026)
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "lake.duckdb"
            with DataLake(db) as lake:
                ents = ["USA", "GBR", "DEU", "FRA", "JPN", "CAN", "AUS", "SWE", "NOR", "CHE", "NLD", "BEL"]
                x_rows, y_rows = [], []
                for e in ents:
                    fe = rng.normal(0, 1.0)
                    for yr in range(1995, 2021):
                        xv = rng.normal(0, 1.0)
                        yv = fe + 1.5 * xv + rng.normal(0, 0.3)
                        x_rows.append({"entity_id": e, "year": yr, "value": xv})
                        y_rows.append({"entity_id": e, "year": yr, "value": yv})
                lake.upsert_series("sim:x", "sim", "x", pd.DataFrame(x_rows))
                lake.upsert_series("sim:y", "sim", "y", pd.DataFrame(y_rows))
                snap = lake.create_snapshot(Path(tmp) / "snapshots")

                specs = [
                    _make_spec(
                        f"e2e_h{i}",
                        "panel_twfe",
                        [VariableSpec("y", "outcome", "sim:y"), VariableSpec("x", "treatment", "sim:x")],
                        start_year=1995,
                        end_year=2020,
                        expected_direction="+",
                    )
                    for i in range(5)
                ]
                res = run_batch(lake, specs, snapshot_id=snap["snapshot_id"], workers=1)
                self.assertEqual(len(res), 5)
                self.assertTrue(all(r["verdict"] == "SUPPORTED" for r in res))

                receipt = reproduce_and_verify(lake, specs, snapshot_id=snap["snapshot_id"], workers=1)
                self.assertTrue(receipt["exact_match"])
                self.assertEqual(receipt["matched"], 5)


if __name__ == "__main__":
    unittest.main()
