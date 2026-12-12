import unittest
from copy import deepcopy

from solution import desk_coverage


def shift(employee, start, end, desk="East"):
    return dict(employee=employee, desk=desk, start=start, end=end)


class DeskCoverageTests(unittest.TestCase):
    def check_report(self, shifts, start, end, required, minimum, missing, gaps, desk="East"):
        original = deepcopy(shifts)
        report = desk_coverage(shifts, desk, start, end, required)
        self.assertEqual(shifts, original, "The report changed the supplied shifts")
        self.assertIsInstance(report, dict)
        self.assertEqual(report, {
            "minimum": minimum,
            "missing_hours": missing,
            "gaps": gaps,
        })

    def test_no_shifts_leave_the_whole_window_short(self):
        self.check_report([], 0, 24, 5, 0, 120, [[0, 24]])
        self.check_report([], 13, 14, 1, 0, 1, [[13, 14]])

    def test_last_hour_and_exact_threshold(self):
        shifts = [shift("Jo", 23, 24), shift("Bo", 22, 23)]
        self.check_report(shifts, 23, 24, 1, 1, 0, [])
        self.check_report(shifts, 23, 24, 2, 1, 1, [[23, 24]])

    def test_handoff_has_no_gap_and_minimum_can_exceed_requirement(self):
        shifts = [shift("A", 0, 24), shift("C", 12, 24), shift("B", 0, 12)]
        self.check_report(shifts, 0, 24, 1, 2, 0, [])
        self.check_report(shifts, 0, 24, 2, 2, 0, [])

    def test_clip_shifts_at_both_ends_and_ignore_touching_shifts(self):
        shifts = [
            shift("A", 0, 24), shift("B", 2, 10), shift("C", 11, 23),
            shift("D", 1, 8), shift("E", 13, 15),
        ]
        # In [8, 13) the counts are 2, 2, 1, 2, 2.
        self.check_report(shifts, 8, 13, 2, 1, 1, [[10, 11]])
        self.check_report(shifts, 8, 13, 3, 1, 6, [[8, 13]])

    def test_duplicates_partial_overlaps_and_returning_employee(self):
        shifts = [
            shift("A", 10, 13), shift("A", 5, 9), shift("B", 6, 10),
            shift("A", 6, 7), shift("A", 3, 7), shift("A", 5, 9),
        ]
        # Both A and B work only during [6, 9). One works at all other hours.
        for order in (shifts, shifts[::-1]):
            with self.subTest(order=order):
                self.check_report(order, 4, 13, 2, 1, 6, [[4, 6], [9, 13]])

    def test_employee_and_desk_names_match_exactly(self):
        shifts = [
            shift("Ana", 8, 10), shift("ana", 8, 11), shift(" Ana", 8, 10),
            shift("Ana", 10, 12, "east"), shift("Jo", 8, 12, "East "),
            shift("Mo", 8, 12, "West"),
        ]
        self.check_report(shifts, 8, 12, 3, 0, 5, [[10, 12]])
        self.check_report(shifts, 8, 12, 1, 0, 2, [[8, 10]], desk="east")
        self.check_report(shifts, 8, 12, 2, 0, 8, [[8, 12]], desk="North")

    def test_same_employee_can_work_at_two_desks_in_the_same_hour(self):
        shifts = [
            shift("Jo", 0, 3, "West"), shift("Jo", 1, 4),
            shift("Bo", 0, 4), shift("Bo", 0, 1, "West"),
        ]
        self.check_report(shifts, 0, 4, 2, 1, 1, [[0, 1]])
        self.check_report(shifts, 0, 4, 2, 0, 4, [[1, 4]], desk="West")

    def test_adjacent_shifts_and_a_one_hour_break_for_one_employee(self):
        shifts = [shift("Jo", 0, 5), shift("Jo", 5, 9), shift("Jo", 10, 24)]
        self.check_report(shifts, 0, 24, 1, 0, 1, [[9, 10]])
        self.check_report(shifts, 0, 24, 2, 0, 25, [[0, 24]])

    def test_surplus_cannot_cover_a_shortfall_in_another_hour(self):
        shifts = [shift("A", 0, 2), shift("B", 0, 1), shift("C", 0, 1)]
        self.check_report(shifts, 0, 2, 2, 1, 1, [[1, 2]])

    def test_single_staffed_hour_splits_two_gaps(self):
        shifts = [shift("A", 9, 10), shift("B", 9, 10)]
        self.check_report(shifts, 8, 11, 2, 0, 4, [[8, 9], [10, 11]])

    def test_changing_shortfalls_stay_in_chronological_maximal_runs(self):
        shifts = [
            shift("A", 7, 13), shift("B", 8, 12), shift("C", 9, 12),
            shift("D", 10, 11), shift("A", 14, 17), shift("B", 14, 16),
            shift("C", 14, 15),
        ]
        # Counts from hour 6 are 0, 1, 2, 3, 4, 3, 1, 0, 3, 2, 1.
        # The three gaps cost 6, 5 and 3 employee-hours respectively.
        self.check_report(shifts, 6, 17, 3, 0, 14, [[6, 9], [12, 14], [15, 17]])


if __name__ == "__main__":
    unittest.main()
