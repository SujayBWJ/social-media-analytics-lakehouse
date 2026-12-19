"""End-to-end integration tests for P14 run_pipeline and dashboard."""
from pathlib import Path

from common.medallion import Layers, read_gold
from common.runner import main
from p14_social_media.bronze import bronze
from p14_social_media.dashboard import dashboard
from p14_social_media.generate_data import generate
from p14_social_media.gold import gold
from p14_social_media.silver import silver

PROJECT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = PROJECT_DIR / "sample_data"


def test_run_pipeline_dashboard_on_sample(tmp_path):
    layers = Layers(tmp_path, landing_dir=SAMPLE_DIR)
    bronze(layers)
    silver(layers)
    gold(layers)

    charts = dashboard(layers)
    assert len(charts) == 4
    for path in charts:
        assert path.exists() and path.stat().st_size > 0


def test_run_pipeline_end_to_end(tmp_path):
    layers = main(
        tmp_path,
        lambda landing, target_mb=0.5: generate(landing, target_mb=target_mb, seed=7),
        bronze,
        silver,
        gold,
        dashboard,
        argv=["--generate", "--target-mb", "0.5"],
    )

    assert (layers.reports / "bronze_manifest.json").exists()
    assert (layers.reports / "silver_dq_report.json").exists()

    expected_tables = [
        "post_performance",
        "best_time_to_post",
        "hashtag_performance",
        "content_type_summary",
        "comment_sentiment_by_post",
        "campaign_roi",
        "moderation_queue",
    ]
    for name in expected_tables:
        assert (layers.gold / f"{name}.parquet").exists()
        assert len(read_gold(layers, name)) > 0, f"Gold table {name} should not be empty"

    perf = read_gold(layers, "post_performance")
    assert (perf["final_views"] >= 0).all()
    assert (perf["engagement_rate_pct"] >= 0).all()

    chart_files = list((layers.reports / "charts").glob("*.png"))
    assert len(chart_files) == 4
    for path in chart_files:
        assert path.stat().st_size > 0
