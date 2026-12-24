"""Tests for analysis utilities."""

import unittest

import dimod

from src.analysis.metrics import (
    count_total_samples,
    compute_feasibility_rate,
    compute_mean_energy,
    compute_optimal_rate,
)


class TestAnalysis(unittest.TestCase):
    """Tests for sample analysis utilities."""

    def setUp(self) -> None:
        """Create deterministic sample sets."""

        self.sampleset = dimod.SampleSet.from_samples(
            [
                {"x": 0},
                {"x": 1},
                {"x": 1},
                {"x": 1},
            ],
            vartype=dimod.BINARY,
            energy=[2.0, 1.0, 1.0, 1.0],
        )

        self.aggregated_sampleset = self.sampleset.aggregate()

        self.empty_sampleset = dimod.SampleSet.from_samples(
            ([], ["x"]),
            vartype=dimod.BINARY,
            energy=[],
        )

    # Original tests

    def test_compute_optimal_rate(self) -> None:
        """Compute the fraction of samples at the optimal energy."""

        num_optimal, optimal_rate = compute_optimal_rate(
            sampleset=self.sampleset,
            optimal_energy=1.0,
        )

        self.assertEqual(num_optimal, 3)
        self.assertAlmostEqual(optimal_rate, 0.75)

    def test_compute_mean_energy(self) -> None:
        """Compute the mean sampled energy."""

        mean_energy = compute_mean_energy(self.sampleset)

        self.assertAlmostEqual(mean_energy, 1.25)

    def test_compute_feasibility_rate(self) -> None:
        """Compute the fraction of feasible samples."""

        def feasibility_check(sample):
            return sample["x"] == 1

        num_feasible, feasibility_rate = compute_feasibility_rate(
            sampleset=self.sampleset,
            feasibility_check=feasibility_check,
        )

        self.assertEqual(num_feasible, 3)
        self.assertAlmostEqual(feasibility_rate, 0.75)

    # Aggregated SampleSet tests

    def test_count_total_samples(self) -> None:
        """Count occurrences rather than stored records."""

        self.assertEqual(len(self.aggregated_sampleset), 2)
        self.assertEqual(count_total_samples(self.sampleset), 4)
        self.assertEqual(
            count_total_samples(self.aggregated_sampleset),
            4,
        )

    def test_aggregated_mean_energy(self) -> None:
        """Compute mean energy correctly for aggregated samples."""

        mean_energy = compute_mean_energy(
            self.aggregated_sampleset
        )

        self.assertAlmostEqual(mean_energy, 1.25)

    def test_aggregated_optimal_rate(self) -> None:
        """Compute optimal rate correctly for aggregated samples."""

        num_optimal, optimal_rate = compute_optimal_rate(
            sampleset=self.aggregated_sampleset,
            optimal_energy=1.0,
        )

        self.assertEqual(num_optimal, 3)
        self.assertAlmostEqual(optimal_rate, 0.75)

    def test_aggregated_feasibility_rate(self) -> None:
        """Compute feasibility rate for aggregated samples."""

        num_feasible, feasibility_rate = compute_feasibility_rate(
            sampleset=self.aggregated_sampleset,
            feasibility_check=lambda sample: sample["x"] == 1,
        )

        self.assertEqual(num_feasible, 3)
        self.assertAlmostEqual(feasibility_rate, 0.75)

    # Empty SampleSet tests

    def test_empty_mean_energy(self) -> None:
        """Reject mean energy computation for empty samples."""

        with self.assertRaises(ValueError):
            compute_mean_energy(self.empty_sampleset)

    def test_empty_optimal_rate(self) -> None:
        """Reject optimal rate computation for empty samples."""

        with self.assertRaises(ValueError):
            compute_optimal_rate(
                sampleset=self.empty_sampleset,
                optimal_energy=1.0,
            )

    def test_empty_feasibility_rate(self) -> None:
        """Reject feasibility rate computation for empty samples."""

        with self.assertRaises(ValueError):
            compute_feasibility_rate(
                sampleset=self.empty_sampleset,
                feasibility_check=lambda sample: True,
            )


if __name__ == "__main__":
    unittest.main()
