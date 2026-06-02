"""Create benchmark charts from results/benchmark_results.csv."""
from __future__ import annotations

import csv
import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
CSV_PATH = RESULTS_DIR / "benchmark_results.csv"

CHARTS = (
    ("serialization_ms", "Serialization Time", "Milliseconds", "serialization_time.png"),
    ("deserialization_ms", "Deserialization / Rehydration Time", "Milliseconds", "deserialization_time.png"),
    ("byte_size", "Serialized Payload Size", "Bytes", "byte_size.png"),
    ("total_sync_ms", "Total Cross-Site Sync Time", "Milliseconds", "total_sync_time.png"),
)

COLORS = ("#2f6f9f", "#9a5b13", "#2f7d4f")


def _configure_matplotlib_cache() -> None:
    cache_root = Path(tempfile.gettempdir()) / "object_serialization_comparison_cache"
    matplotlib_cache = cache_root / "matplotlib"
    xdg_cache = cache_root / "xdg"
    matplotlib_cache.mkdir(parents=True, exist_ok=True)
    xdg_cache.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(matplotlib_cache))
    os.environ.setdefault("XDG_CACHE_HOME", str(xdg_cache))


def _load_rows() -> list[dict[str, str]]:
    if not CSV_PATH.exists():
        raise FileNotFoundError("Benchmark CSV not found. Run python src/benchmark.py first.")
    with CSV_PATH.open("r", encoding="utf-8") as csv_file:
        return list(csv.DictReader(csv_file))


def _plot(metric: str, title: str, ylabel: str, filename: str) -> None:
    _configure_matplotlib_cache()
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = _load_rows()
    formats = [row["format"] for row in rows]
    values = [float(row[metric]) for row in rows]

    figure, axis = plt.subplots(figsize=(8, 5))
    bars = axis.bar(formats, values, color=COLORS[: len(formats)])
    axis.set_title(title)
    axis.set_xlabel("Serialization Format")
    axis.set_ylabel(ylabel)
    axis.grid(axis="y", linestyle="--", linewidth=0.6, alpha=0.35)
    axis.bar_label(bars, fmt="%.2f", padding=3, fontsize=8)
    figure.tight_layout()
    figure.savefig(RESULTS_DIR / filename, dpi=180)
    plt.close(figure)


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    for metric, title, ylabel, filename in CHARTS:
        _plot(metric, title, ylabel, filename)
    print(f"Charts written to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
