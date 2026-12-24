"""Unit tests for the frontend HTTP client."""

import unittest
from unittest.mock import patch

import requests

from contracts.schemas import OptimizationRequest
from frontend.api_client import API_BASE_URL, solve_optimization
from tests.fixtures import (
    reference_assignment_costs,
    reference_opening_costs,
    reference_optimal_sample,
)

class TestFrontendAPIClient(unittest.TestCase):
    """Test HTTP communication with the backend."""

    def setUp(self) -> None:
        """Initialize a reference optimization request."""
        self.request = OptimizationRequest(
            opening_costs=reference_opening_costs(),
            assignment_costs=reference_assignment_costs(),
        )

    @patch("frontend.api_client.requests.post")
    def test_successful_request(self, mock_post):
        """Verify successful communication with the optimization API."""
        mock_response = mock_post.return_value

        mock_response.json.return_value = {
            "solver": "simulated_annealing",
            "num_clients": 3,
            "num_facilities": 2,
            "num_variables": 8,
            "best_energy": 16.0,
            "sample": reference_optimal_sample(),
            "is_feasible": True,
            "num_feasible": 100,
            "feasibility_rate": 1.0,
            "mean_energy": 16.4,
            "decoded_solution": {
                "open_facilities": [1],
                "closed_facilities": [0],
                "client_assignments": {
                    "0": [1],
                    "1": [1],
                    "2": [1],
                },
            },
        }

        result = solve_optimization(self.request)

        mock_post.assert_called_once_with(
            f"{API_BASE_URL}/optimization/solve",
            json=self.request.model_dump(mode="json"),
            timeout=60,
        )

        mock_response.raise_for_status.assert_called_once()

        self.assertEqual(result.best_energy, 16.0)
        self.assertTrue(result.is_feasible)
        self.assertEqual(
            result.decoded_solution.client_assignments[0],
            [1],
        )

    @patch("frontend.api_client.requests.post")
    def test_http_error(self, mock_post):
        """Verify that HTTP errors are propagated."""
        mock_post.return_value.raise_for_status.side_effect = (
            requests.exceptions.HTTPError("Backend error")
        )

        with self.assertRaises(requests.exceptions.HTTPError):
            solve_optimization(self.request)

    @patch("frontend.api_client.requests.post")
    def test_connection_error(self, mock_post):
        """Verify that connection errors are propagated."""
        mock_post.side_effect = (
            requests.exceptions.ConnectionError()
        )

        with self.assertRaises(requests.exceptions.ConnectionError):
            solve_optimization(self.request)
