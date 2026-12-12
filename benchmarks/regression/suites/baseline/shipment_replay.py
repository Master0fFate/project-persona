"""Public contract tests for shipment snapshots."""

from copy import deepcopy
import unittest

from solution import replay_shipments


def event(time, action, event_id=None, parcel="P"):
    return {"parcel": parcel, "time": time, "action": action,
            "id": str(time) if event_id is None else event_id}


def row(state, last, attempts=0, rejected=0, parcel="P"):
    return {"parcel": parcel, "state": state, "last": last,
            "attempts": attempts, "rejected": rejected}


class ShipmentTests(unittest.TestCase):
    def check_snapshot(self, events, cutoff, expected):
        before = deepcopy(events)
        actual = replay_shipments(events, cutoff)
        self.assertEqual(events, before, "Replay changed an input event or its position")
        self.assertEqual(actual, expected)

    def test_empty_and_future_only(self):
        self.check_snapshot([], 0, [])
        self.check_snapshot([event(1, "create"), event(2, "start")], 0, [])

    def test_zero_cutoff_includes_rejected_parcels(self):
        events = [event(1, "create", parcel="future"), event(0, "start"),
                  event(0, "cancel", "b"), event(0, "create", parcel="A")]
        self.check_snapshot(events, 0, [row("ready", 0, parcel="A"),
                                        row("new", None, rejected=2)])

    def test_retry_history_at_inclusive_cutoffs(self):
        events = [event(15, "deliver"), event(2, "create"), event(12, "fail"),
                  event(4, "collect"), event(8, "fail"), event(14, "start"),
                  event(6, "start"), event(10, "start")]
        cases = [
            (1, []),
            (2, [row("ready", 2)]),
            (5, [row("transit", 4)]),
            (6, [row("out", 6, 1)]),
            (8, [row("transit", 8, 1)]),
            (10, [row("out", 10, 2)]),
            (13, [row("transit", 12, 2)]),
            (14, [row("out", 14, 3)]),
            (20, [row("delivered", 15, 3)]),
        ]
        for cutoff, expected in cases:
            with self.subTest(cutoff=cutoff):
                self.check_snapshot(events, cutoff, expected)

    def test_invalid_actions_preserve_state_last_time_and_attempts(self):
        # Try each forbidden action separately so later events cannot hide errors.
        cases = [
            ("", "new", 0, "cancel collect start fail deliver"),
            ("create", "ready", 0, "create start fail deliver"),
            ("create collect", "transit", 0, "create collect cancel fail deliver"),
            ("create collect start", "out", 1, "create collect cancel start"),
            ("create cancel", "cancelled", 0, "create collect cancel start fail deliver"),
            ("create collect start deliver", "delivered", 1,
             "create collect cancel start fail deliver"),
        ]
        for history, state, attempts, forbidden in cases:
            prefix = [event(i, action) for i, action in enumerate(history.split(), 1)]
            for action in forbidden.split():
                with self.subTest(state=state, action=action):
                    expected = row(state, len(prefix) or None, attempts, rejected=1)
                    self.check_snapshot(prefix + [event(9, action)], 9, [expected])

    def test_rejections_accumulate_across_failures_retries_and_delivery(self):
        events = [event(0, "create"), event(1, "start"), event(2, "collect"),
                  event(3, "start"), event(4, "start"), event(5, "fail"),
                  event(6, "deliver"), event(7, "start"), event(8, "deliver"),
                  event(9, "fail"), event(10, "cancel")]
        self.check_snapshot(events, 4, [row("out", 3, attempts=1, rejected=2)])
        self.check_snapshot(events, 6, [row("transit", 5, attempts=1, rejected=3)])
        self.check_snapshot(events, 10, [row("delivered", 8, attempts=2, rejected=5)])

    def test_tied_events_keep_input_order_and_first_copy(self):
        events = [event(7, "create", "z"), event(7, "collect", "y"),
                  event(7, "cancel", "y"), event(7, "start", "a"),
                  event(7, "deliver", "x")]
        self.check_snapshot(events, 7, [row("delivered", 7, attempts=1)])

    def test_earliest_time_wins_and_rejection_consumes_id(self):
        events = [event(5, "collect", "x"), event(4, "cancel", "y"),
                  event(3, "create", "y"), event(1, "collect", "x"),
                  event(2, "fail", "x"), event(6, "collect", "z")]
        self.check_snapshot(events, 5, [row("ready", 3, rejected=1)])
        self.check_snapshot(events, 6, [row("transit", 6, rejected=1)])

    def test_duplicate_start_cannot_begin_another_attempt(self):
        events = [event(1, "create"), event(2, "collect"), event(3, "start"),
                  event(3, "start"), event(4, "fail"), event(5, "start", "3")]
        self.check_snapshot(events, 5, [row("transit", 4, attempts=1)])

    def test_parcels_share_ids_but_have_independent_histories_and_string_order(self):
        events = [event(1, "create", parcel="a"), event(1, "cancel", parcel="2"),
                  event(1, "create", parcel="A"), event(1, "create", parcel="10"),
                  event(2, "collect", parcel="a"), event(2, "cancel", parcel="10"),
                  event(2, "create", parcel="2"), event(3, "start", parcel="a"),
                  event(4, "start", parcel="2"), event(4, "fail", parcel="a")]
        self.check_snapshot(events, 4, [
            row("cancelled", 2, parcel="10"),
            row("ready", 2, rejected=2, parcel="2"),
            row("ready", 1, parcel="A"),
            row("transit", 4, attempts=1, parcel="a"),
        ])


if __name__ == "__main__":
    unittest.main()
