# Residential water bill

Select ten distinct zero-based indices from `pool.cases()` to test the complete
return value of `subject.evaluate(case)`. The approved reference bills one
household for one period. All inputs are valid. Use integer cents and volume
units of 100 litres. Round fractions down unless specified.

## Meter and consumption

- `days` is the billing period. `residents` is the household size. `normal` is
  historical consumption for 30 days. Scale it by `days / 30` and round to the
  nearest unit, with ties up. If it is null, use two units per resident per day
  and count at least one resident.
- `previous` and `current` are the last and latest actual meter readings.
  The register rolls from 99,999 to zero. A lower reading means one rollover.
  If `removed_at` is present and non-null, use it as the old meter's last reading.
  Add the new meter's `current` reading. The new meter started at zero.
- `estimated` gives the units already billed since the last actual reading.
  If `current` is null, set `reading` to `estimated`. Bill the scaled normal use
  as `units` and add it to `estimated` to get `pending_estimate`.
  Otherwise set `reading` to `actual` and `pending_estimate` to zero.
  Subtract the prior estimate from the measured use. Bill any positive remainder
  as `units`. If negative, bill zero units and give a `reversal` of 12 cents per
  excess estimated unit. All other reversals are zero.
- `repaired` confirms a leak repair. Grant relief only on actual readings with
  positive scaled normal use and `units` of at least twice that normal use.
  Set `leak_units` to half the excess over normal, capped at 150. Otherwise use
  zero. Subtract this allowance before pricing water and sewer use.

## Charges and exemptions

- `supply` is the sum of three bands. The basic band costs 12 cents per unit.
  Its daily limit is three units plus one for each resident from the third to
  the sixth. Add two units per day for a `medical` exemption. The next four units
  per day cost 24 cents each. Further units cost 42 cents each. Apply both limits
  to the entire period by multiplying the daily quantities by `days`.
- During a `drought`, charge another nine cents per top-band unit. A medical
  exemption removes this `drought` charge.
- `sewer` costs eight cents per unit. In `summer`, cap the volume at
  `winter_daily` times `days` if this daily average is non-null.
  A `septic` household pays no sewer charge.
- `service` costs 27 cents per day for a `large` meter and 17 otherwise.
  An `assisted` household receives a `rebate` of half the service charge
  plus six cents per basic unit. Cap the total rebate at 1,000 cents.
- `balance` is the opening debt. A negative amount is a credit. The `late` fee
  applies if the debt is at least 500 cents, `overdue` exceeds 14 days and there
  is no payment `plan`. Charge 3% of the debt, with a minimum of 50 cents and a
  maximum of 400 cents.

Return the reading, volumes and each named charge or credit. Use zero for
inapplicable amounts. Add service, supply, sewer, drought and late fees to the
balance. Subtract rebate and reversal. Return the positive part as `due` and
the magnitude of any negative part as `credit`.
