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
        detail: str = "",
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

    def test_validation_error(self):
        error = self.make_error(
            422,
            "Invalid assignment costs.",
        )

        self.assertEqual(
            get_http_error_message(error),
            "Invalid assignment costs.",
        )

    def test_internal_server_error(self):
        error = self.make_error(
            500,
            "Sensitive internal information.",
        )

        self.assertEqual(
            get_http_error_message(error),
            "An internal server error occurred.",
        )

    def test_service_unavailable(self):
        error = self.make_error(503)

        self.assertEqual(
            get_http_error_message(error),
            "The optimization service is temporarily unavailable.",
        )

    def test_not_found(self):
        error = self.make_error(404)

        self.assertEqual(
            get_http_error_message(error),
            "Request failed (HTTP 404).",
        )

    def test_missing_response(self):
        error = requests.exceptions.HTTPError()

        self.assertEqual(
            get_http_error_message(error),
            "An unknown HTTP error occurred.",
        )