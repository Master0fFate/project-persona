# Batch job queue

Call `subject.evaluate(case)` with one JSON object. The queue starts empty at tick 0. The result gives the status of each submitted job after dispatch at tick `until`.

## Input

- `workers` is the initial number of workers. It can be zero.
- `capacity` is the maximum number of active jobs. It is positive.
- `retry_delay` is the positive delay before the first retry.
- `until` is the last tick. It can be zero.
- `events` is a list of commands. Each command has an `at` tick from 0 through `until` and an `op` string.

All numbers are integers. Times and durations use ticks. Job IDs are strings.

| Command | Additional fields | Effect |
| --- | --- | --- |
| `submit` | `id`, `priority`, `ttl`, `runs` | Request a job. Priority is 0 through 3. Lifetime (`ttl`) is positive. |
| `cancel` | `id` | Stop an active job. Ignore unknown and closed jobs. |
| `resize` | `workers` | Set the worker count to a nonnegative value. |

The run plan has one to four entries. Each entry is a pair `[duration, success]` with a positive duration and a Boolean outcome. A successful entry ends the plan.

## Processing order

At each tick, apply these rules in sequence.

1. Complete attempts that finish now. Success closes the job as `done`. Failure on the last attempt closes it as `failed`. Otherwise the job becomes `delayed`. After failure number *n*, the delay in ticks is `retry_delay * 2 ** (n - 1)`.
2. Close each remaining active job as `expired` at its submission tick plus `ttl`. Move jobs whose delay has ended to `queued`.
3. Apply all cancellations and resizes in input order. A cancellation closes the job as `cancelled`. A reduction in workers lets current attempts continue.
4. Process submissions in input order. Ignore every repeat ID, including IDs of rejected jobs. Count queued, running and delayed jobs against capacity. At capacity, close a new request as `rejected`. Otherwise queue it immediately.
5. Assign one queued job to each free worker. The highest score goes first. Add one point to the priority for each three full ticks in the current queue wait. For ties, prefer the earliest time ready, then the earliest submission in processing order. The ready time is the submission tick or the end of the latest retry delay. A started job becomes `running` and finishes at the start tick plus its duration.

## Result

Each job ID maps to an object with `state`, `attempts`, `start` and `end`. Count all attempts started, including any in progress. The most recent start tick is null before the first attempt. The closing tick is null while the job is active.
