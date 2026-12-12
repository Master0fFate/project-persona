def desk_coverage(shifts, desk, start, end, required):
    """Report staffing for one desk during a single day.

    shifts is a list of dicts with keys employee, desk, start and end.
    The list can be empty, unsorted or contain duplicates. All employee and
    desk names are nonempty strings. Compare names exactly, including case.
    All intervals (shifts and the report window) use integer hours with
    0 <= start < end <= 24. required is a positive integer giving the minimum
    staff needed per hour. All inputs are valid. Leave them unchanged.

    For each hour h from start through end - 1, count distinct employees with
    a shift at the requested desk covering h. A shift covers h if its start
    is at or before h and its end is after h. Overlapping records for the
    same employee at this desk count once per hour. Ignore other desks and
    hours outside the report window.

    Return a dict with exactly three keys.
    - minimum is the lowest employee count in the window, including zeros.
    - missing_hours is the sum of positive staffing shortfalls across hours.
      For example, two hours short by three employees each contribute six.
      Extra staff in other hours cannot offset a shortfall.
    - gaps is a chronological list of [start, end] pairs, one per maximal
      run of consecutive hours with fewer than required employees. The end
      is exclusive. Keep a run together even when its staff count changes.
      Return an empty list if there are no shortfalls.
    """
    counts = []
    missing = 0
    gaps = []
    for hour in range(start, end):
        staff = {
            shift["employee"]
            for shift in shifts
            if shift["desk"] == desk and shift["start"] <= hour < shift["end"]
        }
        count = len(staff)
        counts.append(count)
        if count < required:
            missing += required - count
            if gaps and gaps[-1][1] == hour:
                gaps[-1][1] = hour + 1
            else:
                gaps.append([hour, hour + 1])
    return {"minimum": min(counts), "missing_hours": missing, "gaps": gaps}
