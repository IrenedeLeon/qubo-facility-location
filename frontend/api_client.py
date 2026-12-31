"""HTTP client for the optimization API."""

import os

import requests

from contracts.schemas import (
    OptimizationRequest,
    OptimizationResponse,
)


API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000",
)


def solve_optimization(
    request: OptimizationRequest,
) -> OptimizationResponse:
    """Send an optimization request to the backend."""

    response = requests.post(
        f"{API_BASE_URL}/optimization/solve",
        json=request.model_dump(mode="json"),
        timeout=60,
    )

    response.raise_for_status()

    return OptimizationResponse.model_validate(
        response.json()
    )
