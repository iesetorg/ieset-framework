# Changelog

All notable releases and architectural milestones of `iesetorg/ieset-framework`.

---

## [3.0.0] — 2026-11-29

**Clean-slate deterministic empirical engine, full-corpus bit-exact reproduction, and formal retirement of v1/v2.**

### Major Architectural Changes
- **Canonical DuckDB Data Lake (`ieset/lake.py`):** Normalises 26 institutional publishers (`2,307` series, `13,555,096` observations, `1800–2026`) into a single `(series_id, entity_id, year, value)` schema with ingest-time rejection of corrupt HTML payloads and WDI regional aggregates, declarative pure transforms, and content-addressed immutable snapshots (pinned release snapshot: `e4378ecb8d1b72a2`).
- **Typed Hypothesis DSL (`ieset/schema.py`):** Strict `schema_version: ieset-v3` YAML specifications across 16 suites (`4,004` hypotheses, `13` topics) with zero English prose parsing.
- **Nine Synthetic-DGP-Verified Estimators (`ieset/estimators/`):** `panel_twfe`, `event_study`, `did_staggered` (Callaway–Sant'Anna), `synth_control` (SLSQP + Abadie–Diamond–Hainmueller placebo permutation), `local_proj` (Jordà), `iv_2sls` (with cluster-robust first-stage `F >= 10` gate and automatic tier cap on lagged-regressor IVs), `bilateral`, `period_growth` (HC3), and `time_series_break` (Newey–West HAC), mathematically verified by `tests/test_engine.py`.
- **Mechanical Diagnostic-Gated Grader (`ieset/grader.py`):** Clean 6-verdict taxonomy (`SUPPORTED`, `REFUTED`, `NULL`, `INVALID_DESIGN`, `INSUFFICIENT_DATA`, `ERROR`) separating design/identification failures from substantive refutations, with automatic evidence-tier ceilings (`23` causal identified, `78` quasi-experimental, `3,674` associational, `53` descriptive, `176` rejected).
- **Five Hard Scoreboard Invariants (`ieset/policy_map.py`, `ieset/report.py`):** Economics-only outcomes, contested-prediction gate (`357` eligible contested specs; `816` consensus specs withheld), denominator-free fiscal series, 1-question = 1-family deduplication, and Wilson 95% CI lower-bound ranking across all 16 schools.
- **Bit-Exact Uncached Reproducibility (`ieset/runner.py`):** Content-addressed `run_id = sha256(spec_sha256 + snapshot_id + engine_version)[:24]` with verified **`4,004 / 4,004` exact match (`0` mismatches, `atol=1e-10`)** in `runs/reproduction_receipt.json`.
- **Next.js 15 Public Web Platform (`web/`):** Rebuilt static export wired exclusively to `web/public/api/v3/*.json` exports, featuring `/scoreboard/`, `/schools/[id]/`, `/quiz/` (Beliefs Stress-Test), `/hypotheses/` (with slide-over Replication Inspector), `/policy-matrix/`, `/data/`, and `/methodology/`.

### Repository Cleanup, Retirement & Governance
- **Retired v1 & v2 cleanly:** Preserved final legacy tip (`43454e00`) on branch `archive/v1-v2` and annotated tag `v2-legacy-final`; deleted 4 merged/superseded `codex/*` branches; retired the earlier pre-migration staging repository by making it private and archiving it.
- **Standalone & OPSEC-hardened:** Bundled canonical 16-school metadata in `data/schools.yaml`, scrubbed all host-specific filesystem paths across Python modules and migrated legacy specs, re-verified `4,004/4,004` exact reproduction, and updated `scripts/check_public_opsec.py`, `scripts/verify_release_artifacts.py`, and `.github/workflows/validate.yml`.
- **Updated governance & documentation:** Refreshed `README.md`, `METHODOLOGY.md`, `MIGRATION.md`, `DISCLOSURE.md`, `PROVENANCE_HISTORY.md`, `PUBLICATION_POLICY.md`, `CONTRIBUTING.md`, `CITATION.cff`, `LICENSE`, and `LICENSE-DATA`.

---

## [v2-legacy-final] — 2026-10-11 (Archived Legacy Snapshot)

Final commit (`43454e00`) of the legacy v1/v2 per-study repository prior to the v3.0.0 redesign; preserved read-only on branch `archive/v1-v2` and tag `v2-legacy-final`.

- Expanded legacy corpus to `2,670` hypothesis specs (`2,623` run directories), `3,653` policies, `921` historical political movements, and `17` positions (`16` schools + `1` benchmark control).
- Completed 2026-09-03 adversarial audit & verdict quarantine remediation (`engine/evidence_tier_audit.json`, `scripts/audit_integrity_detectors.py`), separating `featured` (`48`), `calibration` (`881`), and `archive` (`1,741`) records.
- Added historical country policy-drift coverage and publisher-rights public export gating.
- **Retired on 2026-11-29** in favour of IESET v3.0.0 — see [MIGRATION.md](MIGRATION.md).

---

## [v1.2.0-public] — 2026-07-18 (Archived Legacy Tag)

Public privacy-migrated release (`4ffd7934`) establishing `iesetorg/ieset-framework`.

- Rewrote pre-2026-07-17 repository history to remove personal paths, non-research files, and machine-specific author metadata (`PROVENANCE_HISTORY.md`).
- Standardized institutional commit metadata (`IESET <iesetorg@users.noreply.github.com>`) and introduced automated public OPSEC checks (`scripts/check_public_opsec.py`).
- Added canonical-basket integrity gate (`supported_subset`) and dual Apache-2.0 / CC-BY-4.0 licensing.

---

## [v1.1.0 & v1.0.0] — 2026 (Initial Launch)

- Initial launch of the IESET pre-registration hypothesis registry, publisher fetchers, per-study replication runner, and static web platform (`framework.ieset.org`).
