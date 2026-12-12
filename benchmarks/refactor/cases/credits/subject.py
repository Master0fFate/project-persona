"""Checkout estimate for the store loyalty program. All money is in cents."""


def evaluate(case):
    tier = case["tier"]
    member = tier != "guest"
    channel = case["channel"]
    regular = case["regular_cents"]
    sale = case["sale_cents"]
    excluded = case["excluded_cents"]
    shipping = case["shipping_cents"]
    offer = case["offer"]
    kind = case["voucher_kind"]
    face = case["voucher_cents"]
    valid_today = case["days_left"] >= 0
    balance = case["point_balance"]
    requested = case["points_requested"]
    bonus_day = case["bonus_day"]
    birthday = case["birthday"]

    # Only the regular-price lines can receive a coupon discount.
    coupon = 0
    if offer == "save10" and regular >= 3000:
        coupon = min(1800, (regular * 10 + 50) // 100)
    elif offer == "app8" and channel == "app" and member:
        if regular + sale >= 5000:
            coupon = min(800, regular)
    elif offer == "club15" and tier in ("plus", "premier"):
        coupon = min(2500, (regular * 15 + 50) // 100)
    regular -= coupon

    # Promotional vouchers are discounts. Gift and service vouchers are tender.
    voucher = 0
    if kind == "promo" and valid_today and member and coupon == 0:
        if regular + sale >= 4000:
            voucher = min(face, regular)
            regular -= voucher

    # Standard delivery allowance is determined before points are spent.
    eligible = regular + sale
    allowance = 0
    if member and eligible > 0:
        if tier == "premier":
            allowance = shipping
        elif tier == "plus" and eligible >= 5000:
            allowance = min(995, shipping)
        elif tier == "core" and eligible >= 7500 and channel != "counter":
            allowance = min(795, shipping)
    shipping -= allowance

    # A redemption must meet the minimum after the spend limit is applied.
    spent = 0
    if member:
        if tier == "premier":
            limit = eligible * 3 // 4
        else:
            limit = eligible // 2

        available = min(balance, requested)
        blocks = min(available // 100, limit // 50)
        if blocks >= 2:
            spent = blocks * 100

    credit = spent // 2
    from_regular = min(credit, regular)
    regular -= from_regular
    sale -= credit - from_regular

    # Remaining tender can reduce the bill without reducing the earning base.
    bill = regular + sale + excluded + shipping
    if kind == "gift":
        voucher = min(face, bill)
    elif kind == "service" and valid_today:
        voucher = min(face, regular + sale + shipping)
    due = bill - voucher if kind != "promo" else bill

    earned = 0
    if member:
        rate = {"core": 1, "plus": 2, "premier": 3}[tier]
        whole_dollars = regular // 100
        earned = whole_dollars * rate
        earned += sale // 200

        if bonus_day:
            earned += whole_dollars
        if channel == "app" and regular >= 3000:
            earned += 50
        if birthday and regular + sale >= 2500:
            if tier == "premier":
                earned += 250
            else:
                earned += 150

    return {
        "coupon_cents": coupon,
        "voucher_used_cents": voucher,
        "shipping_credit_cents": allowance,
        "points_spent": spent,
        "points_credit_cents": credit,
        "amount_due_cents": due,
        "points_earned": earned,
    }
