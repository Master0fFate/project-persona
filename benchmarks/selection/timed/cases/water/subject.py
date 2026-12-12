"""One residential water bill. Units are hundreds of litres and cents."""


REGISTER = 100000


def expected_use(case):
    normal = case["normal"]
    if normal is None:
        residents = max(1, case["residents"])
        return 2 * residents * case["days"]
    # The historical volume covers a 30-day month. Round ties up.
    return (normal * case["days"] + 15) // 30


def measured_use(case, normal):
    current = case["current"]
    if current is None:
        # Wait for an actual read before reconciling prior estimates.
        return normal, case["estimated"] + normal, 0

    previous = case["previous"]
    if case["removed_at"] is None:
        volume = (current - previous) % REGISTER
    else:
        old_meter = (case["removed_at"] - previous) % REGISTER
        volume = old_meter + current

    net = volume - case["estimated"]
    return max(0, net), 0, max(0, -net)


def leak_allowance(case, volume, normal):
    """The account must have a certified repair and an actual reading."""
    if not case["repaired"] or case["current"] is None:
        return 0
    if volume < 2 * normal or normal == 0:
        return 0
    excess = volume - normal
    return min(150, excess // 2)


def bands(case, units):
    days = case["days"]
    extra = max(0, min(6, case["residents"]) - 2)
    daily = 3 + extra
    if case["medical"]:
        daily += 2

    basic = min(units, daily * days)
    regular = min(units - basic, 4 * days)
    high = units - basic - regular
    return basic, regular, high


def sewer_charge(case, volume, allowance):
    if case["septic"]:
        return 0

    units = volume - allowance
    if case["summer"] and case["winter_daily"] is not None:
        cap = case["winter_daily"] * case["days"]
        units = min(units, cap)
    return 8 * units


def service_charge(case):
    daily = 27 if case["large"] else 17
    return daily * case["days"]


def assistance(case, basic, service):
    if not case["assisted"]:
        return 0
    # The rebate covers half the service charge and part of basic use.
    subsidy = service // 2 + basic * 6
    return min(subsidy, 1000)


def drought_charge(case, high):
    if not case["drought"] or case["medical"]:
        return 0
    return high * 9


def arrears_fee(case):
    balance = case["balance"]
    if balance < 500 or case["overdue"] <= 14:
        return 0
    if case["plan"]:
        return 0
    return min(400, max(50, balance * 3 // 100))


def evaluate(case):
    normal = expected_use(case)
    volume, pending, overestimate = measured_use(case, normal)
    allowance = leak_allowance(case, volume, normal)
    basic, regular, high = bands(case, volume - allowance)

    supply = basic * 12 + regular * 24 + high * 42
    service = service_charge(case)
    sewer = sewer_charge(case, volume, allowance)
    drought = drought_charge(case, high)
    rebate = assistance(case, basic, service)
    # Reverse excess estimated units at the basic rate.
    reversal = overestimate * 12
    late = arrears_fee(case)

    charges = service + supply + sewer + drought
    total = case["balance"] + charges + late - rebate - reversal
    return {
        "reading": "estimated" if case["current"] is None else "actual",
        "units": volume,
        "pending_estimate": pending,
        "leak_units": allowance,
        "supply": supply,
        "service": service,
        "sewer": sewer,
        "drought": drought,
        "rebate": rebate,
        "reversal": reversal,
        "late": late,
        "due": max(0, total),
        "credit": max(0, -total),
    }
