# Store replenishment and shipment allocation

Choose ten distinct inputs from `cases()` to preserve the approved behavior of
`evaluate(case)`. Use zero-based indices. Each input describes one independent
day at one store for one item. All quantities, days and cents are integers.

## Inputs

- `shelf` includes the `damaged` units. `space` is the store's storage limit.
  `pack` is the number of units per supplier carton.
- `receipts` lists deliveries with a unit count (`units`), days until delivery
  (`days`, zero means today) and `state` (`firm`, `tentative` or `held`).
- `orders` lists requests in arrival order. Each has a `channel` (`pickup`,
  `web` or `trade`), positive `units`, a signed `due` day relative to today,
  and Boolean `rush` and `split` flags. Trade requests are in whole cartons.
- `capacity` is today's carrier limit in units. `closed` means the carrier is
  unavailable. `remote` affects delivery charges in both directions.
- `daily` is forecast demand per day. `promo` marks a promotion. `lead` and
  `review` give the supplier delay and review interval in days. `buffer` is
  reserve stock. `min_packs` is the smallest supplier order in cartons.
  `express` allows faster supply. `retiring` stops purchases.

## Result

Count usable stock, allocate due orders, then plan one supplier order.
Unfilled quantities include future requests. Forecast supply can affect
purchases before it becomes available for dispatch. The reference defines
the exact priorities, timing, rounding and fees.

Return `shipped` in original request order, `on_hand` in usable units left
after dispatch, `pending` in unfilled units and `dispatch_cents` for customer
shipments. Return `buy` in units, `service` as `regular`, `express`, `end`,
`covered` or `space`, and `supplier_cents` for supply freight. A planned
purchase does not change today's stock.
