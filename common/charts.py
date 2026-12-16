"""Matplotlib/Seaborn helpers for the dashboard (consumption) layer."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import seaborn as sns  # noqa: E402

sns.set_theme(style="whitegrid")


def new_fig(width=9, height=4.5):
    return plt.subplots(figsize=(width, height))


def save(fig, layers, name):
    out = Path(layers.reports) / "charts"
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{name}.png"
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


__all__ = ["new_fig", "save", "plt", "sns"]
