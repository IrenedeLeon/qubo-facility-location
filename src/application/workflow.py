"""End-to-end facility location optimization workflow."""

from collections.abc import Mapping
from contracts.types import SolverType
from src.application.models import OptimizationResult

from src.core.build_facility_location import build_facility_location_bqm
from src.core.solvers import solve_exact, solve_simulated_annealing
from src.core.constraint_validation import is_feasible
from src.analysis.metrics import (
    compute_feasibility_rate,
    compute_mean_energy,
)
from src.application.input_validation import validate_optimization_inputs
from src.application.solution_decoder import decode_solution


def solve_facility_location(
    opening_costs: list[float],
    assignment_costs: list[list[float]],
    assignment_penalty_strength: float = 10.0,
    open_penalty_strength: float = 10.0,
    solver: SolverType = "simulated_annealing",
    num_reads: int = 100,
) -> OptimizationResult:
    """Solve a facility location optimization problem."""
    
    validate_optimization_inputs(
        opening_costs=opening_costs,
        assignment_costs=assignment_costs,
        assignment_penalty_strength=assignment_penalty_strength,
        open_penalty_strength=open_penalty_strength,
        solver=solver,
        num_reads=num_reads,
    )
    # 1. Determine problem dimensions
    num_clients = len(assignment_costs)
    num_facilities = len(opening_costs)

    # 2. Build the binary quadratic model
    bqm = build_facility_location_bqm(
        opening_costs=opening_costs,
        assignment_costs=assignment_costs,
        assignment_penalty_strength=assignment_penalty_strength,
        open_penalty_strength=open_penalty_strength,
    )

    # 3. Select and execute the solver
    if solver == "exact":
        sampleset = solve_exact(bqm)

    elif solver == "simulated_annealing":
        sampleset = solve_simulated_annealing(
            bqm=bqm,
            num_reads=num_reads,
        )

    else:
        raise ValueError(f"Unsupported solver: {solver}")

    # 4. Extract the lowest-energy solution
    best_sample = sampleset.first

    sample = {
        name: int(value)
        for name, value in best_sample.sample.items()
    }

    # 5. Validate the solution
    feasible = is_feasible(
        sample=sample,
        num_clients=num_clients,
        num_facilities=num_facilities,
    )

    # 6. Define the feasibility callback
    def feasibility_check(candidate: Mapping[str, int]) -> bool:
        return is_feasible(
            sample=candidate,
            num_clients=num_clients,
            num_facilities=num_facilities,
        )

    # 7. Compute optimization metrics
    num_feasible, feasibility_rate = compute_feasibility_rate(
        sampleset=sampleset,
        feasibility_check=feasibility_check,
    )

    mean_energy = compute_mean_energy(sampleset)

    decoded_solution = decode_solution(
            sample=sample,
            num_clients=num_clients,
            num_facilities=num_facilities,
        )

    # 8. Return structured results
    return {
        "solver": solver,
        "num_clients": num_clients,
        "num_facilities": num_facilities,
        "num_variables": bqm.num_variables,
        "best_energy": float(best_sample.energy),
        "sample": sample,
        "is_feasible": feasible,
        "num_feasible": int(num_feasible),
        "feasibility_rate": float(feasibility_rate),
        "mean_energy": float(mean_energy),
        "decoded_solution": decoded_solution,
    }