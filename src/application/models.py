"""Data models for facility location optimization."""

from typing import Literal, TypedDict


SolverType = Literal["exact", "simulated_annealing"]


class OptimizationResult(TypedDict):
    """Structured result of a facility location optimization."""

    solver: SolverType
    num_clients: int
    num_facilities: int
    num_variables: int
    best_energy: float
    sample: dict[str, int]
    is_feasible: bool
    num_feasible: int
    feasibility_rate: float
    mean_energy: float