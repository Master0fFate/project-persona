"""Generate repeatable passenger itineraries for the Harbour network."""

from random import Random


def _leg(rng, origin, start):
    modes = ["bus"] * 5 + ["rail"] * 3
    if origin <= 3:
        modes.extend(["tram"] * 2)
    if origin in (1, 2, 4):
        modes.append("airport")

    mode = rng.choice(modes)
    if mode == "airport":
        destination = rng.choice((1, 2)) if origin == 4 else 4
        duration = 25 if min(origin, destination) == 2 else 35
    elif mode == "rail":
        destination = rng.choice([zone for zone in range(1, 5) if zone != origin])
        duration = 10 * abs(origin - destination) + rng.choice((5, 10, 15))
    else:
        outer = 3 if mode == "tram" else 4
        step = rng.choice((-1, 0, 0, 1))
        destination = min(outer, max(1, origin + step))
        duration = rng.choice((10, 15, 20, 25, 30, 35))

    return {"mode": mode, "start": start, "end": start + duration,
            "origin": origin, "destination": destination}


def _day(rng):
    rider = rng.choices(["adult", "student", "senior", "child"], [49, 21, 17, 13])[0]
    day = rng.choice(["weekday"] * 5 + ["weekend"] * 2)
    start = rng.choice([rng.randrange(330, 600, 5), rng.randrange(360, 1170, 5)])
    origin = rng.choice((1, 1, 2, 2, 3, 4))
    trips = []
    outings = rng.choices([1, 2, 3, 4, 5, 6], [18, 38, 17, 14, 8, 5])[0]
    for _ in range(outings):
        legs = rng.choices([1, 2, 3, 4], [46, 34, 15, 5])[0]
        for _ in range(legs):
            if start > 1390:
                break
            leg = _leg(rng, origin, start)
            trips.append(leg)
            origin = leg["destination"]
            start = leg["end"] + rng.randrange(5, 40, 5)
        start = trips[-1]["end"] + rng.choice((45, 60, 75, 90, 120, 180, 240, 360))
    return {"day": day, "rider": rider, "trips": trips}


def cases():
    """Return a fresh list of distinct days in a reproducible order."""
    rng = Random(458792)
    days = [_day(rng) for _ in range(900)]
    unique = list({repr(day): day for day in days}.values())
    rng.shuffle(unique)
    return unique
