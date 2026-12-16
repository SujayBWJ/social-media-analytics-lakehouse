"""Bronze, Silver, and Gold medallion pipeline for P14 Social Media Analytics."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from common.medallion import (
    build_silver,
    ingest_bronze,
    publish_gold,
    read_bronze,
    read_silver,
    save_report,
    standardize,
)

SOURCES = [
    "accounts",
    "campaigns",
    "sentiment_lexicon",
    "posts",
    "post_metrics",
    "comments",
]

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
WEEKDAY_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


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


# ----------------------------------------------------------------------------- Bronze
def bronze(layers):
    """Ingest all 6 landing sources into Bronze Parquet files."""
    return ingest_bronze(layers, SOURCES)


# ----------------------------------------------------------------------------- Silver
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

    campaigns = build_silver(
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


# ----------------------------------------------------------------------------- Gold
def _build_post_performance(posts, accounts, metrics):
    ordered = metrics.sort_values(["post_id", "hours_since_post"], kind="stable")
    latest = ordered.groupby("post_id", as_index=False).last()
    latest = latest.rename(
        columns={
            "hours_since_post": "max_hours_tracked",
            "views": "final_views",
            "likes": "final_likes",
            "comments": "final_comments",
            "shares": "final_shares",
        }
    )

    # Hours until cumulative views reach at least 50% of final_views.
    with_final = ordered.merge(latest[["post_id", "final_views"]], on="post_id", how="inner")
    half_reached = with_final[
        (with_final["final_views"] > 0) & (with_final["views"] >= 0.5 * with_final["final_views"])
    ]
    hours_to_50 = (
        half_reached.groupby("post_id", as_index=False)["hours_since_post"]
        .min()
        .rename(columns={"hours_since_post": "hours_to_50pct"})
    )

    perf = posts[
        ["post_id", "account_id", "platform", "posted_at", "post_type", "campaign_id", "hashtags"]
    ].merge(accounts[["account_id", "handle", "followers", "category", "country"]], on="account_id", how="left")
    perf = perf.merge(
        latest[["post_id", "max_hours_tracked", "final_views", "final_likes", "final_comments", "final_shares"]],
        on="post_id",
        how="left",
    )
    perf = perf.merge(hours_to_50, on="post_id", how="left")

    for col in ["final_views", "final_likes", "final_comments", "final_shares", "max_hours_tracked"]:
        perf[col] = perf[col].fillna(0)

    perf["total_engagements"] = perf["final_likes"] + perf["final_comments"] + perf["final_shares"]
    perf["engagement_rate_pct"] = np.where(
        perf["final_views"] > 0,
        (perf["total_engagements"] / perf["final_views"]) * 100.0,
        0.0,
    ).round(2)
    perf["virality_pct"] = np.where(
        perf["final_views"] > 0,
        (perf["final_shares"] / perf["final_views"]) * 100.0,
        0.0,
    ).round(2)
    return perf


def _build_best_time_to_post(post_perf):
    df = post_perf.copy()
    df["weekday"] = df["posted_at"].dt.day_name()
    df["hour"] = df["posted_at"].dt.hour
    summary = (
        df.groupby(["weekday", "hour"], as_index=False)
        .agg(
            post_count=("post_id", "count"),
            avg_views=("final_views", "mean"),
            avg_engagements=("total_engagements", "mean"),
            avg_engagement_rate_pct=("engagement_rate_pct", "mean"),
        )
    )
    for col in ["avg_views", "avg_engagements", "avg_engagement_rate_pct"]:
        summary[col] = summary[col].round(2)
    summary["weekday"] = pd.Categorical(summary["weekday"], categories=WEEKDAY_ORDER, ordered=True)
    return summary.sort_values(["avg_engagement_rate_pct", "avg_views"], ascending=[False, False]).reset_index(drop=True)


def _build_hashtag_performance(post_perf):
    rows = []
    for _, row in post_perf.iterrows():
        raw_tags = row["hashtags"]
        if not isinstance(raw_tags, str) or raw_tags.strip() == "":
            continue
        for tag in raw_tags.split():
            rows.append(
                {
                    "hashtag": tag,
                    "post_id": row["post_id"],
                    "final_views": row["final_views"],
                    "total_engagements": row["total_engagements"],
                    "engagement_rate_pct": row["engagement_rate_pct"],
                }
            )
    if not rows:
        return pd.DataFrame(
            columns=["hashtag", "post_count", "total_views", "total_engagements", "avg_engagement_rate_pct"]
        )
    expanded = pd.DataFrame(rows)
    summary = (
        expanded.groupby("hashtag", as_index=False)
        .agg(
            post_count=("post_id", "count"),
            total_views=("final_views", "sum"),
            total_engagements=("total_engagements", "sum"),
            avg_engagement_rate_pct=("engagement_rate_pct", "mean"),
        )
    )
    summary["avg_engagement_rate_pct"] = summary["avg_engagement_rate_pct"].round(2)
    return summary.sort_values("total_engagements", ascending=False).reset_index(drop=True)


def _build_content_type_summary(post_perf):
    summary = (
        post_perf.groupby("post_type", as_index=False)
        .agg(
            post_count=("post_id", "count"),
            avg_views=("final_views", "mean"),
            avg_engagements=("total_engagements", "mean"),
            avg_engagement_rate_pct=("engagement_rate_pct", "mean"),
            avg_virality_pct=("virality_pct", "mean"),
            avg_hours_to_50pct=("hours_to_50pct", "mean"),
        )
    )
    for col in ["avg_views", "avg_engagements", "avg_engagement_rate_pct", "avg_virality_pct", "avg_hours_to_50pct"]:
        summary[col] = summary[col].round(2)
    return summary.sort_values("avg_views", ascending=False).reset_index(drop=True)


def _build_comment_sentiment_by_post(comments, posts):
    if len(comments) == 0:
        return pd.DataFrame(
            columns=[
                "post_id",
                "platform",
                "post_type",
                "comment_count",
                "mean_sentiment",
                "positive_comments",
                "negative_comments",
                "toxic_comments",
                "toxic_rate_pct",
            ]
        )
    df = comments.copy()
    df["is_pos"] = (df["sentiment_score"] > 0).astype(int)
    df["is_neg"] = (df["sentiment_score"] < 0).astype(int)
    df["is_tox_int"] = df["is_toxic"].astype(int)

    summary = (
        df.groupby("post_id", as_index=False)
        .agg(
            comment_count=("comment_id", "count"),
            mean_sentiment=("sentiment_score", "mean"),
            positive_comments=("is_pos", "sum"),
            negative_comments=("is_neg", "sum"),
            toxic_comments=("is_tox_int", "sum"),
        )
    )
    summary["mean_sentiment"] = summary["mean_sentiment"].round(4)
    summary["toxic_rate_pct"] = ((summary["toxic_comments"] / summary["comment_count"]) * 100.0).round(2)
    summary = summary.merge(posts[["post_id", "platform", "post_type"]], on="post_id", how="left")
    return summary.sort_values("comment_count", ascending=False).reset_index(drop=True)


def _build_campaign_roi(campaigns, post_perf):
    camp_posts = post_perf[post_perf["campaign_id"].notna()]
    agg = (
        camp_posts.groupby("campaign_id", as_index=False)
        .agg(
            post_count=("post_id", "count"),
            total_views=("final_views", "sum"),
            total_engagements=("total_engagements", "sum"),
            avg_engagement_rate_pct=("engagement_rate_pct", "mean"),
        )
    )
    roi = campaigns[["campaign_id", "campaign_name", "start_date", "end_date", "budget_inr", "hashtag"]].merge(
        agg, on="campaign_id", how="left"
    )
    for col in ["post_count", "total_views", "total_engagements"]:
        roi[col] = roi[col].fillna(0).astype(int)
    roi["avg_engagement_rate_pct"] = roi["avg_engagement_rate_pct"].fillna(0.0).round(2)
    roi["cost_per_engagement_inr"] = np.where(
        roi["total_engagements"] > 0,
        (roi["budget_inr"] / roi["total_engagements"]).round(2),
        np.nan,
    )
    roi["cpm_inr"] = np.where(
        roi["total_views"] > 0,
        (roi["budget_inr"] / roi["total_views"] * 1000.0).round(2),
        np.nan,
    )
    return roi.sort_values("total_engagements", ascending=False).reset_index(drop=True)


def _build_moderation_queue(comments):
    flagged = comments[(comments["is_toxic"]) | (comments["sentiment_score"] <= -0.5)].copy()
    if len(flagged) == 0:
        return pd.DataFrame(
            columns=["comment_id", "post_id", "created_at", "author_handle", "text", "sentiment_score", "is_toxic", "flag_reason"]
        )
    reasons = []
    for is_tox, score in zip(flagged["is_toxic"], flagged["sentiment_score"]):
        parts = []
        if is_tox:
            parts.append("toxic")
        if score <= -0.5:
            parts.append("very_negative")
        reasons.append(";".join(parts))
    flagged["flag_reason"] = reasons
    cols = ["comment_id", "post_id", "created_at", "author_handle", "text", "sentiment_score", "is_toxic", "flag_reason"]
    return flagged[cols].sort_values(["is_toxic", "sentiment_score"], ascending=[False, True]).reset_index(drop=True)


def gold(layers):
    """Build and publish the 7 Gold business tables from Silver data."""
    accounts = read_silver(layers, "accounts")
    campaigns = read_silver(layers, "campaigns")
    posts = read_silver(layers, "posts")
    metrics = read_silver(layers, "post_metrics")
    comments = read_silver(layers, "comments")

    post_perf = _build_post_performance(posts, accounts, metrics)
    tables = {
        "post_performance": post_perf,
        "best_time_to_post": _build_best_time_to_post(post_perf),
        "hashtag_performance": _build_hashtag_performance(post_perf),
        "content_type_summary": _build_content_type_summary(post_perf),
        "comment_sentiment_by_post": _build_comment_sentiment_by_post(comments, posts),
        "campaign_roi": _build_campaign_roi(campaigns, post_perf),
        "moderation_queue": _build_moderation_queue(comments),
    }
    return publish_gold(layers, tables)
