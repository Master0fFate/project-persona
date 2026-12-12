def replay_shipments(events, cutoff):
    """Return a shipment snapshot at an inclusive cutoff time.

    Inputs are valid. cutoff is a nonnegative integer. events is a list of
    objects with exactly four keys. "parcel" and "id" are nonempty strings,
    "time" is a nonnegative integer, and "action" is one of the actions below.
    The input may be empty, unordered, or contain conflicting copies.

    Ignore events after cutoff. Process the rest by increasing time, preserving
    input order for ties. For each parcel, process only the first occurrence of
    each id in this order. Even a rejected action consumes its id. Ignore later
    copies entirely. Different parcels may reuse the same id.

    Each parcel starts in state "new". The only valid transitions are
        create    new       -> ready
        cancel    ready     -> cancelled
        collect   ready     -> transit
        start     transit   -> out
        fail      out       -> transit
        deliver   out       -> delivered
    Reject all other action/state pairs. A rejection increments "rejected"
    and leaves the other fields unchanged. Each valid start increments
    "attempts", including an attempt still in progress. Both counters start
    at zero. "last" is the time of the most recent valid transition or None.

    Return a list of objects with exactly the keys "parcel", "state",
    "attempts", "rejected", and "last". Include one object per parcel with
    at least one event at or before cutoff, even if all actions were rejected.
    Sort by parcel in ascending Python string order. Do not modify the input.
    """
    transitions = {
        ("new", "create"): "ready",
        ("ready", "cancel"): "cancelled",
        ("ready", "collect"): "transit",
        ("transit", "start"): "out",
        ("out", "fail"): "transit",
        ("out", "deliver"): "delivered",
    }
    parcels = {}
    seen = set()
    for event in sorted(events, key=lambda e: e["time"]):
        when = event["time"]
        if when > cutoff:
            continue
        parcel = event["parcel"]
        key = (parcel, event["id"])
        if key in seen:
            continue
        seen.add(key)
        row = parcels.setdefault(parcel, {
            "parcel": parcel, "state": "new", "attempts": 0,
            "rejected": 0, "last": None,
        })
        action = event["action"]
        target = transitions.get((row["state"], action))
        if target is None:
            row["rejected"] += 1
            continue
        row["state"] = target
        if action == "start":
            row["attempts"] += 1
        row["last"] = when
    return [parcels[name] for name in sorted(parcels)]
