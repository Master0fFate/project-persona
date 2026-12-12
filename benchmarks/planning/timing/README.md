# Time to prepare manual QA plans

Project Persona took **36.0% less time** over two rounds of four tasks. The standard runs took 271.6 seconds in total. The skill runs took 173.7 seconds. Both covered every feasible pair of settings in all eight plans.

![Elapsed planning time by task](../../../docs/planning-time.svg)

## Measurements

Times are in seconds. Select a time to see the submitted plan and its receipt. Checks and pairs are per plan. Each task ran twice per condition.

| Task | Standard 1 | Persona 1 | Standard 2 | Persona 2 | Checks | Pairs |
|---|---:|---:|---:|---:|---:|---:|
| Classroom editor | [29.345](submissions/t11) | [17.414](submissions/t12) | [33.549](submissions/t52) | [13.912](submissions/t51) | 12 | 150 |
| Field inspections | [32.860](submissions/t22) | [13.418](submissions/t21) | [32.920](submissions/t61) | [14.369](submissions/t62) | 14 | 189 |
| Hotel reservations | [35.467](submissions/t31) | [33.946](submissions/t32) | [33.587](submissions/t72) | [20.682](submissions/t71) | 12 | 208 |
| Media player | [35.321](submissions/t42) | [18.955](submissions/t41) | [38.597](submissions/t81) | [41.040](submissions/t82) | 14 | 225 |
| **Total per round** | **132.993** | **83.734** | **138.653** | **90.002** | **52** | **772** |

- The first round took 37.0% less time with the skill. We reversed the launch order in the repeat. That round took 35.1% less time with the skill.
- Project Persona finished faster in seven of eight comparisons. The media player repeat took 41.0 seconds with the skill and 38.6 seconds without it.
- Median preparation time per plan was 33.6 seconds for the standard assistant and 18.2 seconds for Project Persona.
- The combined reduction is 100 × (1 − 173.736 / 271.646). The chart adds both runs of each task, then sums tasks left to right. Rounding can affect the final decimal.
- Each condition proposed 104 valid checks across the two rounds. Neither had duplicate or invalid rows within a plan. The 772 feasible pairs recur in round two. They are the same four tasks.

## What was measured

Each fresh assistant received the task after the local clock started. It could write local code. Project Persona supplied a reusable planner. The standard assistant used no skills. The conditions could run concurrently in separate folders. The timer covered reading the task, using any allowed skill, planning, checks and submitting the JSON file. It excluded model startup, final chat text and independent scoring. Seconds are summed across individual assignments. They are not the duration of a parallel session.

The [coverage study](../README.md) tied before we chose to investigate time. The [regression study](../../regression/README.md) also tied against the standard assistant. This follow-up measures time to plan tests on one host. It cannot establish faster execution, higher defect detection, superior overall quality or a universal speedup. Host load, model choice and the brief can change the result. These are four synthetic examples with a repeat, not a significance test.

## Verify the numbers

Run the following from the repository root with Python 3.10 or later.

```sh
python3 benchmarks/planning/timing/verify.py
python3 benchmarks/planning/timing/chart.py
```

The verifier checks each plan against its recorded hash and the task constraints. It recalculates all pair counts independently, reconstructs the durations from monotonic timestamps and checks them against the first-round archive. It cannot authenticate the original clock or recreate past latency.

[Prompt and procedure](protocol.md) · [Task files](../cases) · [Receipts and plans](submissions) · [Computed results](results.json) · [First round](first-run.json)
