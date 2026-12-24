"""Integration tests for the facility location REST API."""

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.main import app
from api.routers.optimization import optimization_slot
from tests.fixtures import (
    reference_assignment_costs,
    reference_opening_costs,
)

class TestOptimizationAPI(unittest.TestCase):
    """Test the optimization API endpoints."""

    def setUp(self) -> None:
        """Initialize the test client and a valid request."""

        self.client = TestClient(app)

        self.payload = {
            "opening_costs": reference_opening_costs(),
            "assignment_costs": reference_assignment_costs(),
            "assignment_penalty_strength": 10.0,
            "open_penalty_strength": 10.0,
            "solver": "exact",
            "num_reads": 100,
        }

        self.endpoint = "/optimization/solve"

    def test_health(self) -> None:
        """Check that the API is available."""

        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "online"})

    def test_exact_optimization(self) -> None:
        """Solve a small problem using ExactSolver."""

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(result["solver"], "exact")
        self.assertEqual(result["num_clients"], 3)
        self.assertEqual(result["num_facilities"], 2)
        self.assertEqual(result["num_variables"], 8)
        self.assertAlmostEqual(result["best_energy"], 16.0)
        self.assertTrue(result["is_feasible"])

    def test_simulated_annealing(self) -> None:
        """Solve a problem using simulated annealing."""

        self.payload["solver"] = "simulated_annealing"

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(result["solver"], "simulated_annealing")
        self.assertEqual(result["num_variables"], 8)
        self.assertGreaterEqual(
            result["best_energy"],
            16.0 - 1e-9,
        )
        self.assertGreaterEqual(result["feasibility_rate"], 0.0)
        self.assertLessEqual(result["feasibility_rate"], 1.0)

        self.assertAlmostEqual(
            result["feasibility_rate"],
            result["num_feasible"] / 100,
        )

    def test_default_parameters(self) -> None:
        """Check that optional parameters have default values."""

        response = self.client.post(
            self.endpoint,
            json={
                "opening_costs": reference_opening_costs(),
                "assignment_costs": reference_assignment_costs(),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["solver"],
            "simulated_annealing",
        )

    def test_negative_cost(self) -> None:
        """Reject negative opening costs."""

        self.payload["opening_costs"] = [-8.0, 6.0]

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 422)

    def test_invalid_solver(self) -> None:
        """Reject unsupported solvers."""

        self.payload["solver"] = "quantum"

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 422)

    def test_unknown_field(self) -> None:
        """Reject unexpected request fields."""

        self.payload["unknown_parameter"] = 10

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 422)

    def test_missing_required_field(self) -> None:
        """Reject requests with missing required fields."""

        del self.payload["opening_costs"]

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 422)

    def test_incompatible_dimensions(self) -> None:
        """Reject incompatible problem dimensions."""

        self.payload["opening_costs"] = [8.0, 6.0, 4.0]

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"],
            "Each assignment cost row must match "
            "the number of facilities.",
        )

    def test_exact_variable_limit(self) -> None:
        """Reject problems exceeding the ExactSolver limit."""

        self.payload["assignment_costs"] = [
            [2.0, 5.0] for _ in range(10)
        ]

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 422)

    def test_simulated_annealing_reads_limit(self) -> None:
        """Reject excessive simulated annealing reads."""

        self.payload["solver"] = "simulated_annealing"
        self.payload["num_reads"] = 1001

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 422)

    def test_invalid_reads_type(self) -> None:
        """Reject string and boolean values for num_reads."""

        for invalid_value in ("100", True):
            with self.subTest(value=invalid_value):
                self.payload["num_reads"] = invalid_value

                response = self.client.post(
                    self.endpoint,
                    json=self.payload,
                )

                self.assertEqual(response.status_code, 422)

    @patch("api.routers.optimization.solve_facility_location")
    def test_internal_error(self, mock_workflow) -> None:
        """Ensure internal errors are not classified as HTTP 422."""

        mock_workflow.side_effect = ValueError(
            "Internal solver failure"
        )

        client = TestClient(
            app,
            raise_server_exceptions=False,
        )

        response = client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 500)
        self.assertNotIn(
            "Internal solver failure",
            response.text,
        )

    def test_decoded_solution(self):
        """Verify the decoded solution returned by the API."""
        response = self.client.post(
            "/optimization/solve",
            json={
                "opening_costs": [8, 6],
                "assignment_costs": [
                    [2, 5],
                    [3, 2],
                    [4, 3],
                ],
                "solver": "exact",
            },
        )

        self.assertEqual(response.status_code, 200)

        decoded = response.json()["decoded_solution"]

        self.assertEqual(decoded["open_facilities"], [1])
        self.assertEqual(decoded["closed_facilities"], [0])

        self.assertEqual(
            decoded["client_assignments"],
            {
                "0": [1],
                "1": [1],
                "2": [1],
            },
        )

    @patch("api.routers.optimization.solve_facility_location")
    def test_schema_facility_limit(self, mock_workflow) -> None:
        """Reject excessive facilities before invoking the workflow."""

        self.payload["opening_costs"] = [1.0] * 501

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 422)
        mock_workflow.assert_not_called()

    @patch("api.routers.optimization.solve_facility_location")
    def test_schema_client_limit(self, mock_workflow) -> None:
        """Reject excessive clients before invoking the workflow."""

        self.payload["assignment_costs"] = [[2.0, 5.0]] * 1000

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 422)
        mock_workflow.assert_not_called()

    @patch("api.routers.optimization.solve_facility_location")
    def test_schema_assignment_row_limit(self, mock_workflow) -> None:
        """Reject oversized assignment rows."""

        self.payload["assignment_costs"] = [[1.0] * 501]

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 422)
        mock_workflow.assert_not_called()

    @patch("api.routers.optimization.solve_facility_location")
    def test_schema_empty_assignment_row(self, mock_workflow) -> None:
        """Reject empty assignment rows."""

        self.payload["assignment_costs"] = [[]]

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 422)
        mock_workflow.assert_not_called()

    @patch("api.routers.optimization.solve_facility_location")
    def test_service_busy(self, mock_workflow) -> None:
        """Reject optimization requests when capacity is exhausted."""

        acquired = optimization_slot.acquire(blocking=False)
        self.assertTrue(acquired)

        try:
            response = self.client.post(
                self.endpoint,
                json=self.payload,
            )

            self.assertEqual(response.status_code, 503)
            self.assertEqual(
                response.json()["detail"],
                "The optimization service is busy.",
            )
            mock_workflow.assert_not_called()

        finally:
            optimization_slot.release()

    def test_slot_released_after_validation_error(self) -> None:
        """Release optimization capacity after invalid inputs."""

        invalid_payload = {
            **self.payload,
            "opening_costs": [8.0, 6.0, 4.0],
        }

        response = self.client.post(
            self.endpoint,
            json=invalid_payload,
        )

        self.assertEqual(response.status_code, 422)

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 200)

    def test_slot_released_after_internal_error(self) -> None:
        """Release optimization capacity after unexpected failures."""

        client = TestClient(
            app,
            raise_server_exceptions=False,
        )

        with patch(
            "api.routers.optimization.solve_facility_location",
            side_effect=RuntimeError("Unexpected failure"),
        ):
            response = client.post(
                self.endpoint,
                json=self.payload,
            )

        self.assertEqual(response.status_code, 500)

        response = self.client.post(
            self.endpoint,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 200)

if __name__ == "__main__":
    unittest.main()
