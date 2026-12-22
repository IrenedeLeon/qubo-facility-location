"""Input validation for facility location optimization."""

from math import isfinite

from contracts.types import SolverType
from src.application.exceptions import OptimizationValidationError

MAX_EXACT_VARIABLES = 16
MAX_SA_VARIABLES = 1000
MAX_SA_READS = 1000


def validate_optimization_inputs(
    opening_costs: list[float],
    assignment_costs: list[list[float]],
    assignment_penalty_strength: float,
    open_penalty_strength: float,
    solver: SolverType,
    num_reads: int,
) -> None:
    """Validate problem dimensions, costs and solver settings."""

    if not opening_costs:
        raise OptimizationValidationError(
            "At least one facility is required."
        )

    if not assignment_costs:
        raise OptimizationValidationError(
            "At least one client is required."
        )

    num_facilities = len(opening_costs)
    num_clients = len(assignment_costs)
    num_variables = num_facilities * (num_clients + 1)

    if solver == "exact":
        if num_variables > MAX_EXACT_VARIABLES:
            raise OptimizationValidationError(
                f"ExactSolver supports at most "
                f"{MAX_EXACT_VARIABLES} variables in this application."
            )

    elif solver == "simulated_annealing":
        if num_variables > MAX_SA_VARIABLES:
            raise OptimizationValidationError(
                f"Simulated Annealing supports at most "
                f"{MAX_SA_VARIABLES} variables in this application."
            )

        if type(num_reads) is not int or not 1 <= num_reads <= MAX_SA_READS:
            raise OptimizationValidationError(
                f"num_reads must be an integer between "
                f"1 and {MAX_SA_READS}."
            )

    else:
        raise OptimizationValidationError(
            f"Unsupported solver: {solver}"
        )

    for row in assignment_costs:
        if len(row) != num_facilities:
            raise OptimizationValidationError(
                "Each assignment cost row must match "
                "the number of facilities."
            )

    for cost in opening_costs:
        if not isfinite(cost) or cost < 0:
            raise OptimizationValidationError(
                "Opening costs must be finite and non-negative."
            )

    for row in assignment_costs:
        for cost in row:
            if not isfinite(cost) or cost < 0:
                raise OptimizationValidationError(
                    "Assignment costs must be finite and non-negative."
                )

    for penalty in (
        assignment_penalty_strength,
        open_penalty_strength,
    ):
        if not isfinite(penalty) or penalty <= 0:
            raise OptimizationValidationError(
                "Penalty strengths must be finite and positive."
            )
        