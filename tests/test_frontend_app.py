"""Automated tests for the Streamlit application."""

# Streamlit AppTest exposes widget-specific methods that Pylint
# cannot reliably infer from its element collections.
# pylint: disable=no-member

import unittest
from pathlib import Path
from unittest.mock import patch

import requests
from pydantic import ValidationError
from streamlit.testing.v1 import AppTest

from contracts.schemas import (
    DecodedSolutionResponse,
    OptimizationResponse,
)
from tests.fixtures import (
    reference_assignment_costs,
    reference_opening_costs,
    reference_optimal_sample,
)

APP_PATH = (
    Path(__file__).resolve().parents[1]
    / "frontend"
    / "app.py"
)

MOCK_SOLVER = "frontend.execution.solve_optimization"


def reference_response() -> OptimizationResponse:
    """Create a feasible reference optimization response."""
    return OptimizationResponse(
        solver="exact",
        num_clients=3,
        num_facilities=2,
        num_variables=8,
        best_energy=16.0,
        sample=reference_optimal_sample(),
        is_feasible=True,
        num_feasible=10,
        feasibility_rate=10 / 256,
        mean_energy=46.5,
        decoded_solution=DecodedSolutionResponse(
            open_facilities=[1],
            closed_facilities=[0],
            client_assignments={
                0: [1],
                1: [1],
                2: [1],
            },
        ),
    )


def infeasible_response() -> OptimizationResponse:
    """Create an infeasible optimization response."""
    return OptimizationResponse(
        solver="simulated_annealing",
        num_clients=3,
        num_facilities=2,
        num_variables=8,
        best_energy=30.0,
        sample={
            variable: 0
            for variable in reference_optimal_sample()
        },
        is_feasible=False,
        num_feasible=0,
        feasibility_rate=0.0,
        mean_energy=30.0,
        decoded_solution=DecodedSolutionResponse(
            open_facilities=[],
            closed_facilities=[0, 1],
            client_assignments={
                0: [],
                1: [],
                2: [],
            },
        ),
    )

