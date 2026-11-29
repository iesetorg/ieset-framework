"""IESET v3 command-line interface."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

from . import ENGINE_VERSION
from .lake import DataLake, ingest_legacy_ieset, materialize_derived_series
from .report import build_corpus_report, render_markdown_report
from .runner import load_specs_from_path, reproduce_and_verify, run_batch

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = DEFAULT_ROOT / "data" / "lake.duckdb"
DEFAULT_SNAPSHOTS = DEFAULT_ROOT / "data" / "snapshots"
DEFAULT_SPECS = DEFAULT_ROOT / "specs"
DEFAULT_RUNS = DEFAULT_ROOT / "runs"


def cmd_ingest(args: argparse.Namespace) -> int:
    t0 = time.perf_counter()
    with DataLake(Path(args.db)) as lake:
        counts = ingest_legacy_ieset(
            lake,
            Path(args.legacy_root),
            max_wdi_bulk=args.max_wdi_bulk,
            verbose=True,
        )
        snap = lake.create_snapshot(Path(args.snapshots_dir))
    elapsed = time.perf_counter() - t0
    print(
        f"\nIngested {sum(counts.values())} series across {len(counts)} publishers "
        f"in {elapsed:.1f}s -> snapshot {snap['snapshot_id']} ({snap['n_obs']:,} obs)"
    )
    return 0


def cmd_derive(args: argparse.Namespace) -> int:
    with DataLake(Path(args.db)) as lake:
        n = materialize_derived_series(lake, verbose=True)
        snap = lake.create_snapshot(Path(args.snapshots_dir))
    print(f"Derived {n} series -> new immutable snapshot {snap['snapshot_id']} ({snap['n_series']} series, {snap['n_obs']:,} obs)")
    return 0


def cmd_catalog(args: argparse.Namespace) -> int:
    with DataLake(Path(args.db), read_only=True) as lake:
        df = lake.list_series(publisher=args.publisher, min_entities=args.min_entities)
        if args.summary:
            summary = lake.con.execute(
                """
                SELECT publisher, COUNT(*) AS n_series, SUM(n_obs) AS total_obs,
                       MIN(min_year) AS earliest, MAX(max_year) AS latest
                FROM series_catalog
                GROUP BY publisher
                ORDER BY n_series DESC
                """
            ).fetchdf()
            print(summary.to_string(index=False))
            print(f"\nLatest snapshot: {lake.latest_snapshot_id()}")
        else:
            print(df[["series_id", "n_entities", "n_obs", "min_year", "max_year"]].head(args.limit).to_string(index=False))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    specs = load_specs_from_path(Path(args.specs))
    print(f"Validated {len(specs)} v3 hypothesis specs cleanly (0 schema errors).")
    return 0


def cmd_generate(args: argparse.Namespace) -> int:
    from .battery import generate_corpus_specs

    with DataLake(Path(args.db), read_only=True) as lake:
        counts = generate_corpus_specs(
            lake,
            Path(args.out),
            legacy_root=Path(args.legacy_root) if args.legacy_root else None,
        )
    total = sum(counts.values())
    print(f"Generated {total} typed v3 hypothesis specs under {args.out}:")
    for k, v in sorted(counts.items()):
        print(f"  - {k}: {v}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    specs = load_specs_from_path(Path(args.specs))
    t0 = time.perf_counter()
    with DataLake(Path(args.db)) as lake:
        results = run_batch(
            lake,
            specs,
            snapshot_id=args.snapshot,
            workers=args.workers,
            force=args.force,
            persist=True,
        )
        snap = args.snapshot or lake.latest_snapshot_id()
    elapsed = time.perf_counter() - t0

    from collections import Counter
    vc = Counter(r["verdict"] for r in results)
    tc = Counter(r["awarded_tier"] for r in results)
    print(f"Executed {len(results)} hypotheses in {elapsed:.2f}s (snapshot={snap}, engine={ENGINE_VERSION})")
    print("  Verdicts:", dict(vc))
    print("  Tiers:   ", dict(tc))
    return 0


def cmd_reproduce(args: argparse.Namespace) -> int:
    specs = load_specs_from_path(Path(args.specs))
    with DataLake(Path(args.db), read_only=True) as lake:
        receipt = reproduce_and_verify(
            lake,
            specs,
            snapshot_id=args.snapshot,
            workers=args.workers,
            atol=args.atol,
        )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(receipt, indent=2, sort_keys=True))
    status = "PASS (100% EXACT MATCH)" if receipt["exact_match"] else "FAIL"
    print(
        f"Reproduction {status}: {receipt['matched']}/{receipt['checked']} matched "
        f"(mismatches={receipt['mismatch_count']}, missing={receipt['missing_baseline']}) "
        f"in {receipt['elapsed_seconds']:.2f}s -> {out_path}"
    )
    return 0 if receipt["exact_match"] else 1


def cmd_report(args: argparse.Namespace) -> int:
    specs = load_specs_from_path(Path(args.specs))
    with DataLake(Path(args.db), read_only=True) as lake:
        report = build_corpus_report(lake, specs, snapshot_id=args.snapshot)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "corpus_report.json").write_text(json.dumps(report, indent=2, sort_keys=True))
    md = render_markdown_report(report)
    (out_dir / "corpus_report.md").write_text(md)
    print(md)
    return 0


def cmd_export_site(args: argparse.Namespace) -> int:
    from .site_export import export_site_data

    specs = load_specs_from_path(Path(args.specs))
    with DataLake(Path(args.db), read_only=True) as lake:
        res = export_site_data(
            lake,
            specs,
            Path(args.out),
            snapshot_id=args.snapshot,
            legacy_root=Path(args.legacy_root) if args.legacy_root else None,
            reproduction_receipt_path=Path(args.receipt) if args.receipt else None,
        )
    print(
        f"Exported IESET v3 static site API to {res['out_dir']}: "
        f"{res['hypotheses_exported']} hypotheses across {res['topics_exported']} topics, "
        f"{res['schools_exported']} schools ({res['ranked_schools']} ranked), "
        f"{res['series_exported']} series (snapshot={res['snapshot_id']})"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ieset", description=f"IESET v{ENGINE_VERSION} empirical engine")
    p.add_argument("--db", default=str(DEFAULT_DB), help="Path to canonical DuckDB lake")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_ing = sub.add_parser("ingest", help="Ingest and normalise legacy IESET data into canonical lake")
    p_ing.add_argument("--legacy-root", required=True, help="Path to archived IESET v1/v2 data root")
    p_ing.add_argument("--snapshots-dir", default=str(DEFAULT_SNAPSHOTS))
    p_ing.add_argument("--max-wdi-bulk", type=int, default=250)
    p_ing.set_defaults(func=cmd_ingest)

    p_der = sub.add_parser("derive", help="Materialize real-level derived series and freeze a new snapshot")
    p_der.add_argument("--snapshots-dir", default=str(DEFAULT_SNAPSHOTS))
    p_der.set_defaults(func=cmd_derive)

    p_cat = sub.add_parser("catalog", help="Inspect canonical series catalog")
    p_cat.add_argument("--publisher", default=None)
    p_cat.add_argument("--min-entities", type=int, default=1)
    p_cat.add_argument("--summary", action="store_true")
    p_cat.add_argument("--limit", type=int, default=40)
    p_cat.set_defaults(func=cmd_catalog)

    p_val = sub.add_parser("validate", help="Strictly validate v3 hypothesis YAML specs")
    p_val.add_argument("--specs", default=str(DEFAULT_SPECS))
    p_val.set_defaults(func=cmd_validate)

    p_gen = sub.add_parser("generate", help="Generate typed v3 hypothesis corpus from lake + optional legacy mappings")
    p_gen.add_argument("--out", default=str(DEFAULT_SPECS))
    p_gen.add_argument("--legacy-root", default=None, help="Optional path to archived IESET v1/v2 checkout")
    p_gen.set_defaults(func=cmd_generate)

    p_run = sub.add_parser("run", help="Run hypotheses against pinned snapshot")
    p_run.add_argument("--specs", default=str(DEFAULT_SPECS))
    p_run.add_argument("--snapshot", default=None)
    p_run.add_argument("--workers", type=int, default=4)
    p_run.add_argument("--force", action="store_true")
    p_run.set_defaults(func=cmd_run)

    p_rep = sub.add_parser("reproduce", help="Re-execute all hypotheses uncached and assert exact numerical match")
    p_rep.add_argument("--specs", default=str(DEFAULT_SPECS))
    p_rep.add_argument("--snapshot", default=None)
    p_rep.add_argument("--workers", type=int, default=4)
    p_rep.add_argument("--atol", type=float, default=1e-10)
    p_rep.add_argument("--out", default=str(DEFAULT_RUNS / "reproduction_receipt.json"))
    p_rep.set_defaults(func=cmd_reproduce)

    p_rpt = sub.add_parser("report", help="Generate corpus summary report and school scoreboard")
    p_rpt.add_argument("--specs", default=str(DEFAULT_SPECS))
    p_rpt.add_argument("--snapshot", default=None)
    p_rpt.add_argument("--out-dir", default=str(DEFAULT_RUNS))
    p_rpt.set_defaults(func=cmd_report)

    p_exp = sub.add_parser("export-site", help="Export deterministic JSON API for the Next.js static site")
    p_exp.add_argument("--specs", default=str(DEFAULT_SPECS))
    p_exp.add_argument("--snapshot", default=None)
    p_exp.add_argument("--out", default=str(DEFAULT_ROOT / "web" / "public" / "api" / "v3"))
    p_exp.add_argument("--legacy-root", default=None, help="Optional legacy checkout path (uses bundled data/schools.yaml by default)")
    p_exp.add_argument("--receipt", default=str(DEFAULT_RUNS / "reproduction_receipt.json"))
    p_exp.set_defaults(func=cmd_export_site)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
