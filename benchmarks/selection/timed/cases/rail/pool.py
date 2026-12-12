"""Bookings sampled from ordinary requests and common time boundaries."""
import json
from random import Random


def cases():
    rng = Random(749521)

    def sample(low, high, edges):
        if rng.randrange(2):
            return rng.choice(edges)
        return rng.randint(low, high)

    def booking():
        left = sample(-180, 4320, [
            -2881, -2880, -2879, -31, -30, -29, -1, 0, 1, 14, 15, 16, 59, 60,
            61, 119, 120, 121, 1439, 1440, 1441,
        ])
        since = max(1 - left, sample(0, 600, [0, 15, 29, 30, 31, 60, 120]))
        changes = rng.choice([0, 0, 0, 0, 1, 1, 2]) if since >= 2 else 0
        ages = [sample(16, 90, [16, 35, 64, 65, 66])]
        for _ in range(rng.choice([0, 0, 1, 1, 2, 3, 4, 5])):
            ages.append(sample(0, 90, [0, 4, 5, 6, 15, 16, 17, 64, 65, 66]))
        rng.shuffle(ages)
        price = sample(120, 15000, [160, 200, 400, 999, 1000, 1001, 1875, 3011, 5500])
        paid = sum(price * (50 if a < 16 else 75 if a >= 65 else 100) // 100
                   for a in ages if a >= 5)
        result = {
            "action": rng.choice(["refund", "change"]),
            "seller": rng.choice(["web", "web", "web", "desk", "desk", "agency"]),
            "ticket": rng.choice(["saver", "standard", "flex"]),
            "minutes": left,
            "since_issue": since,
            "changes": changes,
            "cancelled": rng.randrange(12) == 0,
            "delay": rng.choice([0, 0, 0, 0, 0, 5, 20, 59, 60, 61, 120]),
            "scanned": left <= 15 and rng.randrange(6) == 0,
            "ages": ages,
            "price": price,
            "seat_price": rng.choice([0, 0, 100, 175, 300]),
            "voucher": rng.choice([0, 0, paid, paid // 2, rng.randint(1, paid)]),
        }
        if result["action"] == "change":
            result["replacement_price"] = rng.choice([
                price, price + 1, price - 1, price // 2, price * 2, rng.randint(80, 12000),
            ])
            offset = rng.choice([-1441, -1440, -60, 60, 1440, 1441])
            departure = max(1, left + offset)
            result["replacement_minutes"] = rng.choice([
                departure, departure, rng.randint(1, 6000), rng.randint(1, 3000),
                rng.choice([9, 10, 11]),
            ])
        return result

    pool = {}
    while len(pool) < 1800:
        row = booking()
        pool[json.dumps(row, sort_keys=True)] = row
    rows = list(pool.values())
    rng.shuffle(rows)
    return rows
