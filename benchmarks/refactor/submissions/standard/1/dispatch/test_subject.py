"""Public regression tests for same-day refrigeration dispatch.

Each fixture group gives the fixed request fields and the names of the
remaining columns. Each row pairs those input values with the complete
result recorded from the approved evaluate function, in the order below.
"""
import json
from pathlib import Path
import unittest

from subject import evaluate


COMMON = ("priority", "due", "status")
REJECTED = COMMON + ("reason",)
ASSIGNED = COMMON + (
    "technician", "depart", "travel", "collected", "start", "finish", "overtime", "late"
)


class DispatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).with_name("dispatch_cases.json")
        cls.snapshots = json.loads(path.read_text(encoding="utf-8"))

    def check_cases(self, *groups):
        for group in groups:
            data = self.snapshots[group]
            self.assertTrue(data["cases"], group)
            for row, (values, result) in enumerate(data["cases"], 1):
                request = data["fixed"] | dict(zip(data["columns"], values, strict=True))
                fields = REJECTED if result[2] == "unassigned" else ASSIGNED
                expected = dict(zip(fields, result, strict=True))
                with self.subTest(group=group, row=row, request=request):
                    case = request.copy()
                    actual = evaluate(case)
                    self.assertEqual(request, case)
                    self.assertIsInstance(actual, dict)
                    self.assertDictEqual(expected, actual)
                    for key, value in expected.items():
                        self.assertIs(type(actual[key]), type(value), key)

    def test_job_lift_and_stock(self):
        """Isolate each technician and vary the job, lift, van and depot stock."""
        self.check_cases("qualifications", "van_and_depot")

    def test_departure_and_peak_travel(self):
        """Include pickups that move departure across a peak boundary."""
        self.check_cases("availability", "peak")

    def test_rounding(self):
        """Check integral and fractional travel and work times on each route and crew."""
        self.check_cases("traffic", "work_rounding")

    def test_response_and_access(self):
        """Vary the plan and urgency around opening, receipt and the due minute."""
        self.check_cases("response", "opening", "deadline")

    def test_end_of_service(self):
        """Finish on either side of closing and of each overtime limit."""
        self.check_cases("closing", "overtime")

    def test_rejection_reason(self):
        """Crew members can fail different checks for the same request."""
        self.check_cases("failure_order")

    def test_preference_and_lateness(self):
        """Cross the preference threshold and the deadline by one minute."""
        self.check_cases("preference", "late_first", "both_late")

    def test_assignment_costs(self):
        """Include outages and ties between overtime, collection and preference."""
        self.check_cases("collection_cost", "overtime_cost", "combined_cost")

    def test_tie_breaks(self):
        """Arrivals at different times can tie after waiting for the site to open."""
        self.check_cases("finish_and_name", "wait_and_tie")

    def test_mixed_requests(self):
        self.check_cases("mixed_requests")

    def test_independent_assessments_and_calls(self):
        # Maya needs two packs. Nina can still use all three from the depot.
        request = dict(
            zone="park", job="seal", urgency="routine", plan="care", received=720,
            window="day", packs=4, reserve=3, work_minutes=11, maya_ready=720,
            joel_ready=740, nina_ready=720, traffic_pct=100, preferred="nina", overhead=False,
        )
        expected = dict(
            priority="priority", due=810, status="on_time", technician="nina",
            depart=740, travel=17, collected=3, start=757, finish=772, overtime=0, late=0,
        )
        first = evaluate(request)
        self.assertEqual(expected, first)
        first.clear()
        second = evaluate(request)
        self.assertIsNot(first, second)
        self.assertEqual(expected, second)
        self.assertEqual({}, first)


if __name__ == "__main__":
    unittest.main()
