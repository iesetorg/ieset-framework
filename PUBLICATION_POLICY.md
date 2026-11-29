# Public publication and change-control policy

IESET's public repository contains the research substrate needed to inspect,
reproduce, challenge, and cite the framework. It does not contain operator
automation, credentials, private dispatch material, personal-device metadata,
unpublished essays/monographs, or private control state.

## Institutional authorship

- Public commits, pull requests, releases, and repository administration use
  the `iesetorg` GitHub account surface (`iesetorg/ieset-framework`).
- Public-facing authorship is **IESET** (`iesetorg@users.noreply.github.com`).
  Personal operator identity is not a research dependency and is not required
  for attribution.
- The institutional contact for public engagement and security reports is
  `info@ieset.org`.

## Required gates

Every change to the public default branch (`main`) must pass:

1. **Econometric unit tests** (`python -m unittest discover -s tests -v`) —
   verifies all nine estimators against synthetic data-generating processes and
   end-to-end content-addressed reproducibility;
2. **Strict typed schema validation** (`python -m ieset validate`) — validates
   every YAML specification under `specs/` against `schema_version: ieset-v3`;
3. **Release artifact consistency** (`python scripts/verify_release_artifacts.py`) —
   verifies `runs/reproduction_receipt.json` (`exact_match: true`, zero
   mismatches), pinned snapshot manifest alignment, bundled school metadata,
   and cross-file agreement across `runs/` and `web/public/api/v3/`;
4. **Public OPSEC check** (`python scripts/check_public_opsec.py`) — verifies
   zero local filesystem paths, zero credentials, zero non-research files, and
   100% institutional git commit metadata;
5. **Web platform static export** (`cd web && npm install && npm run build`) —
   confirms the public site compiles and statically exports cleanly from
   `web/public/api/v3/`.

Generated reports (`runs/corpus_report.{md,json}`), reproduction receipts
(`runs/reproduction_receipt.json`), and site JSON exports
(`web/public/api/v3/`) are committed alongside the spec or engine change that
produced them. The site and scoreboard read exclusively from those deterministic
exports with zero manual overrides.

## History and releases

- Ordinary default-branch history is append-only.
- A forced rewrite is permitted only to remove exposed private or security
  material. The replacement tip must pass the full public OPSEC and integrity
  suite before publication.
- Major version transitions preserve the final commit of the retired generation
  on an archive branch and annotated tag (e.g., `archive/v1-v2` and
  `v2-legacy-final`).
- A release identifies one exact git commit and publishes its tag, changelog,
  pinned `snapshot_id`, and verified reproduction receipt summary.
- IESET does not claim a cryptographically signed release, DOI, or independent
  archive timestamp unless the public release page links to verifiable proof.

## Corrections and review

Specific challenges are accepted through the public contribution process in
[CONTRIBUTING.md](CONTRIBUTING.md). Accepted corrections update the affected
specification, econometric code or doctrine mapping, reproduction receipt,
corpus report, and static JSON exports in one reviewable change.
