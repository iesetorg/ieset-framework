#!/usr/bin/env python3
"""Verify cross-artifact consistency across specs, snapshots, receipts, and web API exports."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ieset import ENGINE_VERSION
from ieset.runner import load_specs_from_path


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    specs = load_specs_from_path(ROOT / "specs")
    n_specs = len(specs)
    if n_specs == 0:
        fail("No hypothesis specs found under specs/")

    receipt_path = ROOT / "runs" / "reproduction_receipt.json"
    report_path = ROOT / "runs" / "corpus_report.json"
    api_dir = ROOT / "web" / "public" / "api" / "v3"
    summary_path = api_dir / "summary.json"
    api_receipt_path = api_dir / "reproduction.json"
    scoreboard_path = api_dir / "scoreboard.json"
    schools_path = ROOT / "data" / "schools.yaml"

    for p in (receipt_path, report_path, summary_path, api_receipt_path, scoreboard_path, schools_path):
        if not p.exists():
            fail(f"Required release artifact missing: {p.relative_to(ROOT)}")

    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    report = json.loads(report_path.read_text(encoding="utf-8"))
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    api_receipt = json.loads(api_receipt_path.read_text(encoding="utf-8"))
    scoreboard = json.loads(scoreboard_path.read_text(encoding="utf-8"))
    schools = yaml.safe_load(schools_path.read_text(encoding="utf-8")) or []

    # 1. Reproduction receipt invariants
    if not receipt.get("exact_match"):
        fail("runs/reproduction_receipt.json does not report exact_match=true")
    if receipt.get("mismatch_count") != 0 or receipt.get("missing_baseline") != 0:
        fail(f"Non-zero mismatches or missing baseline in reproduction receipt: {receipt}")
    if receipt.get("total_specs") != n_specs or receipt.get("checked") != n_specs or receipt.get("matched") != n_specs:
        fail(f"Receipt spec count mismatch: specs={n_specs}, receipt={receipt}")
    if receipt.get("engine_version") != ENGINE_VERSION:
        fail(f"Receipt engine_version={receipt.get('engine_version')} != {ENGINE_VERSION}")

    snap_id = receipt["snapshot_id"]

    # 2. Pinned snapshot manifest exists and matches
    snap_path = ROOT / "data" / "snapshots" / f"snapshot_{snap_id}.json"
    if not snap_path.exists():
        fail(f"Pinned snapshot manifest missing: {snap_path.relative_to(ROOT)}")
    snap_doc = json.loads(snap_path.read_text(encoding="utf-8"))
    if snap_doc.get("snapshot_id") != snap_id:
        fail(f"Snapshot manifest ID mismatch in {snap_path.name}")

    # 3. Cross-file alignment across runs/ and web/public/api/v3/
    if report.get("snapshot_id") != snap_id or report.get("total_runs") != n_specs:
        fail("runs/corpus_report.json is out of sync with specs or reproduction receipt")
    if summary.get("snapshot_id") != snap_id or summary.get("total_runs") != n_specs:
        fail("web/public/api/v3/summary.json is out of sync with specs or reproduction receipt")
    if summary.get("engine_version") != ENGINE_VERSION:
        fail("web/public/api/v3/summary.json engine_version mismatch")
    if api_receipt.get("snapshot_id") != snap_id or not api_receipt.get("exact_match"):
        fail("web/public/api/v3/reproduction.json is out of sync with runs/reproduction_receipt.json")
    if api_receipt.get("matched") != n_specs:
        fail("web/public/api/v3/reproduction.json matched count differs from spec count")

    # 4. Bundled school metadata covers every school on the scoreboard
    bundled_ids = {s["school_id"] for s in schools if isinstance(s, dict) and s.get("school_id")}
    scoreboard_ids = {s["school_id"] for s in scoreboard.get("schools", [])}
    missing_schools = sorted(scoreboard_ids - bundled_ids)
    if missing_schools:
        fail(f"data/schools.yaml missing scoreboard school(s): {missing_schools}")

    print(
        f"OK (v{ENGINE_VERSION} · snapshot={snap_id} · {n_specs}/{n_specs} specs validated & matched · "
        f"{len(scoreboard_ids)} schools verified across runs/ and web/public/api/v3/)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
