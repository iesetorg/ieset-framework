"""Canonical DuckDB + Parquet Data Lake, Vintage Ingestor, and Immutable Snapshots.

Every series in IESET v3 is normalised at ingest time into one strict schema:
    (series_id VARCHAR, entity_id VARCHAR, year INTEGER, value DOUBLE)
with deterministic per-series SHA256 hashes over sorted observations, eliminating
all runtime schema guessing and `<latest>.parquet` drift.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any

import duckdb
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from .entities import expand_entities, normalise_entity
from .schema import HypothesisSpec, VariableSpec, canonical_json, sha256_json

_VINTAGE_SPLIT_RE = re.compile(r"^(.+)@(\d{4}-\d{2}-\d{2}T\d{6}Z)$")


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _series_data_sha256(df: pd.DataFrame) -> str:
    """Deterministic content hash over sorted (entity_id, year, value) tuples."""
    if df.empty:
        return hashlib.sha256(b"").hexdigest()
    s = df.sort_values(["entity_id", "year"], kind="mergesort")
    h = hashlib.sha256()
    for ent, yr, val in zip(s["entity_id"].tolist(), s["year"].tolist(), s["value"].tolist()):
        h.update(f"{ent}|{int(yr)}|{float(val):.12g}\n".encode("utf-8"))
    return h.hexdigest()


def _latest_vintages(folder: Path) -> dict[str, Path]:
    """Return {stem_before_@: latest_parquet_path} for a vintage directory."""
    picked: dict[str, tuple[str, Path]] = {}
    if not folder.exists():
        return {}
    for p in folder.glob("*.parquet"):
        stem = p.stem
        m = _VINTAGE_SPLIT_RE.match(stem)
        if m:
            base, ts = m.group(1), m.group(2)
        else:
            base, ts = stem, ""
        prev = picked.get(base)
        if prev is None or ts > prev[0]:
            picked[base] = (ts, p)
    return {k: v[1] for k, v in sorted(picked.items())}


def _clean_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Enforce canonical (entity_id, year, value) schema and reject corrupt rows."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["entity_id", "year", "value"])
    out = df[["entity_id", "year", "value"]].copy()
    out["entity_id"] = out["entity_id"].astype(str).map(normalise_entity)
    out["year"] = pd.to_numeric(out["year"], errors="coerce")
    out["value"] = pd.to_numeric(out["value"], errors="coerce")
    out = out.dropna(subset=["entity_id", "year", "value"])
    out = out[np.isfinite(out["value"].to_numpy(dtype=float))]
    out["year"] = out["year"].astype(int)
    out = out[(out["year"] >= 1800) & (out["year"] <= 2026)]
    if out.empty:
        return pd.DataFrame(columns=["entity_id", "year", "value"])
    # Deduplicate deterministically via mean if sub-rows exist
    out = out.groupby(["entity_id", "year"], as_index=False)["value"].mean()
    return out


def _is_corrupt_html_parquet(cols: list[str]) -> bool:
    return any("<html" in c.lower() or "<!doctype" in c.lower() for c in cols)


class DataLake:
    """Canonical DuckDB-backed data lake with immutable snapshot manifests."""

    def __init__(self, db_path: Path, read_only: bool = False):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.read_only = read_only
        self.con = duckdb.connect(str(self.db_path), read_only=read_only)
        if not read_only:
            self._init_schema()

    def close(self) -> None:
        self.con.close()

    def __enter__(self) -> DataLake:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def _init_schema(self) -> None:
        self.con.execute("""
            CREATE TABLE IF NOT EXISTS series_catalog (
                series_id VARCHAR PRIMARY KEY,
                publisher VARCHAR NOT NULL,
                raw_code VARCHAR NOT NULL,
                title VARCHAR,
                frequency VARCHAR NOT NULL,
                unit VARCHAR,
                n_entities INTEGER NOT NULL,
                n_obs INTEGER NOT NULL,
                min_year INTEGER NOT NULL,
                max_year INTEGER NOT NULL,
                source_file VARCHAR NOT NULL,
                source_sha256 VARCHAR NOT NULL,
                data_sha256 VARCHAR NOT NULL,
                ingested_utc VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS observations (
                series_id VARCHAR NOT NULL,
                entity_id VARCHAR NOT NULL,
                year INTEGER NOT NULL,
                value DOUBLE NOT NULL,
                PRIMARY KEY (series_id, entity_id, year)
            );
            CREATE TABLE IF NOT EXISTS snapshots (
                snapshot_id VARCHAR PRIMARY KEY,
                created_utc VARCHAR NOT NULL,
                n_series INTEGER NOT NULL,
                n_obs BIGINT NOT NULL,
                manifest_json VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS runs (
                run_id VARCHAR PRIMARY KEY,
                hypothesis_id VARCHAR NOT NULL,
                spec_sha256 VARCHAR NOT NULL,
                snapshot_id VARCHAR NOT NULL,
                engine_version VARCHAR NOT NULL,
                verdict VARCHAR NOT NULL,
                awarded_tier VARCHAR NOT NULL,
                verdict_reason VARCHAR NOT NULL,
                estimate DOUBLE,
                std_error DOUBLE,
                p_value DOUBLE,
                ci_low DOUBLE,
                ci_high DOUBLE,
                n_obs INTEGER NOT NULL,
                n_entities INTEGER NOT NULL,
                n_periods INTEGER NOT NULL,
                elapsed_ms DOUBLE NOT NULL,
                record_json VARCHAR NOT NULL,
                created_utc VARCHAR NOT NULL
            );
        """)

    def upsert_series(
        self,
        series_id: str,
        publisher: str,
        raw_code: str,
        df: pd.DataFrame,
        *,
        title: str = "",
        frequency: str = "A",
        unit: str = "",
        source_file: str = "",
        source_sha256: str = "",
    ) -> bool:
        cleaned = _clean_frame(df)
        if cleaned.empty:
            return False
        data_hash = _series_data_sha256(cleaned)
        now = datetime.now(timezone.utc).isoformat()
        cleaned.insert(0, "series_id", series_id)
        self.con.execute("DELETE FROM observations WHERE series_id = ?", [series_id])
        self.con.register("_tmp_obs", cleaned)
        self.con.execute(
            "INSERT INTO observations SELECT series_id, entity_id, year, value FROM _tmp_obs"
        )
        self.con.unregister("_tmp_obs")
        self.con.execute(
            """
            INSERT OR REPLACE INTO series_catalog VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                series_id,
                publisher,
                raw_code,
                title or raw_code,
                frequency,
                unit or "",
                int(cleaned["entity_id"].nunique()),
                int(len(cleaned)),
                int(cleaned["year"].min()),
                int(cleaned["year"].max()),
                source_file,
                source_sha256,
                data_hash,
                now,
            ],
        )
        return True

    def create_snapshot(self, snapshots_dir: Path | None = None) -> dict[str, Any]:
        """Freeze an immutable, content-addressed snapshot of the entire catalog."""
        rows = self.con.execute(
            """
            SELECT series_id, publisher, n_entities, n_obs, min_year, max_year, data_sha256
            FROM series_catalog
            ORDER BY series_id
            """
        ).fetchall()
        series_map = {
            r[0]: {
                "publisher": r[1],
                "n_entities": r[2],
                "n_obs": r[3],
                "min_year": r[4],
                "max_year": r[5],
                "data_sha256": r[6],
            }
            for r in rows
        }
        snapshot_id = sha256_json(series_map)[:16]
        total_obs = sum(r[3] for r in rows)
        created_utc = datetime.now(timezone.utc).isoformat()
        manifest = {
            "schema": "ieset-snapshot-v3",
            "snapshot_id": snapshot_id,
            "created_utc": created_utc,
            "n_series": len(rows),
            "n_obs": total_obs,
            "series": series_map,
        }
        self.con.execute(
            "INSERT OR REPLACE INTO snapshots VALUES (?, ?, ?, ?, ?)",
            [snapshot_id, created_utc, len(rows), total_obs, canonical_json(manifest)],
        )
        if snapshots_dir is not None:
            snapshots_dir.mkdir(parents=True, exist_ok=True)
            (snapshots_dir / f"snapshot_{snapshot_id}.json").write_text(
                json.dumps(manifest, indent=2, sort_keys=True)
            )
        return manifest

    def latest_snapshot_id(self) -> str | None:
        row = self.con.execute(
            "SELECT snapshot_id FROM snapshots ORDER BY created_utc DESC LIMIT 1"
        ).fetchone()
        return row[0] if row else None

    def list_series(self, publisher: str | None = None, min_entities: int = 1) -> pd.DataFrame:
        if publisher:
            return self.con.execute(
                """
                SELECT * FROM series_catalog
                WHERE publisher = ? AND n_entities >= ?
                ORDER BY n_obs DESC
                """,
                [publisher, min_entities],
            ).fetchdf()
        return self.con.execute(
            """
            SELECT * FROM series_catalog
            WHERE n_entities >= ?
            ORDER BY publisher, series_id
            """,
            [min_entities],
        ).fetchdf()

    def fetch_series_map(self, series_ids: list[str]) -> tuple[dict[str, pd.DataFrame], dict[str, str]]:
        """Bulk load multiple canonical series and their data_sha256 hashes."""
        uniq = sorted(set(series_ids))
        if not uniq:
            return {}, {}
        placeholders = ",".join(["?"] * len(uniq))
        hash_rows = self.con.execute(
            f"SELECT series_id, data_sha256 FROM series_catalog WHERE series_id IN ({placeholders})",
            uniq,
        ).fetchall()
        hashes = {r[0]: r[1] for r in hash_rows}
        obs = self.con.execute(
            f"""
            SELECT series_id, entity_id, year, value
            FROM observations
            WHERE series_id IN ({placeholders})
            ORDER BY series_id, entity_id, year
            """,
            uniq,
        ).fetchdf()
        out: dict[str, pd.DataFrame] = {}
        if not obs.empty:
            for sid, grp in obs.groupby("series_id", sort=False):
                out[str(sid)] = grp[["entity_id", "year", "value"]].reset_index(drop=True)
        return out, hashes

    def build_panel(
        self,
        spec: HypothesisSpec,
        preloaded_series: dict[str, pd.DataFrame] | None = None,
        preloaded_hashes: dict[str, str] | None = None,
    ) -> tuple[pd.DataFrame, dict[str, str], list[str]]:
        """Assemble a clean (entity_id, year, <var_names...>) panel for a HypothesisSpec."""
        sids = [v.series_id for v in spec.variables]
        if preloaded_series is not None and preloaded_hashes is not None:
            series_data = {s: preloaded_series[s] for s in sids if s in preloaded_series}
            series_hashes = {s: preloaded_hashes[s] for s in sids if s in preloaded_hashes}
        else:
            series_data, series_hashes = self.fetch_series_map(sids)

        missing = [v.series_id for v in spec.variables if v.series_id not in series_data]
        if missing:
            return pd.DataFrame(), series_hashes, missing

        allowed_entities = expand_entities(spec.sample.entities)
        excluded = set(expand_entities(spec.sample.exclude_entities) or [])

        # Fetch buffer years for lags/diffs/rolling before clipping to [start_year, end_year]
        buf_start = spec.sample.start_year - 6
        buf_end = spec.sample.end_year + 2

        merged: pd.DataFrame | None = None
        for v in spec.variables:
            df = series_data[v.series_id].copy()
            if allowed_entities is not None:
                df = df[df["entity_id"].isin(allowed_entities)]
            if excluded:
                df = df[~df["entity_id"].isin(excluded)]
            df = df[(df["year"] >= buf_start) & (df["year"] <= buf_end)]
            df = apply_transform(df, v)
            df = df.rename(columns={"value": v.name})
            if merged is None:
                merged = df
            else:
                merged = merged.merge(df, on=["entity_id", "year"], how="inner")

        if merged is None or merged.empty:
            return pd.DataFrame(), series_hashes, []

        merged = merged[
            (merged["year"] >= spec.sample.start_year)
            & (merged["year"] <= spec.sample.end_year)
        ].copy()
        var_cols = [v.name for v in spec.variables]
        merged = merged.dropna(subset=var_cols)
        for col in var_cols:
            merged = merged[np.isfinite(merged[col].to_numpy(dtype=float))]
        merged = merged.sort_values(["entity_id", "year"], kind="mergesort").reset_index(drop=True)
        return merged, series_hashes, []


