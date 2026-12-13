"""Optimization endpoints for the facility location API."""

from fastapi import APIRouter, HTTPException

from contracts.schemas import OptimizationRequest, OptimizationResponse
from src.application.exceptions import OptimizationValidationError
from src.application.workflow import solve_facility_location


router = APIRouter(
    prefix="/optimization",
    tags=["Optimization"],
)


@router.post("/solve", response_model=OptimizationResponse)
def solve(request: OptimizationRequest) -> OptimizationResponse:
    """Solve a facility location optimization problem."""

    try:
        result = solve_facility_location(
            opening_costs=request.opening_costs,
            assignment_costs=request.assignment_costs,
            assignment_penalty_strength=request.assignment_penalty_strength,
            open_penalty_strength=request.open_penalty_strength,
            solver=request.solver,
            num_reads=request.num_reads,
        )

    except OptimizationValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    return OptimizationResponse.model_validate(result)