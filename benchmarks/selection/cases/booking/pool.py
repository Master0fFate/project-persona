"""Generate reproducible days at three rehearsal studios."""

from random import Random


STUDIOS = (
    (
        ("Alder", 4, "amps keys", 0, 1150),
        ("Birch", 6, "amps drums", 30, 1500),
        ("Cedar", 6, "amps keys drums", 30, 1650),
        ("Loft", 10, "amps keys drums piano", 60, 2250),
    ),
    (
        ("North", 5, "keys amps drums", 30, 1575),
        ("West", 5, "amps drums", 30, 1450),
        ("East", 5, "amps drums", 30, 1450),
        ("South", 8, "keys piano", 0, 1300),
    ),
    (
        ("Stage", 10, "amps drums keys", 60, 2750),
        ("Den", 4, "keys", 0, 950),
        ("Blue", 6, "amps drums", 30, 1250),
    ),
)
NAMES = ("Ada", "Bo", "Cass", "Dev", "Eli", "Flo", "Gia", "Hal", "Ian",
         "Jo", "Kai", "Lin", "Mia", "Noor", "Ola", "Paz", "Rae", "Sam")
SETS = ("", "", "amps", "keys", "drums", "piano", "amps drums",
        "amps drums", "keys drums", "keys amps", "amps keys drums")


def studio(rng):
    rooms = [dict(id=name, seats=seats, gear=gear.split(), reset=reset, rate=rate)
             for name, seats, gear, reset, rate in rng.choice(STUDIOS)]
    rng.shuffle(rooms)
    return rooms


def initial_schedule(rng, rooms, members, popular):
    bookings = []
    for name in rng.sample(list(members), rng.randint(0, len(members) - 2)):
        room = rng.choice(rooms)
        length = rng.choice((60, 90, 120, 150, 180))
        start = rng.choice((popular, rng.randrange(540, 1381 - length, 30)))
        end = start + length
        if end > 1380:
            continue
        if any(b["room"] == room["id"] and
               end + room["reset"] > b["start"] and
               start < b["end"] + room["reset"] for b in bookings):
            continue
        bookings.append(dict(member=name, start=start, end=end, room=room["id"]))
    return bookings


def day(rng):
    rooms = studio(rng)
    members = {name: rng.choice(("regular", "regular", "resident"))
               for name in rng.sample(NAMES, rng.randint(7, 16))}
    popular = rng.choice((540, 690, 810, 1020, 1080, 1080, 1110, 1140, 1200, 1260))
    bookings = initial_schedule(rng, rooms, members, popular)
    requests = []
    for _ in range(rng.randint(5, 14)):
        start = rng.choice((popular, popular, popular + rng.choice((-60, -30, 30, 60)),
                            rng.randrange(510, 1380, 30), rng.randrange(540, 1350, 30)))
        minutes = rng.choice((30, 60, 60, 60, 90, 90, 90, 120, 120, 150, 180, 240))
        preferred = rng.choice(rooms)["id"] if rng.random() < 0.6 else None
        requests.append(dict(member=rng.choice(list(members)), start=start,
                             minutes=minutes, preferred=preferred,
                             players=rng.choice((1, 2, 3, 3, 4, 4, 5, 6, 7, 9)),
                             gear=rng.choice(SETS).split(), wait=rng.random() < 0.7))
    return dict(members=members, rooms=rooms, bookings=bookings, requests=requests)


def cases():
    rng = Random(29938)
    days = [day(rng) for _ in range(840)]
    rng.shuffle(days)
    return days