def apply_transform(df: pd.DataFrame, v: VariableSpec) -> pd.DataFrame:
    """Apply pure deterministic per-entity transform to (entity_id, year, value)."""
    if df.empty:
        return df
    out = df.sort_values(["entity_id", "year"], kind="mergesort").copy()
    t = v.transform
    if t == "level":
        pass
    elif t == "log":
        vals = out["value"].to_numpy(dtype=np.float64)
        res = np.full(len(vals), np.nan, dtype=np.float64)
        pos = vals > 0.0
        res[pos] = np.log(vals[pos])
        out["value"] = res
    elif t == "log1p":
        vals = out["value"].to_numpy(dtype=np.float64)
        res = np.full(len(vals), np.nan, dtype=np.float64)
        valid = vals > -1.0
        res[valid] = np.log1p(vals[valid])
        out["value"] = res
    elif t == "diff":
        out["_prev_yr"] = out.groupby("entity_id")["year"].shift(1)
        out["_prev_val"] = out.groupby("entity_id")["value"].shift(1)
        out["value"] = np.where(
            out["year"] - out["_prev_yr"] == 1, out["value"] - out["_prev_val"], np.nan
        )
        out = out.drop(columns=["_prev_yr", "_prev_val"])
    elif t in ("pct_change", "yoy_pct"):
        out["_prev_yr"] = out.groupby("entity_id")["year"].shift(1)
        out["_prev_val"] = out.groupby("entity_id")["value"].shift(1)
        valid = (out["year"] - out["_prev_yr"] == 1) & (out["_prev_val"].abs() > 1e-12)
        out["value"] = np.where(
            valid, 100.0 * (out["value"] - out["_prev_val"]) / out["_prev_val"], np.nan
        )
        out = out.drop(columns=["_prev_yr", "_prev_val"])
    elif t in ("lag1", "lag2", "lag3"):
        k = int(t[-1])
        out["_lag_yr"] = out.groupby("entity_id")["year"].shift(k)
        out["_lag_val"] = out.groupby("entity_id")["value"].shift(k)
        out["value"] = np.where(out["year"] - out["_lag_yr"] == k, out["_lag_val"], np.nan)
        out = out.drop(columns=["_lag_yr", "_lag_val"])
    elif t == "lead1":
        out["_lead_yr"] = out.groupby("entity_id")["year"].shift(-1)
        out["_lead_val"] = out.groupby("entity_id")["value"].shift(-1)
        out["value"] = np.where(out["_lead_yr"] - out["year"] == 1, out["_lead_val"], np.nan)
        out = out.drop(columns=["_lead_yr", "_lead_val"])
    elif t in ("rolling3_mean", "rolling5_mean"):
        win = 3 if t == "rolling3_mean" else 5
        out["value"] = (
            out.groupby("entity_id")["value"]
            .transform(lambda s: s.rolling(win, min_periods=max(2, win - 1)).mean())
        )
    elif t == "zscore":
        mu = float(out["value"].mean())
        sd = float(out["value"].std(ddof=1))
        out["value"] = (out["value"] - mu) / sd if sd > 1e-12 else np.nan

    if v.winsorize is not None and not out["value"].dropna().empty:
        lo_q, hi_q = v.winsorize
        lo_v = float(out["value"].quantile(lo_q))
        hi_v = float(out["value"].quantile(hi_q))
        out["value"] = out["value"].clip(lower=lo_v, upper=hi_v)

    return out[["entity_id", "year", "value"]].dropna(subset=["value"])


