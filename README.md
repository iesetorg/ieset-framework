# IESET v3 — Empirical Study of Economic Thought

**A deterministic, compiler-grade empirical framework for contested economic policy hypotheses.**

Public platform: **[framework.ieset.org](https://framework.ieset.org)** · Repository: **[iesetorg/ieset-framework](https://github.com/iesetorg/ieset-framework)**

> [!IMPORTANT]
> **Legacy v1 & v2 Retirement Notice:** On 2026-11-29, IESET retired the legacy v1/v2 per-study prose-spec architecture and upgraded `main` (append-only) to **IESET v3.0.0**. The complete frozen legacy tree (1,112 commits through 2026-10-11) remains permanently accessible on branch [`archive/v1-v2`](https://github.com/iesetorg/ieset-framework/tree/archive/v1-v2) and tags [`v2-legacy-final`](https://github.com/iesetorg/ieset-framework/releases/tag/v2-legacy-final) and `v1.2.0-public`. See **[MIGRATION.md](MIGRATION.md)** and **[CHANGELOG.md](CHANGELOG.md)** for the full explanation of what changed and why.

---

## Verified v3.0.0 Corpus Snapshot

Every figure below is exported directly from pinned DuckDB runs (`runs/corpus_report.md`, `runs/reproduction_receipt.json`, and `web/public/api/v3/summary.json`) with zero manual overrides:

| Dimension | Verified Value |
|---|---|
| **Engine Version** | `3.0.0` |
| **Pinned Data Snapshot** | `e4378ecb8d1b72a2` (`26` publishers · `2,307` canonical series · `13,555,096` observations · `1800–2026`) |
| **Executed Hypotheses** | `4,004` typed specs across `13` economic topics (`3,828` / `95.6%` cleared all diagnostic gates) |
| **Uncached Reproduction** | **`4,004 / 4,004` (100% exact match**, `0` mismatches, `atol=1e-10`) |
| **Verdict Breakdown** | `1,413` `SUPPORTED` (35.3%) · `162` `REFUTED` (4.0%) · `2,253` `NULL` (56.3%) · `148` `INVALID_DESIGN` (3.7%) · `27` `INSUFFICIENT_DATA` (0.7%) · `1` `ERROR` |
| **Evidence Tiers** | `23` `causal_identified` · `78` `quasi_experimental` · `3,674` `associational` · `53` `descriptive` · `176` `rejected` |
| **Multi-Estimator Cross-Check** | `206` families tested across ≥2 estimators (`125` sign-consistent vs `20` sign-conflicting = `86.2%` agreement) |
| **Scoreboard Gate** | `16` ranked schools · `357` contested policy-regime specs (`816` uncontested consensus specs withheld) |

---

## Core Architecture

IESET v3 is a clean-slate redesign built to scale to thousands of auditable, bit-exact reproducible empirical tests without v1's prose-parsing heuristics or v2's per-study manual scripts and quarantine overhead.

1. **Canonical DuckDB Data Lake (`ieset/lake.py`)**
   - Normalises every institutional publisher into one strict schema: `(series_id, entity_id, year, value)`.
   - Rejects corrupt/HTML payloads and WDI regional aggregates at ingest time.
   - Freezes immutable, content-addressed **Snapshots** (`snapshot_id = sha256(catalog_hashes)[:16]`), recorded in `data/snapshots/`.
   - Declarative pure transforms (`level`, `log`, `log1p`, `diff`, `pct_change`, `yoy_pct`, `lag1..3`, `lead1`, `rolling3/5_mean`, `zscore`) with zero ad-hoc `constructed:` text heuristics.

2. **Typed Declarative Hypothesis DSL (`ieset/schema.py`)**
   - Strict schema (`schema_version: ieset-v3`) with zero English prose parsing.
   - Explicit `design`, `sample`, `variables`, `decision_rule`, and optional `school_predictions`.

3. **Nine Verified Econometric Estimators (`ieset/estimators/`)**
   - `panel_twfe`: Two-way fixed effects (Frisch–Waugh–Lovell alternating projections) with entity/year-clustered SEs and SVD rank/conditioning checks.
   - `event_study`: Dynamic leads/lags TWFE gated by a joint pre-trend Wald/F-test (`p >= 0.10`).
   - `did_staggered`: Callaway–Sant'Anna cohort-time `ATT(g, t)` with pre-treatment parallel-trends gate.
   - `synth_control`: Simplex-constrained SLSQP synthetic control + demeaned synth-DiD with pre-fit RMSPE ratio gate and in-space placebo permutation p-value.
   - `local_proj`: Jordà Local Projections at horizon `h` with clustered or Newey–West HAC SEs.
   - `iv_2sls`: Two-stage least squares with FE and cluster-robust first-stage `F >= 10` weak-instrument gate (lagged-regressor IVs mechanically capped at `associational`).
   - `bilateral`: Comparative trajectory / natural-experiment estimator with HAC SEs.
   - `period_growth`: Between-unit cross-country period-mean regression with HC3 SEs (1 obs per country).
   - `time_series_break`: Single-entity structural break (level/slope shift) with Newey–West HAC SEs.
   - Every estimator is mathematically verified against synthetic data-generating processes (`tests/test_engine.py`).

4. **Mechanical Diagnostic-Gated Grader (`ieset/grader.py`)**
   - Separates method invalidity (`INVALID_DESIGN`) from substantive refutation (`REFUTED`) and statistical/practical null (`NULL`).
   - Enforces mechanical evidence-tier ceilings per estimator (`causal_identified`, `quasi_experimental`, `associational`, `descriptive`, `rejected`).

5. **Five Hard Scoreboard Invariants (`ieset/policy_map.py`, `ieset/report.py`)**
   - **Economics-only outcome gate:** Physical emissions / climate-accounting metrics are excluded from economic school rankings.
   - **Contested-prediction gate:** Only mechanisms where ≥1 school predicts `SUPPORTED` and ≥1 school predicts `REFUTED` enter the scoreboard.
   - **Denominator-free fiscal series:** `X/GDP` ratio treatments are blocked from GDP-outcome regressions on the scoreboard to eliminate cyclical denominator bias.
   - **1 question = 1 family deduplication:** Robustness variants of the same mechanism collapse to one family vote per school.
   - **Wilson 95% CI lower-bound ranking & breadth floor:** Schools are ranked conservatively by Wilson 95% CI lower bound across 6 economic pillars.

6. **Content-Addressed Runner & Bit-Exact Reproducer (`ieset/runner.py`)**
   - `run_id = sha256(spec_sha256 + snapshot_id + engine_version)[:24]`.
   - Parallel batch execution backed by DuckDB run ledger.
   - `python -m ieset reproduce` re-runs the entire corpus uncached and verifies exact numerical equality (`atol=1e-10`) against recorded verdicts and series hashes.

See **[METHODOLOGY.md](METHODOLOGY.md)** for full mathematical and architectural specifications.

---

## Repository Layout

```text
ieset/                      Python v3 econometric engine, DuckDB lake, grader, runner, exporter, CLI
  estimators/               Nine verified estimators (panel_twfe, event_study, did_staggered, synth_control, ...)
specs/                      16 strictly typed v3 YAML hypothesis suites (4,004 specifications)
data/
  schools.yaml              Canonical metadata, proponents, key texts, and steelmans for all 16 schools
  snapshots/                Immutable SHA256-hashed data-lake snapshot manifests
runs/
  corpus_report.md          Human-readable corpus evaluation report & school scoreboard
  corpus_report.json        Machine-readable corpus report
  reproduction_receipt.json Signed-off uncached 4,004/4,004 numerical verification receipt
scripts/
  verify_release_artifacts.py  CI gate checking schema validity, receipt match, and JSON API alignment
  check_public_opsec.py     CI gate blocking local paths, secrets, and non-institutional git metadata
tests/
  test_engine.py            Synthetic-DGP mathematical verification & end-to-end reproducibility suite
web/                        Next.js 15 static-export public platform (https://framework.ieset.org)
  public/api/v3/            Deterministic JSON API exported directly from DuckDB runs
  root-redirect-worker.mjs  Cloudflare Worker redirecting ieset.org -> framework.ieset.org
wrangler.toml               Cloudflare Workers Static Assets config (./web/out)
wrangler.redirect.toml      Cloudflare root-domain redirect config
```

> **Note on `data/lake.duckdb`:** The local binary DuckDB database (~380 MB) exceeds GitHub's 100 MB file limit and is gitignored. All schema validation, synthetic-DGP unit tests, release verification, OPSEC checks, and Next.js web builds run directly from this repository without it. To rebuild the local lake from archived legacy publisher vintages, pass `--legacy-root /path/to/ieset-legacy` to `python -m ieset ingest`.

---

## Quickstart

```bash
# Install IESET v3 package and dependencies (Python >= 3.11)
pip install -e .

# Run synthetic-DGP mathematical verification & reproducibility tests
python -m unittest discover -s tests -v

# Strictly validate all 4,004 v3 YAML hypothesis specifications
python -m ieset validate

# Verify release artifact consistency and OPSEC hygiene
python scripts/verify_release_artifacts.py
python scripts/check_public_opsec.py
```

### Full Local Corpus Execution (requires populated `data/lake.duckdb`)

```bash
# 1. Ingest & normalise archived publisher vintages into DuckDB lake + freeze snapshot
python -m ieset ingest --legacy-root /path/to/ieset-legacy
python -m ieset derive

# 2. Execute full 4,004-hypothesis corpus in parallel
python -m ieset run --workers 4

# 3. Reproduce entire corpus uncached and emit verification receipt (atol=1e-10)
python -m ieset reproduce --workers 4

# 4. Regenerate Markdown + JSON corpus report and static site JSON exports
python -m ieset report
python -m ieset export-site --out web/public/api/v3
```

---

## Public Web Platform (`web/` + `wrangler.toml`)

The public Next.js 15 static-export site (`https://framework.ieset.org`) reads exclusively from the deterministic JSON exports under `web/public/api/v3/` (zero hardcoded figures):

- `/` — Executive overview, live corpus KPIs, Wilson 95% CI scoreboard preview, estimator & topic breakdown.
- `/scoreboard/` — Interactive 16-school scoreboard (`All Contested` vs `Causal/QE Only`, sortable, 6-pillar heatmap).
- `/schools/[id]/` — Pre-rendered per-school audit pages (steelman, proponents, key texts, and every Win/Loss/Null/Invalid family with click-to-inspect replication modal).
- `/quiz/` — Interactive Beliefs Stress-Test mapped directly to verified causal/econometric verdicts.
- `/hypotheses/` — Instant multi-facet search & filter explorer over all 4,004 hypotheses with slide-over Replication Inspector.
- `/policy-matrix/` — Single-source-of-truth 22-mechanism × 16-school doctrine matrix wired to live empirical verdicts.
- `/data/` — Canonical DuckDB lake publisher summary, searchable 2,307-series registry, and verified `4,004/4,004` reproduction receipt.
- `/methodology/` — Architectural invariants, estimators, and CLI reproduction guide.

### Build & Deploy (Cloudflare Workers Static Assets)

```bash
cd web && npm install && npm run build
cd .. && npx wrangler deploy
```

---

## Governance, Documentation & Licensing

- **[METHODOLOGY.md](METHODOLOGY.md)** — Complete econometric engine, diagnostic gate, and scoreboard specification.
- **[MIGRATION.md](MIGRATION.md)** — Why v1 & v2 were retired, what changed in v3.0.0, and how to access `archive/v1-v2`.
- **[CHANGELOG.md](CHANGELOG.md)** — Release history from `v1.0.0` through `v3.0.0`.
- **[DISCLOSURE.md](DISCLOSURE.md)** — Institutional transparency commitments and material update log.
- **[PROVENANCE_HISTORY.md](PROVENANCE_HISTORY.md)** — Repository history, privacy migration, and content-addressed provenance.
- **[PUBLICATION_POLICY.md](PUBLICATION_POLICY.md)** — Institutional authorship, required CI gates, and change-control rules.
- **[CONTRIBUTING.md](CONTRIBUTING.md)** — How to challenge specifications, estimators, doctrine mappings, or data series.
- **[SECURITY.md](SECURITY.md)** — Responsible reporting for accidental exposure of credentials or private material (`info@ieset.org`).

### Dual Licensing & Citation

- **Code** (`ieset/`, `scripts/`, `tests/`, `web/`, build configs): **Apache-2.0** — see [LICENSE](LICENSE).
- **Spec library, research artifacts & documentation** (`specs/`, `data/schools.yaml`, `data/snapshots/`, `runs/`, `web/public/api/v3/`, `*.md`): **CC-BY-4.0** — see [LICENSE-DATA](LICENSE-DATA).
- Machine-readable citation metadata: [CITATION.cff](CITATION.cff).
