# Can the tests catch a wrong result?

**Follow-up studies** · [Full suites for a refactor](../refactor/README.md) · [Ten checks per program](../selection/README.md) · [Larger programs](../selection/large/README.md)

## Original test-writing study

Each assistant received a documented, correct Python function and wrote a test suite. A separate scorer ran the tests against an unchanged copy and then against versions with one fault each. Each faulty version has an example input that exposes it. The test authors did not receive these examples or the faulty code.

| Task | Standard | Earlier release | Project Persona |
|---|---:|---:|---:|
| [Order pricing](cases/pricing) | 18/18 | 18/18 | 18/18 |
| [Desk coverage](cases/coverage) | 17/17 | 16/17 | 17/17 |
| [Shipment replay](cases/shipment_replay) · held out | 17/17 | 17/17 | 17/17 |
| [Monthly dashboard](cases/period_dashboard) · held out | 18/18 | 18/18 | 18/18 |
| **Total** | **70/70** | **69/70** | **70/70** |

**The held-out result was a tie.** All three conditions caught 35 of 35 changes. The planned 10 percentage point gain was not achieved. No clean run failed. No timeouts or invalid runs contributed credit.

## What changed

The earlier suite missed an implementation that ignored the case of desk names. “East” and “east” can refer to different desks. The new workflow asks a test author to work out an input that distinguishes two interpretations. It then changes temporary copies of the code to find checks that would pass even with incorrect behavior. The revised suite tests exact desk and employee names separately.

The comparison uses one suite per task per condition. Only the module and its public contract were available to the test authors. Independent agents wrote the tasks and the grading program. The modules and grading examples stayed fixed. All test authors could use local Python. Each had the same limit of 120 nonblank lines. The skill included a test challenge tool. Time and tokens were not constrained equally. The improvement in the desk task is a development result. It cannot establish the effect of a specific change or generalize to other projects.

The two development suites were written before adding a case-folding edit to the challenge tool. We froze the revised method before testing the other two modules. The separate manual planner was added later. The earlier skill is the [initial published version](https://github.com/Master0fFate/project-persona/tree/42316f3f8948d347cddbb7cd8711bdfd367f9d29/skills/project-persona).

## Reproduce the scores

Use a disposable environment for code you have reviewed. The scorer executes the submitted Python files locally. Python 3.12 was used for this run.

```sh
python3 benchmarks/regression/score.py
```

[Protocol and prompt](protocol.md) · [Scoring rules](SCORING.md) · [All test suites](suites) · [Results by fault](results.json)
