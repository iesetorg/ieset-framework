## What changed

<!-- State the engine, specification, doctrine-matrix, data, or public-surface change. -->

## Evidence and impact

<!-- Link affected hypothesis specs, estimators, school mappings, snapshots, or pages. -->

## Public-release checklist

- [ ] No personal identity, local filesystem path, credential, or private operations material (`python scripts/check_public_opsec.py`)
- [ ] All synthetic-DGP unit tests pass (`python -m unittest discover -s tests -v`)
- [ ] All typed YAML specifications validate cleanly (`python -m ieset validate`)
- [ ] If specs or estimators changed, `runs/reproduction_receipt.json`, `runs/corpus_report.{md,json}`, and `web/public/api/v3/` were regenerated and verified (`python scripts/verify_release_artifacts.py`)
- [ ] Contrary, null, and invalid-design outcomes remain visible with zero manual overrides
- [ ] Full Next.js static export builds cleanly (`cd web && npm install && npm run build`)
