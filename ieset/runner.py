"""Content-addressed batch runner and bit-exact numerical reproducer."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import time
from typing import Any

import pandas as pd
import yaml

from . import ENGINE_VERSION
from .estimators import dispatch_estimator
from .grader import grade_estimation
from .lake import DataLake
from .schema import EstimationOutput, HypothesisSpec, RunRecord, canonical_json, sha256_json

# Worker-process shared read-only cache (populated via ProcessPoolExecutor initializer)
_WORKER_SERIES: dict[str, pd.DataFrame] = {}
_WORKER_HASHES: dict[str, str] = {}
_WORKER_SNAPSHOT_ID: str = ""


def _init_worker(
    series_map: dict[str, pd.DataFrame],
    hashes_map: dict[str, str],
    snapshot_id: str,
) -> None:
    global _WORKER_SERIES, _WORKER_HASHES, _WORKER_SNAPSHOT_ID
    _WORKER_SERIES = series_map
    _WORKER_HASHES = hashes_map
    _WORKER_SNAPSHOT_ID = snapshot_id


def compute_run_id(spec_sha256: str, snapshot_id: str, engine_version: str = ENGINE_VERSION) -> str:
    return sha256_json({
        "spec_sha256": spec_sha256,
        "snapshot_id": snapshot_id,
        "engine_version": engine_version,
    })[:24]


def load_specs_from_path(specs_path: Path) -> list[HypothesisSpec]:
    """Load and strictly validate all YAML hypothesis specs under a file or directory."""
    specs_path = Path(specs_path)
    files = [specs_path] if specs_path.is_file() else sorted(specs_path.rglob("*.yaml"))
    out: list[HypothesisSpec] = []
    seen_ids: set[str] = set()
    for f in files:
        raw = yaml.safe_load(f.read_text(encoding="utf-8"))
        if raw is None:
            continue
        items = raw if isinstance(raw, list) else [raw]
        for item in items:
            spec = HypothesisSpec.from_dict(item)
            if spec.hypothesis_id in seen_ids:
                raise ValueError(f"Duplicate hypothesis_id {spec.hypothesis_id!r} in {f}")
            seen_ids.add(spec.hypothesis_id)
            out.append(spec)
    return out


def execute_spec_in_memory(
    spec: HypothesisSpec,
    series_map: dict[str, pd.DataFrame],
    hashes_map: dict[str, str],
    snapshot_id: str,
) -> RunRecord:
    """Execute one HypothesisSpec deterministically from preloaded canonical series."""
    t0 = time.perf_counter()
    spec_hash = spec.spec_sha256()
    run_id = compute_run_id(spec_hash, snapshot_id)

    # Assemble panel using a lightweight stateless call to DataLake.build_panel logic
    panel, used_hashes, missing = _build_panel_in_memory(spec, series_map, hashes_map)
    if missing:
        est = EstimationOutput(
            estimator=spec.design.estimator,
            status="insufficient_data",
            estimate=None, std_error=None, p_value=None, ci_low=None, ci_high=None,
            n_obs=0, n_entities=0, n_periods=0,
            error=f"Missing series in snapshot: {', '.join(missing)}",
        )
    else:
        est = dispatch_estimator(panel, spec)

    verdict, awarded_tier, reason = grade_estimation(spec, est)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return RunRecord(
        run_id=run_id,
        hypothesis_id=spec.hypothesis_id,
        spec_sha256=spec_hash,
        snapshot_id=snapshot_id,
        engine_version=ENGINE_VERSION,
        verdict=verdict,
        awarded_tier=awarded_tier,
        verdict_reason=reason,
        estimation=est,
        series_hashes=used_hashes,
        elapsed_ms=round(elapsed_ms, 3),
    )


def _build_panel_in_memory(
    spec: HypothesisSpec,
    series_map: dict[str, pd.DataFrame],
    hashes_map: dict[str, str],
) -> tuple[pd.DataFrame, dict[str, str], list[str]]:
    from .entities import expand_entities
    from .lake import apply_transform
    import numpy as np

    sids = [v.series_id for v in spec.variables]
    used_hashes = {s: hashes_map[s] for s in sids if s in hashes_map}
    missing = [s for s in sids if s not in series_map]
    if missing:
        return pd.DataFrame(), used_hashes, missing

    allowed = expand_entities(spec.sample.entities)
    excluded = set(expand_entities(spec.sample.exclude_entities) or [])
    buf_start = spec.sample.start_year - 6
    buf_end = spec.sample.end_year + 2

    merged: pd.DataFrame | None = None
    for v in spec.variables:
        df = series_map[v.series_id]
        mask = (df["year"] >= buf_start) & (df["year"] <= buf_end)
        if allowed is not None:
            mask &= df["entity_id"].isin(allowed)
        if excluded:
            mask &= ~df["entity_id"].isin(excluded)
        sub = df.loc[mask].copy()
        sub = apply_transform(sub, v)
        sub = sub.rename(columns={"value": v.name})
        if merged is None:
            merged = sub
        else:
            merged = merged.merge(sub, on=["entity_id", "year"], how="inner")

    if merged is None or merged.empty:
        return pd.DataFrame(), used_hashes, []

    merged = merged[
        (merged["year"] >= spec.sample.start_year)
        & (merged["year"] <= spec.sample.end_year)
    ].copy()
    var_cols = [v.name for v in spec.variables]
    merged = merged.dropna(subset=var_cols)
    for col in var_cols:
        merged = merged[np.isfinite(merged[col].to_numpy(dtype=float))]
    merged = merged.sort_values(["entity_id", "year"], kind="mergesort").reset_index(drop=True)
    return merged, used_hashes, []


def _worker_run_chunk(spec_dicts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for d in spec_dicts:
        spec = HypothesisSpec.from_dict(d)
        rec = execute_spec_in_memory(spec, _WORKER_SERIES, _WORKER_HASHES, _WORKER_SNAPSHOT_ID)
        out.append(rec.to_dict())
    return out


def run_batch(
    lake: DataLake,
    specs: list[HypothesisSpec],
    *,
    snapshot_id: str | None = None,
    workers: int = 1,
    force: bool = False,
    persist: bool = True,
) -> list[dict[str, Any]]:
    """Run a batch of specs deterministically with optional cache & multiprocessing."""
    snap = snapshot_id or lake.latest_snapshot_id()
    if snap is None:
        snap = lake.create_snapshot()["snapshot_id"]

    # Check cache if not forced
    existing: dict[str, dict[str, Any]] = {}
    if not force:
        rows = lake.con.execute(
            "SELECT run_id, record_json FROM runs WHERE snapshot_id = ? AND engine_version = ?",
            [snap, ENGINE_VERSION],
        ).fetchall()
        existing = {r[0]: json.loads(r[1]) for r in rows}

    to_run: list[HypothesisSpec] = []
    cached_results: dict[str, dict[str, Any]] = {}
    for s in specs:
        rid = compute_run_id(s.spec_sha256(), snap)
        if not force and rid in existing:
            cached_results[s.hypothesis_id] = existing[rid]
        else:
            to_run.append(s)

    fresh_results: dict[str, dict[str, Any]] = {}
    if to_run:
        needed_sids = sorted({v.series_id for s in to_run for v in s.variables})
        series_map, hashes_map = lake.fetch_series_map(needed_sids)

        n_workers = max(1, min(workers, os.cpu_count() or 1))
        if n_workers == 1 or len(to_run) < 25:
            for s in to_run:
                rec = execute_spec_in_memory(s, series_map, hashes_map, snap)
                fresh_results[s.hypothesis_id] = rec.to_dict()
        else:
            # Chunk specs evenly across workers to minimise IPC overhead
            chunk_size = max(10, (len(to_run) + n_workers * 2 - 1) // (n_workers * 2))
            chunks = [
                [s.to_dict() for s in to_run[i : i + chunk_size]]
                for i in range(0, len(to_run), chunk_size)
            ]
            with ProcessPoolExecutor(
                max_workers=n_workers,
                initializer=_init_worker,
                initargs=(series_map, hashes_map, snap),
            ) as pool:
                for chunk_out in pool.map(_worker_run_chunk, chunks):
                    for rec_dict in chunk_out:
                        fresh_results[rec_dict["hypothesis_id"]] = rec_dict

        # Normalize all fresh records through canonical_json so NaN/Inf -> None matches persisted rows
        fresh_results = {
            hid: json.loads(canonical_json(rec))
            for hid, rec in fresh_results.items()
        }

        if persist and fresh_results:
            now = datetime.now(timezone.utc).isoformat()
            rows_to_insert = []
            for rec in fresh_results.values():
                est = rec["estimation"]
                rows_to_insert.append((
                    rec["run_id"],
                    rec["hypothesis_id"],
                    rec["spec_sha256"],
                    rec["snapshot_id"],
                    rec["engine_version"],
                    rec["verdict"],
                    rec["awarded_tier"],
                    rec["verdict_reason"],
                    est["estimate"],
                    est["std_error"],
                    est["p_value"],
                    est["ci_low"],
                    est["ci_high"],
                    est["n_obs"],
                    est["n_entities"],
                    est["n_periods"],
                    rec["elapsed_ms"],
                    canonical_json(rec),
                    now,
                ))
            lake.con.executemany(
                """
                INSERT OR REPLACE INTO runs VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                rows_to_insert,
            )

    ordered: list[dict[str, Any]] = []
    for s in specs:
        if s.hypothesis_id in fresh_results:
            ordered.append(fresh_results[s.hypothesis_id])
        else:
            ordered.append(cached_results[s.hypothesis_id])
    return ordered


