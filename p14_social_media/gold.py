"""Gold layer business KPIs and analytical tables for P14 Social Media Analytics."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from common.medallion import Layers, publish_gold, read_silver

WEEKDAY_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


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


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent
    if "--sample" in sys.argv:
        layers = Layers(project_dir / "data_sample", landing_dir=project_dir / "sample_data")
    else:
        layers = Layers(project_dir / "data")
    for name, df in gold(layers).items():
        print(f"{name:<32} {len(df):>10,} rows")
