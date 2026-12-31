"""User-friendly messages for HTTP errors."""

import requests


def get_http_error_message(
    error: requests.exceptions.HTTPError,
) -> str:
    """Convert an HTTP error into a user-friendly message."""

    response = error.response

    if response is None:
        return "An unknown HTTP error occurred."

    if response.status_code == 422:
        try:
            detail = response.json().get("detail")
        except (ValueError, AttributeError):
            return "Invalid optimization parameters."

        if isinstance(detail, str):
            return detail

        return "Invalid optimization parameters."

    if response.status_code == 503:
        return "The optimization service is temporarily unavailable."

    if response.status_code >= 500:
        return "An internal server error occurred."

    return f"Request failed (HTTP {response.status_code})."
