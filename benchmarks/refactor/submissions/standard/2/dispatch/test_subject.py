"""Regression cases for dispatch. Both JSON tables record approved results."""
import json
from itertools import product
from pathlib import Path
import unittest

from subject import evaluate


def fixture(filename):
    return json.loads(Path(__file__).with_name(filename).read_text(encoding="utf-8"))


def request(**changes):
    case = dict(zone="market", job="inspection", urgency="routine", plan="standard",
                received=700, window="anytime", packs=0, reserve=0, work_minutes=10,
                maya_ready=1320, joel_ready=1320, nina_ready=1320, traffic_pct=100,
                preferred="none", overhead=False)
    return dict(case, **changes)


class DispatchTests(unittest.TestCase):
    def assert_visit(self, case, expected):
        actual = evaluate(case.copy())
        self.assertEqual(actual, expected)
        # Dictionary equality alone cannot distinguish e.g. 0 from False.
        for key, value in expected.items():
            self.assertIs(type(actual[key]), type(value), key)

    def test_approved_decisions(self):
        """Each row pairs input values with the assigned or rejected result."""
        data = fixture("dispatch.json")
        for group, rows in data["groups"].items():
            for index, (values, result) in enumerate(rows):
                case = dict(zip(data["inputs"], values))
                fields = data["rejected" if len(result) == 4 else "assigned"]
                with self.subTest(group=group, row=index, case=case):
                    self.assert_visit(case, dict(zip(fields, result)))

    def test_rounding(self):
        """Sweep all traffic percentages and nominal durations in a quiet period."""
        for tech, table in fixture("rounding.json").items():
            case = request(**{tech + "_ready": 700})
            for zone, travel in table["travel"].items():
                for percent, minutes in enumerate(travel, start=60):
                    with self.subTest(tech=tech, zone=zone, percent=percent):
                        result = evaluate(dict(case, zone=zone, traffic_pct=percent))
                        self.assertEqual((result["technician"], result["travel"]), (tech, minutes))
            for nominal, duration in enumerate(table["work"], start=10):
                for lift in ([False] if tech == "nina" else [False, True]):
                    with self.subTest(tech=tech, nominal=nominal, lift=lift):
                        result = evaluate(dict(case, work_minutes=nominal, overhead=lift))
                        self.assertEqual(result["technician"], tech)
                        self.assertEqual(result["finish"] - result["start"],
                                         duration + (15 if lift else 0))

    def test_outage_ignores_preference_collection_and_overtime(self):
        # Maya collects one pack and finishes 33 minutes into overtime.
        # Joel finishes sooner. The first minute of difference in start decides.
        for plan, pref in product(("care", "standard"), ("none", "maya", "joel")):
            for joel, winner in [(960, "joel"), (961, "joel"), (962, "maya")]:
                case = request(job="pump", urgency="outage", plan=plan, preferred=pref,
                               received=960, maya_ready=964, joel_ready=joel,
                               packs=3, reserve=1, work_minutes=50)
                with self.subTest(case=case):
                    self.assertEqual(evaluate(case)["technician"], winner)

    def test_equal_start_finish_and_score(self):
        # Opening holds both pump technicians until 900. Name breaks the tie.
        for job in ("inspection", "seal", "pump"):
            case = request(window="late", job=job, maya_ready=700, joel_ready=800)
            with self.subTest(job=job):
                self.assert_visit(case, dict(priority="routine", due=1080, status="on_time",
                                             technician="joel", depart=800, travel=30,
                                             collected=0, start=900, finish=910,
                                             overtime=0, late=0))

    def test_each_candidate_gets_the_full_reserve(self):
        # Maya needs two packs. Nina must still have access to all three.
        case = request(received=732, maya_ready=732, joel_ready=732, nina_ready=732,
                       job="seal", packs=4, reserve=3, plan="care",
                       preferred="nina", zone="airport")
        self.assert_visit(case, dict(priority="priority", due=822, status="on_time",
                                     technician="nina", depart=752, travel=21,
                                     collected=3, start=773, finish=788, overtime=0, late=0))

    def test_earliest_departures(self):
        # All are ready at receipt. Joel collects parts after his shift starts.
        examples = [
            ("maya", 0, 360, 15, 375, 385, 0, "on_time"),
            ("joel", 6, 496, 42, 538, 548, 0, "on_time"),
            ("nina", 0, 660, 25, 685, 700, 145, "late"),
        ]
        for name, packs, depart, travel, start, finish, late, status in examples:
            case = request(received=360, packs=packs, reserve=2, **{name + "_ready": 360})
            with self.subTest(name=name):
                self.assert_visit(case, dict(priority="routine", due=540, status=status,
                                             technician=name, depart=depart, travel=travel,
                                             collected=2 if packs else 0, start=start,
                                             finish=finish, overtime=0, late=late))

    def test_rejection_precedence(self):
        # Maya can finish before closing, but only after her shift ends.
        # Joel would miss closing and Nina cannot do the job with a lift.
        for job, packs, reason in [("controls", 6, "equipment"), ("seal", 6, "stock"),
                                   ("seal", 4, "window"), ("seal", 2, "shift")]:
            case = request(received=1050, window="late", maya_ready=1050, joel_ready=1300,
                           overhead=True, job=job, packs=packs)
            with self.subTest(job=job, packs=packs):
                self.assert_visit(case, dict(priority="routine", due=1230,
                                             status="unassigned", reason=reason))

    def test_no_stock_or_result_carries_over(self):
        for case in [request(job="controls", nina_ready=700, packs=4, reserve=3),
                     request(job="controls", overhead=True)]:
            with self.subTest(case=case):
                first = evaluate(case.copy())
                saved = first.copy()
                first.clear()
                second = evaluate(case.copy())
                self.assertIsNot(first, second)
                self.assertEqual(second, saved)


if __name__ == "__main__":
    unittest.main()
