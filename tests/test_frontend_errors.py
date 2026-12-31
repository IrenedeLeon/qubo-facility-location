"""Unit tests for frontend HTTP error handling."""

import json
import unittest

import requests

from frontend.errors import get_http_error_message


class TestFrontendErrors(unittest.TestCase):
    """Test user-friendly HTTP error messages."""

    @staticmethod
    def make_error(
        status_code: int,
        detail: object = "",
    ) -> requests.exceptions.HTTPError:
        """Create an HTTP error for testing."""

        response = requests.Response()
        response.status_code = status_code
        response._content = json.dumps(
            {"detail": detail}
        ).encode("utf-8")

        return requests.exceptions.HTTPError(
            response=response
        )

    def test_validation_error(self) -> None:
        """Return the validation message provided by the API."""

        error = self.make_error(
            422,
            "Invalid assignment costs.",
        )

        self.assertEqual(
            get_http_error_message(error),
            "Invalid assignment costs.",
        )

    def test_internal_server_error(self) -> None:
        """Do not expose sensitive internal error details."""

        error = self.make_error(
            500,
            "Sensitive internal information.",
        )

        self.assertEqual(
            get_http_error_message(error),
            "An internal server error occurred.",
        )

    def test_service_unavailable(self) -> None:
        """Handle temporary service unavailability."""

        error = self.make_error(503)

        self.assertEqual(
            get_http_error_message(error),
            "The optimization service is temporarily unavailable.",
        )

    def test_not_found(self) -> None:
        """Handle an unavailable endpoint."""

        error = self.make_error(404)

        self.assertEqual(
            get_http_error_message(error),
            "Request failed (HTTP 404).",
        )

    def test_missing_response(self) -> None:
        """Handle an HTTP error without a response."""

        error = requests.exceptions.HTTPError()

        self.assertEqual(
            get_http_error_message(error),
            "An unknown HTTP error occurred.",
        )

    def test_validation_error_with_invalid_json(self) -> None:
        """Handle a validation response containing malformed JSON."""

        response = requests.Response()
        response.status_code = 422
        response._content = b"Invalid JSON content"

        error = requests.exceptions.HTTPError(
            response=response
        )

        self.assertEqual(
            get_http_error_message(error),
            "Invalid optimization parameters.",
        )

    def test_validation_error_with_non_dictionary_json(self) -> None:
        """Handle valid JSON that is not a dictionary."""

        response = requests.Response()
        response.status_code = 422
        response._content = b'["Invalid parameters"]'

        error = requests.exceptions.HTTPError(
            response=response
        )

        self.assertEqual(
            get_http_error_message(error),
            "Invalid optimization parameters.",
        )

    def test_validation_error_with_structured_detail(self) -> None:
        """Handle structured validation errors from FastAPI."""

        error = self.make_error(
            422,
            [
                {
                    "loc": ["body", "opening_costs"],
                    "msg": "Invalid value",
                    "type": "value_error",
                }
            ],
        )

        self.assertEqual(
            get_http_error_message(error),
            "Invalid optimization parameters.",
        )

    def test_validation_error_without_detail(self) -> None:
        """Handle a validation response without a detail field."""

        response = requests.Response()
        response.status_code = 422
        response._content = b"{}"

        error = requests.exceptions.HTTPError(
            response=response
        )

        self.assertEqual(
            get_http_error_message(error),
            "Invalid optimization parameters.",
        )


if __name__ == "__main__":
    unittest.main()
