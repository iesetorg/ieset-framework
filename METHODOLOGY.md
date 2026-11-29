# IESET v3 Methodology & Architectural Specification

IESET v3 is a deterministic, compiler-grade empirical testing framework for contested economic policy hypotheses. Every specification, data transform, estimator call, diagnostic gate, evidence tier, and school score is executed mechanically from typed data with zero prose parsing and zero manual overrides.

---

## 1. Canonical DuckDB Data Lake & Content-Addressed Snapshots

All empirical inputs are normalised into one canonical long-format schema inside DuckDB (`ieset/lake.py`):

```text
observations(series_id TEXT, entity_id TEXT, year INTEGER, value DOUBLE)
```

### Ingest & Hygiene Invariants
- **Strict identifier namespace:** Every series is addressed as `<publisher>:<code...>` (e.g., `wdi:NY.GDP.PCAP.KD`, `jst:debtgdp`, `bis:cbpol`, `derived:real_gov_cons_pc`).
- **Ingest-time payload rejection:** Corrupt HTML error responses masquerading as parquet/CSV payloads and World Bank regional/income aggregates (e.g., `WLD`, `HIC`, `EUU`, `OED`) are filtered out at ingest time so panels contain only sovereign ISO-3 economies (`ieset/entities.py`).
- **Immutable content-addressed snapshots:** Each series' sorted `(entity_id, year, value)` vector is SHA256-hashed into `series_catalog`. Freezing a snapshot computes:

  ```text
  snapshot_id = sha256(canonical_json({series_id: data_sha256, ...}))[:16]
  ```

  and writes a tracked manifest to `data/snapshots/snapshot_<snapshot_id>.json`.
- **v3.0.0 pinned snapshot (`e4378ecb8d1b72a2`):** `26` institutional publishers, `2,307` canonical series, `13,555,096` observations spanning `1800–2026`.
- **Declarative pure transforms:** Specs compose only audited pure transforms (`level`, `log`, `log1p`, `diff`, `pct_change`, `yoy_pct`, `lag1`, `lag2`, `lag3`, `lead1`, `rolling3_mean`, `rolling5_mean`, `zscore`) plus optional quantile winsorization. Ad-hoc prose `constructed:` formulas from v1 are completely prohibited.

---

## 2. Strictly Typed Hypothesis DSL (`schema_version: ieset-v3`)

Every hypothesis is defined in YAML under `specs/` and validated strictly by `ieset/schema.py` (`HypothesisSpec`). A valid spec must declare:

- `hypothesis_id`, `topic`, `family_id`, `claim`, `claimed_tier`
- `design`: `{estimator, params}` from the 9 supported estimators
- `sample`: `{entities, start_year, end_year, frequency, min_obs, min_entities, exclude_entities}`
- `variables`: typed list of `{name, role, series_id, transform, winsorize}` where `role ∈ {outcome, treatment, control, instrument}`
- `decision_rule`: `{expected_direction ∈ {"+", "-", "nonzero"}, min_abs_effect, alpha, min_pretrend_p, min_first_stage_f, max_pre_rmspe_ratio}`
- `school_predictions` (optional): explicit `{school_id, expected_verdict, polarity}` bindings derived from the single-source-of-truth doctrine matrix (`ieset/policy_map.py`)

Each spec is hashed canonically via `spec_sha256()`, and every execution is uniquely addressed by:

```text
run_id = sha256(canonical_json({spec_sha256, snapshot_id, engine_version}))[:24]
```

---

## 3. Nine Verified Econometric Estimators & Mechanical Tier Ceilings

Every estimator in `ieset/estimators/` is mathematically tested against known synthetic data-generating processes (DGPs) in `tests/test_engine.py` before being admitted to the corpus.

| Estimator | Method & Inference | Mandatory Diagnostic Gates | Maximum Awardable Tier |
|---|---|---|---|
| `did_staggered` | Callaway–Sant'Anna cohort-time `ATT(g, t)` (avoids forbidden already-treated comparisons) | Joint pre-trend test `p >= min_pretrend_p` (default `0.10`), treated/control support | `causal_identified` |
| `event_study` | Dynamic leads/lags TWFE relative to event time | Joint pre-trend Wald/F-test `p >= min_pretrend_p` (default `0.10`) | `causal_identified` |
| `synth_control` | Simplex-constrained SLSQP donor weights + demeaned synth-DiD; Abadie–Diamond–Hainmueller RMSPE-ratio permutation p-value | Pre-fit RMSPE quality gate (`max_pre_rmspe_ratio`), donor pool adequacy | `causal_identified` / `quasi_experimental` |
| `iv_2sls` | Two-stage least squares with FE and cluster-robust SEs | First-stage cluster-robust `F >= min_first_stage_f` (default `10.0`) | `causal_identified` / `quasi_experimental` (external IV only); **lagged-regressor IV mechanically capped at `associational`** |
| `local_proj` | Jordà horizon-`h` local projections with calendar-aligned panel shifts and clustered or Newey–West HAC SEs | Sample/rank conditioning, finite SE | `quasi_experimental` (with exogenous shock) / `associational` |
| `panel_twfe` | Exact Frisch–Waugh–Lovell alternating projections with entity/year-clustered SEs | SVD rank & conditioning check, minimum cluster count | `associational` |
| `period_growth` | Between-unit cross-country period-mean regression (1 obs per country) with HC3 robust SEs | Rank conditioning, minimum entities | `associational` |
| `bilateral` | Comparative trajectory / natural-experiment differential with HAC SEs | Pre/post window support | `quasi_experimental` / `descriptive` |
| `time_series_break` | Single-entity structural break (level/slope shift) with Newey–West HAC SEs | Pre/post window support | `descriptive` |

