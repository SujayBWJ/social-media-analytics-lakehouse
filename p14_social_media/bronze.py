"""Bronze layer ingestion for P14 Social Media Analytics."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.medallion import Layers, ingest_bronze

SOURCES = [
    "accounts",
    "campaigns",
    "sentiment_lexicon",
    "posts",
    "post_metrics",
    "comments",
]


def bronze(layers):
    """Ingest all 6 landing sources into Bronze Parquet files."""
    return ingest_bronze(layers, SOURCES)


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent
    if "--sample" in sys.argv:
        layers = Layers(project_dir / "data_sample", landing_dir=project_dir / "sample_data")
    else:
        layers = Layers(project_dir / "data")
    print(bronze(layers).to_string(index=False))
