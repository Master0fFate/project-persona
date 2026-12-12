"""Synthetic account snapshots, including meter changes and short bills."""
import json
from random import Random


def cases():
    rng = Random(82605)

    def account():
        days = rng.choice([7, 15, 28, 29, 30, 30, 30, 31, 31, 45])
        residents = rng.choice([0, 1, 1, 2, 2, 3, 4, 5, 6, 7, 8])
        normal = rng.choice([None, 0, 60, 90, 120, 150, 210, rng.randint(1, 320)])
        medical = rng.randrange(5) == 0
        # Mix typical consumption with values around the tariff bands.
        daily = 3 + max(0, min(6, residents) - 2) + 2 * medical
        band = (daily + rng.choice([0, 4])) * days
        volume = rng.choice([
            0, 1, band + rng.randint(-1, 1), rng.randint(0, 300),
            rng.randint(10, 500), rng.randint(150, 900),
            days * rng.choice([2, 4, 6, 8, 10, 12]),
        ])
        estimated = rng.choice([0, 0, 0, rng.randint(1, 220), 90, 180])
        prior = rng.choice([rng.randint(0, 99999), rng.randint(0, 99999),
                            rng.randint(99500, 99999), 0])
        removed = None
        current = (prior + volume) % 100000
        kind = rng.randrange(10)
        if kind < 2:
            current = None
        elif kind < 4:
            old_use = rng.randint(0, volume)
            removed = (prior + old_use) % 100000
            current = volume - old_use

        balance = rng.choice([
            0, 0, -rng.randint(1, 8000), rng.randint(1, 20000),
            rng.choice([499, 500, 501, 1650, 1699, 13333, 13500]),
        ])
        overdue = rng.choice([0, 7, 13, 14, 15, 21, 60]) if balance > 0 else 0
        return {
            "days": days, "residents": residents, "normal": normal,
            "previous": prior, "current": current, "removed_at": removed,
            "estimated": estimated, "medical": medical,
            "repaired": rng.randrange(4) == 0, "large": rng.randrange(5) == 0,
            "assisted": rng.randrange(3) == 0, "septic": rng.randrange(5) == 0,
            "summer": rng.choice([True, False]),
            "winter_daily": rng.choice([None, 0, 1, 2, 3, 5, 8]),
            "drought": rng.randrange(3) == 0,
            "balance": balance, "overdue": overdue,
            "plan": balance > 0 and rng.randrange(4) == 0,
        }

    pool = {}
    while len(pool) < 1800:
        row = account()
        pool[json.dumps(row, sort_keys=True)] = row
    rows = list(pool.values())
    rng.shuffle(rows)
    return rows