# ---------------------------------------------------------------------------
# Legacy IESET Data Ingestors (from read-only archived v1/v2 data root)
# ---------------------------------------------------------------------------

def ingest_legacy_ieset(
    lake: DataLake,
    legacy_root: Path,
    *,
    max_wdi_bulk: int = 900,
    verbose: bool = True,
) -> dict[str, int]:
    """Ingest clean, verified series from archived IESET v1/v2 vintages & data root."""
    vintages = legacy_root / "data" / "vintages"
    counts: dict[str, int] = {}

    def _log(msg: str) -> None:
        if verbose:
            print(msg, flush=True)

    # Priority WDI indicators guaranteed to be included from world_bank_wdi_bulk
    wdi_priority_prefixes = (
        "IC.BUS.", "IC.REG.", "GB.XPD.", "IP.PAT.", "LP.LPI.", "EG.USE.", "EG.GDP.",
        "FB.AST.", "FB.BNK.", "FD.AST.", "SI.DST.", "SL.EMP.", "SL.UEM.", "SL.GDP.",
        "SL.TLF.", "TX.VAL.TECH", "NV.SRV.", "NV.AGR.", "NV.IND.", "NE.GDI.", "GC.",
    )

    # 1. World Bank WDI (curated world_bank_wdi first, then priority + dense world_bank_wdi_bulk)
    n_wdi = 0
    seen_wdi: set[str] = set()
    for folder_name, limit in [("world_bank_wdi", None), ("world_bank_wdi_bulk", max_wdi_bulk)]:
        files = _latest_vintages(vintages / folder_name)
        items = list(files.items())
        if limit is not None:
            # Sort priority prefixes first so business/R&D/patents/banking/quintiles always land
            items.sort(key=lambda kv: (0 if kv[0].startswith(wdi_priority_prefixes) else 1, kv[0]))
        added = 0
        for code, path in items:
            if code in seen_wdi:
                continue
            if limit is not None and added >= limit:
                break
            try:
                schema = pq.read_schema(path).names
                if _is_corrupt_html_parquet(schema):
                    continue
                if not {"country_iso3", "year", "value"}.issubset(schema):
                    continue
                df = pd.read_parquet(path, columns=["country_iso3", "year", "value"])
                min_rows = 400 if code.startswith(wdi_priority_prefixes) else 1500
                if limit is not None and len(df.dropna()) < min_rows:
                    continue
                df = df.rename(columns={"country_iso3": "entity_id"})
                if lake.upsert_series(
                    f"wdi:{code}",
                    "wdi",
                    code,
                    df,
                    title=code,
                    source_file=str(path),
                    source_sha256=_file_sha256(path),
                ):
                    seen_wdi.add(code)
                    n_wdi += 1
                    added += 1
            except Exception:
                continue
    counts["wdi"] = n_wdi
    _log(f"  [ingest] wdi: {n_wdi} series")

    # 2. World Bank WGI
    n_wgi = 0
    for code, path in _latest_vintages(vintages / "world_bank_wgi").items():
        try:
            df = pd.read_parquet(path, columns=["country_iso3", "year", "value"])
            df = df.rename(columns={"country_iso3": "entity_id"})
            if lake.upsert_series(
                f"wgi:{code}", "wgi", code, df, title=f"WGI {code}",
                source_file=str(path), source_sha256=_file_sha256(path),
            ):
                n_wgi += 1
        except Exception:
            continue
    counts["wgi"] = n_wgi
    _log(f"  [ingest] wgi: {n_wgi} series")

    # 3. IMF WEO (annual actuals <= 2025, avoiding forecast years > 2025)
    n_imf = 0
    for code, path in _latest_vintages(vintages / "imf_weo_sdmx_bulk").items():
        try:
            schema = pq.read_schema(path).names
            if not {"country_iso3", "year", "value"}.issubset(schema):
                continue
            cols = ["country_iso3", "year", "value"]
            if "FREQUENCY" in schema:
                cols.append("FREQUENCY")
            df = pd.read_parquet(path, columns=cols)
            if "FREQUENCY" in df.columns:
                df = df[df["FREQUENCY"] == "A"]
            df["year"] = pd.to_numeric(df["year"], errors="coerce")
            df = df[df["year"] <= 2025]
            df = df.rename(columns={"country_iso3": "entity_id"})
            clean_code = code.replace("WEO__", "")
            if lake.upsert_series(
                f"imf_weo:{clean_code}", "imf_weo", clean_code, df,
                title=f"IMF WEO {clean_code}",
                source_file=str(path), source_sha256=_file_sha256(path),
            ):
                n_imf += 1
        except Exception:
            continue
    counts["imf_weo"] = n_imf
    _log(f"  [ingest] imf_weo: {n_imf} series")

    # 4. Standard (country_iso3, year, value) cross-country publishers
    simple_pubs = [
        ("pwt", "pwt"),
        ("fraser_efw", "fraser_efw"),
        ("heritage_ief", "heritage_ief"),
        ("chinn_ito", "chinn_ito"),
        ("undp_hdi", "undp_hdi"),
        ("faostat", "faostat"),
        ("movements", "movements"),
        ("freedom_house", "freedom_house"),
        ("transparency_cpi", "transparency_cpi"),
        ("wjp_rol", "wjp_rol"),
        ("oecd_pmr", "oecd_pmr"),
        ("laeven_valencia", "laeven_valencia"),
        ("sipri", "sipri"),
    ]
    for folder_name, pub_name in simple_pubs:
        n_pub = 0
        for code, path in _latest_vintages(vintages / folder_name).items():
            try:
                schema = pq.read_schema(path).names
                if _is_corrupt_html_parquet(schema):
                    continue
                if not {"country_iso3", "year", "value"}.issubset(schema):
                    continue
                df = pd.read_parquet(path, columns=["country_iso3", "year", "value"])
                df = df.rename(columns={"country_iso3": "entity_id"})
                if lake.upsert_series(
                    f"{pub_name}:{code}", pub_name, code, df,
                    title=f"{pub_name} {code}",
                    source_file=str(path), source_sha256=_file_sha256(path),
                ):
                    n_pub += 1
            except Exception:
                continue
        counts[pub_name] = n_pub
        if n_pub:
            _log(f"  [ingest] {pub_name}: {n_pub} series")

    # 5. Maddison Project (gdppc, pop)
    n_mad = 0
    mad_files = _latest_vintages(vintages / "maddison")
    for code, path in mad_files.items():
        try:
            df = pd.read_parquet(path)
            if "country_iso3" not in df.columns or "year" not in df.columns:
                continue
            src_hash = _file_sha256(path)
            if "value" in df.columns:
                if lake.upsert_series(
                    f"maddison:{code}", "maddison", code,
                    df.rename(columns={"country_iso3": "entity_id"}),
                    source_file=str(path), source_sha256=src_hash,
                ):
                    n_mad += 1
            else:
                for col in ("gdppc", "pop"):
                    if col in df.columns:
                        sub = df[["country_iso3", "year", col]].rename(
                            columns={"country_iso3": "entity_id", col: "value"}
                        )
                        if lake.upsert_series(
                            f"maddison:{col}", "maddison", col, sub,
                            title=f"Maddison {col}",
                            source_file=str(path), source_sha256=src_hash,
                        ):
                            n_mad += 1
        except Exception:
            continue
    counts["maddison"] = n_mad
    _log(f"  [ingest] maddison: {n_mad} series")

    # 6. Jordà-Schularick-Taylor (JST) Macrohistory
    n_jst = 0
    jst_files = _latest_vintages(vintages / "jst")
    if jst_files:
        # Pick the fullest JST file or iterate all
        for code, path in jst_files.items():
            try:
                df = pd.read_parquet(path)
                if "country_iso3" not in df.columns or "year" not in df.columns:
                    continue
                src_hash = _file_sha256(path)
                skip = {"year", "country", "country_iso3", "ifs"}
                for col in df.columns:
                    if col in skip:
                        continue
                    if not pd.api.types.is_numeric_dtype(df[col]):
                        continue
                    sub = df[["country_iso3", "year", col]].rename(
                        columns={"country_iso3": "entity_id", col: "value"}
                    )
                    if lake.upsert_series(
                        f"jst:{col}", "jst", col, sub,
                        title=f"JST Macrohistory {col}",
                        source_file=str(path), source_sha256=src_hash,
                    ):
                        n_jst += 1
                if n_jst > 0:
                    break
            except Exception:
                continue
    counts["jst"] = n_jst
    _log(f"  [ingest] jst: {n_jst} series")

    # 7. Polity5
    n_pol = 0
    for code, path in _latest_vintages(vintages / "polity5").items():
        try:
            df = pd.read_parquet(path)
            ent_col = "country_iso3" if "country_iso3" in df.columns else (
                "country_iso3_polity" if "country_iso3_polity" in df.columns else None
            )
            if not ent_col or "year" not in df.columns:
                continue
            src_hash = _file_sha256(path)
            for col in ("polity2", "democ", "autoc", "xconst", "durable"):
                if col in df.columns:
                    sub = df[[ent_col, "year", col]].rename(
                        columns={ent_col: "entity_id", col: "value"}
                    )
                    # Filter Polity special missing codes (-66, -77, -88)
                    sub["value"] = pd.to_numeric(sub["value"], errors="coerce")
                    sub = sub[sub["value"] >= -10]
                    if lake.upsert_series(
                        f"polity5:{col}", "polity5", col, sub,
                        title=f"Polity5 {col}",
                        source_file=str(path), source_sha256=src_hash,
                    ):
                        n_pol += 1
            if n_pol > 0:
                break
        except Exception:
            continue
    counts["polity5"] = n_pol
    _log(f"  [ingest] polity5: {n_pol} series")

    # 8. OWID (single numeric indicator column per parquet)
    n_owid = 0
    for code, path in _latest_vintages(vintages / "owid").items():
        try:
            df = pd.read_parquet(path)
            if "country_iso3" not in df.columns or "year" not in df.columns:
                continue
            val_cols = [
                c for c in df.columns
                if c not in ("country_name", "country_iso3", "year", "entity", "code")
                and pd.api.types.is_numeric_dtype(df[c])
            ]
            if not val_cols:
                continue
            vcol = val_cols[0]
            sub = df[["country_iso3", "year", vcol]].rename(
                columns={"country_iso3": "entity_id", vcol: "value"}
            )
            if lake.upsert_series(
                f"owid:{code}", "owid", code, sub,
                title=vcol,
                source_file=str(path), source_sha256=_file_sha256(path),
            ):
                n_owid += 1
        except Exception:
            continue
    counts["owid"] = n_owid
    _log(f"  [ingest] owid: {n_owid} series")

    # 9. FRED (entity='USA', annual mean)
    n_fred = 0
    for code, path in _latest_vintages(vintages / "fred").items():
        try:
            df = pd.read_parquet(path)
            if not {"date", "value"}.issubset(df.columns):
                continue
            dt = pd.to_datetime(df["date"], errors="coerce")
            sub = pd.DataFrame({
                "entity_id": "USA",
                "year": dt.dt.year,
                "value": pd.to_numeric(df["value"], errors="coerce"),
            }).dropna()
            if lake.upsert_series(
                f"fred:{code}", "fred", code, sub,
                title=f"FRED {code}",
                source_file=str(path), source_sha256=_file_sha256(path),
            ):
                n_fred += 1
        except Exception:
            continue
    counts["fred"] = n_fred
    _log(f"  [ingest] fred: {n_fred} series")

    # 10. WITS tariffs (World partner)
    n_wits = 0
    for code, path in _latest_vintages(vintages / "wits").items():
        try:
            df = pd.read_parquet(path)
            if not {"country_iso3", "year", "value"}.issubset(df.columns):
                continue
            if "partner_iso3" in df.columns:
                w = df[df["partner_iso3"] == "WLD"]
                if not w.empty:
                    df = w
            sub = df[["country_iso3", "year", "value"]].rename(
                columns={"country_iso3": "entity_id"}
            )
            if lake.upsert_series(
                f"wits:{code}", "wits", code, sub,
                title=f"WITS {code}",
                source_file=str(path), source_sha256=_file_sha256(path),
            ):
                n_wits += 1
        except Exception:
            continue
    counts["wits"] = n_wits
    _log(f"  [ingest] wits: {n_wits} series")

    # 11. ieset-data curated corpus (annualised single-entity & multi-entity macro feeds)
    ieset_data_dir = legacy_root / "ieset-data"
    cat_db = ieset_data_dir / "catalog.duckdb"
    n_corpus = 0
    if cat_db.exists():
        cat_con = duckdb.connect(str(cat_db), read_only=True)
        try:
            rows = cat_con.execute(
                """
                SELECT id, source, title, frequency, units, country, path
                FROM series
                WHERE status = 'ok' AND rows > 0
                ORDER BY id
                """
            ).fetchall()
        finally:
            cat_con.close()
        for sid, src, title, freq, units, country, rel_path in rows:
            fpath = ieset_data_dir / rel_path
            if not fpath.exists():
                continue
            ent = normalise_entity(country) if country else None
            if not ent:
                continue
            try:
                df = pd.read_parquet(fpath)
                if not {"date", "value"}.issubset(df.columns):
                    continue
                dt = pd.to_datetime(df["date"], errors="coerce")
                sub = pd.DataFrame({
                    "entity_id": ent,
                    "year": dt.dt.year,
                    "value": pd.to_numeric(df["value"], errors="coerce"),
                }).dropna()
                # Filter out IMF WEO future forecasts > 2025
                if src == "IMF":
                    sub = sub[sub["year"] <= 2025]
                if lake.upsert_series(
                    f"corpus:{sid}", "corpus", sid, sub,
                    title=str(title or sid),
                    frequency=str(freq or "A"),
                    unit=str(units or ""),
                    source_file=str(fpath),
                    source_sha256=_file_sha256(fpath),
                ):
                    n_corpus += 1
            except Exception:
                continue
    counts["corpus"] = n_corpus
    _log(f"  [ingest] ieset-data corpus: {n_corpus} series")

    # 12. Expanded local publishers (BIS, ILOSTAT, Tax Foundation, OECD TaxStruct, WID, SF Fed)
    extra_counts = ingest_expanded_publishers(lake, legacy_root, verbose=verbose)
    counts.update(extra_counts)

    n_derived = materialize_derived_series(lake, verbose=verbose)
    counts["derived"] = n_derived

    return counts


