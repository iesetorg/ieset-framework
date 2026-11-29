# Transparency

IESET is not an anonymous oracle. It is an authored research framework with
published methods, public code, typed specifications, pinned data snapshots,
and bit-exact reproducible results. This page records the commitments that
matter for interpreting the work.

The core integrity claim is methodological: every hypothesis is encoded in a
strictly typed schema with zero prose parsing, every series is hashed into an
immutable DuckDB snapshot, every estimator is verified against synthetic
data-generating processes, diagnostic failures are mechanically separated from
substantive refutations, and every statistic published on the web platform is
exported directly from deterministic runs with zero manual overrides.

---

## Maintainer perspective and privacy

IESET is independently maintained. The maintainer's personal identity, home
directory, device names, addresses, counterparties, and line-item holdings are
not part of the research record and are intentionally kept private.

The framework has explicit priors and puts unusual weight on:

- separating fiscal footprint from regulatory constraint;
- measuring policy trajectories rather than one-year country labels;
- asking whether an intervention creates durable surplus, redistributes a fixed
  surplus, or reduces the base being redistributed;
- preserving enough provenance that a critic can reproduce or challenge a run.

Those are starting points for inquiry, not protected conclusions.

---

## Conflicts and economic exposure

The maintainer may have financial or professional interests relevant to topics
in the corpus. Personal identity, exact holdings, addresses, position sizes,
and third-party information are not published.

## Automation and external review

IESET uses automated and model-assisted tools for drafting, coding, data
acquisition, replication, and quality checks. Those tools are production aids,
not independent authors or reviewers. Published artifacts remain unrefereed
unless explicitly linked to a completed external review.

Internal prompts, provider routing, budgets, credentials, device details, and
operator briefs are operational security material and are not part of the
public evidence substrate.

---

## Operating Commitments

IESET commits to:

1. encoding every hypothesis, transform, sample, and decision rule in strictly
   typed YAML with zero English prose parsing;
2. separating design/identification failures (`INVALID_DESIGN`) from
   substantive refutations (`REFUTED`) and statistical nulls (`NULL`);
3. publishing contrary, null, and invalid results rather than filtering them
   out;
4. preserving content-addressed data snapshots, spec hashes, and exact
   reproduction receipts (`atol=1e-10`);
5. scoring schools exclusively on genuinely contested economics-only
   mechanisms with family deduplication and denominator-free fiscal treatments;
6. accepting specific corrections when a critic identifies a coding, data,
   econometric, or doctrine-mapping error.

This is a transparency model, not a neutrality or peer-review claim. Readers
should judge the framework by whether the methods are inspectable, the evidence
is bit-exact reproducible, limitations are prominent, and the scoreboard moves
mechanically when the evidence changes.

---

## Updates

Material changes to this transparency note appear here as dated entries.

- **Initial publication (v1.0)** — Established framework-level transparency for
  author perspective, broad economic exposure, and pre-registration commitments.
- **Indicator-set integrity (v1.1–v1.2)** — Added the canonical-basket gate
  after an audit found that several social-outcome specs could overstate
  support by selecting favourable indicators.
- **Repository privacy revision (2026-07-17)** — Removed personal-device
  metadata and non-research artifacts from the public repository; standardized
  institutional author metadata (`IESET <iesetorg@users.noreply.github.com>`).
- **Verdict quarantine and correction (2026-09-03)** — An adversarial audit of
  legacy v1/v2 high-confidence runs uncovered sentinel-value defects,
  unit-mismatched thresholds, and unlogged verdict flips. Affected legacy runs
  were quarantined and remain inspectable in `archive/v1-v2` (`v2-legacy-final`).
- **Clean-slate v3.0.0 engine and v1/v2 retirement (2026-11-29)** — Retired the
  legacy v1/v2 per-study prose-spec architecture (preserved read-only on branch
  `archive/v1-v2` and tag `v2-legacy-final`) and replaced `main` with IESET
  v3.0.0: canonical DuckDB lake with SHA256-pinned snapshots, strictly typed
  YAML DSL, nine synthetic-DGP-verified estimators, mechanical diagnostic
  gating, five hard scoreboard invariants, and verified `4,004/4,004` exact
  uncached reproduction. See [MIGRATION.md](MIGRATION.md) and
  [CHANGELOG.md](CHANGELOG.md).
