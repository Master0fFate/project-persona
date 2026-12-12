# Selector development checks

These checks isolate the command that picks the inputs. The [timed trial](timed/README.md) measures the whole process, including the assistant.

## Four programs, one minute each in the timed trial

We used the published programs to develop `--balanced`. We read descriptions of missed faults and tried several general rule changes and priority settings. Both commands below use the approved code and pool alone. Each selects ten cases. The grader runs separately. The programs are known, so these scores cannot estimate performance on a new project.

| Program | Quick | Balanced |
|---|---:|---:|
| [Rail tickets](timed/cases/rail) | 25 | 31 |
| [Store orders](timed/cases/stock) | 40 | 45 |
| [Streaming](timed/cases/streaming) | 43 | 48 |
| [Water bills](timed/cases/water) | 41 | 47 |
| **Total** | **149 / 192** | **171 / 192** |

The scores here come from running the selector without an assistant. The [first timed trial](timed/study.md) scored 152 for Project Persona because the rail submission differed from the command output. The quick pass still has a use on short shared deadlines. It caught 188 of 240 faults on the seven release programs. The balanced pass caught 187 there.

**What changed.** The balanced pass tries mistakes in rounding, counting, missing values, wraparound and the order of sort keys. It gives a rare rule a small bonus. When scores tie, it favors pairs of important effects that individually occur on fewer than half of the inputs. Very common effects can otherwise take up the entire allowance for pairs.

For example, the [water contract](timed/cases/water/brief.md) rounds half units up. For a household with normal use of 249 units per 30 days, a 15-day estimate gives 124.5. Input 545 checks for 125. Rounding to the nearest even number gives 124 and reduces the bill from 1,995 to 1,971 cents. The balanced pass caught that 24-cent difference.

### Check the effect of input order

After freezing the selector, we changed the order of the 1,800 inputs in each pool. Both commands received the same order for each seed. The grader used the new positions for the same fault witnesses. Each row represents the same 192 faults. These runs test sensitivity to order. They do not add independent programs or timed assistant trials.

| Python shuffle seed | Quick | Balanced |
|---|---:|---:|
| 0 | 150 | 168 |
| 1 | 151 | 165 |
| 2 | 149 | 165 |
| 3 | 150 | 163 |
| 4 | 151 | 166 |
| **Mean** | **150.2** | **165.4** |

The balanced pass caught more faults than the quick pass in all five orders. It caught fewer than 171 in every shuffled order. The search uses input order to break ties and sample starting points.

Run from the repository root with Python 3.12 in a disposable environment. The commands run the supplied Python. Only use trusted programs.

```sh
python3 benchmarks/selection/check_selector.py --timed --quick
python3 benchmarks/selection/check_selector.py --timed --balanced
python3 benchmarks/selection/check_selector.py --timed --quick --shuffle 0 1 2 3 4
python3 benchmarks/selection/check_selector.py --timed --balanced --shuffle 0 1 2 3 4
```

## Seven programs in one release

We ran the two versions of `replay.py` without an assistant, manual hints, extra rules or reserved cases. Each selected ten inputs from every pool in the two published studies. Both used the same approved code, input order and [grader](score.py).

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