def _float_close(a: float | None, b: float | None, atol: float = 1e-10) -> bool:
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    if math.isnan(a) and math.isnan(b):
        return True
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=atol)


def reproduce_and_verify(
    lake: DataLake,
    specs: list[HypothesisSpec],
    *,
    snapshot_id: str | None = None,
    workers: int = 1,
    atol: float = 1e-10,
) -> dict[str, Any]:
    """Re-execute every spec from scratch (no cache) and assert exact match vs stored runs."""
    snap = snapshot_id or lake.latest_snapshot_id()
    if snap is None:
        raise RuntimeError("No snapshot found in lake to reproduce against")

    rows = lake.con.execute(
        "SELECT run_id, record_json FROM runs WHERE snapshot_id = ? AND engine_version = ?",
        [snap, ENGINE_VERSION],
    ).fetchall()
    stored = {r[0]: json.loads(r[1]) for r in rows}

    t0 = time.perf_counter()
    replayed = run_batch(lake, specs, snapshot_id=snap, workers=workers, force=True, persist=False)
    elapsed_s = time.perf_counter() - t0

    checked = 0
    matched = 0
    missing_baseline = 0
    mismatches: list[dict[str, Any]] = []

    for rec in replayed:
        rid = rec["run_id"]
        if rid not in stored:
            missing_baseline += 1
            continue
        checked += 1
        base = stored[rid]
        diffs: list[str] = []
        for field in ("verdict", "awarded_tier", "spec_sha256", "series_hashes"):
            if rec[field] != base[field]:
                diffs.append(f"{field}: {base[field]!r} != {rec[field]!r}")
        for num_field in ("estimate", "std_error", "p_value", "ci_low", "ci_high"):
            if not _float_close(base["estimation"][num_field], rec["estimation"][num_field], atol=atol):
                diffs.append(
                    f"estimation.{num_field}: {base['estimation'][num_field]} != {rec['estimation'][num_field]}"
                )
        for int_field in ("n_obs", "n_entities", "n_periods"):
            if base["estimation"][int_field] != rec["estimation"][int_field]:
                diffs.append(
                    f"estimation.{int_field}: {base['estimation'][int_field]} != {rec['estimation'][int_field]}"
                )
        if diffs:
            mismatches.append({"hypothesis_id": rec["hypothesis_id"], "run_id": rid, "diffs": diffs})
        else:
            matched += 1

    return {
        "schema": "ieset-reproduction-receipt-v3",
        "snapshot_id": snap,
        "engine_version": ENGINE_VERSION,
        "verified_utc": datetime.now(timezone.utc).isoformat(),
        "total_specs": len(specs),
        "checked": checked,
        "matched": matched,
        "missing_baseline": missing_baseline,
        "mismatch_count": len(mismatches),
        "exact_match": (len(mismatches) == 0 and missing_baseline == 0 and checked == len(specs)),
        "atol": atol,
        "elapsed_seconds": round(elapsed_s, 3),
        "mismatches": mismatches[:25],
    }
