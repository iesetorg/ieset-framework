# Retirement of IESET v1 & v2 — Migration Guide to v3.0.0

On **2026-11-29**, IESET retired the legacy v1 and v2 codebase and upgraded `main` (append-only) to **IESET v3.0.0**.

This document explains **why** v1 and v2 were retired, **what changed** architecturally and empirically, **how legacy paths map to v3**, and **how to inspect the frozen v1/v2 archive**.

---

## 1. Where the Retired Versions Live

Nothing from v1 or v2 was destroyed or force-erased from public history:

| Artifact | Location | Status |
|---|---|---|
| **Final legacy v1/v2 tree** (1,112 commits, last updated 2026-10-11, commit `43454e00`) | Branch [`archive/v1-v2`](https://github.com/iesetorg/ieset-framework/tree/archive/v1-v2) & tag [`v2-legacy-final`](https://github.com/iesetorg/ieset-framework/releases/tag/v2-legacy-final) | Frozen (read-only archive) |
| **v1.2 public privacy-migrated baseline** (2026-07-18, commit `4ffd7934`) | Tag `v1.2.0-public` | Frozen (read-only archive) |
| **Pre-migration staging repository** (Jun 2026) | Made private & archived | Retired (superseded by `iesetorg/ieset-framework`) |
| **Legacy `codex/*` feature branches** (4 merged/superseded branches from Oct 2026) | Deleted from remote | Retired |
| **Active production framework & web platform** | Branch `main`, tag `v3.0.0`, live at `https://framework.ieset.org` | Active |

To inspect the retired v1/v2 repository locally at any time:

```bash
git fetch origin --tags
git checkout v2-legacy-final   # or: git checkout archive/v1-v2
```

---

## 2. Why v1 and v2 Were Retired

Both earlier generations proved the core vision of empirical, falsifiable testing of economic doctrines — and surfaced structural failure modes that could not be fixed incrementally without a compiler-grade redesign.

### Structural Failure Modes in v1 (Launch through `v1.2.0-public`)
- **Prose-parsing heuristics:** Falsification rules and thresholds were written in English prose (`rule: "Not supported if (a) ... OR (b) ..."`) and parsed heuristically. As documented in the legacy `HYPOTHESIS_FRAMEWORK_AUDIT.md`, compound AND-chained rules caused systematic asymmetry (error class E1) and produced `1,189` ambiguous `partial` verdicts.
- **Ad-hoc per-study replication scripts:** Each of the `2,623` run directories contained its own generated `replication.py` script with inconsistent variable construction (`constructed:` strings), unit handling, and standard error estimators.
- **Unchecked identification & data defects:** The 2026-09-03 adversarial audit uncovered sentinel values scored as `MET`, unit-mismatched thresholds, byte-identical series cited as independent sources, and unlogged verdict flips.
- **Scoreboard & polarity noise:** Claim polarities (`aligned` vs `inverted`) required manual row-by-row auditing across `17` position files, and ratio treatments (`X/GDP`) could introduce cyclical denominator bias into GDP regressions.

### Structural Bottlenecks in v2 (Aug–Oct 2026 Hardening Cycle, `v2-legacy-final`)
- **Per-study audit bureaucracy without a unified engine:** v2 layered audit scripts, evidence-tier ledgers, quarantine lists, and pre-registration index checks on top of the v1 per-study file tree. By `v2-legacy-final` (`engine/public_corpus_census.json`, `schema_version: 2`):
  - Out of `2,670` registered specs, **`1,741` (65.2%) were excluded into `archive_records`**, leaving only `929` public-visible results (`48` featured, `881` calibration).
  - Exclusions included `1,320` `legacy_same_commit` registrations, `270` `estimator_floor_failed` (`155` effectively zero, `127` primary estimator failed, `60` rank deficiency), `203` `replication_missing`, `107` `verdict_missing`, `36` `integrity_detector_flagged`, `32` `external_integrity_quarantine`, and `12` `audit_quarantined_pending_v2`.
- **Fragile, unscalable file layout:** Tracking thousands of individual YAML specs, per-run scripts, and intermediate audit JSONs made full-corpus re-execution slow and brittle.

---

## 3. Architectural Comparison: v1 → v2 → v3.0.0

| Dimension | IESET v1 (`v1.0`–`v1.2`) | IESET v2 (`v2-legacy-final`) | IESET v3 (`v3.0.0`) |
|---|---|---|---|
| **Hypothesis Spec Format** | Per-file YAML with English prose falsification rules | Same YAML tree + manual quarantine & polarity overrides | Strictly typed `schema_version: ieset-v3` YAML suites (`specs/01_*.yaml`–`16_*.yaml`), **zero prose parsing** |
| **Data Substrate** | Per-publisher parquet vintages + ad-hoc `constructed:` scripts | Same parquet vintages + rights/integrity flags | **Canonical DuckDB lake** `(series_id, entity_id, year, value)` with ingest-time HTML/aggregate rejection & SHA256-pinned immutable snapshots (`e4378ecb8d1b72a2`) |
| **Econometric Engine** | 2,600+ per-run standalone `replication.py` scripts | Same scripts + post-hoc estimator-floor audit detector | **9 unified, synthetic-DGP-verified estimators** (`panel_twfe`, `event_study`, `did_staggered`, `synth_control`, `local_proj`, `iv_2sls`, `bilateral`, `period_growth`, `time_series_break`) |
| **Validity Gating** | Often AND-joined inside prose falsification rules | Post-hoc audit exclusions (`270` floor failures, `36` detector flags) | **Mechanical pre-verdict diagnostic gates** separating `INVALID_DESIGN` from `REFUTED` and `NULL`, with automatic evidence-tier ceilings |
| **Verdict Taxonomy** | 10 overlapping strings (`supported`, `partial`, `weakened`, `refuted_or_weak`, `missing`, ...) | Same 10 strings + 13 exclusion reason buckets | **6 crisp machine verdicts:** `SUPPORTED`, `REFUTED`, `NULL`, `INVALID_DESIGN`, `INSUFFICIENT_DATA`, `ERROR` |
| **Scoreboard Integrity** | Hand-mapped `positions/*.yaml` claims; manual polarity audit | Gated public visibility + quarantine flags | **5 hard invariants:** economics-only outcomes, contested-only mechanisms (`POLICY_DOCTRINE_MATRIX`), denominator-free fiscal series, 1-question = 1-family deduplication, Wilson 95% CI lower-bound ranking |
| **Corpus Scale & Validity** | ~411 initial verdicts -> ~2,623 mixed runs | `2,670` specs (`929` public-visible, `1,741` archived/excluded) | **`4,004` executed specs (`3,828` / `95.6%` valid graded)** across 13 topics |
| **Reproducibility** | Per-study script re-runs; no single full-corpus verification receipt | Audit-script checks on checked-in artifacts | **Content-addressed `run_id` + full uncached verification (`4,004/4,004` exact match, `atol=1e-10`, ~56s)** |
| **Web Platform** | Static Next.js reading scattered YAML/MD run folders | Same + complex exclusion/quarantine banners | **Next.js 15 static export** wired exclusively to deterministic `web/public/api/v3/*.json` exports + interactive Beliefs Stress-Test (`/quiz/`) |

---

## 4. Directory & Artifact Mapping (v1/v2 → v3.0.0)

| Legacy v1/v2 Path (`archive/v1-v2`) | IESET v3.0.0 Equivalent (`main`) | Notes |
|---|---|---|
| `hypotheses/<topic>/<id>.yaml` | `specs/01_*.yaml` … `specs/16_*.yaml` | Migrated legacy v1 hypotheses live in `specs/08_migrated_legacy_v1.yaml` and `specs/15_migrated_legacy_v1_expanded.yaml` (preserving relative `provenance.source_yaml` references to `archive/v1-v2`). |
| `engine/runs/<id>/replication.py` & `result_card.md` | `ieset/estimators/*.py`, `ieset/runner.py`, `web/public/api/v3/hypotheses_by_topic/*.json` | Unified verified engine replaces per-study scripts. |
| `engine/public_corpus_census.json` & `engine/evidence_tier_audit.json` | `runs/corpus_report.{md,json}`, `runs/reproduction_receipt.json`, `web/public/api/v3/summary.json` | Single deterministic report & receipt generated directly from DuckDB. |
| `positions/*.yaml` | `data/schools.yaml` + `ieset/policy_map.py` | School steelmans, proponents, and key texts are preserved in `data/schools.yaml`; contested mechanism predictions are centralized in `POLICY_DOCTRINE_MATRIX`. |
| `data/fetchers/` & `data/manifests/` | `ieset/lake.py` & `data/snapshots/snapshot_*.json` | Immutable SHA256 snapshot manifests replace scattered fetch manifests. |
| `policies/`, `movements/`, `axes.yaml`, `prereg/`, `review/`, `schemas/` | Retired (preserved in `archive/v1-v2`) | Replaced by typed v3 specs, policy-regime batteries (`specs/11_real_regimes_and_policy_axes.yaml`), and `ieset/schema.py`. |
| `scripts/check_public_opsec.py` | `scripts/check_public_opsec.py` | Retained and updated for v3 tree + commit-identity enforcement. |
| `wrangler.toml`, `wrangler.redirect.toml`, `web/root-redirect-worker.mjs` | Retained at repo root & `web/` | Cloudflare Workers Static Assets & `ieset.org` → `framework.ieset.org` redirect preserved seamlessly. |

---

## 5. What Was Preserved Unchanged

- **Institutional identity & privacy boundary:** Public commits remain strictly institutional (`IESET <iesetorg@users.noreply.github.com>`), with automated OPSEC enforcement (`scripts/check_public_opsec.py`) blocking local paths, secrets, and non-research artifacts.
- **Dual open licensing:** Apache-2.0 for all code (`LICENSE`) and CC-BY-4.0 for specifications, manifests, receipts, exported JSONs, and documentation (`LICENSE-DATA`).
- **All 16 economic schools and their steelmans:** Carried forward directly from the canonical school definitions into `data/schools.yaml` and rendered on `/schools/[id]/`.
- **Append-only git history on `main`:** In accordance with `PUBLICATION_POLICY.md`, v3.0.0 lands on top of `43454e00` without rewriting public git history.
