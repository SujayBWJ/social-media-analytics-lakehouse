"""Silver layer cleaning, validation, and sentiment scoring for P14 Social Media Analytics."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from common.medallion import (
    Layers,
    build_silver,
    read_bronze,
    save_report,
    standardize,
)

PLATFORM_MAP = {
    "instagram": "Instagram",
    "ig": "Instagram",
    "insta": "Instagram",
    "x": "X",
    "twitter": "X",
    "linkedin": "LinkedIn",
    "youtube": "YouTube",
    "yt": "YouTube",
}

METRIC_COLS = ["views", "likes", "comments", "shares"]
VALID_POST_TYPES = ["Reel", "Video", "Image", "Carousel", "Text"]


def extract_hashtags(text):
    """Extract unique lowercase hashtags from a caption as a space-separated string."""
    if not isinstance(text, str) or text.strip() == "":
        return ""
    tags = []
    for word in text.split():
        cleaned = word.strip(".,!?;:\"'()[]")
        if cleaned.startswith("#") and len(cleaned) > 1:
            tags.append(cleaned.lower())
    return " ".join(dict.fromkeys(tags))


def flag_non_monotonic(df):
    """Return a boolean mask that is True where cumulative counters never drop below running max."""
    if len(df) == 0:
        return pd.Series(dtype=bool)
    ordered = df.sort_values(["post_id", "hours_since_post", "snapshot_ts"], kind="stable")
    running_max = ordered.groupby("post_id", sort=False)[METRIC_COLS].cummax()
    ok = pd.Series(True, index=ordered.index)
    for col in METRIC_COLS:
        col_ok = ordered[col].isna() | (ordered[col] >= running_max[col])
        ok = ok & col_ok
    return ok.reindex(df.index)


def score_comments(df, lexicon_df):
    """Score comment text using lexicon polarity * weight and flag toxic comments."""
    weights = {}
    toxic_terms = set()
    for _, row in lexicon_df.iterrows():
        term = str(row["term"]).strip().lower()
        weights[term] = float(row["polarity"]) * float(row["weight"])
        if bool(row["is_toxic"]):
            toxic_terms.add(term)

    scores = []
    toxic_flags = []
    for text in df["text"]:
        if not isinstance(text, str) or text.strip() == "":
            scores.append(0.0)
            toxic_flags.append(False)
            continue
        matched = []
        is_toxic = False
        for raw_word in text.lower().split():
            token = raw_word.strip(".,!?;:\"'()[]")
            if token in weights:
                matched.append(weights[token])
            if token in toxic_terms:
                is_toxic = True
        if len(matched) > 0:
            scores.append(round(sum(matched) / len(matched), 4))
        else:
            scores.append(0.0)
        toxic_flags.append(is_toxic)

    out = df.copy()
    out["sentiment_score"] = scores
    out["is_toxic"] = toxic_flags
    return out


def _transform_campaigns(df):
    df["hashtag"] = df["hashtag"].astype("string").str.strip().str.lower()
    return df


def _transform_lexicon(df):
    df["term"] = df["term"].astype("string").str.strip().str.lower()
    df["is_toxic"] = df["is_toxic"].fillna(False)
    return df


def _transform_posts(df):
    df["platform"] = standardize(df["platform"], PLATFORM_MAP)
    df["hashtags"] = [extract_hashtags(x) for x in df["caption"]]
    return df


def silver(layers):
    """Clean, validate, deduplicate, and quarantine all 6 Bronze tables into Silver."""
    report = []

    accounts = build_silver(
        layers,
        read_bronze(layers, "accounts"),
        "accounts",
        schema={
            "account_id": "str",
            "handle": "str",
            "platform": "str",
            "followers": "int",
            "category": "str",
            "country": "str",
        },
        keys=["account_id"],
        transform=lambda d: d.assign(platform=standardize(d["platform"], PLATFORM_MAP)),
        rules=lambda d: {
            "has_account_id": d["account_id"].notna(),
            "valid_platform": d["platform"].notna(),
            "valid_followers": d["followers"].notna() & (d["followers"] >= 0),
        },
        report=report,
    )

    build_silver(
        layers,
        read_bronze(layers, "campaigns"),
        "campaigns",
        schema={
            "campaign_id": "str",
            "campaign_name": "str",
            "start_date": "datetime",
            "end_date": "datetime",
            "budget_inr": "float",
            "hashtag": "str",
        },
        keys=["campaign_id"],
        transform=_transform_campaigns,
        rules=lambda d: {
            "has_campaign_id": d["campaign_id"].notna(),
            "valid_dates": d["start_date"].notna() & d["end_date"].notna() & (d["end_date"] >= d["start_date"]),
            "positive_budget": d["budget_inr"].notna() & (d["budget_inr"] > 0),
        },
        report=report,
    )

    lexicon = build_silver(
        layers,
        read_bronze(layers, "sentiment_lexicon"),
        "sentiment_lexicon",
        schema={
            "term": "str",
            "polarity": "int",
            "weight": "float",
            "is_toxic": "bool",
        },
        keys=["term"],
        transform=_transform_lexicon,
        rules=lambda d: {
            "has_term": d["term"].notna(),
            "valid_polarity": d["polarity"].isin([-1, 1]),
            "valid_weight": d["weight"].notna() & (d["weight"] >= 0) & (d["weight"] <= 1),
        },
        report=report,
    )

    valid_accounts = set(accounts["account_id"].dropna())
    posts = build_silver(
        layers,
        read_bronze(layers, "posts"),
        "posts",
        schema={
            "post_id": "str",
            "account_id": "str",
            "platform": "str",
            "posted_at": "datetime",
            "post_type": "str",
            "caption": "str",
            "campaign_id": "str",
        },
        keys=["post_id"],
        transform=_transform_posts,
        rules=lambda d: {
            "has_post_id": d["post_id"].notna(),
            "known_account": d["account_id"].isin(valid_accounts),
            "valid_platform": d["platform"].notna(),
            "valid_posted_at": d["posted_at"].notna(),
            "valid_post_type": d["post_type"].isin(VALID_POST_TYPES),
        },
        report=report,
    )

    valid_posts = set(posts["post_id"].dropna())
    build_silver(
        layers,
        read_bronze(layers, "post_metrics"),
        "post_metrics",
        schema={
            "post_id": "str",
            "snapshot_ts": "datetime",
            "hours_since_post": "int",
            "views": "float",
            "likes": "float",
            "comments": "float",
            "shares": "float",
        },
        keys=["post_id", "hours_since_post"],
        rules=lambda d: {
            "known_post": d["post_id"].isin(valid_posts),
            "valid_hour": d["hours_since_post"].notna() & (d["hours_since_post"] >= 1),
            "non_null_metrics": d["views"].notna() & d["likes"].notna() & d["comments"].notna() & d["shares"].notna(),
            "non_negative": (d["views"] >= 0) & (d["likes"] >= 0) & (d["comments"] >= 0) & (d["shares"] >= 0),
            "monotonic": flag_non_monotonic(d),
        },
        report=report,
    )

    build_silver(
        layers,
        read_bronze(layers, "comments"),
        "comments",
        schema={
            "comment_id": "str",
            "post_id": "str",
            "created_at": ("datetime", ["%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"]),
            "author_handle": "str",
            "author_verified": "bool",
            "text": "str",
            "like_count": "int",
            "language": "str",
        },
        keys=["comment_id"],
        transform=lambda d: score_comments(d, lexicon),
        rules=lambda d: {
            "has_comment_id": d["comment_id"].notna(),
            "known_post": d["post_id"].isin(valid_posts),
            "has_text": d["text"].notna() & d["text"].str.strip().ne(""),
        },
        report=report,
    )

    return save_report(layers, report)


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent
    if "--sample" in sys.argv:
        layers = Layers(project_dir / "data_sample", landing_dir=project_dir / "sample_data")
    else:
        layers = Layers(project_dir / "data")
    print(silver(layers).drop(columns="reject_reasons").to_string(index=False))
