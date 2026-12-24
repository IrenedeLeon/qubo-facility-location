"""Tests for shared plotting utilities."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from matplotlib.figure import Figure

from src.analysis.plotting import load_results, save_figure


class TestPlotting(unittest.TestCase):
    """Test experimental data loading and figure export."""

    def test_load_results(self) -> None:
        """Load an existing CSV file."""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "results.csv"

            expected = pd.DataFrame(
                {"num_reads": [10, 100], "energy": [16, 17]}
            )
            expected.to_csv(path, index=False)

            actual = load_results(path)

            pd.testing.assert_frame_equal(actual, expected)

    def test_load_missing_results(self) -> None:
        """Reject a missing CSV file."""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "missing.csv"

            with self.assertRaises(FileNotFoundError):
                load_results(path)

    def test_save_figure(self) -> None:
        """Export a figure in both supported formats."""
        with TemporaryDirectory() as directory:
            output_path = Path(directory) / "figure"

            figure = Figure()
            axis = figure.add_subplot(111)
            axis.plot([1, 2], [3, 4])

            save_figure(figure, output_path)

            for extension in (".png", ".svg"):
                path = output_path.with_suffix(extension)

                self.assertTrue(path.is_file())
                self.assertGreater(path.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
