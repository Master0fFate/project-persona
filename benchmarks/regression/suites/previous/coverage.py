"""Regression tests for the public desk coverage report."""

import unittest
from copy import deepcopy

from solution import desk_coverage


def shift(employee, start, end, desk="Front"):
    return {"employee": employee, "desk": desk, "start": start, "end": end}


class DeskCoverageTests(unittest.TestCase):
    def check_report(self, shifts, start, end, required, *, minimum, missing, gaps,
                     desk="Front"):
        original = deepcopy(shifts)
        report = desk_coverage(shifts, desk, start, end, required)
        self.assertEqual(shifts, original, "The shift list or a record changed")
        self.assertIsInstance(report, dict)
        self.assertEqual(report, {
            "minimum": minimum,
            "missing_hours": missing,
            "gaps": gaps,
        })

    def test_empty_day_counts_every_missing_employee(self):
        self.check_report([], 0, 24, 3, minimum=0, missing=72, gaps=[[0, 24]])

    def test_one_hour_at_close(self):
        shifts = [shift("Jo", 0, 23), shift("Kai", 23, 24)]
        self.check_report(shifts, 23, 24, 1, minimum=1, missing=0, gaps=[])
        self.check_report(shifts, 23, 24, 2, minimum=1, missing=1, gaps=[[23, 24]])

    def test_shifts_touching_window_from_outside_do_not_count(self):
        shifts = [shift("A", 0, 9), shift("B", 11, 24)]
        self.check_report(shifts, 9, 11, 3, minimum=0, missing=6, gaps=[[9, 11]])

    def test_window_clips_both_ends_of_shifts_and_gaps(self):
        shifts = [shift("A", 5, 10), shift("B", 9, 16), shift("C", 0, 24)]
        self.check_report(shifts, 8, 12, 3, minimum=2, missing=3,
                          gaps=[[8, 9], [10, 12]])
        self.check_report(shifts, 9, 10, 2, minimum=3, missing=0, gaps=[])

    def test_exact_handoff_leaves_no_gap(self):
        shifts = [shift("B", 4, 24), shift("A", 0, 4)]
        self.check_report(shifts, 0, 24, 1, minimum=1, missing=0, gaps=[])

    def test_duplicate_records_do_not_fill_a_vacancy(self):
        shifts = [shift("Lee", 8, 12), shift("Lee", 8, 12)]
        self.check_report(shifts, 8, 12, 2, minimum=1, missing=4, gaps=[[8, 12]])

    def test_overlapping_records_keep_both_tails_but_count_once(self):
        shifts = [shift("Lee", 10, 13), shift("Pat", 9, 12),
                  shift("Lee", 8, 11), shift("Lee", 9, 10)]
        for order in (shifts, shifts[::-1]):
            with self.subTest(order=order):
                self.check_report(order, 8, 13, 3, minimum=1, missing=7,
                                  gaps=[[8, 13]])

    def test_same_employee_can_leave_and_return(self):
        shifts = [shift("Kim", 12, 14), shift("Kim", 8, 10)]
        self.check_report(shifts, 8, 14, 1, minimum=0, missing=2, gaps=[[10, 12]])

    def test_only_exact_desk_name_matches(self):
        shifts = [shift("A", 8, 10, "East"), shift("B", 8, 10, "east"),
                  shift("A", 10, 12, "West"), shift("C", 8, 12, "East ")]
        self.check_report(shifts, 8, 12, 1, desk="East", minimum=0, missing=2,
                          gaps=[[10, 12]])
        self.check_report(shifts, 8, 12, 1, desk="West", minimum=0, missing=2,
                          gaps=[[8, 10]])
        self.check_report(shifts, 8, 12, 1, desk="North", minimum=0, missing=4,
                          gaps=[[8, 12]])

    def test_same_employee_on_another_desk_cannot_hide_a_matching_shift(self):
        shifts = [shift("Jo", 7, 10, "Back"), shift("Jo", 8, 9),
                  shift("Jo", 7, 10, "Side")]
        self.check_report(shifts, 7, 10, 1, minimum=0, missing=2,
                          gaps=[[7, 8], [9, 10]])

    def test_minimum_can_be_interior_and_above_requirement(self):
        shifts = [shift("A", 0, 24), shift("B", 3, 17),
                  shift("C", 4, 6), shift("D", 8, 11)]
        self.check_report(shifts, 4, 11, 1, minimum=2, missing=0, gaps=[])

    def test_employee_names_are_exact(self):
        shifts = [shift(name, 0, 3) for name in ("Kai", "kai", "Kai ")]
        self.check_report(shifts, 0, 3, 3, minimum=3, missing=0, gaps=[])

    def test_surplus_cannot_cancel_shortfall(self):
        shifts = [shift("A", 8, 10), shift("B", 8, 9), shift("C", 8, 9)]
        self.check_report(shifts, 8, 10, 2, minimum=1, missing=1, gaps=[[9, 10]])

    def test_gap_continues_across_changes_in_shortfall(self):
        # Staff per hour from 6 to 13 is 3, 2, 1, 0, 1, 2, 3.
        shifts = [shift("A", 6, 9), shift("B", 6, 8), shift("C", 6, 7),
                  shift("D", 10, 13), shift("E", 11, 13), shift("F", 12, 13)]
        self.check_report(shifts, 6, 13, 3, minimum=0, missing=9, gaps=[[7, 12]])

    def test_one_covered_hour_separates_runs_in_time_order(self):
        shifts = [shift("A", 6, 7), shift("B", 2, 3), shift("C", 4, 5)]
        self.check_report(shifts, 0, 9, 1, minimum=0, missing=6,
                          gaps=[[0, 2], [3, 4], [5, 6], [7, 9]])


if __name__ == "__main__":
    unittest.main()