def ingest_expanded_publishers(
    lake: DataLake,
    legacy_root: Path,
    *,
    verbose: bool = True,
) -> dict[str, int]:
    """Ingest BIS (housing/credit/policy rates), ILOSTAT (labour/wages), Tax Foundation,
    OECD Tax Structures, WID wealth concentration, and SF Fed monetary surprises."""
    vintages = legacy_root / "data" / "vintages"
    counts: dict[str, int] = {}

    def _log(msg: str) -> None:
        if verbose:
            print(msg, flush=True)

    # A. Tax Foundation ITCI, OECD TaxStruct, WID Concentration (all country_iso3, year, value)
    for folder, pub_prefix in [
        ("taxfoundation_itci", "tax"),
        ("oecd_taxstruct", "oecd_tax"),
        ("wid_concentration", "wid"),
    ]:
        n_ok = 0
        for code, path in _latest_vintages(vintages / folder).items():
            try:
                cols = pq.read_schema(path).names
                if not {"country_iso3", "year", "value"}.issubset(cols):
                    continue
                df = pd.read_parquet(path, columns=["country_iso3", "year", "value"]).rename(
                    columns={"country_iso3": "entity_id"}
                )
                if lake.upsert_series(
                    f"{pub_prefix}:{code}", pub_prefix, code, df,
                    title=f"{pub_prefix} {code}",
                    source_file=str(path), source_sha256=_file_sha256(path),
                ):
                    n_ok += 1
            except Exception:
                continue
        counts[pub_prefix] = n_ok
        if n_ok:
            _log(f"  [ingest] {pub_prefix}: {n_ok} series")

    # B. SF Fed Orthogonalized Monetary Policy Surprises (USA external monetary IV!)
    n_sf = 0
    for code, path in _latest_vintages(vintages / "sffed_surprises").items():
        try:
            df = pd.read_parquet(path)
            if not {"date", "value"}.issubset(df.columns):
                continue
            dt = pd.to_datetime(df["date"], errors="coerce")
            sub = pd.DataFrame({
                "entity_id": "USA",
                "year": dt.dt.year,
                "value": pd.to_numeric(df["value"], errors="coerce"),
            }).dropna()
            # Sum surprises within calendar year (standard Romer-Romer / Bauer-Swanson annualization)
            sub = sub.groupby(["entity_id", "year"], as_index=False)["value"].sum()
            if lake.upsert_series(
                f"sffed:{code.lower()}", "sffed", code.lower(), sub,
                title=f"SF Fed Monetary Surprise {code}",
                source_file=str(path), source_sha256=_file_sha256(path),
            ):
                n_sf += 1
        except Exception:
            continue
    counts["sffed"] = n_sf
    if n_sf:
        _log(f"  [ingest] sffed: {n_sf} series")

    # C. ILOSTAT (clean total-sex, total-age / youth slices)
    n_ilo = 0
    ilo_files = _latest_vintages(vintages / "ilostat")
    ilo_specs = [
        ("EAP_2WAP_SEX_AGE_RT_A", "lfp_total", "SEX_T", "AGE_YTHADULT_YGE15"),
        ("EAP_2WAP_SEX_AGE_RT_A", "lfp_female", "SEX_F", "AGE_YTHADULT_YGE15"),
        ("EAP_2WAP_SEX_AGE_RT_A", "lfp_youth", "SEX_T", "AGE_YTHADULT_Y15-24"),
        ("UNE_2EAP_SEX_AGE_RT_A", "unemp_total", "SEX_T", "AGE_YTHADULT_YGE15"),
        ("UNE_2EAP_SEX_AGE_RT_A", "unemp_youth", "SEX_T", "AGE_YTHADULT_Y15-24"),
        ("UNE_2EAP_SEX_AGE_RT_A", "unemp_female", "SEX_F", "AGE_YTHADULT_YGE15"),
        ("SDG_0111_SEX_AGE_RT_A", "working_poverty", "SEX_T", "AGE_YTHADULT_YGE15"),
        ("EMP_NIFL_SEX_RT", "informal_emp_rate", "SEX_T", None),
        ("EAR_EHRA_SEX_NB_A", "hourly_earnings", "SEX_T", None),
        ("SDG_0851_SEX_OCU_NB_A", "hourly_earnings_sdg", "SEX_T", "OCU_SKILL_TOTAL"),
    ]
    for stem, out_code, sex_val, c1_val in ilo_specs:
        path = ilo_files.get(stem)
        if not path:
            continue
        try:
            df = pd.read_parquet(path)
            if "country_iso3" not in df.columns:
                continue
            val_col = "value" if "value" in df.columns else "obs_value"
            yr_col = "year" if "year" in df.columns else "time"
            sub = df
            if "sex" in sub.columns and sex_val:
                sub = sub[sub["sex"] == sex_val]
            if "classif1" in sub.columns and c1_val:
                m = sub[sub["classif1"] == c1_val]
                if not m.empty:
                    sub = m
            clean = pd.DataFrame({
                "entity_id": sub["country_iso3"],
                "year": sub[yr_col],
                "value": sub[val_col],
            })
            if lake.upsert_series(
                f"ilo:{out_code}", "ilo", out_code, clean,
                title=f"ILOSTAT {out_code}",
                source_file=str(path), source_sha256=_file_sha256(path),
            ):
                n_ilo += 1
        except Exception:
            continue
    counts["ilo"] = n_ilo
    if n_ilo:
        _log(f"  [ingest] ilo: {n_ilo} series")

    # D. BIS Bulk (Central Bank Policy Rates, Real & Nominal House Prices, Credit/GDP, Debt Service)
    n_bis = 0
    bis_files = _latest_vintages(vintages / "bis_bulk")

    def _bis_ref_to_iso(series_col: pd.Series) -> pd.Series:
        # REF_AREA looks like "US: United States" or "US"
        return series_col.astype(str).str.split(":").str[0].str.strip()

    def _bis_period_to_year(series_col: pd.Series) -> pd.Series:
        return pd.to_numeric(series_col.astype(str).str.slice(0, 4), errors="coerce")

    # D1. Central bank policy rates
    if "WS_CBPOL" in bis_files:
        path = bis_files["WS_CBPOL"]
        try:
            df = pd.read_parquet(path, columns=["FREQ", "REF_AREA", "TIME_PERIOD", "OBS_VALUE"])
            m = df[df["FREQ"].astype(str).str.startswith("M")]
            if m.empty:
                m = df
            clean = pd.DataFrame({
                "entity_id": _bis_ref_to_iso(m["REF_AREA"]),
                "year": _bis_period_to_year(m["TIME_PERIOD"]),
                "value": pd.to_numeric(m["OBS_VALUE"], errors="coerce"),
            })
            if lake.upsert_series(
                "bis:cbpol", "bis", "cbpol", clean,
                title="BIS Central Bank Policy Rate (% p.a., annual avg)",
                source_file=str(path), source_sha256=_file_sha256(path),
            ):
                n_bis += 1
        except Exception:
            pass

    # D2. Selected Residential Property Prices (Real & Nominal Index 2010=100)
    if "WS_SPP" in bis_files:
        path = bis_files["WS_SPP"]
        try:
            cols = pq.read_schema(path).names
            need = [c for c in ["REF_AREA", "TIME_PERIOD", "OBS_VALUE", "VALUE", "UNIT_MEASURE"] if c in cols]
            df = pd.read_parquet(path, columns=need)
            if "UNIT_MEASURE" in df.columns:
                idx_df = df[df["UNIT_MEASURE"].astype(str).str.startswith("628")]
                if not idx_df.empty:
                    df = idx_df
            for vcode, out_name in [("R", "spp_real"), ("N", "spp_nom")]:
                sub = df[df["VALUE"].astype(str).str.startswith(vcode)] if "VALUE" in df.columns else df
                clean = pd.DataFrame({
                    "entity_id": _bis_ref_to_iso(sub["REF_AREA"]),
                    "year": _bis_period_to_year(sub["TIME_PERIOD"]),
                    "value": pd.to_numeric(sub["OBS_VALUE"], errors="coerce"),
                })
                if lake.upsert_series(
                    f"bis:{out_name}", "bis", out_name, clean,
                    title=f"BIS Residential Property Prices ({out_name}, 2010=100)",
                    source_file=str(path), source_sha256=_file_sha256(path),
                ):
                    n_bis += 1
        except Exception:
            pass

    # D3. Total Credit to Non-Financial Sector (% GDP: Private, Households, Non-Fin Corp, Gov)
    if "WS_TC" in bis_files:
        path = bis_files["WS_TC"]
        try:
            cols = pq.read_schema(path).names
            need = [c for c in ["REF_AREA", "TIME_PERIOD", "OBS_VALUE", "TC_BORROWERS", "TC_LENDERS", "UNIT_TYPE", "TC_ADJUST"] if c in cols]
            df = pd.read_parquet(path, columns=need)
            if "UNIT_TYPE" in df.columns:
                df = df[df["UNIT_TYPE"].astype(str).str.startswith("770")]  # % of GDP
            if "TC_LENDERS" in df.columns:
                df = df[df["TC_LENDERS"].astype(str).str.startswith("A")]  # All sectors
            if "TC_ADJUST" in df.columns:
                adj = df[df["TC_ADJUST"].astype(str).str.startswith("A")]
                if not adj.empty:
                    df = adj
            for bcode, out_name in [
                ("P", "credit_priv_gdp"),
                ("H", "credit_hh_gdp"),
                ("N", "credit_nfc_gdp"),
                ("G", "credit_gov_gdp"),
            ]:
                sub = df[df["TC_BORROWERS"].astype(str).str.startswith(bcode)] if "TC_BORROWERS" in df.columns else df
                clean = pd.DataFrame({
                    "entity_id": _bis_ref_to_iso(sub["REF_AREA"]),
                    "year": _bis_period_to_year(sub["TIME_PERIOD"]),
                    "value": pd.to_numeric(sub["OBS_VALUE"], errors="coerce"),
                })
                if lake.upsert_series(
                    f"bis:{out_name}", "bis", out_name, clean,
                    title=f"BIS Total Credit {out_name} (% GDP)",
                    source_file=str(path), source_sha256=_file_sha256(path),
                ):
                    n_bis += 1
        except Exception:
            pass

    # D4. Debt Service Ratios (Private Non-Financial Sector)
    if "WS_DSR" in bis_files:
        path = bis_files["WS_DSR"]
        try:
            cols = pq.read_schema(path).names
            need = [c for c in ["REF_AREA", "TIME_PERIOD", "OBS_VALUE", "BORROWERS_CTY"] if c in cols]
            df = pd.read_parquet(path, columns=need)
            if "BORROWERS_CTY" in df.columns:
                sub = df[df["BORROWERS_CTY"].astype(str).str.startswith("P")]
                if not sub.empty:
                    df = sub
            clean = pd.DataFrame({
                "entity_id": _bis_ref_to_iso(df["REF_AREA"]),
                "year": _bis_period_to_year(df["TIME_PERIOD"]),
                "value": pd.to_numeric(df["OBS_VALUE"], errors="coerce"),
            })
            if lake.upsert_series(
                "bis:dsr_priv", "bis", "dsr_priv", clean,
                title="BIS Private Sector Debt Service Ratio (%)",
                source_file=str(path), source_sha256=_file_sha256(path),
            ):
                n_bis += 1
        except Exception:
            pass

    counts["bis"] = n_bis
    if n_bis:
        _log(f"  [ingest] bis: {n_bis} series")

    return counts


