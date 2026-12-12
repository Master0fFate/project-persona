"""Reproducible sample of single-item rental returns."""
from random import Random


def cases():
    rng = Random(740923)
    choose, rand = rng.choice, rng.randint
    result = []
    for _ in range(2240):
        tool, day, excess = choose([
            ("drill", 4200, 9500), ("sander", 7600, 16500),
            ("pump", 10800, 28500), ("lift", 28600, 95000),
        ])
        plan, grace, window = choose([
            ("retail", 15, 0), ("retail", 15, 0), ("trade", 30, 60),
            ("club", 45, 120), ("fleet", 60, 240),
        ])
        current = plan == "retail" or rand(1, 10) != 1
        if not current:
            grace, window = 15, 0
        drop = choose(["counter"] * 5 + ["locker"] * 3 + ["transfer"] * 2)
        queue = 0 if drop == "locker" else choose([0, 0, 0, 5, 15, 30, rand(1, 120), 89, 90, 91])
        scan_ok = drop != "locker" or rand(1, 6) != 1
        closure = choose([0] * 8 + [60, 119, 120, 121, 720, 721, 960, rand(20, 800)])
        if rand(1, 2) == 1:
            closure = 0
        booked = choose([4, 4, 5, 8, 12, 24, 24, 24, 25, 28, 48, 72, 96, 120,
                         144, 167, 168, 168, 169, 172, 240, 336, 671, 672, 673,
                         rand(4, 72), rand(48, 840)])
        extra = choose([0] * 12 + [1, 2, 4, 8, 12, 23, 24, 24, 25, 48, 72, 168])
        signed = choose([-120, -30, -1, 0, 1, window - 1, window, window + 1,
                         rand(-200, 300)]) if extra else 0
        confirmed = bool(extra and rand(1, 3) != 1)
        blocked = bool(extra and rand(1, 6) == 1)
        scheduled = (booked + choose([extra, extra, 0])) * 60
        offset = choose([
            -rand(0, scheduled - 1), -1440, -361, -360, -359, -60, -1, 0, 0, 1,
            15, 20, 30, 45, 60, 61, 120, 241, 300, 1440, 1441, 2880, 3600,
            rand(1, 180), rand(1, 720), rand(1, 6000),
            grace + choose([-1, 0, 1, 15, 16, 59, 60, 61, 1440, 1441]),
            grace + closure + choose([-1, 0, 1, 30, 60, 61, 120]),
        ])
        returned = max(30, scheduled + offset, booked * 60 + signed + 1 if extra else 1)
        elapsed = returned + min(90, queue)
        cause = choose(["none"] * 9 + ["mechanical"] * 4 + ["misuse"] * 3)
        outage, estimate = 0, 0
        if cause == "mechanical":
            outage = min(returned, choose([15, 59, 60, 61, 120, 180, 181, 240, 720,
                                          booked * 30 + choose([-1, 0, 1]),
                                          returned // 2, rand(1, returned)]))
        if cause == "misuse":
            estimate = choose([1000, excess // 2, excess - 1, excess, excess + 1,
                               2 * excess, 3 * excess, rand(100, 4 * excess)])
        condition = choose(["clear"] * 6 + ["dust"] * 3 + ["mud"] * 3 + ["spill"])
        weeks, rest = divmod(booked, 168)
        cost = day * (5 * weeks + min(5, (rest + 23) // 24))
        prepaid = choose([0, 0, cost // 2, cost, cost, cost, cost + day, cost * 9 // 10])
        deposit = choose([0, excess // 2, excess, excess, excess * 2, excess * 3, rand(500, excess)])
        result.append(dict(
            tool=tool, plan=plan, current=current, booked_hours=booked, elapsed=elapsed,
            drop=drop, queue=queue, scan_ok=scan_ok, closure=closure, extra_hours=extra,
            request_delta=signed, confirmed=confirmed, blocked=blocked,
            flex=bool(rand(0, 1)), cause=cause, outage=outage, estimate=estimate,
            verified=cause != "none" and rand(1, 4) != 1,
            replacement=cause == "mechanical" and rand(1, 3) == 1,
            condition=condition, wash_pass=rand(1, 3) == 1, waiver=bool(rand(0, 1)),
            inspected=rand(1, 3 if drop != "locker" else 2) != 1,
            tax_exempt=plan in ("trade", "fleet") and rand(1, 4) == 1,
            prepaid=prepaid, deposit=deposit,
        ))
    rng.shuffle(result)
    return result
