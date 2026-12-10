"""Integration tests for the optimization workflow."""

import unittest

from src.application.workflow import solve_facility_location


class TestWorkflow(unittest.TestCase):
    """Tests for the end-to-end optimization workflow."""

    def setUp(self) -> None:
        """Define a small facility location instance."""

        self.opening_costs = [8.0, 6.0]

        self.assignment_costs = [
            [2.0, 5.0],
            [3.0, 2.0],
            [4.0, 3.0],
        ]

    def test_exact_problem_dimensions(self) -> None:
        """Check problem dimensions returned by the workflow."""

        result = solve_facility_location(
            opening_costs=self.opening_costs,
            assignment_costs=self.assignment_costs,
            solver="exact",
        )

        self.assertEqual(result["solver"], "exact")
        self.assertEqual(result["num_clients"], 3)
        self.assertEqual(result["num_facilities"], 2)
        self.assertEqual(result["num_variables"], 8)

    def test_exact_optimal_energy(self) -> None:
        """Check that ExactSolver finds the known optimal energy."""

        result = solve_facility_location(
            opening_costs=self.opening_costs,
            assignment_costs=self.assignment_costs,
            solver="exact",
        )

        self.assertAlmostEqual(result["best_energy"], 16.0)
        self.assertTrue(result["is_feasible"])

    def test_exact_optimal_sample(self) -> None:
        """Check the known optimal binary configuration."""

        result = solve_facility_location(
            opening_costs=self.opening_costs,
            assignment_costs=self.assignment_costs,
            solver="exact",
        )

        expected_sample = {
            "assignment_0_0": 0,
            "assignment_0_1": 1,
            "assignment_1_0": 0,
            "assignment_1_1": 1,
            "assignment_2_0": 0,
            "assignment_2_1": 1,
            "facility_0": 0,
            "facility_1": 1,
        }

        self.assertEqual(result["sample"], expected_sample)

    def test_exact_feasibility_metrics(self) -> None:
        """Check feasibility across the full configuration space."""

        result = solve_facility_location(
            opening_costs=self.opening_costs,
            assignment_costs=self.assignment_costs,
            solver="exact",
        )

        self.assertEqual(result["num_feasible"], 10)

        self.assertAlmostEqual(
            result["feasibility_rate"],
            10 / 256,
        )

    def test_exact_mean_energy(self) -> None:
        """Check mean energy across all binary configurations."""

        result = solve_facility_location(
            opening_costs=self.opening_costs,
            assignment_costs=self.assignment_costs,
            solver="exact",
        )

        self.assertAlmostEqual(result["mean_energy"], 46.5)

    def test_simulated_annealing(self) -> None:
        """Check consistent results from the stochastic solver."""

        num_reads = 100

        result = solve_facility_location(
            opening_costs=self.opening_costs,
            assignment_costs=self.assignment_costs,
            solver="simulated_annealing",
            num_reads=num_reads,
        )

        self.assertEqual(
            result["solver"],
            "simulated_annealing",
        )

        self.assertEqual(result["num_variables"], 8)
        self.assertEqual(len(result["sample"]), 8)

        self.assertGreaterEqual(
            result["best_energy"],
            16.0 - 1e-9,
        )

        self.assertGreaterEqual(result["num_feasible"], 0)
        self.assertLessEqual(result["num_feasible"], num_reads)

        self.assertGreaterEqual(result["feasibility_rate"], 0.0)
        self.assertLessEqual(result["feasibility_rate"], 1.0)

        self.assertAlmostEqual(
            result["feasibility_rate"],
            result["num_feasible"] / num_reads,
        )

        self.assertGreaterEqual(
            result["mean_energy"] + 1e-9,
            result["best_energy"],
        )

    def test_invalid_assignment_dimensions(self) -> None:
        """Reject inconsistent assignment cost dimensions."""

        with self.assertRaises(ValueError):
            solve_facility_location(
                opening_costs=self.opening_costs,
                assignment_costs=[[2.0, 5.0, 7.0]],
            )

    def test_exact_solver_variable_limit(self) -> None:
        """Reject instances exceeding the exact solver limit."""

        with self.assertRaises(ValueError):
            solve_facility_location(
                opening_costs=self.opening_costs,
                assignment_costs=[[2.0, 5.0]] * 10,
                solver="exact",
            )


if __name__ == "__main__":
    unittest.main()