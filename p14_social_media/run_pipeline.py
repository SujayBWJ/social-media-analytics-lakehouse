"""CLI entry point for running the P14 Social Media Analytics pipeline."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runner import main
from p14_social_media.bronze import bronze
from p14_social_media.dashboard import dashboard
from p14_social_media.generate_data import generate
from p14_social_media.gold import gold
from p14_social_media.silver import silver

if __name__ == "__main__":
    main(Path(__file__).resolve().parent, generate, bronze, silver, gold, dashboard)
