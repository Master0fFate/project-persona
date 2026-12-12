"""Independent account snapshots with billing and playback history."""
import random


def cases():
    rng = random.Random(932157)
    pick = rng.choice
    plans = ("basic", "plus", "max")
    rows = []
    for _ in range(1800):
        length = pick((28, 29, 30, 30, 31))
        months = pick((0, 0, 0, 1, 3, 6, 11, 12, 13, 24))
        trial = 0 if months else pick((0, 7, 14, length, length - 1))
        plan = pick(plans)
        finish = pick((*plans, plan))
        change = pick((0, 1, 7, 14, length // 2, length - 1, rng.randrange(length)))
        arrears = pick((0, 0, 0, 120, 599, 1099, rng.randint(1, 2000))) if months else 0
        payment = pick((0, arrears, arrears + 599, 10000, 10000, rng.randint(1, 3600)))
        requests = []
        for i in range(pick((0, 1, 2, 2, 3, 4, 5, 6, 8))):
            requests.append(dict(
                device=pick((i, i, rng.randint(0, i))), height=pick((480, 720, 1080, 2160)),
                away=rng.random() < .28, mobile=rng.random() < .32, live=rng.random() < .31,
            ))
        rows.append(dict(
            length=length, trial=trial, plan=plan, next=finish, change=change,
            months=months, guests=pick((0, 0, 1, 2)), sports=rng.random() < .45,
            offer=pick(("none", "welcome", "student", "bundle")),
            verified=rng.random() < .55, tax_bp=pick((0, 500, 725, 850, 1000, 1750)),
            credit=pick((0, 0, 100, 599, 2000, rng.randint(0, 1500))),
            arrears=arrears, late=pick((1, 2, 3, 4, 7, 30)) if arrears else 0,
            payment=payment, requests=requests,
        ))
    rng.shuffle(rows)
    return rows
