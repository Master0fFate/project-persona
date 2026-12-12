"""Price a refund or train change for all passengers on one booking."""


def fares(price, ages):
    """Round each passenger's fare down to cents. Lap children travel free."""
    result = []
    for age in ages:
        if age < 5:
            continue
        if age < 16:
            rate = 50
        elif age >= 65:
            rate = 75
        else:
            rate = 100
        result.append(price * rate // 100)
    return result


def refusal(case, disrupted, grace):
    left = case["minutes"]
    ticket = case["ticket"]
    change = case["action"] == "change"

    if case["scanned"]:
        return "used"
    if change and case["replacement_minutes"] < 10:
        return "boarding"
    if disrupted:
        return "expired" if left < -2880 else None
    if case["seller"] == "agency":
        return "contact_agent"
    if grace:
        return None

    if change:
        if left < 15:
            return "change_closed"
        if case["changes"] >= 2:
            return "change_limit"
    elif ticket == "saver":
        return "restricted"
    elif ticket == "standard" and left < 120:
        return "refund_closed"
    elif ticket == "flex" and left < -30:
        return "expired"
    return None


def refund(case, prices, protected):
    total = sum(prices)
    penalty = 0
    if not protected:
        if case["ticket"] == "standard":
            # The minimum deduction applies separately to each paid ticket.
            penalty = sum(min(p, max(200, p // 5)) for p in prices)
        elif case["minutes"] <= 0:
            penalty = total // 10

    seats = 0
    if protected or case["minutes"] >= 1440:
        seats = case["seat_price"] * len(prices)

    # Restore voucher funds before returning any fare money to the card.
    released = total - penalty
    voucher = min(released, case["voucher"])
    return {
        "status": "refund",
        "deduction": penalty,
        "card_return": released - voucher + seats,
        "voucher_return": voucher,
        "collect": 0,
    }


def change_fee(case, passengers, protected):
    if protected or case["ticket"] == "flex":
        return 0
    advance = case["minutes"] >= 1440
    first = case["changes"] == 0
    if advance and first and case["ticket"] == "standard":
        return 0

    per_person = 500 if case["ticket"] == "saver" else 250
    if case["minutes"] < 60:
        per_person += 100
    fee = min(1500, per_person * passengers)
    if case["seller"] == "desk":
        fee += 125
    return fee


def change(case, prices, disrupted, grace):
    ticket = case["ticket"]
    new_prices = fares(case["replacement_price"], case["ages"])
    difference = sum(new_prices) - sum(prices)
    charge = max(0, difference)
    surplus = max(0, -difference)

    # Only a replacement within a day of the original train is price protected.
    distance = abs(case["replacement_minutes"] - case["minutes"])
    if disrupted and distance <= 1440:
        charge = 0

    card = 0
    voucher = 0
    if disrupted or grace or ticket == "flex":
        voucher = min(surplus, case["voucher"])
        card = surplus - voucher
    elif ticket == "standard":
        voucher = surplus

    # Seat reservations transfer. Change fees are paid separately.
    fee = change_fee(case, len(prices), disrupted or grace)
    return {
        "status": "change",
        "change_fee": fee,
        "card_return": card,
        "voucher_return": voucher,
        "collect": charge + fee,
    }


def evaluate(case):
    disrupted = case["cancelled"] or case["delay"] >= 60
    grace = (
        case["changes"] == 0
        and case["since_issue"] <= 30
        and case["minutes"] >= 60
    )
    reason = refusal(case, disrupted, grace)
    if reason is not None:
        return {"status": reason}

    prices = fares(case["price"], case["ages"])
    if case["action"] == "refund":
        return refund(case, prices, disrupted or grace)
    return change(case, prices, disrupted, grace)
