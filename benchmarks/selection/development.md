# Selector development check

How much of the change comes from the program that picks the tests? We ran the two versions of `replay.py` without an assistant, manual hints, extra rules or reserved cases. Each selected ten inputs from every pool in the two published studies. Both used the same approved code, input order and [grader](score.py).

**The quick pass caught 188 of 240 faults, up from 175.** That reduced the missed count from 65 to 52, a 20% reduction. These programs were used during development. For a comparison with an assistant using no skills, see the [timed trial on four separate programs](timed/README.md).

| Program | [719cedc](https://github.com/Master0fFate/project-persona/commit/719cedc30e688445867afc52ad2eade9871ac3bd) | Quick pass |
|---|---:|---:|
| [Returns](cases/returns) | 14/24 | 18/24 |
| [Job queue](cases/queue) | 23/24 | 24/24 |
| [Transit](cases/transit) | 23/24 | 24/24 |
| [Booking](cases/booking) | 22/24 | 24/24 |
| [Parcels](large/cases/parcels) | 30/48 | 32/48 |
| [Print](large/cases/print) | 35/48 | 35/48 |
| [Rental](large/cases/rental) | 28/48 | 31/48 |

In one run on the same host, the quick pass took 47.85 seconds across the seven programs. The baseline took 97.74 seconds. These totals exclude grading. We ran the baseline first. Host load varied, so treat these times as observations.

The selector now checks cases such as a missing category, a removed sort key and a missing deduction. It increases the weight of an exact boundary and of rules only a few inputs can expose. A check can cover several of these at once. For small suites the search can replace two checks together, even when replacing either one alone would lose coverage.

The quick pass skips general arithmetic substitutions and one-unit shifts. Use the full pass with reviewed alternatives when the main risk is a domain calculation. A high score for simulated changes does not guarantee that the selected checks will find a real defect.

## Run both versions

Use a full Git checkout and Python 3.12. Run from the repository root in a disposable environment. The script runs trusted local code. It prints the selected indices and scores for each task. Elapsed time includes the selector process only. Host load affects it.

```sh
baseline=$(mktemp -d)
git archive 719cedc30e688445867afc52ad2eade9871ac3bd skills/project-persona/scripts | tar -x -C "$baseline"
python3 benchmarks/selection/check_selector.py --script "$baseline/skills/project-persona/scripts/replay.py"
python3 benchmarks/selection/check_selector.py --quick
```
