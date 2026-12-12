# Rail ticket changes and refunds

Select ten distinct zero-based indices from `pool.cases()` to test the full return
value of `subject.evaluate(case)`. The approved reference quotes one request for
the whole booking. All inputs are valid. All amounts are integer cents.

## Booking fields

- `action` is `refund` or `change`. The `ticket` is `saver`, `standard` or `flex`.
  The `seller` is `web`, `desk` or `agency`.
- `minutes` is the signed time until scheduled departure. Zero means departure now.
  `since_issue` is the elapsed time since purchase. Both times are in minutes.
  `changes` counts previous changes. `scanned` means the booking was used.
- `cancelled` reports a train cancellation. `delay` is the announced delay in minutes.
- `ages` lists passenger ages in years. Each booking includes someone aged 16 or older.
  `price` is the full fare for one person. Ages 0–4 travel free without a seat.
  Ages 5–15 pay 50%, ages 16–64 pay 100%, and ages 65 and over pay 75%.
  Round each passenger fare down. `seat_price` applies to each paying passenger.
  `voucher` is the fare paid by voucher. The card paid the rest and all seat fees.
- Changes also include `replacement_price` and `replacement_minutes`. These give
  the new full fare and the time until the replacement train leaves.

## Decision order

A refusal returns only `status`. Apply these checks in order.

1. Refuse scanned bookings as `used`. Refuse a change if the new train leaves in
   less than 10 minutes (`boarding`).
2. A cancellation or a delay of at least 60 minutes counts as a disruption.
   Allow the request through 2,880 minutes after departure. Later requests are
   `expired`. Skip all remaining eligibility checks for disruptions.
3. Refer agency sales to the agent (`contact_agent`).
4. Allow an unchanged booking in the first 30 minutes after purchase if at least
   60 minutes remain before departure. This is the grace period.
5. For a change, require at least 15 minutes before departure (`change_closed`).
   Then require fewer than two previous changes (`change_limit`).
6. For a refund, refuse saver tickets (`restricted`). Require at least 120 minutes
   before departure for standard tickets (`refund_closed`). Flex tickets expire
   more than 30 minutes after departure (`expired`).

## Settlement

Success returns the action as `status`, with `card_return`, `voucher_return`,
`collect` and one action-specific field. Disruption and grace protect both actions.

**Refund.** Return the fare less `deduction`. Protected refunds have no deduction.
For a standard ticket, deduct 20% per paying passenger, rounded down, with a
minimum of 200 cents and a maximum of that passenger's fare. For flex, deduct
10% of the total fare at or after departure, rounded down. Otherwise deduct zero.
Restore voucher funds first, up to the original voucher amount. Return the rest
to the card. Also refund seats to the card for protected requests or when at
least 1,440 minutes remain. Collect zero.

**Change.** Transfer the seats. Price the new train for the same passengers.
Collect any increase unless disruption applies and the departures are at most
1,440 minutes apart. On a price decrease, protected and flex bookings restore
voucher funds first and return the rest to the card. Other standard bookings
return the entire decrease as a voucher. Other saver bookings forfeit it.

Add `change_fee` to the amount to collect. Do not offset it against returns.
The fee is zero for protected or flex bookings and for the first standard change
at least 1,440 minutes in advance. Otherwise charge 500 cents per paying saver
passenger or 250 per paying standard passenger. Add 100 per paying passenger
when less than 60 minutes remain. Cap the booking fee at 1,500 cents, then add
125 cents for desk sales.
