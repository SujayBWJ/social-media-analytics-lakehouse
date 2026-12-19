"""Unit and layer tests for P14 Silver cleaning, validation, and sentiment scoring."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from common.medallion import Layers, read_quarantine, read_silver
from p14_social_media.bronze import bronze
from p14_social_media.silver import (
    extract_hashtags,
    flag_non_monotonic,
    score_comments,
    silver,
)

PROJECT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = PROJECT_DIR / "sample_data"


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


def test_silver_sample_dq_and_quarantine(tmp_path):
    layers = Layers(tmp_path, landing_dir=SAMPLE_DIR)
    bronze(layers)

    dq = silver(layers).set_index("table")
    assert (layers.reports / "silver_dq_report.json").exists()
    assert dq.loc["accounts", "valid"] == 2 and dq.loc["accounts", "rejected"] == 0
    assert dq.loc["campaigns", "valid"] == 1 and dq.loc["campaigns", "rejected"] == 1
    assert dq.loc["sentiment_lexicon", "valid"] == 6 and dq.loc["sentiment_lexicon", "rejected"] == 1
    assert dq.loc["posts", "valid"] == 3 and dq.loc["posts", "rejected"] == 1
    assert dq.loc["post_metrics", "duplicates_removed"] == 1
    assert dq.loc["post_metrics", "valid"] == 6 and dq.loc["post_metrics", "rejected"] == 3
    assert dq.loc["comments", "valid"] == 4 and dq.loc["comments", "rejected"] == 2

    assert read_quarantine(layers, "campaigns")["campaign_id"].tolist() == ["CMP002"]
    assert read_quarantine(layers, "campaigns")["_reject_reason"].tolist() == ["valid_dates;"]
    assert read_quarantine(layers, "posts")["post_id"].tolist() == ["PST0000004"]
    assert read_quarantine(layers, "posts")["_reject_reason"].tolist() == ["known_account;"]
    assert (layers.quarantine / "post_metrics.parquet").exists()

    posts_silver = read_silver(layers, "posts").set_index("post_id")
    assert posts_silver.loc["PST0000001", "platform"] == "Instagram"
    assert posts_silver.loc["PST0000002", "platform"] == "Instagram"
    assert posts_silver.loc["PST0000003", "platform"] == "X"
