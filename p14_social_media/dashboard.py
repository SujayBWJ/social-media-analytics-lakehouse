"""Dashboard charts built from Gold tables for P14 Social Media Analytics."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.charts import plt, save
from common.medallion import read_gold


def dashboard(layers):
    """Generate PNG charts from Gold DataFrames using repository-taught plotting concepts."""
    charts = []

    # 1. Average views by content type (Gold: content_type_summary)
    content_df = read_gold(layers, "content_type_summary")
    if len(content_df) > 0:
        fig = plt.figure(figsize=(8, 4.5))
        plt.bar(content_df["post_type"], content_df["avg_views"], color="orange", edgecolor="green")
        plt.title("Average Views by Content Type")
        plt.xlabel("Post Type")
        plt.ylabel("Average Views")
        charts.append(save(fig, layers, "content_type_views"))

    # 2. Average engagement rate by hour (Gold: best_time_to_post)
    time_df = read_gold(layers, "best_time_to_post")
    if len(time_df) > 0:
        hourly = time_df.groupby("hour", as_index=False)["avg_engagement_rate_pct"].mean()
        fig = plt.figure(figsize=(8, 4.5))
        plt.plot(
            hourly["hour"],
            hourly["avg_engagement_rate_pct"],
            color="red",
            marker="o",
            linestyle="--",
            linewidth=2,
            markersize=8,
        )
        plt.title("Average Engagement Rate by Hour")
        plt.xlabel("Hour")
        plt.ylabel("Average Engagement Rate (%)")
        charts.append(save(fig, layers, "best_time_heatmap"))

    # 3. Top hashtags by engagements (Gold: hashtag_performance)
    hashtag_df = read_gold(layers, "hashtag_performance").head(10)
    if len(hashtag_df) > 0:
        fig = plt.figure(figsize=(8, 4.5))
        plt.barh(hashtag_df["hashtag"], hashtag_df["total_engagements"], color="orange", edgecolor="green")
        plt.title("Top Hashtags by Total Engagements")
        plt.xlabel("Total Engagements")
        plt.ylabel("Hashtag")
        charts.append(save(fig, layers, "hashtag_performance"))

    # 4. Campaign cost histogram and box plot (Gold: campaign_roi)
    camp_df = read_gold(layers, "campaign_roi")
    costs = camp_df["cost_per_engagement_inr"].dropna() if len(camp_df) > 0 else []
    if len(costs) == 0:
        costs = [0]

    fig = plt.figure(figsize=(10, 6))
    plt.subplot(1, 2, 1)
    plt.hist(costs, bins=4, edgecolor="black")
    plt.title("Campaign Cost Distribution")
    plt.xlabel("Cost per Engagement (INR)")
    plt.ylabel("Frequency")

    plt.subplot(1, 2, 2)
    plt.boxplot(costs)
    plt.title("Campaign Cost Box Plot")
    plt.tight_layout()

    charts.append(save(fig, layers, "campaign_roi"))
    return charts