def materialize_derived_series(lake: DataLake, *, verbose: bool = True) -> int:
    """Compute pure, deterministic real-level & structural derived series inside the lake.

    Eliminates cyclical GDP-denominator bias (e.g., real government spending per capita
    instead of G/GDP) and constructs canonical analytical variables (profit share,
    capital-labour ratio, Piketty r-g, pooled health share, real wages/house prices).
    """
    sql_defs: list[tuple[str, str, str, str]] = [
        (
            "derived:imf_real_gov_spend_pc",
            "IMF real general government expenditure per capita (GGX / (PCPI * LP))",
            "index_real_pc",
            """
            SELECT g.entity_id, g.year, g.value / (p.value * l.value) AS value
            FROM observations g
            JOIN observations p ON p.series_id='imf_weo:PCPI' AND p.entity_id=g.entity_id AND p.year=g.year
            JOIN observations l ON l.series_id='imf_weo:LP' AND l.entity_id=g.entity_id AND l.year=g.year
            WHERE g.series_id='imf_weo:GGX' AND g.value > 0 AND p.value > 0 AND l.value > 0
            """,
        ),
        (
            "derived:imf_real_gov_rev_pc",
            "IMF real general government revenue per capita (GGR / (PCPI * LP))",
            "index_real_pc",
            """
            SELECT g.entity_id, g.year, g.value / (p.value * l.value) AS value
            FROM observations g
            JOIN observations p ON p.series_id='imf_weo:PCPI' AND p.entity_id=g.entity_id AND p.year=g.year
            JOIN observations l ON l.series_id='imf_weo:LP' AND l.entity_id=g.entity_id AND l.year=g.year
            WHERE g.series_id='imf_weo:GGR' AND g.value > 0 AND p.value > 0 AND l.value > 0
            """,
        ),
        (
            "derived:wdi_real_gov_cons_pc",
            "Real general government final consumption per capita (constant USD)",
            "const_usd",
            """
            SELECT g.entity_id, g.year, (g.value / 100.0) * y.value AS value
            FROM observations g
            JOIN observations y ON y.series_id='wdi:NY.GDP.PCAP.KD' AND y.entity_id=g.entity_id AND y.year=g.year
            WHERE g.series_id='wdi:NE.CON.GOVT.ZS' AND g.value > 0 AND y.value > 0
            """,
        ),
        (
            "derived:wdi_real_priv_invest_pc",
            "Real private gross fixed capital formation per capita (constant USD)",
            "const_usd",
            """
            SELECT g.entity_id, g.year, (g.value / 100.0) * y.value AS value
            FROM observations g
            JOIN observations y ON y.series_id='wdi:NY.GDP.PCAP.KD' AND y.entity_id=g.entity_id AND y.year=g.year
            WHERE g.series_id='wdi:NE.GDI.FPRV.ZS' AND g.value > 0 AND y.value > 0
            """,
        ),
        (
            "derived:wdi_real_total_invest_pc",
            "Real gross fixed capital formation per capita (constant USD)",
            "const_usd",
            """
            SELECT g.entity_id, g.year, (g.value / 100.0) * y.value AS value
            FROM observations g
            JOIN observations y ON y.series_id='wdi:NY.GDP.PCAP.KD' AND y.entity_id=g.entity_id AND y.year=g.year
            WHERE g.series_id='wdi:NE.GDI.FTOT.ZS' AND g.value > 0 AND y.value > 0
            """,
        ),
        (
            "derived:wdi_real_health_pc",
            "Real current health expenditure per capita (constant USD)",
            "const_usd",
            """
            SELECT g.entity_id, g.year, (g.value / 100.0) * y.value AS value
            FROM observations g
            JOIN observations y ON y.series_id='wdi:NY.GDP.PCAP.KD' AND y.entity_id=g.entity_id AND y.year=g.year
            WHERE g.series_id='wdi:SH.XPD.CHEX.GD.ZS' AND g.value > 0 AND y.value > 0
            """,
        ),
        (
            "derived:wdi_pooled_health_share",
            "Non-out-of-pocket (public/pooled) share of health expenditure (%)",
            "pct",
            """
            SELECT entity_id, year, 100.0 - value AS value
            FROM observations
            WHERE series_id='wdi:SH.XPD.OOPC.CH.ZS' AND value >= 0 AND value <= 100
            """,
        ),
        (
            "derived:wdi_co2_per_gdp",
            "CO2 emissions per $1,000 constant GDP (tCO2 / $1k)",
            "tco2_per_1k_usd",
            """
            SELECT c.entity_id, c.year, c.value / (y.value / 1000.0) AS value
            FROM observations c
            JOIN observations y ON y.series_id='wdi:NY.GDP.PCAP.KD' AND y.entity_id=c.entity_id AND y.year=c.year
            WHERE c.series_id='wdi:EN.GHG.CO2.PC.CE.AR5' AND c.value > 0 AND y.value > 0
            """,
        ),
        (
            "derived:pwt_profit_share",
            "Capital / profit share of national income (1 - PWT labour share)",
            "share",
            """
            SELECT entity_id, year, 1.0 - value AS value
            FROM observations
            WHERE series_id='pwt:labsh' AND value > 0 AND value < 1
            """,
        ),
        (
            "derived:pwt_capital_labor_ratio",
            "Capital stock per employed worker (PWT rkna / employment)",
            "const_intl_usd",
            """
            SELECT k.entity_id, k.year, k.value / (g.value / e.value) AS value
            FROM observations k
            JOIN observations g ON g.series_id='pwt:rgdpna' AND g.entity_id=k.entity_id AND g.year=k.year
            JOIN observations e ON e.series_id='pwt:rgdpo_per_emp' AND e.entity_id=k.entity_id AND e.year=k.year
            WHERE k.series_id='pwt:rkna' AND k.value > 0 AND g.value > 0 AND e.value > 0
            """,
        ),
        (
            "derived:jst_real_gov_spend_pc",
            "JST real government expenditure per capita (1870-2020)",
            "index_real_pc",
            """
            SELECT g.entity_id, g.year, g.value / (p.value * l.value) AS value
            FROM observations g
            JOIN observations p ON p.series_id='jst:cpi' AND p.entity_id=g.entity_id AND p.year=g.year
            JOIN observations l ON l.series_id='jst:pop' AND l.entity_id=g.entity_id AND l.year=g.year
            WHERE g.series_id='jst:expenditure' AND g.value > 0 AND p.value > 0 AND l.value > 0
            """,
        ),
        (
            "derived:jst_real_gov_rev_pc",
            "JST real government revenue per capita (1870-2020)",
            "index_real_pc",
            """
            SELECT g.entity_id, g.year, g.value / (p.value * l.value) AS value
            FROM observations g
            JOIN observations p ON p.series_id='jst:cpi' AND p.entity_id=g.entity_id AND p.year=g.year
            JOIN observations l ON l.series_id='jst:pop' AND l.entity_id=g.entity_id AND l.year=g.year
            WHERE g.series_id='jst:revenue' AND g.value > 0 AND p.value > 0 AND l.value > 0
            """,
        ),
        (
            "derived:jst_real_hp",
            "JST real house price index (hpnom / cpi)",
            "index",
            """
            SELECT h.entity_id, h.year, h.value / p.value AS value
            FROM observations h
            JOIN observations p ON p.series_id='jst:cpi' AND p.entity_id=h.entity_id AND p.year=h.year
            WHERE h.series_id='jst:hpnom' AND h.value > 0 AND p.value > 0
            """,
        ),
        (
            "derived:jst_real_wage",
            "JST real wage index (wage / cpi)",
            "index",
            """
            SELECT w.entity_id, w.year, w.value / p.value AS value
            FROM observations w
            JOIN observations p ON p.series_id='jst:cpi' AND p.entity_id=w.entity_id AND p.year=w.year
            WHERE w.series_id='jst:wage' AND w.value > 0 AND p.value > 0
            """,
        ),
        (
            "derived:jst_credit_to_gdp",
            "JST private bank credit to GDP (%, 100 * tloans / gdp)",
            "pct_gdp",
            """
            SELECT c.entity_id, c.year, 100.0 * c.value / g.value AS value
            FROM observations c
            JOIN observations g ON g.series_id='jst:gdp' AND g.entity_id=c.entity_id AND g.year=c.year
            WHERE c.series_id='jst:tloans' AND c.value > 0 AND g.value > 0
            """,
        ),
        (
            "derived:jst_gov_deficit_gdp",
            "JST government fiscal deficit (% GDP, 100 * (exp - rev) / gdp)",
            "pct_gdp",
            """
            SELECT e.entity_id, e.year, 100.0 * (e.value - r.value) / g.value AS value
            FROM observations e
            JOIN observations r ON r.series_id='jst:revenue' AND r.entity_id=e.entity_id AND r.year=e.year
            JOIN observations g ON g.series_id='jst:gdp' AND g.entity_id=e.entity_id AND g.year=e.year
            WHERE e.series_id='jst:expenditure' AND g.value > 0
            """,
        ),
        (
            "derived:jst_r_minus_g",
            "Piketty r - g gap (JST real total return on capital minus real GDP/cap growth)",
            "rate_diff",
            """
            WITH g_growth AS (
                SELECT entity_id, year,
                       (value - LAG(value) OVER (PARTITION BY entity_id ORDER BY year))
                       / NULLIF(LAG(value) OVER (PARTITION BY entity_id ORDER BY year), 0) AS g_rate,
                       year - LAG(year) OVER (PARTITION BY entity_id ORDER BY year) AS yr_diff
                FROM observations
                WHERE series_id='jst:rgdpmad' AND value > 0
            )
            SELECT r.entity_id, r.year, r.value - g.g_rate AS value
            FROM observations r
            JOIN g_growth g ON g.entity_id=r.entity_id AND g.year=r.year AND g.yr_diff=1
            WHERE r.series_id='jst:capital_tr'
            """,
        ),
        (
            "derived:jst_debt_sovereign_only",
            "JST public debt/GDP in floating/non-pegged sovereign currency regimes (peg == 0)",
            "pct_gdp",
            """
            SELECT d.entity_id, d.year, d.value AS value
            FROM observations d
            JOIN observations p ON p.series_id='jst:peg' AND p.entity_id=d.entity_id AND p.year=d.year
            WHERE d.series_id='jst:debtgdp' AND p.value = 0
            """,
        ),
        (
            "derived:jst_debt_pegged_only",
            "JST public debt/GDP in pegged / fixed-FX / currency-union regimes (peg == 1)",
            "pct_gdp",
            """
            SELECT d.entity_id, d.year, d.value AS value
            FROM observations d
            JOIN observations p ON p.series_id='jst:peg' AND p.entity_id=d.entity_id AND p.year=d.year
            WHERE d.series_id='jst:debtgdp' AND p.value = 1
            """,
        ),
    ]

    n_ok = 0
    for sid, title, unit, sql in sql_defs:
        try:
            df = lake.con.execute(sql).fetchdf()
            raw_code = sid.split(":", 1)[1]
            if lake.upsert_series(
                sid, "derived", raw_code, df,
                title=title, unit=unit,
                source_file="sql://ieset/lake.py#materialize_derived_series",
                source_sha256=hashlib.sha256(sql.strip().encode("utf-8")).hexdigest(),
            ):
                n_ok += 1
        except Exception as exc:
            if verbose:
                print(f"  [derive] WARN {sid}: {exc}", flush=True)
    if verbose:
        print(f"  [derive] materialized {n_ok}/{len(sql_defs)} derived real-level series", flush=True)
    return n_ok
