"""Tests for optimization input validation."""

import unittest

from src.application.input_validation import (
    validate_optimization_inputs,
)
from typing import cast

from contracts.types import SolverType
from src.application.exceptions import OptimizationValidationError

class TestInputValidation(unittest.TestCase):
    """Tests for facility location input validation."""

    def setUp(self) -> None:
        """Define valid default inputs."""

        self.opening_costs = [8.0, 6.0]

        self.assignment_costs = [
            [2.0, 5.0],
            [3.0, 2.0],
            [4.0, 3.0],
        ]

    def test_valid_inputs(self) -> None:
        """Accept a valid optimization problem."""

        validate_optimization_inputs(
            opening_costs=self.opening_costs,
            assignment_costs=self.assignment_costs,
            assignment_penalty_strength=10.0,
            open_penalty_strength=10.0,
            solver="exact",
            num_reads=100,
        )


    def test_empty_opening_costs(self) -> None:
        """Reject problems without facilities."""

        with self.assertRaises(ValueError):
            validate_optimization_inputs(
                [],
                self.assignment_costs,
                10.0,
                10.0,
                "exact",
                100,
            )

    def test_empty_assignment_costs(self) -> None:
        """Reject problems without clients."""

        with self.assertRaises(ValueError):
            validate_optimization_inputs(
                self.opening_costs,
                [],
                10.0,
                10.0,
                "exact",
                100,
            )

    def test_invalid_assignment_dimensions(self) -> None:
        """Reject inconsistent assignment cost dimensions."""

        with self.assertRaises(ValueError):
            validate_optimization_inputs(
                self.opening_costs,
                [[2.0, 5.0, 7.0]],
                10.0,
                10.0,
                "exact",
                100,
            )

    def test_invalid_opening_costs(self) -> None:
        """Reject negative and non-finite opening costs."""

        for invalid_cost in [-1.0, float("inf"), float("nan")]:
            with self.subTest(cost=invalid_cost):
                with self.assertRaises(ValueError):
                    validate_optimization_inputs(
                        [invalid_cost, 6.0],
                        self.assignment_costs,
                        10.0,
                        10.0,
                        "exact",
                        100,
                    )

    def test_invalid_assignment_costs(self) -> None:
        """Reject negative and non-finite assignment costs."""

        for invalid_cost in [-1.0, float("inf"), float("nan")]:
            with self.subTest(cost=invalid_cost):
                with self.assertRaises(ValueError):
                    validate_optimization_inputs(
                        self.opening_costs,
                        [[invalid_cost, 5.0]],
                        10.0,
                        10.0,
                        "exact",
                        100,
                    )

    def test_invalid_assignment_penalty(self) -> None:
        """Reject invalid assignment penalty strengths."""

        for penalty in [0.0, -1.0, float("inf"), float("nan")]:
            with self.subTest(penalty=penalty):
                with self.assertRaises(ValueError):
                    validate_optimization_inputs(
                        self.opening_costs,
                        self.assignment_costs,
                        penalty,
                        10.0,
                        "exact",
                        100,
                    )

    def test_invalid_open_penalty(self) -> None:
        """Reject invalid opening penalty strengths."""

        for penalty in [0.0, -1.0, float("inf"), float("nan")]:
            with self.subTest(penalty=penalty):
                with self.assertRaises(ValueError):
                    validate_optimization_inputs(
                        self.opening_costs,
                        self.assignment_costs,
                        10.0,
                        penalty,
                        "exact",
                        100,
                    )

    def test_exact_variable_limit(self) -> None:
        """Reject oversized exact optimization problems."""

        with self.assertRaises(ValueError):
            validate_optimization_inputs(
                self.opening_costs,
                [[2.0, 5.0]] * 10,
                10.0,
                10.0,
                "exact",
                100,
            )

    def test_exact_variable_boundary(self) -> None:
        """Accept exactly 16 binary variables."""

        validate_optimization_inputs(
            self.opening_costs,
            [[2.0, 5.0]] * 7,
            10.0,
            10.0,
            "exact",
            100,
        )

    def test_sa_variable_limit(self) -> None:
        """Reject oversized simulated annealing problems."""

        with self.assertRaises(ValueError):
            validate_optimization_inputs(
                self.opening_costs,
                [[2.0, 5.0]] * 500,
                10.0,
                10.0,
                "simulated_annealing",
                100,
            )

    def test_sa_variable_boundary(self) -> None:
        """Accept exactly 1000 binary variables."""

        validate_optimization_inputs(
            self.opening_costs,
            [[2.0, 5.0]] * 499,
            10.0,
            10.0,
            "simulated_annealing",
            100,
        )

    def test_invalid_num_reads(self) -> None:
        """Reject invalid numbers of simulated annealing reads."""

        for num_reads in [0, -1, 1001, True]:
            with self.subTest(num_reads=num_reads):
                with self.assertRaises(ValueError):
                    validate_optimization_inputs(
                        self.opening_costs,
                        self.assignment_costs,
                        10.0,
                        10.0,
                        "simulated_annealing",
                        num_reads,
                    )

    def test_valid_num_reads_boundaries(self) -> None:
        """Accept the minimum and maximum numbers of reads."""

        for num_reads in [1, 1000]:
            with self.subTest(num_reads=num_reads):
                validate_optimization_inputs(
                    self.opening_costs,
                    self.assignment_costs,
                    10.0,
                    10.0,
                    "simulated_annealing",
                    num_reads,
                )

    def test_unsupported_solver(self) -> None:
        """Reject unsupported optimization solvers."""

        unsupported_solver = cast(
            SolverType,
            "unsupported_solver",
        )

        with self.assertRaisesRegex(
            OptimizationValidationError,
            "Unsupported solver: unsupported_solver",
        ):
            validate_optimization_inputs(
                opening_costs=[8.0, 6.0],
                assignment_costs=[
                    [2.0, 5.0],
                    [3.0, 2.0],
                    [4.0, 3.0],
                ],
                assignment_penalty_strength=10.0,
                open_penalty_strength=10.0,
                solver=unsupported_solver,
                num_reads=100,
            )


if __name__ == "__main__":
    unittest.main()