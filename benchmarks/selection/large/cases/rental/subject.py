"""Settlement at check-in for a single equipment rental."""

# Day rate, hourly overtime, cleaning fee, damage excess, inspection reserve.
_RATES = {
    "drill": (4200, 850, 1500, 9500, 5000),
    "sander": (7600, 1500, 2600, 16500, 8000),
    "pump": (10800, 2100, 3900, 28500, 16000),
    "lift": (28600, 5400, 8200, 95000, 44000),
}

# Included grace minutes, hire discount in basis points, free reschedule window.
_PLANS = {
    "retail": (15, 0, 0),
    "trade": (30, 600, 60),
    "club": (45, 1000, 120),
    "fleet": (60, 1400, 240),
}


def _ceil(n, size):
    return (n + size - 1) // size


def _share(cents, bps):
    return (cents * bps + 5000) // 10000


def _hire(minutes, rate, compact):
    # A weekly rate buys seven days for the price of five.
    weeks, tail = divmod(minutes, 10080)
    days, stub = divmod(tail, 1440)
    full_days = min(days, 5)
    partial = 0
    if stub and days < 5:
        if compact and stub <= 240:
            partial = _share(rate, 6500)
        else:
            partial = rate
    amount = (weeks * 5 + full_days) * rate + partial
    if weeks >= 4:
        amount -= (weeks // 4) * 2 * rate
    # Cap each partial four-week period at the full period price.
    return min(amount, (weeks // 4 + 1) * 18 * rate)


def evaluate(case):
    """Quote, settle and release the deposit using the check-in evidence."""
    tool = case["tool"]
    compact = tool in ("drill", "sander")
    day, hour, wash, excess, reserve = _RATES[tool]
    plan = case["plan"] if case["current"] else "retail"
    grace, discount, reschedule = _PLANS[plan]
    account = plan in ("trade", "fleet")
    unattended = case["drop"] == "locker"
    remote = case["drop"] == "transfer"
    booked = case["booked_hours"] * 60
    extra = case["extra_hours"] * 60
    signed = case["request_delta"]
    due = booked
    change_fee = 0
    status = "none"
    if extra:
        if case["blocked"] or signed > reschedule:
            status = "declined"
        elif not case["confirmed"] and (extra > 1440 or not account):
            status = "pending"
        else:
            status = "accepted"
            due += extra
            if signed > 0 and plan != "fleet":
                change_fee = 1200 if compact else 2500

    # Staff log the time of handover. Locker time is the original scan.
    elapsed = case["elapsed"]
    queue = 0 if unattended else min(case["queue"], 90)
    returned = max(1, elapsed - queue)
    if remote:
        grace = min(grace, 20)
    if unattended and not case["scan_ok"]:
        grace = 0
    if case["closure"] and not unattended:
        grace += min(case["closure"], 720)
    delay = max(0, returned - due)
    late_minutes = delay - grace if delay > grace else 0
    if late_minutes and not compact:
        # Heavy equipment blocks the next dispatch for the full delay.
        late_minutes = delay

    early = due - returned
    billable = due
    if case["flex"] and early >= 360 and status != "accepted":
        billable = max(returned, 240 if compact else 1440)
        billable = min(due, billable)
    credit_minutes = 0
    fault = case["outage"]
    verified = case["cause"] == "mechanical" and case["verified"]
    if verified and fault >= 60:
        credit_minutes = min(fault, returned, billable)
        if credit_minutes * 2 >= billable and not case["replacement"]:
            credit_minutes = billable
        elif case["replacement"]:
            credit_minutes = min(credit_minutes, 180)

    before_credit = _hire(billable, day, compact)
    base = _hire(billable - credit_minutes, day, compact)
    if account and billable >= 10080:
        discount += 300
    if plan == "club" and case["flex"]:
        discount = min(750, discount)
    saving = _share(base, discount)
    rent = base - saving

    late_days, remainder = divmod(late_minutes, 1440)
    overtime = late_days * day
    if remainder:
        if compact and remainder <= 60:
            overtime += _ceil(remainder, 15) * _share(hour, 2500)
        else:
            overtime += min(day, _ceil(remainder, 60) * hour)
    if late_minutes > 1440 and not account:
        overtime += _share(overtime - day, 2000)
    if verified and not case["replacement"] and late_minutes:
        overtime = max(0, overtime - min(day, _ceil(fault, 60) * hour))

    condition = case["condition"]
    clean = 0
    if condition == "dust":
        if plan not in ("club", "fleet") and not case["wash_pass"]:
            clean = _share(wash, 5000)
    elif condition == "mud":
        clean = wash
        if case["wash_pass"]:
            clean = 0
        elif plan == "fleet" and not remote:
            clean = _share(wash, 5000)
    elif condition == "spill":
        clean = wash * 3 + (3500 if compact else 6900)
        if case["wash_pass"]:
            clean -= wash

    # Transfer runs are included on week-long fleet bookings.
    delivery = 0
    if remote and not (plan == "fleet" and due >= 10080):
        delivery = 1800 if compact else 6500
        if case["closure"] >= 120:
            delivery = 0
    inspection = "clear"
    repair = 0
    estimate = case["estimate"]
    if case["cause"] == "misuse" and estimate:
        if case["inspected"]:
            repair = estimate
            if case["waiver"] and condition != "spill":
                repair = min(repair, excess)
                if account and case["verified"]:
                    repair = min(repair, _share(excess, 7500))
        else:
            inspection = "damage"
    elif unattended and not case["inspected"]:
        inspection = "locker"
    elif condition == "spill" and not case["inspected"]:
        inspection = "hazard"

    taxable = rent + overtime + change_fee + clean + delivery
    if case["tax_exempt"] and account:
        taxable = clean + delivery
    tax = _share(taxable, 825)
    total = rent + overtime + change_fee + clean + delivery + repair + tax
    balance = total - case["prepaid"]
    deposit = case["deposit"]
    use = min(deposit, max(0, balance))
    hold = 0
    if inspection != "clear":
        hold = reserve
        if inspection == "damage":
            hold = max(reserve, min(estimate, excess) if case["waiver"] else estimate)
        elif inspection == "locker" and plan == "fleet" and case["scan_ok"]:
            hold = _share(reserve, 5000)
        hold = min(hold, deposit - use)
    return {
        "extension": status,
        "due": due,
        "late_minutes": late_minutes,
        "hire": rent,
        "service_credit": before_credit - base,
        "discount": saving,
        "overtime": overtime,
        "change_fee": change_fee,
        "cleaning": clean,
        "transfer": delivery,
        "repair": repair,
        "inspection": inspection,
        "tax": tax,
        "total": total,
        "deposit_used": use,
        "deposit_held": hold,
        "deposit_released": deposit - use - hold,
        "collect": max(0, balance - use),
        "refund": max(0, -balance),
    }
