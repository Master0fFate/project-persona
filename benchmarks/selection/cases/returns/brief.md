# Return authorization

Call `subject.evaluate(case)` with a valid order record. The function quotes one
return against an order of identical items. It does not update the order.
All amounts are integer cents. The order has no separate tax or service charge.

## Input

| Field | Meaning |
| --- | --- |
| `purchased`, `delivered`, `requested` | Calendar dates in YYYY-MM-DD format, in that order. The dates can be equal. |
| `category` | One of `general`, `electronics`, `hygiene`. |
| `reason` | One of `unwanted`, `wrong_item`, `defect`. |
| `condition` | One of `sealed`, `opened`, `used`. |
| `final_sale`, `member`, `gift` | Boolean values for sale restriction, membership and gift status. |
| `route` | The customer uses `mail` or a store `counter`. |
| `quantity` | Original number of items. |
| `already_returned` | Number of items previously accepted, from zero to one less than the quantity. |
| `returning` | Number of items in this request, from one to the number still held. |
| `items_cents` | Positive total for all items after discounts. |
| `credit_cents` | Part of the item total paid with store credit, from zero to the full amount. |
| `delivery_cents` | Original delivery charge, which can be zero. The customer paid this charge and the remaining item cost by card. |

## Decision

A wrong item or a defect counts as an order problem. The customer has 90 days
after delivery to report a problem. Sale restrictions and item condition do
not limit this right.

For an unwanted item, check these restrictions in sequence. A final sale gives
`final_sale`. An unsealed hygiene item gives `seal_broken`. A used item gives
`used`. Then check the time limit. Allow 14 days after delivery for electronics
and 30 days for other items. Add 15 days for members. For purchases from
November 1 through December 24, extend any earlier deadline to January 15
of the next year.

Accept requests on the deadline. A later request gives `too_late`.
A refusal returns only `decision` set to `deny` and `reason` set to the first
applicable code.

## Approved return

Set `decision` to `approve` and `remaining` to the item count after this return.
Set `stock_action` to `quarantine` for a defect or `inspect` for a wrong item.
For unwanted items, use `open_box` if opened and `reshelve` if sealed.

Calculate the following amounts. Use zero for each charge or refund that
does not apply.

- For `items`, allocate the original item total to this request. For each
  cumulative count, multiply the total by that count and divide by the original
  quantity. Round down. Subtract the allocation before this return from the
  allocation after it.
- For an unwanted return, charge a `restock_fee` of 15% of the allocated
  value for opened electronics. Round to the nearest cent, with half cents
  rounded up. Charge a single `label_fee` of 595 cents for mail from a
  nonmember. Limit this fee to the value left after the restocking charge.
- For an order problem, waive both fees. Refund the original charge in
  `delivery` only if this request accounts for all items still held.
- The net refund equals the item allocation less both fees plus the delivery
  refund. For a gift, issue the entire net refund as `store_credit`. Otherwise,
  allocate the original credit with the same calculation used for items and
  limit it to the net refund. Pay the balance to the `card`.
