"""Optimization endpoints for the facility location API."""

from threading import BoundedSemaphore

from fastapi import APIRouter, HTTPException

from contracts.schemas import OptimizationRequest, OptimizationResponse
from src.application.exceptions import OptimizationValidationError
from src.application.workflow import solve_facility_location


router = APIRouter(
    prefix="/optimization",
    tags=["Optimization"],
)

optimization_slot = BoundedSemaphore(value=1)

@router.post("/solve", response_model=OptimizationResponse)
def solve(request: OptimizationRequest) -> OptimizationResponse:
    """Solve a facility location optimization problem."""

    if not optimization_slot.acquire(blocking=False):
        raise HTTPException(
            status_code=503,
            detail="The optimization service is busy.",
        )

    try:
        result = solve_facility_location(
            opening_costs=request.opening_costs,
            assignment_costs=request.assignment_costs,
            assignment_penalty_strength=request.assignment_penalty_strength,
            open_penalty_strength=request.open_penalty_strength,
            solver=request.solver,
            num_reads=request.num_reads,
        )

        return OptimizationResponse.model_validate(result)

    except OptimizationValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    finally:
        optimization_slot.release()
