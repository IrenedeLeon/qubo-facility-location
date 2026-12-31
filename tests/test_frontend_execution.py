"""Unit tests for frontend optimization execution."""

import unittest
from unittest.mock import Mock, patch

import requests

from tests.fixtures import (
    reference_opening_costs,
    reference_assignment_costs,
)
from contracts.schemas import (
    OptimizationRequest,
    OptimizationResponse,
)
from frontend.execution import execute_optimization


class TestFrontendExecution(unittest.TestCase):
    """Test optimization execution."""

    def setUp(self) -> None:
        """Initialize the reference data for execution tests."""
        self.request = OptimizationRequest(
            opening_costs=reference_opening_costs(),
            assignment_costs=reference_assignment_costs(),
        )

    @patch("frontend.execution.solve_optimization")
    def test_successful_execution(self, mock_solve):
        """Verify successful execution of an optimization request."""
        response = Mock(spec=OptimizationResponse)
        mock_solve.return_value = response

        run = execute_optimization(
            request=self.request,
            run_id=1,
        )

        mock_solve.assert_called_once_with(self.request)

        self.assertEqual(run["run_id"], 1)
        self.assertEqual(run["request"], self.request)
        self.assertIs(run["result"], response)
        self.assertGreaterEqual(run["execution_time"], 0)
        self.assertIsNotNone(run["timestamp"])

    @patch("frontend.execution.solve_optimization")
    def test_execution_failure(self, mock_solve):
        """Verify error propagation when optimization fails."""
        mock_solve.side_effect = requests.exceptions.Timeout(
            "Request timed out"
        )

        with self.assertRaises(requests.exceptions.Timeout):
            execute_optimization(
                request=self.request,
                run_id=1,
            )
