"""Decode binary facility location solutions."""

from collections.abc import Mapping
from src.application.models import DecodedSolution


def decode_solution(
    sample: Mapping[str, int],
    num_clients: int,
    num_facilities: int,
) -> DecodedSolution:
    """Convert binary variables into facility location decisions."""

    open_facilities = [
        j for j in range(num_facilities)
        if sample[f"facility_{j}"] == 1
    ]

    closed_facilities = [
        j for j in range(num_facilities)
        if sample[f"facility_{j}"] == 0
    ]

    client_assignments = {
        i: [
            j for j in range(num_facilities)
            if sample[f"assignment_{i}_{j}"] == 1
        ]
        for i in range(num_clients)
    }

    return {
        "open_facilities": open_facilities,
        "closed_facilities": closed_facilities,
        "client_assignments": client_assignments,
    }
