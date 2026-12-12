"""Reproducible, shuffled sample of individual outbound parcels."""

from random import Random


def cases():
    rng = Random(621905)
    choose = rng.choice
    between = rng.randint

    def weighted(items, weights):
        return rng.choices(items, weights=weights, k=1)[0]

    def near(point):
        return point + choose((-1, 0, 0, 1))

    def dimensions(profile, address):
        mass, length, perimeter, _, _ = profile
        if address == "locker" and rng.random() < 0.73:
            return choose([
                [near(600), between(150, 400), between(50, 350)],
                [between(430, 580), near(400), between(40, 350)],
                [between(450, 600), between(355, 400), near(350)],
                [between(120, 600), between(85, 400), between(35, 350)],
            ])
        mode = between(0, 11)
        if mode < 4:
            return [between(100, 780), between(75, 475), between(30, 365)]
        if mode < 6:
            return list(choose([
                (220, 150, 45), (300, 200, 150), (350, 250, 150),
                (400, 300, 200), (600, 400, 300), (600, 300, 200),
                (450, 350, 250), (500, 300, 180), (800, 450, 400),
            ]))
        if mode < 8:
            return [near(choose((1000, length))), between(120, 500), between(60, 410)]
        if mode < 10:
            total = near(choose((2400, perimeter)))
            long = between(450, length // 2) * 2 + total % 2
            rest = (total - long) // 2
            return [long, rest // 2, rest - rest // 2]
        if mode == 10:
            return [between(390, 1250), between(325, 810), between(240, 680)]
        return [between(575, 1650), between(65, 160), between(50, 135)]

    profiles = {
        "cedar": (31500, 1750, 3300, 500000, 1020),
        "kite": (25000, 1500, 3000, 750000, 1080),
        "brook": (20000, 1200, 2700, 250000, 960),
    }
    shipments = []
    for _ in range(2048):
        carrier = choose(tuple(profiles))
        lane = weighted(("metro", "regional", "island", "export"), (32, 27, 18, 23))
        service = weighted(("economy", "priority", "express"), (38, 31, 31))
        address = weighted(("home", "business", "locker"), (45, 32, 23))
        account = weighted(("retail", "merchant", "volume"), (31, 36, 33))
        contents = weighted(("standard", "liquid", "battery", "chilled"), (54, 16, 16, 14))
        pickup = rng.random() < (0.32 if account == "retail" else 0.62)
        mass, _, _, insured_max, close = profiles[carrier]
        mm = dimensions(profiles[carrier], address)
        tube = contents != "chilled" and rng.random() < 0.14
        if tube and rng.random() < 0.8:
            diameter = between(65, 200)
            mm = [max(mm), diameter, diameter]
        rng.shuffle(mm)
        grams = weighted((
            between(60, 6500), between(3000, 19000), between(8000, mass + 2500),
            near(choose((500, 1000, 5000, 10000, 15000, mass))),
            near(10000 if address == "locker" else choose((15000, mass))),
        ), (31, 22, 14, 17, 16))
        cut = close - 120 * pickup - (60 if service == "express" else 30 if lane == "export" else 0)
        minute = weighted((between(0, 1439), between(480, 1170), near(cut), near(close)),
                          (15, 50, 25, 10))
        ceiling = 30000 if address == "locker" else 50000 if contents == "chilled" else insured_max
        value = weighted((
            between(100, 20000), between(15000, 95000), between(75000, insured_max),
            near(choose((7500, 10000, 15000, 30000, 50000, 100000, 150000, insured_max))),
            near(ceiling), choose((0, 999, 4999, 25000, 50000, 100000, 150000)),
        ), (29, 23, 12, 16, 10, 10))
        shipments.append({
            "carrier": carrier,
            "lane": lane,
            "service": service,
            "address": address,
            "account": account,
            "contents": contents,
            "pickup": pickup,
            "tube": tube,
            "signature": rng.random() < 0.19,
            "insured": rng.random() < (0.33 if value < 15000 else 0.68),
            "value": value,
            "grams": grams,
            "mm": mm,
            "weekday": weighted(range(7), (15, 13, 14, 17, 23, 10, 8)),
            "minute": minute,
        })
    rng.shuffle(shipments)
    return shipments
