"""Command-line orchestrator: landing -> bronze -> silver -> gold -> dashboard."""
import argparse
import logging
import time
from pathlib import Path

from .datagen import sizes
from .medallion import Layers

log = logging.getLogger("runner")


def main(project_dir, generate, bronze, silver, gold, dashboard, argv=None):
    project_dir = Path(project_dir)
    parser = argparse.ArgumentParser(description=f"Medallion pipeline: {project_dir.name}")
    parser.add_argument("--sample", action="store_true", help="run on the small committed sample_data/ files")
    parser.add_argument("--generate", action="store_true", help="force (re)generation of landing data")
    parser.add_argument("--target-mb", type=float, default=100, help="size of generated landing data")
    parser.add_argument("--skip-charts", action="store_true")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s")

    if args.sample:
        layers = Layers(project_dir / "data_sample", landing_dir=project_dir / "sample_data")
    else:
        layers = Layers(project_dir / "data")
        if args.generate or not layers.landing.exists() or not any(layers.landing.rglob("*.*")):
            log.info("Generating ~%s MB of landing data in %s", args.target_mb, layers.landing)
            generate(layers.landing, target_mb=args.target_mb)

    print("\n=== LANDING ZONE ===\n" + sizes(layers.landing).to_string(index=False))
    start = time.perf_counter()
    print("\n=== BRONZE ===\n" + bronze(layers).to_string(index=False))
    print("\n=== SILVER DATA QUALITY ===\n" + silver(layers).drop(columns="reject_reasons").to_string(index=False))
    tables = gold(layers)
    print("\n=== GOLD ===")
    for name, df in tables.items():
        print(f"  {name:<32} {len(df):>10,} rows")
    if not args.skip_charts:
        print("\n=== DASHBOARD ===")
        for path in dashboard(layers):
            print("  chart:", path)
    log.info("Pipeline finished in %.1fs -> %s", time.perf_counter() - start, layers.data_root)
    return layers
