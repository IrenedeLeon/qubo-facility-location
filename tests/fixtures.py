"""Shared reference fixtures for facility location tests."""


def reference_opening_costs() -> list[float]:
    """Return opening costs for the reference problem."""
    return [8.0, 6.0]


def reference_assignment_costs() -> list[list[float]]:
    """Return assignment costs for the reference problem."""
    return [
        [2.0, 5.0],
        [3.0, 2.0],
        [4.0, 3.0],
    ]


def reference_optimal_sample() -> dict[str, int]:
    """Return the known optimal sample for the reference problem."""
    return {
        "facility_0": 0,
        "facility_1": 1,
        "assignment_0_0": 0,
        "assignment_0_1": 1,
        "assignment_1_0": 0,
        "assignment_1_1": 1,
        "assignment_2_0": 0,
        "assignment_2_1": 1,
    }
