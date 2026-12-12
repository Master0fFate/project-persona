def price_order(items, member, coupon_cents, delivery):
    """Return a price breakdown for one nonempty order. All amounts are integer cents.

    Each entry in the list items is a dict with unit_cents (positive integer),
    quantity (positive integer) and clearance (boolean). member is a boolean.
    coupon_cents is a nonnegative integer. delivery is "pickup", "standard"
    or "express". Inputs meet these conditions. Leave them unchanged.

    Apply these steps in order. Round each percentage amount to the nearest
    cent, with half cents rounded up. Compute each percentage once per order.

    1. subtotal is the full price of all units.
    2. If there are at least 3 non-clearance units across the order, bulk
       is 10% of the full price of those units. Otherwise bulk is zero.
    3. For members, loyalty is 5% of (subtotal minus bulk) (including clearance
       in the base). For other customers loyalty is zero.
    4. coupon is the smaller of coupon_cents and the remaining goods price
       after both discounts. Subtract coupon to get net goods.
    5. Pickup costs zero. Standard shipping costs 500 if net goods are below
       5000 and zero otherwise. Express costs standard shipping plus 700,
       even when standard shipping is free. Ship even a fully discounted order.
    6. tax is 8.25% of net goods only. total is net goods plus shipping and tax.

    Return a dict with exactly these keys: subtotal, bulk, loyalty, coupon,
    shipping, tax and total. State savings as positive amounts or zero.
    """
    subtotal = regular = units = 0
    for row in items:
        line = row["unit_cents"] * row["quantity"]
        subtotal += line
        if not row["clearance"]:
            regular += line
            units += row["quantity"]

    bulk = (regular * 10 + 50) // 100 if units >= 3 else 0
    balance = subtotal - bulk
    loyalty = (balance * 5 + 50) // 100 if member else 0
    balance -= loyalty
    coupon = min(coupon_cents, balance)
    net = balance - coupon

    shipping = 0
    if delivery != "pickup":
        if net < 5000:
            shipping = 500
        if delivery == "express":
            shipping += 700

    tax = (net * 825 + 5000) // 10000
    return {
        "subtotal": subtotal,
        "bulk": bulk,
        "loyalty": loyalty,
        "coupon": coupon,
        "shipping": shipping,
        "tax": tax,
        "total": net + shipping + tax,
    }
