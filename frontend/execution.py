"""Execute optimization requests and build history records."""

from datetime import datetime, timezone
from time import perf_counter

from contracts.schemas import OptimizationRequest
from frontend.api_client import solve_optimization
from frontend.models import OptimizationRun

def execute_optimization(
    request: OptimizationRequest,
    run_id: int,
) -> OptimizationRun:
    """Execute an optimization and return its history record."""

    timestamp = datetime.now(timezone.utc)
    start = perf_counter()

    result = solve_optimization(request)

    execution_time = perf_counter() - start

    return {
        "run_id": run_id,
        "timestamp": timestamp,
        "request": request,
        "result": result,
        "execution_time": execution_time,
    }
