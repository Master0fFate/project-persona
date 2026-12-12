# Equipment return settlement

Call `subject.evaluate(case)` with one rental record. Each record describes one item and one return. The function returns a JSON object. Use integer cents for money. All times are integer minutes unless a field name specifies hours. The records in `pool.cases()` are valid inputs.

## Input record

| Keys | Meaning |
| --- | --- |
| `tool` | `drill`, `sander`, `pump` or `lift`. |
| `plan`, `current` | Membership at pickup and a Boolean that indicates whether it remains active. Plans are `retail`, `trade`, `club` and `fleet`. |
| `booked_hours`, `elapsed` | Original booking of at least four hours and positive time from pickup to check-in. |
| `drop`, `queue`, `scan_ok`, `closure` | Return route (`counter`, `locker` for key deposit or `transfer` to another depot), queue time included in elapsed time, valid scan flag and depot closure duration. |
| `extra_hours`, `request_delta` | Requested extension, zero if absent. Request time relative to the original due time. A negative value means an early request. |
| `confirmed`, `blocked`, `flex` | Boolean flags for staff confirmation, an inventory block and flexible booking terms. |
| `cause`, `outage`, `estimate` | Incident type (`none`, `mechanical` or `misuse`), time out of service and estimated repair price. Use zero for costs or times that do not apply. |
| `verified`, `replacement`, `inspected` | Boolean flags for confirmed incident evidence, replacement equipment and completed return inspection. |
| `condition` | Cleaning assessment of `clear`, `dust`, `mud` or `spill`. |
| `wash_pass`, `waiver`, `tax_exempt` | Boolean flags for prepaid cleaning, damage cover and an exemption certificate. |
| `prepaid`, `deposit` | Advance payment on the invoice and a separate security deposit. |

Durations, payments and estimates are nonnegative. Only the request time offset can be negative. Use JSON Booleans for all flags.

## Result

`extension` gives the decision (`none`, `accepted`, `pending` or `declined`). `due` is the final due time from pickup. `late_minutes` is the delay used for billing.

`hire` includes the reductions for `service_credit` and `discount`. `total` is the sum of `hire`, `overtime`, `change_fee`, `cleaning`, `transfer`, `repair` and `tax`.

`inspection` identifies any outstanding assessment (`clear`, `locker`, `damage` or `hazard`). The deposit splits into `deposit_used`, `deposit_held` and `deposit_released`. The invoice balance after the advance payment and applied deposit determines `collect` or `refund`. The refund excludes released deposit funds.
