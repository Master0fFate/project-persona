"""Return authorization for one order of identical items. All amounts are cents."""

from datetime import date, timedelta


def _deadline(case, problem):
    """Compute the last date on which the customer can request a return."""
    received = date.fromisoformat(case["delivered"])
    if problem:
        return received + timedelta(days=90)

    days = 14 if case["category"] == "electronics" else 30
    if case["member"]:
        days += 15
    end = received + timedelta(days=days)

    purchased = date.fromisoformat(case["purchased"])
    if (11, 1) <= (purchased.month, purchased.day) <= (12, 24):
        end = max(end, date(purchased.year + 1, 1, 15))
    return end


def _refusal(case, problem):
    """Return one reason code, in customer service priority order."""
    if not problem:
        if case["final_sale"]:
            return "final_sale"
        if case["category"] == "hygiene" and case["condition"] != "sealed":
            return "seal_broken"
        if case["condition"] == "used":
            return "used"
    if date.fromisoformat(case["requested"]) > _deadline(case, problem):
        return "too_late"
    return None


def _share(total, case):
    """Allocate cents in return order, with no loss across partial returns."""
    count = case["quantity"]
    first = case["already_returned"]
    after = first + case["returning"]
    return total * after // count - total * first // count


def _fees(case, value):
    """Calculate deductions for a voluntary return, up to the item value."""
    restock = 0
    if case["category"] == "electronics" and case["condition"] == "opened":
        restock = (value * 15 + 50) // 100
    label = 0
    if case["route"] == "mail" and not case["member"]:
        label = min(595, value - restock)
    return restock, label


def _stock_action(case):
    if case["reason"] == "defect":
        return "quarantine"
    if case["reason"] == "wrong_item":
        return "inspect"
    if case["condition"] == "opened":
        return "open_box"
    return "reshelve"


def evaluate(case):
    """Decide the request and quote the payment split and stock action."""
    problem = case["reason"] in ("wrong_item", "defect")
    refusal = _refusal(case, problem)
    if refusal:
        return {"decision": "deny", "reason": refusal}

    value = _share(case["items_cents"], case)
    outstanding = case["quantity"] - case["already_returned"]
    complete = case["returning"] == outstanding

    restock = label = freight = 0
    if problem:
        if complete:
            freight = case["delivery_cents"]
    else:
        restock, label = _fees(case, value)

    net = value - restock - label + freight
    if case["gift"]:
        credit = net
    else:
        credit = min(net, _share(case["credit_cents"], case))

    return {
        "decision": "approve",
        "remaining": outstanding - case["returning"],
        "stock_action": _stock_action(case),
        "items": value,
        "restock_fee": restock,
        "label_fee": label,
        "delivery": freight,
        "store_credit": credit,
        "card": net - credit,
    }
