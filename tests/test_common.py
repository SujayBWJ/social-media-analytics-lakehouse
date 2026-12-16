import numpy as np
import pandas as pd
import pytest

from common.datagen import dirty, fill_until, fmt_dates, nest, write_file
from common.io import flatten, iter_frames
from common.medallion import (Layers, build_silver, cast_columns, dedupe, ingest_bronze, parse_dates,
                              read_bronze, split_valid, standardize)


def test_cast_columns_handles_dirty_values():
    raw = pd.DataFrame({"a": ["1", "2.0", "x", None], "b": ["1,234.5", "abc", "3", ""],
                        "c": ["yes", "N", "true", "maybe"], "d": ["2024-01-05", "05/01/2024", "bad", None]},
                       dtype="string")
    out = cast_columns(raw, {"a": "int", "b": "float", "c": "bool", "d": "datetime", "e": "str"})
    assert out["a"].tolist()[:2] == [1, 2] and out["a"].isna().sum() == 2
    assert out["b"].iloc[0] == 1234.5 and np.isnan(out["b"].iloc[1])
    assert out["c"].tolist()[:3] == [True, False, True] and pd.isna(out["c"].iloc[3])
    assert out["d"].iloc[0] == out["d"].iloc[1] == pd.Timestamp("2024-01-05")
    assert out["e"].isna().all()


def test_epoch_cast():
    out = cast_columns(pd.DataFrame({"t": ["0", "86400"]}, dtype="string"), {"t": "epoch"})
    assert out["t"].tolist() == [pd.Timestamp("1970-01-01"), pd.Timestamp("1970-01-02")]


def test_parse_dates_custom_formats():
    s = pd.Series(["2024-03-01 10:00:00", "01/03/2024 10:00"])
    assert parse_dates(s, ["%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"]).nunique() == 1


def test_standardize():
    s = pd.Series([" Male", "f", "unknown"], dtype="string")
    out = standardize(s, {"male": "M", "f": "F"})
    assert out.tolist()[:2] == ["M", "F"] and pd.isna(out.iloc[2])


def test_split_valid_and_dedupe():
    df = pd.DataFrame({"id": [1, 1, 2, 3], "v": [5, 5, -1, None], "_ingested_at": "t", "_source_file": "f"})
    df = dedupe(df, ["id"])
    valid, bad = split_valid(df, {"positive": df["v"] > 0})
    assert valid["id"].tolist() == [1]
    assert bad["_reject_reason"].eq("positive;").all()


def test_nest_and_flatten_roundtrip():
    rec = nest({"id": 1, "device__type": "rfid", "x": np.nan})
    assert rec == {"id": 1, "device": {"type": "rfid"}, "x": None}
    flat = flatten(pd.DataFrame([rec]))
    assert "device_type" in flat.columns


def test_dirty_adds_duplicates_and_nulls():
    rng = np.random.default_rng(0)
    df = dirty(pd.DataFrame({"a": range(1000)}), rng, rate=0.1, nulls=["a"])
    assert len(df) > 1000 and df["a"].isna().any()


def test_fmt_dates_alt_format():
    rng = np.random.default_rng(0)
    out = fmt_dates(pd.date_range("2024-01-01", periods=200), rng, alt_rate=0.5)
    assert any("/" in v for v in out) and any("-" in v for v in out)


@pytest.mark.parametrize("fmt", ["csv", "tsv", "psv", "jsonl", "json", "xml", "parquet", "xlsx"])
def test_every_format_roundtrips_through_bronze_reader(tmp_path, fmt):
    df = pd.DataFrame({"id": [1, 2], "name": ["a", "b"], "meta__tag": ["x", "y"]})
    path = write_file(df, tmp_path / f"f.{fmt}", fmt)
    back = pd.concat(list(iter_frames(path)))
    assert len(back) == 2 and "id" in back.columns


def test_fill_until_reaches_target(tmp_path):
    make = lambda rng, start, n: pd.DataFrame({"id": np.arange(start, start + n), "v": rng.random(n)})
    rows = fill_until(tmp_path / "x.csv", make, target_mb=0.2, chunk_rows=2_000)
    assert (tmp_path / "x.csv").stat().st_size >= 0.2 * 1024 ** 2 and rows % 2_000 == 0


def test_haversine_known_distance():
    from common.geo import haversine_km
    assert haversine_km(0, 0, 0, 1) == pytest.approx(111.19, abs=0.05)
    assert haversine_km([28.556], [77.100], [28.556], [77.100])[0] == 0


def test_build_silver_without_schema(tmp_path):
    df = pd.DataFrame({"id": [1, 2, 2], "v": [1.0, -1.0, -1.0]})
    report = []
    valid = build_silver(Layers(tmp_path), df, "t", None, ["id"], rules=lambda d: {"neg": d["v"] > 0}, report=report)
    assert valid["id"].tolist() == [1] and report[0]["duplicates_removed"] == 1


def test_bronze_and_silver_end_to_end(tmp_path):
    lay = Layers(tmp_path)
    write_file(pd.DataFrame({"id": ["1", "1", "2"], "amt": ["10", "10", "-3"]}), lay.landing / "src" / "a.csv", "csv")
    write_file(pd.DataFrame({"id": ["3"], "amt": ["7"]}), lay.landing / "src" / "b.jsonl", "jsonl")
    manifest = ingest_bronze(lay, ["src"])
    assert manifest["rows"].sum() == 4
    raw = read_bronze(lay, "src")
    report = []
    valid = build_silver(lay, raw, "t", {"id": "int", "amt": "float"}, ["id"],
                         rules=lambda d: {"neg": d["amt"] > 0}, report=report)
    assert sorted(valid["id"].tolist()) == [1, 3]
    assert report[0]["duplicates_removed"] == 1 and report[0]["rejected"] == 1
