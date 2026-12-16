"""Reusable building blocks for Bronze -> Silver -> Gold (medallion) pipelines.

Bronze : raw files ingested as-is (all columns as strings) + audit columns, stored as Parquet parts.
Silver : typed, standardized, de-duplicated, validated data. Bad rows go to quarantine with a reason.
Gold   : business-level aggregates / KPIs published as Parquet + CSV for BI tools.
"""
import json
import logging
import shutil
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .io import SUPPORTED, iter_frames

log = logging.getLogger("medallion")

AUDIT_COLS = ["_source_file", "_ingested_at", "_batch_id"]
DEFAULT_DATE_FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%d/%m/%Y %H:%M", "%d/%m/%Y"]
NULL_TOKENS = ["", "nan", "NaN", "None", "null", "NULL", "<NA>"]
BOOL_MAP = {"true": True, "t": True, "1": True, "1.0": True, "yes": True, "y": True,
            "false": False, "f": False, "0": False, "0.0": False, "no": False, "n": False}


@dataclass(frozen=True)
class Layers:
    data_root: Path
    landing_dir: Path | None = None

    @property
    def landing(self) -> Path:
        return Path(self.landing_dir) if self.landing_dir else Path(self.data_root) / "landing"

    @property
    def bronze(self) -> Path:
        return Path(self.data_root) / "bronze"

    @property
    def silver(self) -> Path:
        return Path(self.data_root) / "silver"

    @property
    def gold(self) -> Path:
        return Path(self.data_root) / "gold"

    @property
    def quarantine(self) -> Path:
        return Path(self.data_root) / "quarantine"

    @property
    def reports(self) -> Path:
        return Path(self.data_root) / "reports"


def reset_dir(path):
    path = Path(path)
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    return path


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")
    return path


def normalize_column(name):
    return str(name).strip().lower().replace(" ", "_").replace("-", "_").replace(".", "_")


# ----------------------------------------------------------------------------- Bronze
def ingest_bronze(layers, sources):
    """Ingest every supported file under landing/<source>/ into bronze/<source>/part-*.parquet."""
    batch_id = uuid.uuid4().hex[:12]
    ingested_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    manifest = []
    for source in sources:
        src_dir = layers.landing / source
        files = sorted(p for p in src_dir.glob("*") if p.suffix.lower() in SUPPORTED) if src_dir.exists() else []
        if not files:
            raise FileNotFoundError(f"No input files for source '{source}' in {src_dir}")
        out_dir = reset_dir(layers.bronze / source)
        part = 0
        for f in files:
            rows = 0
            for chunk in iter_frames(f):
                chunk = chunk.astype("string")
                chunk.columns = [normalize_column(c) for c in chunk.columns]
                chunk["_source_file"] = f.name
                chunk["_ingested_at"] = ingested_at
                chunk["_batch_id"] = batch_id
                chunk.to_parquet(out_dir / f"part-{part:05d}.parquet", index=False)
                part += 1
                rows += len(chunk)
            manifest.append({"source": source, "file": f.name, "format": f.suffix[1:],
                             "mb": round(f.stat().st_size / 1024 ** 2, 2), "rows": rows})
            log.info("bronze <- %s/%s (%s rows)", source, f.name, f"{rows:,}")
    write_json(layers.reports / "bronze_manifest.json", manifest)
    return pd.DataFrame(manifest)


# ----------------------------------------------------------------------------- IO helpers
def read_layer(path):
    path = Path(path)
    if path.is_dir():
        parts = sorted(path.glob("*.parquet"))
        if not parts:
            raise FileNotFoundError(f"No parquet parts in {path}")
        return pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
    return pd.read_parquet(path)


def read_bronze(layers, source):
    return read_layer(layers.bronze / source)


def write_table(df, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)
    return path


def read_silver(layers, name):
    return pd.read_parquet(layers.silver / f"{name}.parquet")


def read_quarantine(layers, name):
    return pd.read_parquet(layers.quarantine / f"{name}.parquet")


def read_gold(layers, name):
    return pd.read_parquet(layers.gold / f"{name}.parquet")


def publish_gold(layers, tables):
    """Write every gold table as Parquet (for engines) and CSV (for BI / Excel users)."""
    layers.gold.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        if not isinstance(df.index, pd.RangeIndex):
            df = df.reset_index()
        tables[name] = df
        df.to_parquet(layers.gold / f"{name}.parquet", index=False)
        df.to_csv(layers.gold / f"{name}.csv", index=False)
        log.info("gold -> %s (%s rows)", name, f"{len(df):,}")
    return tables


