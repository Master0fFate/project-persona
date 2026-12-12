"""Contract checks and complete, frozen results from the approved dispatcher."""
import json
from pathlib import Path
import unittest

from subject import evaluate


BASE = dict(zone="market", job="pump", urgency="routine", plan="standard",
            received=600, window="anytime", packs=0, reserve=0, work_minutes=10,
            maya_ready=600, joel_ready=600, nina_ready=600, traffic_pct=100,
            preferred="none", overhead=False)


class DispatchTests(unittest.TestCase):
    def test_approved_requests(self):
        # The file stores [input, expected] pairs. Review changes against the brief.
        path = Path(__file__).with_name("approved.json")
        examples = json.loads(path.read_text(encoding="utf-8"))
        self.assertTrue(examples)
        for index, (case, expected) in enumerate(examples):
            with self.subTest(index=index, case=case):
                request = case.copy()
                result = evaluate(request)
                self.assertEqual(request, case)
                self.assertIsInstance(result, dict)
                self.assertEqual(result, expected)
                for key, value in expected.items():  # False, 0 and 0.0 compare equal.
                    self.assertIs(type(result[key]), type(value), key)

    def test_shift_opening_collection_wait_and_retry(self):
        case = dict(BASE, job="controls", plan="care", window="late", packs=4,
                    reserve=3, traffic_pct=101, work_minutes=51)
        expected = dict(priority="priority", due=990, status="on_time", technician="nina",
                        depart=680, collected=3, travel=26, start=900, finish=960,
                        late=0, overtime=0)
        first = evaluate(case)
        self.assertEqual(first, expected)
        self.assertEqual(evaluate(dict(case, reserve=2))["reason"], "stock")
        again = evaluate(case)
        self.assertIsNot(again, first)
        self.assertEqual(again, expected)
        self.assertEqual(first, expected)

    def test_collection_can_move_departure_into_or_out_of_peak(self):
        for ready, travel in [(407, 15), (408, 27), (527, 27), (528, 15),
                              (947, 15), (948, 27)]:
            with self.subTest(ready=ready):
                result = evaluate(dict(BASE, received=360, maya_ready=ready, packs=3,
                                       reserve=1, joel_ready=1320))
                self.assertEqual((result["depart"], result["travel"]), (ready + 12, travel))

    def test_window_closing_is_inclusive_even_when_target_is_later(self):
        case = dict(BASE, received=972, work_minutes=20, urgency="priority",
                    plan="care", joel_ready=1320)
        # Maya departs at 973, travels 27 and finishes exactly at 1020.
        for ready, window, outcome in [(973, "day", "on_time"), (974, "day", "unassigned"),
                                       (974, "anytime", "on_time")]:
            with self.subTest(ready=ready, window=window):
                result = evaluate(dict(case, window=window, maya_ready=ready))
                self.assertEqual((result["due"], result["status"]), (1062, outcome))
                if outcome == "unassigned":
                    self.assertEqual(result["reason"], "window")
                else:
                    self.assertEqual(result["overtime"], ready - 973)

    def test_rejection_uses_last_surviving_candidate(self):
        case = dict(BASE, job="controls", received=1260, packs=2, window="day")
        for reason, changes in [
            ("equipment", dict(overhead=True)), ("stock", {}),
            ("window", dict(reserve=1)),
            ("shift", dict(reserve=1, window="anytime", nina_ready=1300)),
            # Maya fails her shift check. Joel fails the window check later.
            ("shift", dict(job="seal", window="late", joel_ready=1320)),
        ]:
            with self.subTest(reason=reason, changes=changes):
                self.assertEqual(evaluate(dict(case, **changes)),
                                 dict(priority="routine", due=1440,
                                      status="unassigned", reason=reason))

    def test_score_ties_use_finish_then_name(self):
        for minutes in (10, 50):
            with self.subTest(minutes=minutes):
                case = dict(BASE, maya_ready=615, work_minutes=minutes)
                self.assertEqual(evaluate(case)["technician"], "joel")
        # Preference ties the scores at 615, but Maya finishes first.
        case = dict(BASE, preferred="joel")
        self.assertEqual(evaluate(case)["technician"], "maya")
        self.assertEqual(evaluate(dict(case, maya_ready=601))["technician"], "joel")

        # A collection fee ties scores. Joel starts later but finishes sooner.
        case = dict(BASE, packs=3, reserve=1, joel_ready=602, work_minutes=100)
        self.assertEqual(evaluate(case)["technician"], "joel")

    def test_preference_applies_even_with_overtime(self):
        case = dict(BASE, zone="park", received=930, maya_ready=943, joel_ready=945,
                    work_minutes=50, plan="care")
        self.assertEqual(evaluate(case)["technician"], "joel")
        self.assertEqual(evaluate(dict(case, preferred="maya"))["technician"], "maya")

    def test_rounding_across_the_full_range_of_minutes_and_percentages(self):
        # Each scaled value must fall in the final interval, above its lower limit.
        for tech, rate, distance in [("maya", 100, 15), ("joel", 90, 30), ("nina", 110, 25)]:
            case = dict(BASE, job="seal", maya_ready=1320, joel_ready=1320, nina_ready=1320)
            case[tech + "_ready"] = 700
            for minutes in range(10, 151):
                traffic = minutes + 50
                result = evaluate(dict(case, work_minutes=minutes, traffic_pct=traffic))
                self.assertEqual(result["technician"], tech)
                duration = result["finish"] - result["start"]
                self.assertEqual(duration % 5, 0)
                self.assertIn(100 * duration - rate * minutes, range(500), (tech, minutes))
                self.assertIn(100 * result["travel"] - distance * traffic, range(100), (tech, traffic))

    def test_late_minutes_outrank_preference(self):
        case = dict(BASE, plan="care", preferred="joel", maya_ready=674)
        for ready, winner in [(660, "joel"), (661, "maya")]:
            with self.subTest(ready=ready):
                self.assertEqual(evaluate(dict(case, joel_ready=ready))["technician"], winner)

    def test_collection_and_overtime_can_change_the_winner(self):
        # Maya starts at 627 with one collected pack, or 975 with five minutes overtime.
        stock = dict(BASE, packs=3, reserve=1)
        shift = dict(BASE, zone="park", received=940, maya_ready=943,
                     work_minutes=50, plan="care")
        for case, tie in [(stock, 602), (shift, 960)]:
            for offset, winner in [(-1, "joel"), (0, "maya"), (1, "maya")]:
                with self.subTest(case=case, offset=offset):
                    request = dict(case, joel_ready=tie + offset)
                    self.assertEqual(evaluate(request)["technician"], winner)
                    outage = dict(request, urgency="outage", preferred="joel")
                    self.assertEqual(evaluate(outage)["technician"], "maya")


if __name__ == "__main__":
    unittest.main()
