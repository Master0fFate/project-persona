"""Public contract for a single refrigeration service request."""
import json
from pathlib import Path
import unittest

from subject import evaluate


def request(**changes):
    """Both pump technicians are available at 600. Maya arrives first."""
    case = dict(zone="market", job="pump", urgency="routine", plan="standard",
                received=600, window="anytime", packs=1, reserve=0, work_minutes=50,
                maya_ready=600, joel_ready=600, nina_ready=660, traffic_pct=100,
                preferred="none", overhead=False)
    return dict(case, **changes)


class DispatchTests(unittest.TestCase):
    def test_collection_can_move_departure_into_peak_traffic(self):
        for receipt, depart, travel, start in [(407, 419, 16, 435), (408, 420, 28, 448)]:
            with self.subTest(receipt=receipt):
                case = request(plan="care", received=receipt, maya_ready=360, joel_ready=1320,
                               packs=3, reserve=1, work_minutes=11, overhead=True, traffic_pct=101)
                self.assertEqual(evaluate(case), dict(
                    priority="priority", due=receipt + 90, technician="maya", status="on_time",
                    collected=1, depart=depart, travel=travel, start=start, finish=start + 30,
                    late=0, overtime=0))

    def test_peak_edges_and_park_exception(self):
        for start, end, tech, normal, park in [(420, 540, "maya", 15, 32),
                                               (960, 1080, "joel", 30, 25)]:
            for t, delay in [(start - 1, 0), (start, 12), (end - 1, 12), (end, 0)]:
                for zone, minutes in [("market", normal + delay), ("park", park)]:
                    with self.subTest(depart=t, zone=zone):
                        case = request(received=t, zone=zone, maya_ready=1320, joel_ready=1320)
                        case[tech + "_ready"] = 360
                        self.assertEqual(evaluate(case)["travel"], minutes)

    def test_deadline_is_inclusive_and_applies_to_start(self):
        for t, status, late in [(674, "on_time", 0), (675, "on_time", 0), (676, "late", 1)]:
            with self.subTest(ready=t):
                visit = evaluate(request(maya_ready=t, joel_ready=1320, plan="care"))
                self.assertEqual((visit["due"], visit["status"], visit["late"]), (690, status, late))

    def test_overtime_limits_for_each_shift(self):
        # Park departures that put the finish at exactly the end of the shift.
        for tech, depart in [("maya", 938), ("joel", 1130), ("nina", 1248)]:
            for plan, urgency, allowance in [
                ("standard", "routine", 0), ("standard", "priority", 0),
                ("care", "routine", 15), ("care", "priority", 15),
                ("standard", "outage", 45), ("care", "outage", 45),
            ]:
                for extra in (allowance - 1, allowance, allowance + 1):
                    case = request(job="seal", zone="park", urgency=urgency, plan=plan,
                                   maya_ready=1320, joel_ready=1320, nina_ready=1320)
                    case[tech + "_ready"] = depart + extra
                    with self.subTest(case=case):
                        result = evaluate(case)
                        if extra > allowance:
                            self.assertEqual(result["reason"], "shift")
                        else:
                            self.assertEqual(result["technician"], tech)
                            self.assertEqual(result["overtime"], max(0, extra))

    def test_site_closing_takes_precedence_over_shift_extension(self):
        for window, job, ready, closing in [("day", "pump", 950, 1020),
                                             ("late", "controls", 1248, 1320)]:
            for delta in (-1, 0, 1):
                with self.subTest(window=window, delta=delta):
                    case = request(zone="park", window=window, job=job, urgency="outage",
                                   maya_ready=1320, joel_ready=ready + delta, nina_ready=ready + delta)
                    result = evaluate(case)
                    if delta == 1:
                        self.assertEqual(result["reason"], "window")
                    else:
                        self.assertEqual(result["finish"], closing + delta)

    def test_eligibility_failure_order(self):
        for reason, changes in [
            ("equipment", dict(job="controls", overhead=True, packs=6)),
            ("stock", dict(job="controls", packs=6)),
            ("window", dict(job="controls", window="day")),
            ("shift", dict(job="seal", packs=2, joel_ready=1320, work_minutes=150)),
        ]:
            with self.subTest(reason=reason):
                result = evaluate(request(received=1150, **changes))
                self.assertEqual(result, dict(priority="routine", due=1330,
                                              status="unassigned", reason=reason))

    def test_tied_scores_use_finish_then_name(self):
        # Both arrive at 630. Joel finishes earlier for 50 minutes and ties for 10.
        for work in (50, 10):
            self.assertEqual(evaluate(request(work_minutes=work, maya_ready=615))["technician"], "joel")
        # Joel's preference credit ties the scores. Maya finishes earlier.
        self.assertEqual(evaluate(request(preferred="joel"))["technician"], "maya")

    def test_lateness_precedes_double_overtime_cost(self):
        # Maya starts at 980, with 10 minutes of overtime. Her score is 1000.
        for receipt, ready, winner in [(920, 974, "joel"), (920, 975, "maya"), (890, 974, "maya")]:
            case = request(plan="care", zone="park", received=receipt, maya_ready=948, joel_ready=ready)
            self.assertEqual(evaluate(case)["technician"], winner, case)

    def test_outage_ignores_collection_and_preference_but_normal_work_does_not(self):
        case = request(packs=4, reserve=2, joel_ready=602)  # Maya starts at 631, Joel at 632.
        for preferred in ("none", "joel"):
            case["preferred"] = preferred
            self.assertEqual(evaluate(case)["technician"], "joel")
            self.assertEqual(evaluate(dict(case, urgency="outage"))["technician"], "maya")

    def test_reserve_and_results_are_independent(self):
        case = request(packs=5, reserve=3)
        first = evaluate(case)
        self.assertEqual((first["technician"], first["collected"]), ("joel", 1))
        saved = first.copy()
        evaluate(request(packs=6))
        again = evaluate(case)
        self.assertIsNot(again, first)
        self.assertEqual(first, saved)
        self.assertEqual(again, saved)

    def test_approved_examples(self):
        fixtures = Path(__file__).with_name("approved.json")
        examples = json.loads(fixtures.read_text(encoding="utf-8"))
        self.assertTrue(examples)
        for index, (case, expected) in enumerate(examples):
            with self.subTest(index=index, case=case):
                original = case.copy()
                result = evaluate(case)
                self.assertIsInstance(result, dict)
                self.assertEqual(case, original)
                self.assertEqual(result, expected)
                for key, value in expected.items():
                    self.assertIs(type(result[key]), type(value))


if __name__ == "__main__":
    unittest.main()