# ----------------------------------------------------------------------------- Silver
def to_number(s):
    return pd.to_numeric(s.astype(str).str.strip().str.replace(",", "", regex=False), errors="coerce")


def parse_dates(s, formats=None):
    """Parse strings that may arrive in several formats; unparseable values become NaT."""
    raw = s.astype(str).str.strip()
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    for fmt in formats or DEFAULT_DATE_FORMATS:
        missing = out.isna()
        if not missing.any():
            break
        out[missing] = pd.to_datetime(raw[missing], format=fmt, errors="coerce")
    return out


def cast_columns(df, schema):
    """Enforce a schema. spec: 'int' | 'float' | 'str' | 'bool' | 'epoch' | 'datetime' | ('datetime', [formats])."""
    out = pd.DataFrame(index=df.index)
    for col, spec in schema.items():
        kind, fmts = (spec, None) if isinstance(spec, str) else spec
        if col in df.columns:
            s = df[col]
        else:
            log.warning("column '%s' missing from input; filled with nulls", col)
            s = pd.Series(pd.NA, index=df.index, dtype="string")
        if kind == "int":
            v = to_number(s)
            out[col] = v.where(v % 1 == 0).astype("Int64")
        elif kind == "float":
            out[col] = to_number(s)
        elif kind == "datetime":
            out[col] = parse_dates(s, fmts)
        elif kind == "epoch":
            out[col] = pd.to_datetime(to_number(s), unit="s", errors="coerce")
        elif kind == "bool":
            out[col] = s.astype("string").str.strip().str.lower().map(BOOL_MAP).astype("boolean")
        elif kind == "str":
            out[col] = s.astype("string").str.strip().replace(NULL_TOKENS, pd.NA)
        else:
            raise ValueError(f"Unknown type '{kind}' for column '{col}'")
    return out


def standardize(s, mapping):
    """Map messy categorical values (case/whitespace/synonyms) to canonical ones; unknown -> NA."""
    return s.astype("string").str.strip().str.lower().map(mapping).astype("string")


def dedupe(df, keys):
    order = [c for c in ("_ingested_at", "_source_file") if c in df.columns]
    if order:
        df = df.sort_values(order, kind="stable")
    return df.drop_duplicates(subset=keys, keep="last")


def split_valid(df, rules):
    """rules: {rule_name: boolean mask where True = valid}. Returns (valid, rejected_with_reason)."""
    reasons = pd.Series("", index=df.index, dtype=object)
    for name, ok in rules.items():
        ok = pd.Series(ok, index=df.index).fillna(False).astype(bool)
        reasons = reasons.where(ok, reasons + f"{name};")
    bad = reasons.ne("")
    return df[~bad].copy(), df[bad].assign(_reject_reason=reasons[bad])


def build_silver(layers, raw, table, schema, keys, transform=None, rules=None, report=None):
    """Standard silver flow: cast -> transform -> dedupe -> validate -> write silver + quarantine.

    Pass schema=None when `raw` is already typed (e.g. a table derived from other silver tables).
    """
    typed = raw.copy() if schema is None else cast_columns(raw, schema)
    for col in AUDIT_COLS:
        if col in raw.columns:
            typed[col] = raw[col]
    input_rows = len(typed)
    if transform is not None:
        typed = transform(typed)
    typed = dedupe(typed, keys)
    valid, rejected = split_valid(typed, rules(typed) if rules else {})
    valid = valid.reset_index(drop=True)
    write_table(valid, layers.silver / f"{table}.parquet")
    write_table(rejected.reset_index(drop=True), layers.quarantine / f"{table}.parquet")
    entry = {
        "table": table,
        "input_rows": input_rows,
        "duplicates_removed": input_rows - len(typed),
        "rejected": len(rejected),
        "valid": len(valid),
        "valid_pct": round(100 * len(valid) / max(input_rows, 1), 2),
        "reject_reasons": {k: int(v) for k, v in rejected["_reject_reason"].value_counts().head(10).items()},
    }
    log.info("silver -> %s valid=%s rejected=%s dups=%s", table, f"{len(valid):,}", f"{len(rejected):,}",
             f"{entry['duplicates_removed']:,}")
    if report is not None:
        report.append(entry)
    return valid


def save_report(layers, report):
    write_json(layers.reports / "silver_dq_report.json", report)
    return pd.DataFrame(report)
