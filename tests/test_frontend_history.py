"""Unit tests for frontend history utilities."""

import unittest
from datetime import datetime, timezone
from unittest.mock import Mock

from contracts.schemas import (
    OptimizationRequest,
    OptimizationResponse,
)
from frontend.history import find_matching_runs
from frontend.models import OptimizationRun
from tests.fixtures import (
    reference_opening_costs,
    reference_assignment_costs,
)

class TestFrontendHistory(unittest.TestCase):
    """Test optimization history queries."""

    def setUp(self) -> None:
        self.request = OptimizationRequest(
            opening_costs=reference_opening_costs(),
            assignment_costs=reference_assignment_costs(),
        )

    def make_run(
        self,
        run_id: int,
        request: OptimizationRequest,
    ) -> OptimizationRun:
        """Create a history record for testing."""

        return {
            "run_id": run_id,
            "timestamp": datetime.now(timezone.utc),
            "request": request,
            "result": Mock(spec=OptimizationResponse),
            "execution_time": 0.1,
        }

    def test_empty_history(self):
        self.assertEqual(
            find_matching_runs(self.request, []),
            [],
        )

    def test_single_matching_run(self):
        run = self.make_run(1, self.request)

        self.assertEqual(
            find_matching_runs(self.request, [run]),
            [run],
        )

    def test_multiple_matching_runs(self):
        run1 = self.make_run(1, self.request)
        run2 = self.make_run(2, self.request)

        self.assertEqual(
            find_matching_runs(self.request, [run1, run2]),
            [run1, run2],
        )

    def test_different_parameters(self):
        different_request = self.request.model_copy(
            update={"num_reads": 200}
        )

        run = self.make_run(1, different_request)

        self.assertEqual(
            find_matching_runs(self.request, [run]),
            [],
        )