"""Calculate the fares for one passenger's day on the Harbour network."""

# Monetary values are cents. Times are minutes from midnight.
BASE = {"bus": 215, "tram": 245, "rail": 285, "airport": 285}
CAP = {"adult": 1120, "student": 850, "senior": 730, "child": 560}


def _peak(day, minute):
    if day != "weekday":
        return False
    return 420 <= minute < 570 or 960 <= minute < 1110


def _journeys(trips):
    """Group consecutive legs into through journeys."""
    groups = []
    for trip in trips:
        if groups:
            current = groups[-1]
            elapsed = trip["start"] - current[0]["start"]
            wait = trip["start"] - current[-1]["end"]
            if elapsed <= 90 and wait <= 30:
                current.append(trip)
                continue
        groups.append([trip])
    return groups


def _discount(amount, rider, peak):
    """Apply one concession and round the result up to a multiple of five."""
    if rider == "child":
        percent = 50
    elif rider == "senior":
        percent = 75 if peak else 40
    elif rider == "student":
        percent = 75
    else:
        percent = 100
    return ((amount * percent + 499) // 500) * 5


def _price(group, day, rider):
    """Price a through journey before applying the daily cap."""
    peak = _peak(day, group[0]["start"])
    lowest = highest = group[0]["origin"]
    base = 0
    uses_rail = False
    extra = 0
    for leg in group:
        mode = leg["mode"]
        lowest = min(lowest, leg["destination"])
        highest = max(highest, leg["destination"])
        base = max(base, BASE[mode])
        if mode in ("rail", "airport"):
            uses_rail = True
        if mode == "airport":
            extra += 325

    zones = highest - lowest + 1
    fare = base + 65 * (zones - 1)
    if peak and uses_rail:
        fare += 55
    return zones, _discount(fare, rider, peak), extra


def evaluate(case):
    """Return one receipt per journey and daily totals in cents."""
    day = case["day"]
    rider = case["rider"]
    limit = CAP[rider]
    if day == "weekend":
        limit = min(limit, 800)

    paid = 0
    extras = 0
    saved = 0
    receipts = []
    for group in _journeys(case["trips"]):
        zones, fare, extra = _price(group, day, rider)
        charge = min(fare, limit - paid)
        paid += charge
        saved += fare - charge
        extras += extra
        receipts.append({
            "legs": len(group),
            "zones": zones,
            "fare": charge,
            "supplement": extra,
        })

    return {"journeys": receipts, "total": paid + extras, "cap_saving": saved}
