"""Single-piece parcel rating for the outbound desk."""


# Limit lengths include packaging. Rates and liability limits are in cents.
CARRIERS = {
    # mass, longest side, length + girth, volume divisor, included, insured max, cutoff
    "cedar": (31500, 1750, 3300, 5000, 10000, 500000, 1020),
    "kite": (25000, 1500, 3000, 4000, 15000, 750000, 1080),
    "brook": (20000, 1200, 2700, 6000, 7500, 250000, 960),
}
TARIFFS = {
    # Base includes the first unit, followed by a price per additional unit.
    "cedar": {"economy": (575, 58), "priority": (780, 78), "express": (1190, 130)},
    "kite": {"economy": (650, 61), "priority": (770, 82), "express": (1020, 116)},
    "brook": {"economy": (475, 54), "priority": (695, 72), "express": (1240, 142)},
}
LANES = {
    # Base adjustment, unit adjustment, fuel basis points, extra working days.
    "metro": (0, 0, 425, 0),
    "regional": (180, 8, 525, 1),
    "island": (540, 20, 850, 2),
    "export": (1090, 46, 975, 3),
}


def _ceil(n, d):
    return (n + d - 1) // d


def _schedule(case, cutoff, extra_days, manual):
    lane, service = case["lane"], case["service"]
    if case["pickup"]:
        cutoff -= 120
    if service == "express":
        cutoff -= 60
    elif lane == "export":
        cutoff -= 30
    day = case["weekday"]
    ready = day + int(case["minute"] >= cutoff)
    if ready % 7 >= 5:
        ready += 7 - ready % 7
    working = {"economy": 3, "priority": 2, "express": 1}[service] + extra_days
    if manual and service != "economy":
        working += 1
    if lane == "export" and case["value"] > 150000:
        working += 1
    saturday = (
        service == "express" and lane in ("metro", "regional")
        and case["carrier"] != "brook" and case["address"] != "business"
    )
    week = 6 if saturday else 5
    arrival = ready + working + (7 - week) * ((ready % 7 + working) // week)
    return {
        "cutoff": cutoff,
        "dispatch_in": ready - day,
        "delivery_in": arrival - day,
        "saturday": arrival % 7 == 5,
    }


def evaluate(case):
    carrier, lane, service = case["carrier"], case["lane"], case["service"]
    address, contents, account = case["address"], case["contents"], case["account"]
    actual, value = case["grams"], case["value"]
    length, width, height = sorted(case["mm"], reverse=True)
    girth_total = length + 2 * (width + height)
    volume = length * width * height
    mass_cap, side_cap, size_cap, divisor, included, limit, cutoff = CARRIERS[carrier]
    base, per_unit = TARIFFS[carrier][service]
    zone_fee, zone_unit, fuel_bp, extra_days = LANES[lane]
    domestic = lane in ("metro", "regional")
    locker = address == "locker"
    volume_plan = account == "volume"
    cold = contents == "chilled"

    # Export and express shipments share a tighter volume allowance.
    if lane == "export" or service == "express":
        divisor = min(divisor, 4500)
    elif volume_plan and domestic:
        divisor += 500
    dimensional = _ceil(volume, divisor)
    unit = 500 if service == "express" or carrier == "kite" else 1000
    units = _ceil(max(actual, dimensional), unit)
    billed = units * unit
    heavy = actual > 15000
    bulky = length > 1000 or girth_total > 2400
    manual = heavy or bulky or case["tube"]
    signature = (
        case["signature"] or value >= 50000
        or (lane == "export" and case["insured"])
    )
    if cold:
        limit = min(limit, 50000)
    if locker:
        limit = min(limit, 30000)
    coverage = min(value, limit if case["insured"] else included)
    timing = _schedule(case, cutoff, extra_days, manual)

    reasons = []
    if actual > mass_cap:
        reasons.append("MASS")
    if length > side_cap or girth_total > size_cap:
        reasons.append("SIZE")
    if billed > 2 * mass_cap:
        reasons.append("FREIGHT")
    if lane == "island" and service == "express" and carrier != "kite":
        reasons.append("NO_ROUTE")
    if lane == "export" and carrier == "brook" and service == "economy":
        reasons.append("NO_ROUTE")
    if locker:
        if not domestic or carrier == "kite" and service == "express":
            reasons.append("LOCKER_ROUTE")
        if length > 600 or width > 400 or height > 350 or actual > 10000 or case["tube"]:
            reasons.append("LOCKER_FIT")
        if signature:
            reasons.append("HANDOVER")
    if case["insured"] and value > limit:
        reasons.append("COVERAGE")
    if contents == "battery":
        if lane == "export" or service == "express" or lane == "island" and carrier != "cedar":
            reasons.append("GROUND_ONLY")
        if carrier == "brook" and case["pickup"]:
            reasons.append("DEPOT_ONLY")
    if contents == "liquid" and (case["tube"] or locker or lane == "export" and carrier == "brook"):
        reasons.append("CONTAINER")
    if cold:
        if carrier == "brook" or locker or account == "retail":
            reasons.append("COLD_CHAIN")
        if timing["delivery_in"] - timing["dispatch_in"] > 2:
            reasons.append("SHELF_LIFE")
    if case["pickup"] and account == "retail" and lane == "island":
        reasons.append("PICKUP_AREA")

    linehaul = base + zone_fee + (units - 1) * (per_unit + zone_unit)
    discount_bp = {"retail": 0, "merchant": 650, "volume": 1250}[account]
    if lane == "export":
        discount_bp = min(discount_bp, 800)
    elif domestic and locker and account != "retail":
        discount_bp += 200
    discount = linehaul * discount_bp // 10000

    # Only the largest manual handling charge applies.
    handling = max(
        425 if heavy else 0,
        590 if bulky else 0,
        325 if case["tube"] else 0,
    )
    if volume_plan and not bulky and lane != "export":
        handling = max(0, handling - 150)
    special = {"standard": 0, "liquid": 130, "battery": 275, "chilled": 550}[contents]
    if contents == "battery" and lane == "island":
        special += 200
    pickup = 0
    if case["pickup"] and not (volume_plan and domestic):
        pickup = 450 if account == "retail" else 225
        if heavy:
            pickup += 175
    destination = 0
    if address == "home" and not (carrier == "brook" and domestic):
        destination = 195 if lane in ("island", "export") else 120
    elif locker and service != "express":
        destination = -85
    proof = 0
    if signature and not (service == "express" or value >= 100000 and case["insured"]):
        proof = 155
    premium = 0
    if coverage > included:
        rate = 110 if lane == "export" else 70
        if volume_plan and domestic:
            rate -= 15
        premium = max(125, _ceil(coverage - included, 10000) * rate)
    clearance = 0
    if lane == "export":
        clearance = 425 if value <= 150000 else 925
        if carrier == "kite" and account != "retail":
            clearance -= 100
    fuel_base = linehaul - discount + handling + pickup
    if lane == "island":
        fuel_base += special
    fuel = (fuel_base * fuel_bp + 5000) // 10000
    fees = {
        "linehaul": linehaul,
        "discount": -discount,
        "handling": handling,
        "special": special,
        "pickup": pickup,
        "destination": destination,
        "proof": proof,
        "premium": premium,
        "clearance": clearance,
        "fuel": fuel,
    }
    return {
        "eligible": not reasons,
        "reasons": reasons,
        "dimensional_grams": dimensional,
        "billed_grams": billed,
        "signature": signature,
        "manual": manual,
        "coverage": coverage,
        "timing": timing,
        "fees": fees,
        "total": sum(fees.values()),
    }
