"""Tests for P14 Gold business KPIs and analytical tables."""
from pathlib import Path

from common.medallion import Layers
from p14_social_media.bronze import bronze
from p14_social_media.gold import gold
from p14_social_media.silver import silver

PROJECT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = PROJECT_DIR / "sample_data"


def test_gold_sample_kpis(tmp_path):
    layers = Layers(tmp_path, landing_dir=SAMPLE_DIR)
    bronze(layers)
    silver(layers)
    tables = gold(layers)

    expected_tables = {
        "post_performance",
        "best_time_to_post",
        "hashtag_performance",
        "content_type_summary",
        "comment_sentiment_by_post",
        "campaign_roi",
        "moderation_queue",
    }
    assert set(tables.keys()) == expected_tables
    for name in expected_tables:
        assert (layers.gold / f"{name}.parquet").exists()
        assert (layers.gold / f"{name}.csv").exists()

    perf = tables["post_performance"].set_index("post_id")
    assert perf.loc["PST0000001", "final_views"] == 5000
    assert perf.loc["PST0000001", "total_engagements"] == 500
    assert perf.loc["PST0000001", "engagement_rate_pct"] == 10.0
    assert perf.loc["PST0000001", "virality_pct"] == 1.0
    assert perf.loc["PST0000001", "hours_to_50pct"] == 2

    roi = tables["campaign_roi"].set_index("campaign_id")
    assert roi.loc["CMP001", "post_count"] == 1
    assert roi.loc["CMP001", "cost_per_engagement_inr"] == 100.0
    assert roi.loc["CMP001", "cpm_inr"] == 10000.0

    hashtags = tables["hashtag_performance"].set_index("hashtag")
    assert hashtags.loc["#tech", "post_count"] == 2

    mod_q = tables["moderation_queue"]
    assert mod_q["comment_id"].tolist() == ["CM000000003"]
    assert bool(mod_q.loc[0, "is_toxic"]) is True