class TestFrontendApp(unittest.TestCase):
    """Test Streamlit application behavior."""

    def setUp(self) -> None:
        """Create an independent application for each test."""
        self.app = AppTest.from_file(
            str(APP_PATH),
            default_timeout=15,
        )

    # -------------------------------------------------
    # Helper methods
    # -------------------------------------------------

    def _click_button(self, label: str) -> None:
        """Find and click a button by its label."""
        button = next(
            button
            for button in self.app.button
            if button.label == label
        )
        button.click().run()

    def _submit_reference_problem(self) -> None:
        """Submit the default problem using the exact solver."""
        self.app.run()
        self.app.selectbox[0].select("exact").run()
        self._click_button("Run optimization")

    def _assert_no_exceptions(self) -> None:
        """Verify that Streamlit raised no exceptions."""
        self.assertEqual(len(self.app.exception), 0)

    def _assert_error_message(self, message: str) -> None:
        """Verify that an expected error is displayed."""
        messages = [
            element.value
            for element in self.app.error
        ]
        self.assertIn(message, messages)

    def _assert_empty_history(self) -> None:
        """Verify that no unsuccessful run was stored."""
        self.assertEqual(
            self.app.session_state["history"],
            [],
        )
        self.assertIsNone(
            self.app.session_state["last_run"]
        )

    def _assert_backend_failure(
        self,
        error: Exception,
        expected_message: str,
    ) -> None:
        """Verify the application's behavior after a backend failure."""
        with patch(
            MOCK_SOLVER,
            side_effect=error,
        ) as mock_solve:
            self._submit_reference_problem()
            mock_solve.assert_called_once()

        self._assert_no_exceptions()
        self._assert_error_message(expected_message)
        self._assert_empty_history()

    # -------------------------------------------------
    # Initialization
    # -------------------------------------------------

    def test_app_loads_without_errors(self) -> None:
        """Verify that the application starts successfully."""
        self.app.run()

        self._assert_no_exceptions()

    def test_default_widget_values(self) -> None:
        """Verify the default optimization configuration."""
        self.app.run()

        expected_values = {
            "Number of clients": 3,
            "Number of facilities": 2,
            "Number of reads": 100,
            "Facility 1": 8.0,
            "Facility 2": 6.0,
            "Assignment penalty": 10.0,
            "Opening penalty": 10.0,
        }

        actual_values = {
            widget.label: widget.value
            for widget in self.app.number_input
        }

        for label, expected in expected_values.items():
            with self.subTest(label=label):
                self.assertEqual(
                    actual_values[label],
                    expected,
                )

        self.assertEqual(
            self.app.selectbox[0].value,
            "simulated_annealing",
        )

    def test_initial_session_state(self) -> None:
        """Verify the initial session state."""
        self.app.run()

        self._assert_empty_history()

        self.assertIsNone(
            self.app.session_state["pending_request"]
        )
        self.assertIsNone(
            self.app.session_state["selected_run_id"]
        )

    # -------------------------------------------------
    # Problem configuration
    # -------------------------------------------------

    def test_change_number_of_clients(self) -> None:
        """Verify that the problem dimensions can change."""
        self.app.run()

        self.app.number_input[0].set_value(5).run()

        self.assertEqual(
            self.app.number_input[0].value,
            5,
        )
        self.assertEqual(
            self.app.number_input[1].value,
            2,
        )

        self._assert_no_exceptions()

    def test_change_number_of_facilities(self) -> None:
        """Verify that additional facilities are supported."""
        self.app.run()

        self.app.number_input[1].set_value(3).run()

        self.assertEqual(
            self.app.number_input[1].value,
            3,
        )
        self.assertEqual(
            self.app.number_input(key="opening_2").value,
            10.0,
        )

        self._assert_no_exceptions()

    def test_select_exact_solver(self) -> None:
        """Verify that the exact solver can be selected."""
        self.app.run()

        self.app.selectbox[0].select("exact").run()

        self.assertEqual(
            self.app.selectbox[0].value,
            "exact",
        )
        self.assertFalse(self.app.button[0].disabled)

        self._assert_no_exceptions()

    def test_exact_solver_disabled_for_large_problem(self) -> None:
        """Prevent exact optimization above the variable limit."""
        self.app.run()

        self.app.number_input[0].set_value(10).run()
        self.app.selectbox[0].select("exact").run()

        self.assertTrue(self.app.button[0].disabled)

        warnings = [
            element.value
            for element in self.app.warning
        ]

        self.assertIn(
            "Exact solver supports a maximum of 16 variables.",
            warnings,
        )

        self._assert_no_exceptions()

    def test_simulated_annealing_enabled_for_large_problem(self) -> None:
        """Allow simulated annealing for larger problems."""
        self.app.run()

        self.app.number_input[0].set_value(10).run()
        self.app.selectbox[0].select(
            "simulated_annealing"
        ).run()

        self.assertFalse(self.app.button[0].disabled)

        self._assert_no_exceptions()

    def test_invalid_opening_cost(self) -> None:
        """Reject negative opening costs before calling the API."""
        self.app.run()

        self.app.number_input(
            key="opening_0"
        ).set_value(-1.0)

        with patch(MOCK_SOLVER) as mock_solve:
            self._click_button("Run optimization")

            mock_solve.assert_not_called()

        self._assert_error_message(
            "Invalid optimization parameters."
        )

        self._assert_empty_history()
        self._assert_no_exceptions()

    # -------------------------------------------------
    # Successful optimization
    # -------------------------------------------------

    def test_successful_optimization(self) -> None:
        """Verify successful optimization and history storage."""
        with patch(
            MOCK_SOLVER,
            return_value=reference_response(),
        ) as mock_solve:
            self._submit_reference_problem()

            mock_solve.assert_called_once()

            request = mock_solve.call_args.args[0]

            self.assertEqual(request.solver, "exact")
            self.assertEqual(
                request.opening_costs,
                reference_opening_costs(),
            )

            self.assertEqual(
                request.assignment_costs,
                reference_assignment_costs(),
            )

        history = self.app.session_state["history"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["run_id"], 1)
        self.assertEqual(
            history[0]["result"].best_energy,
            16.0,
        )
        self.assertTrue(
            history[0]["result"].is_feasible
        )
        self.assertEqual(
            self.app.session_state["selected_run_id"],
            1,
        )

        self._assert_no_exceptions()

    def test_feasible_result_display(self) -> None:
        """Verify that a feasible result is displayed correctly."""
        with patch(
            MOCK_SOLVER,
            return_value=reference_response(),
        ):
            self._submit_reference_problem()

        messages = [
            element.value
            for element in self.app.success
        ]

        self.assertIn(
            "Feasible solution found.",
            messages,
        )

        metrics = {
            metric.label: metric.value
            for metric in self.app.metric
        }

        self.assertEqual(
            metrics["Best energy"],
            "16.00",
        )
        self.assertEqual(
            metrics["Mean energy"],
            "46.50",
        )
        self.assertEqual(
            metrics["Feasible samples"],
            "3.91%",
        )

        self._assert_no_exceptions()

    def test_infeasible_result_display(self) -> None:
        """Verify that infeasible solutions are reported."""
        self.app.run()

        with patch(
            MOCK_SOLVER,
            return_value=infeasible_response(),
        ) as mock_solve:
            self._click_button("Run optimization")

            mock_solve.assert_called_once()

        warnings = [
            element.value
            for element in self.app.warning
        ]

        self.assertIn(
            "The solution is infeasible.",
            warnings,
        )

        history = self.app.session_state["history"]

        self.assertEqual(len(history), 1)
        self.assertFalse(
            history[0]["result"].is_feasible
        )

        self._assert_no_exceptions()

    # -------------------------------------------------
    # Optimization history
    # -------------------------------------------------

    def test_reuse_previous_result(self) -> None:
        """Reuse an existing result without another API call."""
        with patch(
            MOCK_SOLVER,
            return_value=reference_response(),
        ) as mock_solve:
            self._submit_reference_problem()
            self._click_button("Run optimization")

            self.assertIsNotNone(
                self.app.session_state["pending_request"]
            )

            self._click_button("Reuse previous result")

            mock_solve.assert_called_once()

        self.assertEqual(
            len(self.app.session_state["history"]),
            1,
        )
        self.assertEqual(
            self.app.session_state["selected_run_id"],
            1,
        )
        self.assertIsNone(
            self.app.session_state["pending_request"]
        )

        self._assert_no_exceptions()

    def test_run_optimization_again(self) -> None:
        """Execute a new optimization with identical parameters."""
        with patch(
            MOCK_SOLVER,
            return_value=reference_response(),
        ) as mock_solve:
            self._submit_reference_problem()
            self._click_button("Run optimization")
            self._click_button("Run again")

            self.assertEqual(mock_solve.call_count, 2)

        history = self.app.session_state["history"]

        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["run_id"], 1)
        self.assertEqual(history[1]["run_id"], 2)

        self.assertEqual(
            self.app.session_state["selected_run_id"],
            2,
        )
        self.assertIsNone(
            self.app.session_state["pending_request"]
        )

        self._assert_no_exceptions()

    def test_cancel_pending_optimization(self) -> None:
        """Cancel a repeated request without calling the API."""
        with patch(
            MOCK_SOLVER,
            return_value=reference_response(),
        ) as mock_solve:
            self._submit_reference_problem()
            self._click_button("Run optimization")
            self._click_button("Cancel")

            mock_solve.assert_called_once()

        self.assertEqual(
            len(self.app.session_state["history"]),
            1,
        )
        self.assertIsNone(
            self.app.session_state["pending_request"]
        )
        self.assertEqual(
            self.app.session_state["selected_run_id"],
            1,
        )

        self._assert_no_exceptions()

    def test_select_previous_optimization_run(self) -> None:
        """Display an earlier result without executing the solver."""
        with patch(
            MOCK_SOLVER,
            return_value=reference_response(),
        ) as mock_solve:
            self._submit_reference_problem()
            self._click_button("Run optimization")
            self._click_button("Run again")

            self.app.selectbox(
                key="selected_run_id"
            ).select(1).run()

            self.assertEqual(mock_solve.call_count, 2)

        self.assertEqual(
            self.app.session_state["selected_run_id"],
            1,
        )
        self.assertEqual(
            len(self.app.session_state["history"]),
            2,
        )

        captions = [
            element.value
            for element in self.app.caption
        ]

        self.assertIn(
            "Displaying optimization run 1.",
            captions,
        )

        self._assert_no_exceptions()


    # -------------------------------------------------
    # Backend error handling
    # -------------------------------------------------

    def test_backend_timeout(self) -> None:
        """Display a meaningful timeout error."""
        self._assert_backend_failure(
            requests.exceptions.Timeout(),
            "The optimization request timed out.",
        )

    def test_backend_connection_error(self) -> None:
        """Handle an unavailable backend."""
        self._assert_backend_failure(
            requests.exceptions.ConnectionError(),
            "Could not connect to the backend.",
        )

    def test_backend_http_error(self) -> None:
        """Handle an internal server error."""
        response = requests.Response()
        response.status_code = 500

        error = requests.exceptions.HTTPError(
            response=response,
        )

        self._assert_backend_failure(
            error,
            "An internal server error occurred.",
        )

    def test_backend_validation_error(self) -> None:
        """Handle an invalid response from the API."""
        with self.assertRaises(ValidationError) as context:
            OptimizationResponse.model_validate({})

        self._assert_backend_failure(
            context.exception,
            "Invalid response received from the backend.",
        )

    def test_unexpected_request_exception(self) -> None:
        """Handle other communication failures."""
        self._assert_backend_failure(
            requests.exceptions.RequestException(),
            "An unexpected communication error occurred.",
        )

    def test_failed_run_preserves_previous_history(self) -> None:
        """Preserve successful results after a failed execution."""
        with patch(
            MOCK_SOLVER,
            side_effect=[
                reference_response(),
                requests.exceptions.Timeout(),
            ],
        ) as mock_solve:
            self._submit_reference_problem()
            self._click_button("Run optimization")
            self._click_button("Run again")

            self.assertEqual(mock_solve.call_count, 2)

        history = self.app.session_state["history"]

        self.assertEqual(len(history), 1)
        self.assertEqual(
            history[0]["result"].best_energy,
            16.0,
        )
        self.assertEqual(
            self.app.session_state["selected_run_id"],
            1,
        )

        self._assert_error_message(
            "The optimization request timed out."
        )
        self._assert_no_exceptions()


if __name__ == "__main__":
    unittest.main()
