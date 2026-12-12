"""A reproducible mix of store days, order sizes and delivery schedules."""
import random


def cases():
    rng = random.Random(563879)
    pick = rng.choice
    rows = []
    for _ in range(1800):
        pack = pick((2, 4, 6, 8, 10, 12))
        space = rng.randint(4, 20) * pack
        shelf = pick((0, space, rng.randrange(space + 1), rng.randrange(space + 1),
                      rng.randint(1, min(space, 25)), rng.randint(1, space)))
        lead = pick((1, 2, 3, 5, 7))
        receipts = []
        for _ in range(pick((0, 0, 1, 1, 2, 3))):
            receipts.append(dict(
                days=pick((0, 1, lead, lead + 1, rng.randint(0, 9))),
                units=rng.randint(1, 30),
                state=pick(("firm", "firm", "firm", "held", "tentative")),
            ))
        orders = []
        for _ in range(pick((0, 1, 1, 2, 2, 3, 3, 4, 5))):
            channel = pick(("pickup", "web", "web", "trade"))
            units = (pack * rng.randint(1, 4) if channel == "trade" else
                     pick((1, 2, 6, 12, 13, rng.randint(1, 18), rng.randint(1, 25))))
            orders.append(dict(
                units=units, channel=channel, split=rng.random() < .6,
                due=pick((-2, -1, 0, 0, 0, 0, 1, 2)), rush=rng.random() < .3,
            ))
        rows.append(dict(
            shelf=shelf, damaged=pick((0, 0, rng.randint(0, min(shelf, 12)))),
            space=space, pack=pack, lead=lead, review=pick((1, 2, 3, 7, 14)),
            daily=rng.randint(0, 10), buffer=pick((0, 1, 5, pack, rng.randint(0, 15))),
            min_packs=pick((1, 1, 2, 3, 5)), promo=rng.random() < .25,
            retiring=rng.random() < .08, express=rng.random() < .55,
            remote=rng.random() < .22, closed=rng.random() < .12,
            capacity=pick((0, 12, 24, 60, rng.randint(1, 35), rng.randint(1, 25))),
            orders=orders, receipts=receipts,
        ))
    rng.shuffle(rows)
    return rows
