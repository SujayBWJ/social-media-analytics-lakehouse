from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from common.medallion import Layers, read_gold, read_quarantine, read_silver
from p14_social_media.dashboard import dashboard
from p14_social_media.generate_data import generate
from p14_social_media.pipeline import (
    bronze,
    extract_hashtags,
    flag_non_monotonic,
    gold,
    score_comments,
    silver,
)

PROJECT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = PROJECT_DIR / "sample_data"


# ----------------------------------------------------------------------------- Unit tests
@pytest.mark.parametrize(
    "caption,expected",
    [
        ("Festive drop is here #Festive #tech", "#festive #tech"),
        ("Double #AI #ai #Python!", "#ai #python"),
        ("No hashtags here", ""),
        ("", ""),
        (None, ""),
    ],
)
def test_extract_hashtags(caption, expected):
    assert extract_hashtags(caption) == expected


def test_flag_non_monotonic():
    df = pd.DataFrame(
        {
            "post_id": ["P1", "P1", "P1", "P2", "P2"],
            "hours_since_post": [1, 2, 3, 1, 2],
            "snapshot_ts": pd.to_datetime(
                [
                    "2024-01-01 01:00:00",
                    "2024-01-01 02:00:00",
                    "2024-01-01 03:00:00",
                    "2024-01-01 01:00:00",
                    "2024-01-01 02:00:00",
                ]
            ),
            "views": [100.0, 200.0, 300.0, 50.0, np.nan],
            "likes": [10.0, 30.0, 20.0, 5.0, 10.0],
            "comments": [1.0, 2.0, 3.0, 1.0, 2.0],
            "shares": [1.0, 2.0, 3.0, 0.0, 1.0],
        }
    )
    mask = flag_non_monotonic(df)
    assert mask.tolist() == [True, True, False, True, True]


@pytest.mark.parametrize(
    "text,expected_score,expected_toxic",
    [
        ("Love this so much 😍", 1.0, False),
        ("great launch but delivery was terrible", -0.1, False),
        ("you idiot this is boring", -0.8, True),
        ("when is the price update", 0.0, False),
        (None, 0.0, False),
    ],
)
def test_score_comments(text, expected_score, expected_toxic):
    lexicon = pd.DataFrame(
        [
            {"term": "love", "polarity": 1, "weight": 1.0, "is_toxic": False},
            {"term": "great", "polarity": 1, "weight": 0.8, "is_toxic": False},
            {"term": "😍", "polarity": 1, "weight": 1.0, "is_toxic": False},
            {"term": "terrible", "polarity": -1, "weight": 1.0, "is_toxic": False},
            {"term": "boring", "polarity": -1, "weight": 0.6, "is_toxic": False},
            {"term": "idiot", "polarity": -1, "weight": 1.0, "is_toxic": True},
        ]
    )
    df = pd.DataFrame({"comment_id": ["C1"], "text": [text]})
    scored = score_comments(df, lexicon)
    assert scored.loc[0, "sentiment_score"] == pytest.approx(expected_score, abs=1e-4)
    assert bool(scored.loc[0, "is_toxic"]) is expected_toxic


# ----------------------------------------------------------------------------- Golden test (sample_data)
def test_sample_data_golden(tmp_path):
    layers = Layers(tmp_path, landing_dir=SAMPLE_DIR)

    manifest = bronze(layers)
    assert set(manifest["source"]) == {
        "accounts",
        "campaigns",
        "sentiment_lexicon",
        "posts",
        "post_metrics",
        "comments",
    }

    dq = silver(layers).set_index("table")
    assert dq.loc["accounts", "valid"] == 2 and dq.loc["accounts", "rejected"] == 0
    assert dq.loc["campaigns", "valid"] == 1 and dq.loc["campaigns", "rejected"] == 1
    assert dq.loc["sentiment_lexicon", "valid"] == 6 and dq.loc["sentiment_lexicon", "rejected"] == 1
    assert dq.loc["posts", "valid"] == 3 and dq.loc["posts", "rejected"] == 1
    assert dq.loc["post_metrics", "duplicates_removed"] == 1
    assert dq.loc["post_metrics", "valid"] == 6 and dq.loc["post_metrics", "rejected"] == 3
    assert dq.loc["comments", "valid"] == 4 and dq.loc["comments", "rejected"] == 2

    # Verify quarantine reasons on sample edge cases
    assert read_quarantine(layers, "campaigns")["campaign_id"].tolist() == ["CMP002"]
    assert read_quarantine(layers, "campaigns")["_reject_reason"].tolist() == ["valid_dates;"]
    assert read_quarantine(layers, "posts")["post_id"].tolist() == ["PST0000004"]
    assert read_quarantine(layers, "posts")["_reject_reason"].tolist() == ["known_account;"]

    posts_silver = read_silver(layers, "posts").set_index("post_id")
    assert posts_silver.loc["PST0000001", "platform"] == "Instagram"
    assert posts_silver.loc["PST0000002", "platform"] == "Instagram"
    assert posts_silver.loc["PST0000003", "platform"] == "X"

    tables = gold(layers)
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

    charts = dashboard(layers)
    assert len(charts) == 4
    for path in charts:
        assert path.exists() and path.stat().st_size > 0


# ----------------------------------------------------------------------------- End-to-end test (generated data)
def test_end_to_end_generated(tmp_path):
    layers = Layers(tmp_path)
    generate(layers.landing, target_mb=0.5, seed=7)

    bronze(layers)
    dq = silver(layers)
    assert (dq["valid"] > 0).all()

    tables = gold(layers)
    for name, df in tables.items():
        assert len(df) > 0, f"Gold table {name} should not be empty"
        assert (layers.gold / f"{name}.parquet").exists()

    perf = read_gold(layers, "post_performance")
    assert (perf["final_views"] >= 0).all()
    assert (perf["engagement_rate_pct"] >= 0).all()

    charts = dashboard(layers)
    assert len(charts) == 4
    for path in charts:
        assert path.exists() and path.stat().st_size > 0
