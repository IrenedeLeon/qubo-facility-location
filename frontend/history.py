"""Utilities for managing optimization history."""

from contracts.schemas import OptimizationRequest
from frontend.models import OptimizationRun


def find_matching_runs(
    request: OptimizationRequest,
    history: list[OptimizationRun],
) -> list[OptimizationRun]:
    """Find previous runs with identical input parameters."""

    return [
        run
        for run in history
        if run["request"] == request
    ]
