"""Unit tests for facility location solution decoding."""

import unittest

from src.application.solution_decoder import decode_solution


class TestSolutionDecoder(unittest.TestCase):
    """Test decoding of binary solutions."""

    def test_feasible_solution(self):
        """Decode a feasible facility location solution."""
        sample = {
            "facility_0": 0,
            "facility_1": 1,
            "assignment_0_0": 0,
            "assignment_0_1": 1,
        }

        result = decode_solution(sample, 1, 2)

        self.assertEqual(result["open_facilities"], [1])
        self.assertEqual(result["closed_facilities"], [0])
        self.assertEqual(result["client_assignments"], {0: [1]})

    def test_unassigned_client(self):
        """Preserve clients without facility assignments."""
        sample = {
            "facility_0": 1,
            "assignment_0_0": 0,
        }

        result = decode_solution(sample, 1, 1)

        self.assertEqual(result["client_assignments"], {0: []})

    def test_multiple_assignments(self):
        """Preserve multiple facility assignments for a client."""
        sample = {
            "facility_0": 1,
            "facility_1": 1,
            "assignment_0_0": 1,
            "assignment_0_1": 1,
        }

        result = decode_solution(sample, 1, 2)

        self.assertEqual(result["client_assignments"], {0: [0, 1]})

    def test_assignment_to_closed_facility(self):
        """Preserve assignments to closed facilities."""
        sample = {
            "facility_0": 0,
            "assignment_0_0": 1,
        }

        result = decode_solution(sample, 1, 1)

        self.assertEqual(result["closed_facilities"], [0])
        self.assertEqual(result["client_assignments"], {0: [0]})
