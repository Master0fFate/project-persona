"""Plan one store's dispatches and next purchase of a single item."""


def _ceil(value, divisor):
    return (value + divisor - 1) // divisor


def _supply(case):
    available = case["shelf"] - case["damaged"]
    inbound = 0
    for lot in case["receipts"]:
        days = lot["days"]
        units = lot["units"]
        if lot["state"] == "held":
            continue
        if days == 0:
            if lot["state"] == "firm":
                available += units
        elif days <= case["lead"]:
            if lot["state"] == "tentative":
                units //= 2
            inbound += units
    return available, inbound


_CHANNEL = {"pickup": 0, "web": 1, "trade": 2}


def _priority(pair):
    index, order = pair
    return (order["due"], not order["rush"], _CHANNEL[order["channel"]], index)


def _freight(case, order, sent):
    if not sent or order["channel"] == "pickup":
        return 0
    if order["channel"] == "trade":
        pallets = _ceil(sent, 4 * case["pack"])
        return 840 * pallets
    boxes = _ceil(sent, 6)
    fee = 360 + (boxes - 1) * 90
    if sent >= 12 and not case["remote"]:
        fee = 0
    if case["remote"]:
        fee += 240
    if order["rush"]:
        fee += 170 * boxes
    return fee


def _dispatch(case, available):
    orders = case["orders"]
    shipped = [0] * len(orders)
    slots = case["capacity"]
    freight = backlog = 0
    for index, order in sorted(enumerate(orders), key=_priority):
        units = order["units"]
        kind = order["channel"]
        if order["due"] > 0:
            backlog += units
            continue
        if kind != "pickup" and case["closed"]:
            backlog += units
            continue

        # The store can release its buffer for late orders or counter pickup.
        limit = available
        if order["due"] == 0 and kind != "pickup":
            limit = max(0, available - case["buffer"])
        if kind != "pickup":
            limit = min(limit, slots)
        sent = min(units, limit)
        if kind == "trade":
            sent -= sent % case["pack"]
        if not order["split"] and sent < units:
            sent = 0
        if 0 < sent < units and kind == "web" and sent < 3:
            sent = 0

        shipped[index] = sent
        available -= sent
        if kind != "pickup":
            slots -= sent
        freight += _freight(case, order, sent)
        backlog += units - sent
    return shipped, available, backlog, freight


def _purchase(case, remaining, backlog, inbound):
    rate = case["daily"]
    if case["promo"]:
        rate = _ceil(rate * 5, 4)
    demand = case["lead"] * rate
    threshold = demand + case["buffer"]
    target = threshold + rate * case["review"]
    position = remaining + inbound - backlog
    pack = case["pack"]

    if case["retiring"]:
        return 0, "end", 0
    if position > threshold or position >= target:
        return 0, "covered", 0

    # Reserve room for inbound goods, after clearing pending orders.
    room = max(0, case["space"] - remaining - inbound + backlog)
    fit = room // pack
    minimum = case["min_packs"]
    if fit < minimum:
        return 0, "space", 0
    wanted = max(minimum, _ceil(target - position, pack))
    packs = min(fit, wanted)
    units = packs * pack

    service = "regular"
    charge = 650 if packs < 6 else 0
    if remaining < backlog + rate and case["express"] and case["lead"] > 1:
        service = "express"
        charge = 950 + 85 * packs
    if case["remote"]:
        charge += 45 * packs
    return units, service, charge


def evaluate(case):
    available, inbound = _supply(case)
    shipped, remaining, backlog, freight = _dispatch(case, available)
    units, service, charge = _purchase(case, remaining, backlog, inbound)
    return {
        "shipped": shipped,
        "on_hand": remaining,
        "pending": backlog,
        "dispatch_cents": freight,
        "buy": units,
        "service": service,
        "supplier_cents": charge,
    }
