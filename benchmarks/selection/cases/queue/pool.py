"""Generate reproducible, independent queue histories using local random state."""

from random import Random


def _plan(rng):
    runs = []
    limit = rng.randint(1, 4)
    for _ in range(limit):
        success = rng.random() < 0.60
        runs.append([rng.randint(1, 4), success])
        if success:
            break
    return runs


def _history(rng):
    until = rng.randint(6, 18)
    capacity = rng.randint(2, 8)
    workers = rng.randint(0, min(4, capacity))
    events = []
    burst = rng.randint(0, until // 2)
    numbers = rng.sample(range(100, 1000), rng.randint(3, 11))
    for number in numbers:
        at = burst if rng.random() < 0.36 else rng.randint(0, until)
        key = f"task-{number}"
        request = {
            "at": at, "op": "submit", "id": key,
            "priority": rng.randint(0, 3),
            "ttl": rng.randint(2, 16),
            "runs": _plan(rng),
        }
        events.append(request)
        if rng.random() < 0.14:
            events.append(dict(request, at=rng.randint(at, until)))
        if rng.random() < 0.22:
            when = rng.randint(at, until)
            events.append({"at": when, "op": "cancel", "id": key})
    for _ in range(rng.randint(0, 3)):
        events.append({"op": "resize", "at": rng.randint(0, until),
                       "workers": rng.randint(0, min(4, capacity))})
    rng.shuffle(events)
    events.sort(key=lambda event: event["at"])
    return {
        "workers": workers,
        "capacity": capacity,
        "retry_delay": rng.randint(1, 3),
        "until": until,
        "events": events,
    }


def cases():
    """Return a fixed sample of complete requests as JSON-compatible values."""
    rng = Random(516473)
    histories = [_history(rng) for _ in range(840)]
    rng.shuffle(histories)
    return histories
