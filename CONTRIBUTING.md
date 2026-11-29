# Contributing

IESET v3 depends on specific, reproducible, evidence-backed contributions. The
most valuable submissions identify a data defect, econometric bug, specification
weakness, policy-to-school doctrine mapping error, or stronger opposing
steelman.

## Public repository scope

The public repository contains:

- the deterministic econometric engine (`ieset/`),
- synthetic-DGP and reproducibility unit tests (`tests/`),
- typed v3 YAML hypothesis suites (`specs/`),
- canonical school metadata (`data/schools.yaml`) and immutable snapshot
  manifests (`data/snapshots/`),
- corpus reports and exact reproduction receipts (`runs/`),
- CI and OPSEC verification scripts (`scripts/`), and
- the Next.js static public platform (`web/`) and exported JSON API
  (`web/public/api/v3/`).

Credentials, local filesystem paths, operator notes, private automation,
outreach, administrative plans, and long-form monographs (`reports/`) belong
outside this repository.

## Kinds of contribution

### 1. Specification & econometric challenges
"Your hypothesis `H` has an identification flaw, a wrong control set, a bad
sample window, or a better causal estimator exists."
Open an issue or PR adding or updating a typed YAML spec under `specs/` (or
fixing an estimator in `ieset/estimators/` with a synthetic-DGP unit test in
`tests/test_engine.py`).

### 2. Policy-to-school doctrine mapping challenges
"Your `POLICY_DOCTRINE_MATRIX` in `ieset/policy_map.py` misrepresents school X's
prediction on mechanism Y."
Open an issue or PR citing canonical texts or documented positions in
`data/schools.yaml`. Remember the hard scoreboard invariant: every scored
mechanism must be genuinely contested (`>=1 supported` and `>=1 refuted`) on an
economics-only outcome, with zero strawman tags.

### 3. Data integrity challenges
"Series `publisher:code` in the canonical DuckDB lake contains an ingest error,
unit mismatch, regional aggregate leak, or superior official source."
Open an issue with the publisher citation, series identifier, and concrete
failure case.

### 4. Steelman improvements
"The steelman for school X in `data/schools.yaml` does not represent the
strongest form of that school's economic argument."
Submit a PR strengthening the steelman text and/or key texts.

### 5. Methodological challenges
"One of the diagnostic gates, evidence-tier ceilings, or scoreboard invariants
in `METHODOLOGY.md` is flawed."
Open an issue detailing the statistical failure mode and proposed rule.

## Local verification before submitting a PR

```bash
# 1. Run synthetic-DGP mathematical verification tests
python -m unittest discover -s tests -v

# 2. Validate every YAML spec against the strict v3 schema
python -m ieset validate

# 3. Verify release artifacts & OPSEC cleanliness
python scripts/verify_release_artifacts.py
python scripts/check_public_opsec.py --tree-only

# 4. If you have a local DuckDB lake and changed specs/estimators, re-run & verify exact reproduction:
python -m ieset run --workers 4
python -m ieset reproduce --workers 4
python -m ieset report
python -m ieset export-site --out web/public/api/v3

# 5. If you changed web/, verify the static export builds cleanly
cd web && npm install && npm run build
```

## Out of scope

- Rhetorical reframings without data, code, or specification substance.
- Ideological assertions unsupported by citations or testable specifications.
- Demands that specific verdicts or school rankings be reached regardless of
  evidence.
- Attempts to identify or harass private contributors or maintainers.

## Code of conduct

Engage with the strongest version of the position you disagree with. Write for
clarity, falsifiability, and reproducibility rather than point-scoring.
