# Same-day refrigeration service

Write regression tests for `subject.evaluate(case)`. The function receives one service request. It returns a new dictionary. Each call starts with the same crew and stock. Use only valid requests. All input combinations are valid.

## Input

The input is a flat JSON object. Include all 15 fields. The file `domain.json` lists the exact values and inclusive integer limits. All times are whole minutes after local midnight. Durations are whole minutes.

| Field | Meaning |
| --- | --- |
| `zone` | Customer location |
| `job` | Type of work |
| `urgency` | Requested priority |
| `plan` | Customer service plan |
| `received` | Time the request arrived |
| `window` | Site access period |
| `packs` | Number of parts packs needed for the job |
| `reserve` | Extra packs available at the depot |
| `work_minutes` | Nominal time to do the work |
| `maya_ready`, `joel_ready`, `nina_ready` | First time each technician is free at the depot |
| `traffic_pct` | Travel time as a percentage of the base time |
| `preferred` | Preferred technician or `none` |
| `overhead` | True if the job needs a lift |

## Priority and access

The care plan raises routine requests to priority. All other requests keep their urgency. Use the resulting priority for all decisions.

| Window | Opens | Closes |
| --- | ---: | ---: |
| day | 480 | 1020 |
| late | 900 | 1320 |
| anytime | 360 | 1440 |

The response period starts at the later of receipt and opening. Add 180 minutes for routine work, 90 for priority work, or 45 for an outage. This gives the target start time, `due`. Keep this target even if it is after closing.

## Crew

All technicians can do inspections and seal work. Each technician can also do the job in the second column.

| Technician | Other job | Lift | Packs in van | Shift | Work time |
| --- | --- | --- | ---: | --- | ---: |
| maya | pump | yes | 2 | 360–1020 | 100% |
| joel | pump | yes | 4 | 480–1200 | 90% |
| nina | controls | no | 1 | 660–1320 | 110% |

Base travel times are in minutes.

| Technician | market | river | park | airport |
| --- | ---: | ---: | ---: | ---: |
| maya | 15 | 24 | 32 | 50 |
| joel | 30 | 18 | 25 | 37 |
| nina | 25 | 33 | 17 | 21 |

## Check each technician

1. Check the job type and lift requirement.
2. Use packs from the van first. Collect any shortfall from the depot. Reject the technician if the reserve cannot cover the shortfall. Assess each technician with the full reserve.
3. Start preparation at the latest of receipt, shift start, and the time the technician is free. If the technician collects packs, add 8 minutes plus 4 minutes per pack collected. Depart immediately after preparation.
4. Multiply the base travel time by the traffic percentage. Round up to a whole minute. Add 12 minutes for departures from 420 through 539 or from 960 through 1079. The park route has no peak delay.
5. Start work on arrival or at opening, whichever is later. Multiply the nominal work time by the crew member's work percentage. Round up to a multiple of 5 minutes. Add 15 minutes for overhead work. Work must finish by closing.
6. Count all minutes from the shift end to a later finish as overtime. Allow up to 45 minutes for outages. Allow up to 15 minutes for priority work on the care plan. All other work must finish by shift end.

## Choose a visit

Count each minute that work starts after `due` as one minute late. Choose the visit with the fewest late minutes. Break ties in this order.

1. Choose the lowest score. For an outage, use the start time alone. For other work, add twice the overtime and 5 minutes per pack collected to the start time. Then subtract 30 minutes for the preferred technician on a care plan or 15 on a standard plan.
2. Choose the earliest finish.
3. Choose the technician whose name comes first in alphabetical order.

## Output

Every result includes `priority`, `due`, and `status`.

An assigned visit has status `on_time` or `late`. It includes `technician`, `depart`, `travel`, `collected`, `start`, `finish`, `overtime`, and `late`. Travel includes the peak delay and excludes waiting at the site. The collected pack count, overtime, and late minutes each have a minimum of zero.

If no visit qualifies, return status `unassigned` and add only `reason` to the three common fields. Apply the checks to the crew in order. Report the first check that leaves no candidates.

| Reason | Check |
| --- | --- |
| equipment | Job type and lift availability |
| stock | Enough packs in the van and depot |
| window | Finish by site closing |
| shift | Finish within allowed overtime |
