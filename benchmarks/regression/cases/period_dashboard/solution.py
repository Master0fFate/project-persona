def sales_dashboard(entries, month):
    """Compare sales by store for a calendar month and the preceding month.

    Inputs are valid. month is a string in YYYY-MM format, year 0002 to 9999.
    entries is a list of objects with exactly these keys:
      "date"    valid calendar date YYYY-MM-DD, year 0001 to 9999
      "store"   nonempty string, case sensitive
      "status"  "paid", "refunded", or "pending"
      "amount"  nonnegative decimal string with one to nine integer digits,
                a decimal point and exactly two fractional digits, in dollars
    Ignore pending entries and dates outside the two months. Count all other
    entries independently, including identical copies. Each paid entry adds
    its amount to the net sales for its store and month. Each refunded entry
    subtracts its amount in the month of the refund. Zero amounts count.

    Return one object per store with at least one counted entry in either
    month. Return the objects as a list sorted by decreasing current net
    sales, breaking ties by ascending store name in Python string order.
    Use exactly these fields. All monetary values are integer cents.
      "store"          store name
      "current"        net sales for month, default 0
      "previous"       net sales for the preceding month, default 0
      "change"         current minus previous
      "paid_count"     number of paid entries in month, default 0
      "mean_paid"      mean amount of paid entries in month, excluding all
                       refunds, rounded to the nearest cent with half cents
                       rounded up. Use None when paid_count is 0.
    An empty result is []. Do not change the inputs.
    """
    year, number = map(int, month.split("-"))
    previous = f"{year - 1:04d}-12" if number == 1 else f"{year:04d}-{number - 1:02d}"
    totals = {}
    for entry in entries:
        period = entry["date"][:7]
        status = entry["status"]
        if period not in (month, previous) or status == "pending":
            continue
        store = entry["store"]
        row = totals.setdefault(store, {
            "store": store, "current": 0, "previous": 0,
            "paid_count": 0, "gross": 0,
        })
        cents = int(entry["amount"].replace(".", ""))
        field = "current" if period == month else "previous"
        row[field] += cents if status == "paid" else -cents
        if period == month and status == "paid":
            row["paid_count"] += 1
            row["gross"] += cents
    for row in totals.values():
        count = row["paid_count"]
        gross = row.pop("gross")
        row["change"] = row["current"] - row["previous"]
        row["mean_paid"] = (2 * gross + count) // (2 * count) if count else None
    return sorted(totals.values(), key=lambda row: (-row["current"], row["store"]))
