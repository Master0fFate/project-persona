# Rehearsal room booking

`subject.evaluate(case)` processes one day at one studio. It returns a list of decisions in request order. Each call starts with the supplied bookings and empty waiting lists. Inputs stay unchanged.

## Input

The input is a JSON object with four fields.

| Field | Contents |
| --- | --- |
| `members` | Object that maps each member name to `regular` or `resident`. |
| `rooms` | List of rooms. Each room has a unique string `id`, seat count `seats`, equipment list `gear`, reset time `reset` in minutes, and half-hour price `rate` in cents. |
| `bookings` | List of confirmed sessions. Each has a `member`, room ID `room`, `start`, and `end`. |
| `requests` | List of requests. Each has a `member`, `start`, duration `minutes`, group size `players`, required equipment list `gear`, `preferred` room ID or null, and a Boolean `wait` flag. |

Times are integer minutes after midnight. Times and durations use 30-minute steps. Durations and group sizes are positive. All references are valid. Confirmed sessions comply with the booking rules. A request can be outside studio hours or shorter than the minimum session.

## Decisions

Each decision has a `status` field. Apply the following checks in order. Return the first applicable status for that request and proceed to the next request.

1. Return `invalid_time` if the request starts before 09:00, ends after 23:00, or lasts less than 60 minutes.
2. Return `daily_limit` if the request would put the member above 180 minutes for a regular member or 240 minutes for a resident. Count all confirmed sessions, including earlier approvals in this call.
3. Return `member_busy` if the member has an overlapping session. A member can start a session as soon as another ends.
4. Return `unsuitable` if no room has enough seats and all required equipment.
5. Check suitable rooms in order. Check the preferred room first if it qualifies. Rank all other rooms by fewest seats, then lowest rate, then ascending room ID. The interval between two sessions in the same room must be at least that room's reset time. The reset can extend beyond studio hours.
6. Confirm the first available room. Return `booked` with `room` and total price `cents`. Add the session to the schedule and count its duration against the member's limit.
7. If all suitable rooms are busy, return `unavailable` when `wait` is false. Otherwise return `waiting` with the highest ranked suitable `room` and a `position` starting at 1. Each room, start time, and end time combination has a separate queue. Waiting adds no time to the member's total and reserves no room.

## Price

Multiply the room rate by the number of half hours. For residents, charge 90% of this base amount, rounded down to whole cents. Then add 300 cents per half hour from 18:00 onward for all members.