---

## 4. Mechanical Diagnostic-Gated Verdict Semantics (`ieset/grader.py`)

IESET v3 eliminates v1's ambiguous `partial` / `weakened` / prose-parsed verdicts in favour of six mutually exclusive machine verdicts:

| Verdict | Meaning | Awarded Tier |
|---|---|---|
| `SUPPORTED` | All diagnostic gates pass, `p < alpha`, `|estimate| >= min_abs_effect`, and sign matches `expected_direction`. | `min(claimed_tier, estimator_ceiling)` |
| `REFUTED` | All diagnostic gates pass, `p < alpha`, `|estimate| >= min_abs_effect`, and sign is strictly **opposite** to `expected_direction`. | `min(claimed_tier, estimator_ceiling)` |
| `NULL` | All diagnostic gates pass, but the estimate is statistically indistinguishable from zero (`p >= alpha`) or below `min_abs_effect`. | `min(claimed_tier, estimator_ceiling)` |
| `INVALID_DESIGN` | One or more mandatory diagnostic gates failed (e.g., pre-trend `p < 0.10`, weak IV `F < 10`, failed synth pre-fit, rank deficiency). Method failure is never scored as a school win or loss. | `rejected` |
| `INSUFFICIENT_DATA` | Required series or sample window lacks minimum observations or entities. | `rejected` |
| `ERROR` | Numerical or runtime failure during estimation. | `rejected` |

---

## 5. Five Hard Scoreboard Invariants (`ieset/policy_map.py`, `ieset/report.py`)

To prevent partisan gaming, denominator artefacts, double-counting, or cherry-picked narrow coverage, the 16-school scoreboard enforces five mechanical gates:

1. **Economics-Only Outcome Gate:** Physical emissions and climate-accounting indicators (`CO2`, `GHG`, renewable generation shares) remain testable in the corpus but are excluded from economic-doctrine school scoring.
2. **Contested-Prediction Gate:** Only policy mechanisms where at least one school predicts `SUPPORTED` and at least one school predicts `REFUTED` (defined in `POLICY_DOCTRINE_MATRIX`, 22 contested mechanisms across 6 economic pillars) enter the scoreboard. Uncontested consensus or accounting-identity facts (`816` specs in v3.0.0) remain in the corpus as calibration checks but award zero partisan points.
3. **Denominator-Free Fiscal Series:** Treatments expressed as ratios to GDP (`X/GDP`, such as government spending/GDP or debt/GDP) are blocked from GDP-outcome scoreboard regressions to prevent mechanical negative bias when GDP enters both sides of the equation. Real per-capita level series (`derived:real_gov_cons_pc`, etc.) are used instead.
4. **1 Question = 1 Family Deduplication:** Multiple robustness checks, sample windows, or estimators testing the same underlying economic mechanism share a `family_id` and collapse to one family outcome per school (`win`, `loss`, `null`, `mixed`, or `invalid`).
5. **Wilson 95% CI Lower-Bound Ranking & Breadth Floor:** Every ranked school must clear the decisive-family and multi-pillar coverage floor across the 6 economic pillars (`growth_trade`, `inst_markets`, `monetary_macro`, `fiscal_debt`, `labour_housing`, `living_standards`), and schools are ordered conservatively by the lower bound of their Wilson 95% confidence interval on directional accuracy (`wins / (wins + losses)`).

---

## 6. Bit-Exact Uncached Reproducibility

`python -m ieset reproduce --workers 4` bypasses the persisted DuckDB `runs` cache, re-executes every specification in `specs/` from the raw canonical `observations` table against the pinned `snapshot_id`, and asserts exact numerical equality (`atol=1e-10`) on every point estimate, standard error, p-value, diagnostic gate, verdict, and awarded tier, writing the machine-readable proof to `runs/reproduction_receipt.json`.

In v3.0.0 (`snapshot_id = e4378ecb8d1b72a2`), uncached re-execution verified **`4,004 / 4,004` exact matches (`0` mismatches)** in under 60 seconds.
