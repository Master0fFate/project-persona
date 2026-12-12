# Outbound parcel desk

A desk agent wants to know if a carrier will take one parcel and how much the service will cost. Each call to `subject.evaluate(case)` takes one complete shipment. It returns a JSON object and leaves the input unchanged. The carrier names and rates are fictional.

## Shipment

Use all fields. Strings are case sensitive. Numeric fields are integers. All money is in cents.

| Field | Allowed values |
| --- | --- |
| `carrier` | `cedar`, `kite`, `brook` |
| `lane` | `metro`, `regional`, `island`, `export` |
| `service` | `economy`, `priority`, `express` |
| `address` | `home`, `business`, `locker` |
| `account` | `retail`, `merchant`, `volume` |
| `contents` | `standard`, `liquid`, `battery`, `chilled` |
| `pickup` | Boolean. True requests collection from the sender. False means depot drop-off. |
| `tube` | Boolean. True means a tube in place of a box. |
| `signature` | Boolean. True requests a signature at delivery. |
| `insured` | Boolean. True requests additional cover up to the declared value. |
| `value` | Declared value from 0 to 2000000 |
| `grams` | Packed mass from 1 to 100000 |
| `mm` | Three outside dimensions in any order. Each is from 1 to 3000 mm. For a tube use its enclosing box. |
| `weekday` | Day the parcel is ready, from Monday (0) to Sunday (6) |
| `minute` | Local time the parcel is ready, in minutes after midnight from 0 to 1439 |

All combinations are valid requests. A valid request can result in a refusal.

## Result

- `eligible` indicates acceptance. The ordered `reasons` list contains each reason for refusal. An empty list means the carrier accepts the parcel.
- `dimensional_grams` gives the mass derived from the packed volume. `billed_grams` gives the mass used for the price.
- `manual` indicates special handling. `signature` gives the final signature requirement. `coverage` gives the amount covered.
- `timing.cutoff` is the first minute too late for same-day dispatch on a working day. `dispatch_in` and `delivery_in` count calendar days from the ready date. Zero means today. `saturday` indicates Saturday delivery.
- `fees` lists signed amounts. Credits reduce the price. `total` is the sum.

A refusal still includes the full cost and schedule for comparison. These estimates do not authorize a booking. `pool.cases()` supplies independent examples.
