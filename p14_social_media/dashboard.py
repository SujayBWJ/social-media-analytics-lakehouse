"""Dashboard charts built from Gold tables for P14 Social Media Analytics."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.charts import new_fig, save, sns
from common.medallion import read_gold


def dashboard(layers):
    """Generate PNG charts from Gold tables and return their file paths."""
    charts = []

    # 1. Content type summary
    content_df = read_gold(layers, "content_type_summary")
    if len(content_df) > 0:
        fig, ax = new_fig(8, 4.5)
        sns.barplot(data=content_df, x="post_type", y="avg_views", ax=ax)
        ax.set_title("Average Views by Content Type")
        ax.set_xlabel("Post Type")
        ax.set_ylabel("Average Views")
        charts.append(save(fig, layers, "content_type_views"))

    # 2. Best time to post (weekday x hour)
    time_df = read_gold(layers, "best_time_to_post")
    if len(time_df) > 0:
        pivot = time_df.pivot(index="weekday", columns="hour", values="avg_engagement_rate_pct")
        fig, ax = new_fig(11, 4.5)
        sns.heatmap(pivot, cmap="YlGnBu", ax=ax)
        ax.set_title("Average Engagement Rate (%) by Weekday and Hour")
        ax.set_xlabel("Hour of Day")
        ax.set_ylabel("Weekday")
        charts.append(save(fig, layers, "best_time_heatmap"))

    # 3. Top hashtags by total engagements
    hashtag_df = read_gold(layers, "hashtag_performance").head(10)
    if len(hashtag_df) > 0:
        fig, ax = new_fig(8, 4.5)
        sns.barplot(data=hashtag_df, y="hashtag", x="total_engagements", ax=ax)
        ax.set_title("Top Hashtags by Total Engagements")
        ax.set_xlabel("Total Engagements")
        ax.set_ylabel("Hashtag")
        charts.append(save(fig, layers, "hashtag_performance"))

    # 4. Campaign ROI (Cost per Engagement)
    camp_df = read_gold(layers, "campaign_roi").dropna(subset=["cost_per_engagement_inr"]).head(10)
    if len(camp_df) > 0:
        fig, ax = new_fig(9, 4.5)
        sns.barplot(data=camp_df, x="campaign_name", y="cost_per_engagement_inr", ax=ax)
        ax.set_title("Campaign Cost per Engagement (INR)")
        ax.set_xlabel("Campaign")
        ax.set_ylabel("Cost per Engagement (INR)")
        ax.tick_params(axis="x", rotation=30)
        charts.append(save(fig, layers, "campaign_roi"))

    return charts
