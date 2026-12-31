"""Data models for the optimization frontend."""

from datetime import datetime
from typing import TypedDict

from contracts.schemas import (
    OptimizationRequest,
    OptimizationResponse,
)


class OptimizationRun(TypedDict):
    """Record of a completed optimization."""

    run_id: int
    timestamp: datetime
    request: OptimizationRequest
    result: OptimizationResponse
    execution_time: float
