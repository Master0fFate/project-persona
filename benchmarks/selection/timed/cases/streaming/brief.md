# Streaming account settlement and playback

Choose ten distinct inputs from `cases()` to preserve the approved behavior of
`evaluate(case)`. Use zero-based indices. Each input describes one independent
account at the end of one billing cycle. All amounts are integer cents.

## Inputs

- `length` is the number of days in the cycle. `trial` gives the number of
  free days at the start. `months` counts previous months of membership.
- `plan` is the initial subscription and `next` is the final subscription.
  Values are `basic`, `plus` and `max`. The first `change` days use the initial
  plan. A zero means the final plan applies immediately. Plans can be equal.
- `guests` counts requested guest seats. `sports` indicates enrollment in
  live sports. These selections stay on file across plan changes.
- `offer` is `none`, `welcome`, `student` or `bundle`. `verified` indicates
  student verification. `tax_bp` gives the tax rate in basis points.
- `credit` is the opening wallet amount. `arrears` is older debt, `late` its
  age in days, and `payment` the amount offered at settlement.
- `requests` is a playback queue. Each request specifies a `device` number,
  requested `height` in pixels, and Boolean flags for an off-site viewer
  (`away`), a mobile connection (`mobile`) and live sports (`live`).
  Devices can repeat. Accepted sessions stay active through the queue.

## Result

Bill the paid days, settle the invoice and determine playback access for the
closing plan. The reference defines rates, rounding, benefits and priorities.

Return `base`, `extras`, `discount`, `tax` and `total` for this cycle. Return
`credit_left` and unpaid `balance` after settlement. The account `state` is
`clear`, `grace` or `blocked`. The `streams` field gives the concurrent session
limit before playback. For each request, `playback` gives the allowed height
or a refusal reason (`billing`, `duplicate`, `sports`, `household` or
`capacity`) in request order.
