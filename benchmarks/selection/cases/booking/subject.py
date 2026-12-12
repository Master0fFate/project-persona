"""Process one day's requests at a rehearsal studio."""

OPEN = 9 * 60
CLOSE = 23 * 60
PEAK = 18 * 60
STEP = 30
DAILY_LIMIT = {"regular": 180, "resident": 240}


def member_busy(schedule, member, start, end):
    """The member can change rooms without using a setup slot."""
    for entry in schedule:
        if entry["member"] != member:
            continue
        if start < entry["end"] and end > entry["start"]:
            return True
    return False


def room_free(schedule, room, start, end):
    """Leave enough time between sessions for the crew to reset the room."""
    gap = room["reset"]
    for entry in schedule:
        if entry["room"] != room["id"]:
            continue
        if end + gap <= entry["start"]:
            continue
        if start >= entry["end"] + gap:
            continue
        return False
    return True


def options(rooms, request):
    """Rank suitable rooms without considering their current availability."""
    needed = set(request["gear"])
    choices = []
    for room in rooms:
        if room["seats"] < request["players"]:
            continue
        if not needed.issubset(room["gear"]):
            continue
        choices.append(room)
    return sorted(choices, key=lambda room: (
        room["id"] != request["preferred"],
        room["seats"], room["rate"], room["id"]
    ))


def cost(room, tier, start, end):
    """Rates and the evening supplement are in cents per half hour."""
    base = (end - start) // STEP * room["rate"]
    evening = max(0, end - max(PEAK, start)) // STEP
    if tier == "resident":
        base = base * 90 // 100
    return base + evening * 300


def evaluate(case):
    """Return one decision per request, in processing order."""
    schedule = list(case["bookings"])
    used = {name: 0 for name in case["members"]}
    for entry in schedule:
        used[entry["member"]] += entry["end"] - entry["start"]

    queues = {}
    decisions = []
    for request in case["requests"]:
        member = request["member"]
        tier = case["members"][member]
        start = request["start"]
        duration = request["minutes"]
        end = start + duration
        if start < OPEN or end > CLOSE or duration < 60:
            decisions.append({"status": "invalid_time"})
            continue
        if used[member] + duration > DAILY_LIMIT[tier]:
            decisions.append({"status": "daily_limit"})
            continue
        if member_busy(schedule, member, start, end):
            decisions.append({"status": "member_busy"})
            continue

        candidates = options(case["rooms"], request)
        if not candidates:
            decisions.append({"status": "unsuitable"})
            continue

        for room in candidates:
            if room_free(schedule, room, start, end):
                break
        else:
            if request["wait"]:
                target = candidates[0]["id"]
                key = (target, start, end)
                queues[key] = queues.get(key, 0) + 1
                decisions.append({"status": "waiting", "room": target,
                                  "position": queues[key]})
            else:
                decisions.append({"status": "unavailable"})
            continue

        schedule.append({"member": member, "room": room["id"],
                         "start": start, "end": end})
        used[member] += duration
        decisions.append({"status": "booked", "room": room["id"],
                          "cents": cost(room, tier, start, end)})
    return decisions
