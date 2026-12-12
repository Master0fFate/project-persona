import unittest
from copy import deepcopy

from solution import replay_shipments


def event(time, action, parcel="P", eid=None):
    return {"parcel": parcel, "id": str(time) if eid is None else eid,
            "time": time, "action": action}


def row(state, last, attempts=0, rejected=0, parcel="P"):
    return {"parcel": parcel, "state": state, "last": last,
            "attempts": attempts, "rejected": rejected}


class ShipmentReplayTests(unittest.TestCase):
    def check_replay(self, events, cutoff, *expected):
        original = deepcopy(events)
        result = replay_shipments(events, cutoff)
        self.assertEqual(events, original, "Replay changed the input")
        self.assertEqual(result, list(expected))

    def test_empty_and_cutoff_at_zero(self):
        self.check_replay([], 0)
        self.check_replay([event(1, "create")], 0)
        self.check_replay([event(0, "create"), event(1, "cancel")], 0, row("ready", 0))

    def test_every_action_from_each_state(self):
        # Each column gives the complete expected result. None marks a rejection.
        actions = ("create", "cancel", "collect", "start", "fail", "deliver")
        cases = [
            ("new", "", 0, (row("ready", 9), None, None, None, None, None)),
            ("ready", "create", 0,
             (None, row("cancelled", 9), row("transit", 9), None, None, None)),
            ("transit", "create collect", 0,
             (None, None, None, row("out", 9, 1), None, None)),
            ("out", "create collect start", 1,
             (None, None, None, None, row("transit", 9, 1), row("delivered", 9, 1))),
            ("cancelled", "create cancel", 0, (None,) * 6),
            ("delivered", "create collect start deliver", 1, (None,) * 6),
        ]
        for state, history, attempts, outcomes in cases:
            prefix = [event(i, a) for i, a in enumerate(history.split(), 1)]
            for action, outcome in zip(actions, outcomes):
                with self.subTest(state=state, action=action):
                    if outcome is None:
                        outcome = row(state, len(prefix) or None, attempts, rejected=1)
                    self.check_replay(prefix + [event(9, action)], 9, outcome)

    def test_retries_and_rejections_at_each_cutoff(self):
        history = "fail create collect start start fail start fail start deliver cancel"
        events = [event(i, a) for i, a in enumerate(history.split(), 1)]
        snapshots = [
            row("new", None, 0, 1), row("ready", 2, 0, 1), row("transit", 3, 0, 1),
            row("out", 4, 1, 1), row("out", 4, 1, 2), row("transit", 6, 1, 2),
            row("out", 7, 2, 2), row("transit", 8, 2, 2), row("out", 9, 3, 2),
            row("delivered", 10, 3, 2), row("delivered", 10, 3, 3),
        ]
        for cutoff, expected in enumerate(snapshots, 1):
            with self.subTest(cutoff=cutoff):
                self.check_replay(events, cutoff, expected)

    def test_time_order_precedes_duplicate_filtering(self):
        events = [event(8, "cancel", eid="scan"), event(4, "start"),
                  event(3, "collect"), event(1, "create", eid="scan"),
                  event(5, "deliver"), event(2, "cancel", eid="scan")]
        self.check_replay(events, 5, row("delivered", 5, 1))
        self.check_replay(events, 8, row("delivered", 5, 1))

    def test_equal_times_keep_input_order_including_conflicting_ids(self):
        create = event(2, "create", eid="z")
        cancel = event(2, "cancel", eid="a")
        collect = event(2, "collect", eid="a")
        self.check_replay([create, collect, cancel], 2, row("transit", 2))
        self.check_replay([create, cancel, collect], 2, row("cancelled", 2))
        self.check_replay([collect, create, cancel], 2, row("ready", 2, rejected=1))

    def test_rejected_id_cannot_be_reused_after_state_change(self):
        events = [event(0, "collect", eid="x"), event(1, "create"),
                  event(2, "collect", eid="x"), event(3, "cancel", eid="x")]
        self.check_replay(events, 3, row("ready", 1, rejected=1))

    def test_identical_copies_never_count_again(self):
        events = [event(0, "create"), event(0, "create"), event(1, "start"),
                  event(1, "start"), event(2, "collect")]
        self.check_replay(events, 2, row("transit", 2, rejected=1))

    def test_duplicate_start_after_failure_and_fresh_attempt(self):
        events = [
            event(0, "create"), event(1, "collect"), event(2, "start", eid="r"),
            event(3, "fail"), event(4, "start", eid="r"),
            event(5, "start", eid="R"), event(6, "deliver", eid="r"),
            event(7, "deliver"),
        ]
        self.check_replay(events, 4, row("transit", 3, 1))
        self.check_replay(events, 6, row("out", 5, 2))
        self.check_replay(events, 7, row("delivered", 7, 2))

    def test_rejected_id_is_local_to_one_parcel(self):
        events = [event(0, "start", "p", "one"), event(1, "create", "P", "one"),
                  event(2, "create", "p", "one"), event(3, "collect", "P", "two")]
        self.check_replay(events, 3,
                          row("transit", 3, parcel="P"),
                          row("new", None, rejected=1, parcel="p"))

    def test_unordered_events_with_multiple_ties_at_cutoff(self):
        events = [event(10, "start", eid="z"), event(2, "create", eid="04"),
                  event(10, "fail", eid="a"), event(2, "collect", eid="4"),
                  event(10, "start", eid="m"), event(11, "deliver")]
        self.check_replay(events, 9, row("transit", 2))
        self.check_replay(events, 10, row("out", 10, 2))

    def test_interleaved_parcels_share_ids_and_sort_by_string(self):
        events = [
            event(0, "create", "a"), event(1, "cancel", "Z2"),
            event(0, "create", "Z10"), event(1, "collect", "a"),
            event(2, "start", "a"), event(1, "cancel", "Z10"),
            event(2, "deliver", "Z2"), event(3, "create", "A"),
        ]
        self.check_replay(events, 2,
                          row("cancelled", 1, parcel="Z10"),
                          row("new", None, rejected=2, parcel="Z2"),
                          row("out", 2, attempts=1, parcel="a"))


if __name__ == "__main__":
    unittest.main()
