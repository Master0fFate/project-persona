import unittest
from copy import deepcopy

from solution import replay_shipments


def event(time, action, uid, parcel="P"):
    return {"parcel": parcel, "id": uid, "time": time, "action": action}


def history(actions):
    return [event(t, action, str(t)) for t, action in enumerate(actions.split(), 1)]


def row(state, last, attempts=0, rejected=0, parcel="P"):
    return {"parcel": parcel, "state": state, "last": last,
            "attempts": attempts, "rejected": rejected}


class ShipmentReplayTests(unittest.TestCase):
    def check(self, events, cutoff, *expected):
        original = deepcopy(events)
        actual = replay_shipments(events, cutoff)
        self.assertEqual(events, original)
        self.assertEqual(actual, list(expected))
        for item in actual:
            for field in ("attempts", "rejected"):
                self.assertIs(type(item[field]), int)
            if item["last"] is not None:
                self.assertIs(type(item["last"]), int)

    def test_empty_and_zero_cutoff(self):
        self.check([], 0)
        events = [event(1, "create", "f", "future"), event(1, "cancel", "b")]
        self.check(events, 0)
        self.check(events + [event(0, "create", "a")], 0, row("ready", 0))

    def test_snapshots_through_retries_and_delivery(self):
        events = history("create collect start fail start fail start deliver")
        snapshots = [
            row("ready", 1), row("transit", 2),
            row("out", 3, 1), row("transit", 4, 1),
            row("out", 5, 2), row("transit", 6, 2),
            row("out", 7, 3), row("delivered", 8, 3),
        ]
        for cutoff, expected in enumerate(snapshots, 1):
            with self.subTest(cutoff=cutoff):
                self.check(events, cutoff, expected)
        self.check(events, 2, row("transit", 2))

    def test_each_forbidden_action_only_increments_rejected(self):
        all_actions = "create cancel collect start fail deliver"
        cases = [
            ("", row("new", None), "cancel collect start fail deliver"),
            ("create", row("ready", 1), "create start fail deliver"),
            ("create collect", row("transit", 2), "create cancel collect fail deliver"),
            ("create collect start", row("out", 3, 1), "create cancel collect start"),
            ("create cancel", row("cancelled", 2), all_actions),
            ("create collect start deliver", row("delivered", 4, 1), all_actions),
        ]
        for prefix, before, forbidden in cases:
            for action in forbidden.split():
                with self.subTest(state=before["state"], action=action):
                    events = history(prefix) + [event(9, action, "extra")]
                    self.check(events, 10, dict(before, rejected=1))

    def test_rejections_accumulate_across_valid_transitions(self):
        events = history("start fail create deliver collect cancel start start fail start deliver fail")
        self.check(events, 2, row("new", None, rejected=2))
        self.check(events, 8, row("out", 7, attempts=1, rejected=5))
        self.check(events, 12, row("delivered", 11, attempts=2, rejected=6))

    def test_earliest_time_wins_before_deduplication(self):
        events = [event(9, "cancel", "x"), event(5, "start", "s"),
                  event(3, "collect", "x"), event(2, "create", "c")]
        self.check(events, 2, row("ready", 2))
        self.check(events, 3, row("transit", 3))
        self.check(events, 9, row("out", 5, 1))

    def test_tied_conflicts_follow_input_order(self):
        create = event(2, "create", "z")
        cancel = event(2, "cancel", "a")
        collect = event(2, "collect", "a")
        self.check([create, cancel, collect], 2, row("cancelled", 2))
        self.check([create, collect, cancel], 2, row("transit", 2))
        self.check([collect, create, cancel], 2, row("ready", 2, rejected=1))

    def test_rejected_id_cannot_be_reused_even_after_recovery(self):
        events = [event(0, "collect", "x"), event(0, "collect", "x"),
                  event(1, "create", "c"), event(2, "collect", "x"),
                  event(3, "cancel", "x"), event(4, "collect", "X")]
        self.check(events, 3, row("ready", 1, rejected=1))
        self.check(events, 4, row("transit", 4, rejected=1))

    def test_duplicate_start_cannot_open_another_attempt(self):
        events = history("create collect start fail")
        events += [event(5, "start", "3"), event(6, "start", "fresh")]
        self.check(events, 5, row("transit", 4, 1))
        self.check(events, 6, row("out", 6, 2))

    def test_replaying_a_batch_does_not_repeat_valid_or_rejected_events(self):
        batch = history("cancel create collect start fail start deliver deliver")
        self.check(batch + deepcopy(batch), 8, row("delivered", 7, 2, 2))

    def test_distinct_ids_at_one_time_can_record_two_attempts(self):
        events = [event(7, action, uid) for uid, action in [
            ("z", "create"), ("y", "collect"), ("x", "start"),
            ("w", "fail"), ("x", "start"), ("v", "start"), ("u", "deliver"),
        ]]
        self.check(events, 7, row("delivered", 7, 2))

    def test_conflicting_copy_after_delivery_is_ignored(self):
        events = history("create collect start deliver")
        events += [event(5, "cancel", "1"), event(6, "deliver", "5")]
        self.check(events, 5, row("delivered", 4, 1))
        self.check(events, 6, row("delivered", 4, 1, 1))

    def test_parcels_share_ids_but_have_independent_sorted_snapshots(self):
        events = [event(4, "start", "a ", "p2"), event(1, "create", "A", "p2"),
                  event(1, "cancel", "A", "p10"), event(2, "create", "A", "P2"),
                  event(3, "collect", "a", "p2"), event(3, "cancel", "a", "P2"),
                  event(2, "create", "A", " p2"), event(4, "create", "A", "p10")]
        self.check(events, 4,
                   row("ready", 2, parcel=" p2"),
                   row("cancelled", 3, parcel="P2"),
                   row("new", None, rejected=1, parcel="p10"),
                   row("out", 4, attempts=1, parcel="p2"))


if __name__ == "__main__":
    unittest.main()
