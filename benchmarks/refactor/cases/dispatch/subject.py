"""Assign a single same-day repair request to a refrigeration technician."""

WINDOWS = {"day": (480, 1020), "late": (900, 1320), "anytime": (360, 1440)}
TARGET = {"routine": 180, "priority": 90, "outage": 45}
CREW = {
    "maya": {
        "jobs": ("inspection", "seal", "pump"),
        "lift": True, "stock": 2, "shift": (360, 1020), "time_pct": 100,
        "route": {"market": 15, "river": 24, "park": 32, "airport": 50},
    },
    "joel": {
        "jobs": ("inspection", "seal", "pump"),
        "lift": True, "stock": 4, "shift": (480, 1200), "time_pct": 90,
        "route": {"market": 30, "river": 18, "park": 25, "airport": 37},
    },
    "nina": {
        "jobs": ("inspection", "seal", "controls"),
        "lift": False, "stock": 1, "shift": (660, 1320), "time_pct": 110,
        "route": {"market": 25, "river": 33, "park": 17, "airport": 21},
    },
}


def _travel(case, tech, depart):
    base = tech["route"][case["zone"]]
    travel = (base * case["traffic_pct"] + 99) // 100
    if 420 <= depart < 540 or 960 <= depart < 1080:
        if case["zone"] != "park":
            travel += 12
    return travel


def _duration(case, tech):
    scaled = case["work_minutes"] * tech["time_pct"]
    duration = ((scaled + 499) // 500) * 5
    if case["overhead"]:
        duration += 15
    return duration


def _rank(case, priority, visit):
    start = visit["start"]
    if priority == "outage":
        score = start
    else:
        score = start + 2 * visit["overtime"] + 5 * visit["collected"]
        if case["preferred"] == visit["technician"]:
            credit = 30 if case["plan"] == "care" else 15
            score -= credit
    return visit["late"], score, visit["finish"], visit["technician"]


def evaluate(case):
    """Return a fresh assignment or the last failed eligibility stage."""
    priority = case["urgency"]
    if priority == "routine" and case["plan"] == "care":
        priority = "priority"

    opens, closes = WINDOWS[case["window"]]
    due = max(case["received"], opens) + TARGET[priority]
    result = {"priority": priority, "due": due}
    if priority == "outage":
        extension = 45
    elif priority == "priority" and case["plan"] == "care":
        extension = 15
    else:
        extension = 0

    candidates = []
    stage = 0
    for name, tech in CREW.items():
        if case["job"] not in tech["jobs"]:
            continue
        if case["overhead"] and not tech["lift"]:
            continue
        stage = max(stage, 1)

        collected = max(0, case["packs"] - tech["stock"])
        if collected > case["reserve"]:
            continue
        stage = max(stage, 2)

        shift_start, shift_end = tech["shift"]
        ready = case[name + "_ready"]
        depart = max(case["received"], shift_start, ready)
        if collected:
            depart += 8 + 4 * collected

        travel = _travel(case, tech, depart)
        start = max(opens, depart + travel)
        finish = start + _duration(case, tech)
        if finish > closes:
            continue
        stage = max(stage, 3)

        overtime = max(0, finish - shift_end)
        if overtime > extension:
            continue

        late = max(0, start - due)
        visit = {
            "technician": name,
            "depart": depart,
            "travel": travel,
            "collected": collected,
            "start": start,
            "finish": finish,
            "overtime": overtime,
            "late": late,
        }
        candidates.append(visit)

    if not candidates:
        result["status"] = "unassigned"
        result["reason"] = ("equipment", "stock", "window", "shift")[stage]
        return result

    best = min(candidates, key=lambda visit: _rank(case, priority, visit))
    result.update(best)
    result["status"] = "late" if best["late"] else "on_time"
    return result
