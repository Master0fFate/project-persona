"""Simulate one queue with discrete time, bounded retries and a hard job lifetime."""


def _close(job, state, now):
    job["state"] = state
    job["end"] = now


def _new_job(event, now, order):
    return {
        "state": "queued",
        "priority": event["priority"],
        "deadline": now + event["ttl"],
        "runs": event["runs"],
        "order": order,
        "ready": now,
        "attempts": 0,
        "start": None,
        "end": None,
    }


def _advance(jobs, now, retry_delay):
    # A worker result at the deadline is still valid.
    for job in jobs.values():
        if job["state"] == "running" and job["finish"] == now:
            success = job["runs"][job["attempts"] - 1][1]
            if success:
                _close(job, "done", now)
            elif job["attempts"] == len(job["runs"]):
                _close(job, "failed", now)
            else:
                delay = retry_delay * 2 ** (job["attempts"] - 1)
                job["ready"] = now + delay
                job["state"] = "delayed"

        if job["end"] is None and now >= job["deadline"]:
            _close(job, "expired", now)
        elif job["state"] == "delayed" and job["ready"] <= now:
            job["state"] = "queued"


def _dispatch(jobs, now, workers):
    # Reducing the worker count never interrupts an attempt.
    busy = sum(job["state"] == "running" for job in jobs.values())
    slots = max(0, workers - busy)

    def rank(job):
        bonus = (now - job["ready"]) // 3
        return (-(job["priority"] + bonus), job["ready"], job["order"])

    waiting = [job for job in jobs.values() if job["state"] == "queued"]
    for job in sorted(waiting, key=rank)[:slots]:
        duration = job["runs"][job["attempts"]][0]
        job["attempts"] += 1
        job["start"] = now
        job["finish"] = now + duration
        job["state"] = "running"


def evaluate(case):
    """Return a status snapshot after the last tick, including rejected requests."""
    workers = case["workers"]
    jobs = {}
    schedule = {}
    for event in case["events"]:
        schedule.setdefault(event["at"], []).append(event)

    for now in range(case["until"] + 1):
        _advance(jobs, now, case["retry_delay"])
        batch = schedule.get(now, ())

        # Control commands precede new submissions in the same tick.
        for event in batch:
            if event["op"] == "resize":
                workers = event["workers"]
            elif event["op"] == "cancel":
                job = jobs.get(event["id"])
                if job is not None and job["end"] is None:
                    _close(job, "cancelled", now)

        for event in batch:
            if event["op"] != "submit":
                continue
            key = event["id"]
            if key in jobs:
                continue
            active = sum(job["end"] is None for job in jobs.values())
            job = _new_job(event, now, len(jobs))
            if active >= case["capacity"]:
                _close(job, "rejected", now)
            jobs[key] = job

        _dispatch(jobs, now, workers)

    fields = ("state", "attempts", "start", "end")
    return {key: {name: job[name] for name in fields} for key, job in jobs.items()}
