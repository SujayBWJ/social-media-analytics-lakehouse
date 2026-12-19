"""Tests for P14 Bronze layer ingestion."""
from pathlib import Path

from common.medallion import Layers, read_bronze
from p14_social_media.bronze import SOURCES, bronze

PROJECT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = PROJECT_DIR / "sample_data"


def test_bronze_sample_ingestion(tmp_path):
    layers = Layers(tmp_path, landing_dir=SAMPLE_DIR)
    manifest = bronze(layers)

    assert set(manifest["source"]) == set(SOURCES)
    assert (layers.reports / "bronze_manifest.json").exists()

    counts = manifest.set_index("source")["rows"].to_dict()
    assert counts == {
        "accounts": 2,
        "campaigns": 2,
        "sentiment_lexicon": 7,
        "posts": 4,
        "post_metrics": 10,
        "comments": 6,
    }

    for src in SOURCES:
        assert (layers.bronze / src / "part-00000.parquet").exists()
        df = read_bronze(layers, src)
        assert {"_source_file", "_ingested_at", "_batch_id"}.issubset(df.columns)
