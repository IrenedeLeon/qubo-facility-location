"""Shared utilities for loading results and exporting figures."""

from pathlib import Path

from matplotlib.figure import Figure
import pandas as pd


FIGURE_DPI = 300


def load_results(results_path: Path) -> pd.DataFrame:
    """Load experimental results from a CSV file.

    Args:
        results_path: Path to the results CSV file.

    Returns:
        DataFrame containing experimental results.

    Raises:
        FileNotFoundError: If the results CSV does not exist.
    """
    if not results_path.exists():
        raise FileNotFoundError(
            f"Results file not found: {results_path}"
        )

    return pd.read_csv(results_path)


def save_figure(
    figure: Figure,
    output_path: Path,
) -> None:
    """Save a figure in PNG and SVG formats.

    Args:
        figure: Matplotlib figure to save.
        output_path: Output path without a file extension.
    """
    figure.savefig(
        output_path.with_suffix(".png"),
        dpi=FIGURE_DPI,
        bbox_inches="tight",
    )

    figure.savefig(
        output_path.with_suffix(".svg"),
        bbox_inches="tight",
    )
