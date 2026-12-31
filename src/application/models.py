"""Data models for facility location optimization."""

from typing import TypedDict

from contracts.types import SolverType

class DecodedSolution(TypedDict):
    """Interpretable facility location decisions."""

    open_facilities: list[int]
    closed_facilities: list[int]
    client_assignments: dict[int, list[int]]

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
    decoded_solution: DecodedSolution
