# Harbour fares

Call `subject.evaluate(case)` with one passenger's complete service day. All amounts are integer cents. Times are integer minutes after midnight. The caller supplies valid inputs.

## Input

- `day` is `weekday` or `weekend`. The same day type applies to all trips.
- `rider` is `adult`, `student`, `senior` or `child`.
- `trips` lists the legs in time order. Each leg has a `mode`, a `start`, an `end`, an `origin` zone and a `destination` zone. The mode is `bus`, `tram`, `rail` or `airport`.
- Zones are numbered 1 to 4. Each leg starts in the zone where the last leg ended. The legs do not overlap. Start and end are between 0 and 1439 inclusive. Each ride lasts at least one minute.

## Approved rules

A new leg belongs to the current journey if it starts within 90 minutes of the first boarding and within 30 minutes of the last arrival. Both limits are inclusive. Otherwise, start a new journey.

Use the first boarding to set the peak status for the whole journey. Weekday peak times run from 07:00 to before 09:30 and from 16:00 to before 18:30. All weekend journeys are off peak.

Use the highest base fare in the journey. A bus costs 215, a tram costs 245, and either rail service costs 285. Count all zones from the lowest zone visited to the highest, including zones passed through. Add 65 for each zone after the first. Add 55 once if a peak journey includes rail or airport service.

Apply the passenger's percentage to this fare. Round the result up to the nearest multiple of 5. An exact multiple stays unchanged.

| Rider | Peak share | Off-peak share | Daily cap |
| --- | ---: | ---: | ---: |
| Adult | 100% | 100% | 1120 |
| Student | 75% | 75% | 850 |
| Senior | 75% | 40% | 730 |
| Child | 50% | 50% | 560 |

On weekends, use the lower of the rider's cap and 800. Charge each journey in order up to the remaining cap. Each airport boarding also costs 325. This supplement always applies in full. It does not count toward the cap.

## Receipt

Return a dictionary with three fields.

- `journeys` lists the receipts in order. Each has the number of `legs`, the count of `zones`, the `fare` after the cap, and the total `supplement` for that journey. Include journeys with a zero fare.
- `total` is the sum of all fares and supplements charged.
- `cap_saving` is the amount the cap removed from the rounded fares.

An empty trip list produces no receipts and both totals are zero.
