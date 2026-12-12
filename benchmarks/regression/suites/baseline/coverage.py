import unittest
from copy import deepcopy

from solution import desk_coverage


def shift(employee, start, end, desk="Front"):
    return {"employee": employee, "desk": desk, "start": start, "end": end}


class DeskCoverageTests(unittest.TestCase):
    def check_report(self, shifts, start, end, required, *,
                     minimum, missing, gaps, desk="Front"):
        before = deepcopy(shifts)
        report = desk_coverage(shifts, desk, start, end, required)
        self.assertEqual(shifts, before, "The call changed the input shifts")
        self.assertEqual(report, {
            "minimum": minimum,
            "missing_hours": missing,
            "gaps": gaps,
        })

    def test_empty_schedule_charges_each_missing_employee_each_hour(self):
        self.check_report([], 7, 9, 3, minimum=0, missing=6, gaps=[[7, 9]])

    def test_full_day_with_exact_handover(self):
        shifts = [shift("Jo", 12, 24), shift("Bo", 0, 24), shift("Ali", 0, 12)]
        self.check_report(shifts, 0, 24, 2, minimum=2, missing=0, gaps=[])

    def test_gaps_can_touch_both_limits_of_the_day(self):
        shifts = [shift("Jo", 1, 23)]
        self.check_report(shifts, 0, 24, 1, minimum=0, missing=2,
                          gaps=[[0, 1], [23, 24]])

    def test_single_hour_includes_start_and_excludes_end(self):
        shifts = [shift("A", 0, 8), shift("B", 8, 9), shift("C", 9, 24)]
        self.check_report(shifts, 8, 9, 2, minimum=1, missing=1, gaps=[[8, 9]])

    def test_outside_shifts_do_not_fill_the_window(self):
        shifts = [shift("A", 0, 6), shift("A", 10, 24)]
        self.check_report(shifts, 6, 10, 1, minimum=0, missing=4, gaps=[[6, 10]])

    def test_clip_both_ends_of_shifts_to_window(self):
        shifts = [shift("A", 0, 24), shift("B", 6, 10), shift("C", 11, 17)]
        self.check_report(shifts, 8, 13, 2, minimum=1, missing=1, gaps=[[10, 11]])

    def test_duplicate_and_overlapping_records_count_once_per_hour(self):
        shifts = [
            shift("A", 9, 12), shift("B", 8, 13), shift("A", 8, 11),
            shift("A", 10, 11), shift("A", 9, 12),
        ]
        self.check_report(shifts, 8, 13, 3, minimum=1, missing=6, gaps=[[8, 13]])
        self.check_report(shifts, 8, 13, 2, minimum=1, missing=1, gaps=[[12, 13]])

    def test_employee_can_return_after_a_break(self):
        shifts = [shift("A", 23, 24), shift("A", 20, 22)]
        self.check_report(shifts, 20, 24, 1, minimum=0, missing=1, gaps=[[22, 23]])

    def test_names_and_desk_must_match_exactly(self):
        shifts = [
            shift("A", 0, 1, "West"), shift("a", 0, 1, "West"),
            shift("A ", 0, 1, "West"), shift("A", 0, 1, "Front"),
            shift("B", 0, 1, "west"), shift("C", 0, 1, "West "),
        ]
        self.check_report(shifts, 0, 1, 4, minimum=3, missing=1,
                          gaps=[[0, 1]], desk="West")
        self.check_report(shifts, 0, 1, 1, minimum=0, missing=1,
                          gaps=[[0, 1]], desk="East")

    def test_changing_shortfalls_stay_together_until_fully_staffed(self):
        # Counts from 8 through 15 are 0, 1, 2, 3, 1, 4, 2, 0.
        shifts = [
            shift("C", 11, 12), shift("A", 9, 15), shift("B", 10, 12),
            shift("C", 13, 14), shift("D", 13, 14), shift("B", 13, 15),
        ]
        self.check_report(shifts, 8, 16, 3, minimum=0, missing=12,
                          gaps=[[8, 11], [12, 13], [14, 16]])

    def test_large_surplus_cannot_cancel_a_shortfall(self):
        shifts = [shift(name, 0, 1) for name in ("A", "B", "C", "D", "E")]
        self.check_report(shifts, 0, 2, 2, minimum=0, missing=2, gaps=[[1, 2]])

    def test_minimum_can_exceed_requirement(self):
        shifts = [shift("A", 9, 12), shift("B", 9, 12), shift("C", 9, 10)]
        self.check_report(shifts, 9, 12, 1, minimum=2, missing=0, gaps=[])


if __name__ == "__main__":
    unittest.main()
