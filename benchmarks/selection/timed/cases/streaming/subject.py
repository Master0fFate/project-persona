"""Close one streaming account's cycle and authorize its playback queue."""

# Monthly price in cents, concurrent streams, resolution ceiling.
_PLANS = {
    "basic": (599, 1, 720),
    "plus": (1099, 2, 1080),
    "max": (1699, 4, 2160),
}


def _prorate(price, days, length):
    return (price * days + length // 2) // length


def _charges(case):
    length = case["length"]
    trial = case["trial"]
    start = case["plan"]
    finish = case["next"]
    change = case["change"]
    first = max(0, change - trial)
    second = length - max(trial, change)
    if start == finish:
        base = _prorate(_PLANS[start][0], length - trial, length)
    else:
        base = _prorate(_PLANS[start][0], first, length)
        base += _prorate(_PLANS[finish][0], second, length)

    # Basic does not support guests. Max includes sports in its base price.
    guest_days = (first if start != "basic" else 0)
    guest_days += second if finish != "basic" else 0
    extras = _prorate(325, guest_days, length) * case["guests"]
    if case["sports"]:
        sports_days = (first if start != "max" else 0)
        sports_days += second if finish != "max" else 0
        extras += _prorate(475, sports_days, length)
    return base, extras


def _discount(case, base):
    offer = case["offer"]
    coupon = 0
    if offer == "welcome" and case["months"] == 0:
        coupon = min(500, base // 2)
    elif offer == "student" and case["verified"]:
        coupon = base * 30 // 100
    elif offer == "bundle" and base >= 900 and case["sports"]:
        coupon = 200
    loyalty = 0
    if case["months"] >= 12:
        loyalty = min(250, base // 8)
    return max(coupon, loyalty)


def _settle(case, base, extras):
    discount = _discount(case, base)
    subtotal = base - discount + extras
    tax = (subtotal * case["tax_bp"] + 5000) // 10000
    total = subtotal + tax
    used = min(case["credit"], total)
    due = total - used + case["arrears"]
    paid = min(case["payment"], due)
    open_balance = due - paid
    if not open_balance:
        state = "clear"
    elif paid >= case["arrears"] or case["late"] <= 3:
        state = "grace"
    else:
        state = "blocked"
    return discount, tax, total, case["credit"] - used, open_balance, state


def _access(case, state):
    plan = case["next"]
    _, streams, height = _PLANS[plan]
    guests = case["guests"] if plan != "basic" else 0
    sports = case["sports"] or plan == "max"
    if state == "blocked":
        return 0, 0, 0, False
    if state == "grace":
        return 1, min(height, 1080), 0, False
    if case["trial"] == case["length"]:
        return min(2, streams), height, 0, False
    return streams + guests, height, guests, sports


def _authorize(case, limits):
    slots, ceiling, guests, sports = limits
    active = set()
    result = []
    for request in case["requests"]:
        device = request["device"]
        outside = request["away"]
        if slots == 0:
            answer = "billing"
        elif device in active:
            answer = "duplicate"
        elif request["live"] and not sports:
            answer = "sports"
        elif outside and guests == 0:
            answer = "household"
        elif len(active) >= slots:
            answer = "capacity"
        else:
            active.add(device)
            if outside:
                guests -= 1
            height = min(ceiling, request["height"])
            if request["mobile"]:
                height = min(720, height)
            if request["live"]:
                height = min(1080, height)
            answer = height
        result.append(answer)
    return result


def evaluate(case):
    base, extras = _charges(case)
    discount, tax, total, credit, balance, state = _settle(case, base, extras)
    limits = _access(case, state)
    return {
        "base": base,
        "extras": extras,
        "discount": discount,
        "tax": tax,
        "total": total,
        "credit_left": credit,
        "balance": balance,
        "state": state,
        "streams": limits[0],
        "playback": _authorize(case, limits),
    }
