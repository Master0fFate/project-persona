# Selecting regression checks for seven programs

**Project Persona caught more faults and finished sooner in all three runs.** Each assistant aimed to select 70 checks for a release in one minute. It had to choose exactly ten of the available inputs per program. All six submissions met the time target and the check limits.

![Cumulative results for three repetitions of the same seven programs. Project Persona recorded 564 detections in 85.5 seconds. Standard recorded 524 in 133.3 seconds.](../../../docs/release.svg)

## Results

Each point adds one completed run. The same 240 faults appear in all three runs. That makes 720 opportunities per method to detect a fault. Select a count to see the submitted indices and clock record.

| Run | Standard detections | Standard time | Persona detections | Persona time |
|---|---:|---:|---:|---:|
| 1 | [182](submissions/r11) | 37.681 s | [188](submissions/r12) | 29.117 s |
| 2 | [164](submissions/r22) | 39.136 s | [188](submissions/r21) | 27.764 s |
| 3 | [178](submissions/r31) | 56.525 s | [188](submissions/r32) | 28.633 s |
| **Total** | **524 / 720** | **133.342 s** | **564 / 720** | **85.515 s** |

- The detection rate rose from **72.8% to 78.3%**. The increase of 5.56 percentage points fell short of the ten-point target.
- Misses fell from 196 to 156. The relative reduction was **20.4%**, calculated as 40 fewer misses divided by 196.
- Selection took **35.9% less time** across the three runs, exceeding the 20% target. This uses the ratio of summed times, before rounding. Time excludes grading and execution of the selected tests.

## Detections by program

| Program | Inputs | Standard | Project Persona |
|---|---:|---:|---:|
| [Room booking](../cases/booking/brief.md) | 840 | 70 / 72 | 72 / 72 |
| [Job queue](../cases/queue/brief.md) | 840 | 70 / 72 | 72 / 72 |
| [Returns](../cases/returns/brief.md) | 960 | 48 / 72 | 54 / 72 |
| [Transit](../cases/transit/brief.md) | 900 | 70 / 72 | 72 / 72 |
| [Parcels](../large/cases/parcels/brief.md) | 2,048 | 90 / 144 | 96 / 144 |
| [Print](../large/cases/print/brief.md) | 2,160 | 97 / 144 | 105 / 144 |
| [Rental](../large/cases/rental/brief.md) | 2,240 | 79 / 144 | 93 / 144 |

The [batch command](../../../skills/project-persona/scripts/batch.py) returned the same 70 indices in all three runs. Each set caught 188 of 240 faults. The repetitions show timing differences and variation in Standard’s choices.

| Outcome across three runs | Count |
|---|---:|
| Both caught the fault | 476 |
| Only Project Persona caught it | 88 |
| Only Standard caught it | 48 |
| Both missed it | 108 |

[Every result by fault](results.json) · [Submissions and timers](submissions) · [Assignment](assignment.txt) · [Protocol](protocol.md)

## One fault in detail

The [equipment rental program](../large/cases/rental/subject.py) grants a credit for a verified mechanical fault that lasts at least an hour. [Fault L44](../large/cases/rental/faults.json#L261) changes `>= 60` to `> 60`. A 61-minute outage still qualifies under both rules. An outage of exactly 60 minutes separates them.

The selector chose [input 2056](submissions/r12/selection.json). Its 60-minute outage earns 2,730 cents in credit. The changed program returns zero credit. All three Project Persona submissions caught the difference. All three Standard submissions missed it.

## What changed

The [selector](../../../skills/project-persona/references/replay.md) gives extra weight to exact limits and mistakes that only a few inputs expose. It can drop a category, remove a sort key or omit a deduction in a temporary copy. It can also replace two checks together when a single replacement loses coverage. The batch command runs the same search on several programs in parallel.

All six assistants could run Python, use parallel processes and build their own tools. Standard had no skills. Both groups saw the same approved implementations, contracts and 9,988 candidate inputs. We verified the inputs against the published [small](../inputs.sha256) and [large](../large/inputs.sha256) hashes. Neither group received any faults or scored examples.

We [fixed the command and protocol](https://github.com/Master0fFate/project-persona/commit/1b06bdf7ad797d15a5257010ecdde92b21de31a7) before collecting these selections. We used six agents of the same model in three pairs. Each had just worked on a different program in the [first single-program trial](../timed/study.md) under the same condition. We alternated launch order, used separate folders, kept every first submission and scored only after collection. The clock ran from the task reveal to the saved file. It includes local computation and model latency. The archived timestamps allow arithmetic checks. They cannot establish future performance.

## Limits

These seven public programs informed selector development. The result describes a time-limited release using those programs. In the [first four-program trial](../timed/study.md), each program had its own minute. Standard caught 164 of 192 faults against 152 for Project Persona on the first pass, and 168 against 166 after unrestricted review. The [repeat on those four programs](../timed/README.md) tests the balanced selector. The workloads and time budgets differ. There is no general claim about fault detection across projects.

## Reproduce the results

Use a disposable environment for trusted code. The scripts execute local Python modules and changed copies. We used Python 3.12. Run from the repository root.

```sh
cd benchmarks/selection/release
python3 -m unittest
python3 release.py --suites
python3 ../timed/chart.py --release --check
```

The [grader](../score.py) checks that the public result differs and counts each fault once per run. Exceptions alone earn no credit. The verifier checks the pool and submission hashes, recalculates all counts from the code and reconstructs the durations. With `--suites` it builds 42 executable suites and checks them against the approved programs and 1,440 changed copies. Use `python3 ../timed/chart.py --release` to redraw the graph.

To try the batch command, run the following in the same directory with an unused output path. For a new timed comparison, follow the [collection procedure](protocol.md#collection-and-scoring).

```sh
python3 release.py --prepare work
python3 work/r12/skill/scripts/batch.py work/r12/cases --budget 10 --quick > picks.json
```

Compare `picks.json` with the [first skill submission](submissions/r12/selection.json). The [development check](../development.md) compares the selector itself with release 719cedc without any assistant.
