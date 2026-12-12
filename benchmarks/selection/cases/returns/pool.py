"""Generate repeatable requests for a mix of products, order dates and tenders."""

from datetime import date, timedelta
from random import Random


def cases():
    rng = Random(71023)
    prices = {
        "general": [349, 500, 699, 1299, 1495, 2199, 3000, 4599, 7299, 12495],
        "electronics": [499, 1290, 1999, 2999, 5495, 8900, 12345, 34999],
        "hygiene": [295, 440, 599, 995, 1250, 1699, 2999, 6499],
    }
    delays = [0, 1, 2, 4, 7, 10, 13, 14, 15, 20, 25, 28, 29, 30, 31, 35,
              42, 45, 46, 55, 60, 75, 89, 90, 91, 100]
    requests = []
    while len(requests) < 960:
        year = rng.choice([2022, 2023, 2024, 2025])
        if rng.random() < 0.26:
            purchase = date(year, 11, 1) + timedelta(days=rng.randrange(61))
        else:
            purchase = date(year, 1, 1) + timedelta(days=rng.randrange(365))
        delivery = purchase + timedelta(days=rng.choice([0, 1, 2, 3, 4, 5, 7, 10]))
        reason = rng.choice(["unwanted"] * 6 + ["defect"] * 2 + ["wrong_item"])
        delay = rng.choice(delays) if rng.random() < 0.6 else rng.randrange(1, 38)
        if reason == "wrong_item" and rng.random() < 0.6:
            delay = rng.randrange(8)
        condition = rng.choice(["sealed"] * 4 + ["opened"] * 4 + ["used"])
        if reason == "defect":
            condition = rng.choice(["opened", "used"])

        category = rng.choice(["general"] * 3 + ["electronics"] * 2 + ["hygiene"])
        quantity = rng.choice([1, 1, 1, 2, 2, 3, 4, 5, 6])
        previous = rng.randrange(quantity) if delay and rng.random() < 0.42 else 0
        remaining = quantity - previous
        returning = remaining if rng.random() < 0.43 else rng.randint(1, remaining)
        subtotal = quantity * rng.choice(prices[category])
        discount = rng.choice([0, 0, 0, 5, 10, 15, 20, 25])
        items = subtotal - (subtotal * discount + 50) // 100
        credit = rng.choice([0, 0, 0, 0, items, items // 2, items // 3,
                             min(items, rng.choice([500, 1000, 2500]))])
        request = {
            "purchased": purchase.isoformat(),
            "delivered": delivery.isoformat(),
            "requested": (delivery + timedelta(days=delay)).isoformat(),
            "category": category,
            "reason": reason,
            "condition": condition,
            "final_sale": rng.random() < 0.13,
            "member": rng.random() < 0.37,
            "gift": rng.random() < 0.15,
            "route": rng.choice(["mail", "mail", "counter"]),
            "quantity": quantity,
            "already_returned": previous,
            "returning": returning,
            "items_cents": items,
            "credit_cents": credit,
            "delivery_cents": rng.choice([0, 0, 0, 395, 595, 799, 1195]),
        }
        if request not in requests:
            requests.append(request)
    rng.shuffle(requests)
    return requests
