"""Request and response schemas for the optimization API."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from contracts.types import SolverType


Cost = Annotated[
    float,
    Field(ge=0, allow_inf_nan=False),
]

Penalty = Annotated[
    float,
    Field(gt=0, allow_inf_nan=False),
]

MAX_FACILITIES = 500
MAX_CLIENTS = 999

AssignmentRow = Annotated[
    list[Cost],
    Field(min_length=1, max_length=MAX_FACILITIES),
]

class OptimizationRequest(BaseModel):
    """Input data for a facility location optimization."""

    model_config = ConfigDict(extra="forbid")

    opening_costs: list[Cost] = Field(
        min_length=1,
        max_length=MAX_FACILITIES,
    )

    assignment_costs: list[AssignmentRow] = Field(
        min_length=1,
        max_length=MAX_CLIENTS,
    )

    assignment_penalty_strength: Penalty = 10.0

    open_penalty_strength: Penalty = 10.0

    solver: SolverType = "simulated_annealing"

    num_reads: int = Field(default=100, ge=1, strict=True)

class DecodedSolutionResponse(BaseModel):
    """Decoded facility location decisions."""

    open_facilities: list[int]
    closed_facilities: list[int]
    client_assignments: dict[int, list[int]]

class OptimizationResponse(BaseModel):
    """Results returned by the optimization API."""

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
    decoded_solution: DecodedSolutionResponse
