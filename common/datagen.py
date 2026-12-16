"""Helpers to generate large, realistic *and dirty* landing-zone files.

Every project's generate_data.py builds DataFrame chunks and uses these helpers to
stream them to disk until a target size (MB) is reached.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

MB = 1024 * 1024
DELIMS = {"csv": ",", "tsv": "\t", "psv": "|"}


def _prepare(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    return path


def _clean(v):
    if v is None or v is pd.NA or v is pd.NaT:
        return None
    if isinstance(v, (float, np.floating)):
        return None if np.isnan(v) else float(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.bool_):
        return bool(v)
    return v


def nest(record):
    """Turn {'device__type': 'x'} into {'device': {'type': 'x'}} for nested JSON output."""
    out = {}
    for key, value in record.items():
        value = _clean(value)
        if "__" in key:
            parent, child = key.split("__", 1)
            out.setdefault(parent, {})[child] = value
        else:
            out[key] = value
    return out


def append_chunk(df, path, fmt, first):
    if fmt in DELIMS:
        df.to_csv(path, sep=DELIMS[fmt], index=False, header=first, mode="w" if first else "a")
    elif fmt == "jsonl":
        with open(path, "a", encoding="utf-8") as fh:
            for rec in df.to_dict(orient="records"):
                fh.write(json.dumps(nest(rec), default=str) + "\n")
    else:
        raise ValueError(f"{fmt} cannot be appended; use write_file")


def fill_until(path, make_chunk, target_mb, fmt="csv", chunk_rows=20_000, seed=0):
    """Append chunks from make_chunk(rng, start_id, n) until file >= target_mb. Returns rows generated."""
    path = _prepare(path)
    rng = np.random.default_rng(seed)
    target, i = target_mb * MB, 0
    while i == 0 or path.stat().st_size < target:
        append_chunk(make_chunk(rng, i * chunk_rows, chunk_rows), path, fmt, first=(i == 0))
        i += 1
    return i * chunk_rows


def write_file(df, path, fmt):
    """Write a whole DataFrame in parquet / xlsx / xml / json / csv / tsv / psv / jsonl."""
    path = _prepare(path)
    if fmt == "parquet":
        df.astype("string").to_parquet(path, index=False)
    elif fmt == "xlsx":
        df.to_excel(path, index=False)
    elif fmt == "xml":
        df.astype("string").fillna("").to_xml(path, index=False, parser="etree", root_name="records", row_name="record")
    elif fmt == "json":
        path.write_text(json.dumps([nest(r) for r in df.to_dict(orient="records")], default=str, indent=1), encoding="utf-8")
    else:
        append_chunk(df, path, fmt, first=True)
    return path


def dirty(df, rng, rate=0.01, nulls=(), corrupt=None, dup_rate=None):
    """Inject realistic data-quality issues: nulls, corrupt values and duplicate rows."""
    df = df.copy()
    n = len(df)
    for col in nulls:
        df[col] = df[col].astype(object)
        df.loc[rng.random(n) < rate, col] = None
    for col, bad in (corrupt or {}).items():
        df[col] = df[col].astype(object)
        mask = rng.random(n) < rate
        values = np.array(bad if isinstance(bad, list) else [bad], dtype=object)
        df.loc[mask, col] = rng.choice(values, int(mask.sum()))
    dups = df.iloc[np.flatnonzero(rng.random(n) < (rate if dup_rate is None else dup_rate))]
    return pd.concat([df, dups], ignore_index=True)


def variants(canonical, mapping, rng):
    """Replace each canonical value with a random messy spelling, e.g. {'final': ['final', 'FINAL', 'end-term']}."""
    canonical = np.asarray(canonical, dtype=object)
    out = canonical.copy()
    for key, options in mapping.items():
        mask = canonical == key
        out[mask] = rng.choice(np.array(options, dtype=object), int(mask.sum()))
    return out


def ids(prefix, numbers, width=5):
    return np.char.add(prefix, np.char.zfill(np.asarray(numbers).astype(str), width)).astype(object)


def fmt_dates(values, rng, fmt="%Y-%m-%d", alt_fmt="%d/%m/%Y", alt_rate=0.05):
    """Format datetimes as strings, a small share in an alternative format (schema drift)."""
    s = pd.Series(pd.to_datetime(values))
    out = s.dt.strftime(fmt).to_numpy(dtype=object)
    alt = rng.random(len(s)) < alt_rate
    out[alt] = s[alt].dt.strftime(alt_fmt).to_numpy(dtype=object)
    return out


def sizes(landing):
    landing = Path(landing)
    rows = [{"file": str(p.relative_to(landing)), "format": p.suffix[1:], "mb": round(p.stat().st_size / MB, 2)}
            for p in sorted(landing.rglob("*")) if p.is_file()]
    df = pd.DataFrame(rows, columns=["file", "format", "mb"])
    total = pd.DataFrame([{"file": "TOTAL", "format": "", "mb": round(df["mb"].sum(), 2)}])
    return pd.concat([df, total], ignore_index=True)


def cli(generate, project_dir):
    parser = argparse.ArgumentParser(description="Generate landing-zone input files")
    parser.add_argument("--target-mb", type=float, default=100)
    parser.add_argument("--out", type=Path, default=Path(project_dir) / "data" / "landing")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generate(args.out, target_mb=args.target_mb, seed=args.seed)
    print(sizes(args.out).to_string(index=False))
