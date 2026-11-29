# Repository history and provenance

## 2026-07-17 — Privacy migration (v1.2.0-public)

On 2026-07-17 the public repository history was rewritten to remove personal
filesystem paths, non-research files, and machine-specific author metadata.
Institutional metadata (`IESET <iesetorg@users.noreply.github.com>`) replaced
personal or device-derived author identities. Commit author and committer
timestamps were preserved, while commit hashes changed.

Two methodological consequences apply to pre-migration references:

1. Links to pre-2026-07-17 commit hashes are obsolete.
2. A self-hosted git timestamp is not an independent registration authority.

---

## 2026-11-29 — Retirement of v1/v2 and append-only upgrade to v3.0.0

On 2026-11-29 IESET retired the legacy v1/v2 architecture and published
**IESET v3.0.0** as an append-only upgrade on `main` (in compliance with
[PUBLICATION_POLICY.md](PUBLICATION_POLICY.md)):

- **Frozen legacy tree:** The final pre-v3 commit (`43454e00`, 2026-10-11,
  covering 1,112 historical commits across v1.0, v1.1, v1.2, and the v2
  hardening/audit cycle) is preserved intact on branch `archive/v1-v2` and
  annotated tag `v2-legacy-final` (in addition to `v1.2.0-public`).
- **Retired stale branches:** Four merged or superseded legacy `codex/*`
  working branches were deleted to keep branch topology clean.
- **Retired duplicate pre-migration repo:** The older personal pre-migration
  repository was removed from public circulation and archived privately so that
  `https://github.com/iesetorg/ieset-framework` is the single public canonical
  repository.
- **Content-addressed v3 provenance:** Rather than relying on per-study ad-hoc
  scripts or mutable working directories, every v3 run is addressed by:
  - `snapshot_id = sha256(catalog_hashes)[:16]` (recorded in
    `data/snapshots/snapshot_<id>.json`)
  - `run_id = sha256(spec_sha256 + snapshot_id + engine_version)[:24]`
  - Verified uncached numerical reproduction recorded in
    `runs/reproduction_receipt.json` (`atol=1e-10`).

See [MIGRATION.md](MIGRATION.md) for the complete rationale and structural
mapping from v1/v2 to v3.0.0.
