"""Format-agnostic readers used by the Bronze layer.

Supported landing formats: CSV, TSV, PSV (pipe), JSON Lines, JSON, XML, Parquet, Excel.
Nested JSON objects are flattened to `parent_child` columns.
"""
import json
from pathlib import Path

import pandas as pd

DELIMITED = {".csv": ",", ".tsv": "\t", ".psv": "|"}
SUPPORTED = set(DELIMITED) | {".jsonl", ".json", ".xml", ".parquet", ".xlsx"}


def flatten(df):
    for col in list(df.columns):
        if df[col].map(lambda v: isinstance(v, dict)).any():
            records = df[col].map(lambda v: v if isinstance(v, dict) else {}).tolist()
            flat = pd.json_normalize(records, sep="_").add_prefix(f"{col}_")
            flat.index = df.index
            df = df.drop(columns=col).join(flat)
    return df


def iter_frames(path, chunksize=250_000):
    """Yield DataFrames from any supported file; big text files are streamed in chunks."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext in DELIMITED:
        yield from pd.read_csv(path, sep=DELIMITED[ext], dtype=str, chunksize=chunksize)
    elif ext == ".jsonl":
        with pd.read_json(path, lines=True, dtype=False, convert_dates=False, chunksize=chunksize) as reader:
            for chunk in reader:
                yield flatten(chunk)
    elif ext == ".json":
        yield pd.json_normalize(json.loads(path.read_text(encoding="utf-8")), sep="_")
    elif ext == ".xml":
        yield pd.read_xml(path, parser="etree", dtype=str)
    elif ext == ".parquet":
        yield pd.read_parquet(path)
    elif ext == ".xlsx":
        yield pd.read_excel(path, dtype=str)
    else:
        raise ValueError(f"Unsupported file format: {path.name}")
