# How many faults can ten checks catch?

**Project Persona caught 171 of 192 faults in 48.5 seconds. Standard caught 157 in 159.8 seconds.** Project Persona caught more faults and finished faster on all four programs. Its score rose from 152 to 171 on the same public tasks, seven above the first Standard score of 164.

![Cumulative faults detected by selection time. Project Persona caught 171 in 48.5 seconds. Standard caught 157 in 159.8 seconds.](../../../docs/balanced-selection.svg)

## First selection

Each assistant had a one-minute target to choose ten inputs from 1,800. Both sides received the same contract, approved code and pool. Each program had 48 faults. A fault counted once if at least one selected input exposed a different public result. A crash earned no credit.

| Program | Standard faults | Standard time | Persona faults | Persona time |
|---|---:|---:|---:|---:|
| [Rail tickets](cases/rail/brief.md) | [28](rerun/submissions/t11/first.json) | 32.069 s | [31](rerun/submissions/t12/first.json) | 12.096 s |
| [Store orders](cases/stock/brief.md) | [42](rerun/submissions/t22/first.json) | 43.289 s | [45](rerun/submissions/t21/first.json) | 11.882 s |
| [Streaming](cases/streaming/brief.md) | [43](rerun/submissions/t31/first.json) | 43.037 s | [48](rerun/submissions/t32/first.json) | 11.736 s |
| [Water bills](cases/water/brief.md) | [44](rerun/submissions/t42/first.json) | 41.401 s | [47](rerun/submissions/t41/first.json) | 12.817 s |
| **Total** | **157 / 192** | **159.796 s** | **171 / 192** | **48.532 s** |

Each point adds one completed program in table order. The clock measures the time to choose the checks. We ran the checks separately. Select a count for the ten inputs. The [receipts](rerun/submissions) record the times and file hashes.

All eight first sets met the deadline. The detection rate rose from 81.8% to 89.1%, a gain of **7.29 percentage points**. This fell short of the ten-point target. Project Persona missed **21 faults** against Standard’s **35**, a 40% reduction. It took **69.6% less time** to choose the checks, exceeding the 20% target. Percentages use unrounded totals.

All four first sets from Project Persona matched the output of `replay.py --balanced`. For example, [water input 545](rerun/submissions/t41/first.json) requires 124.5 units to round up. Rounding to 124 cuts the bill by 24 cents. Project Persona caught this error. Standard missed it. The [selector comparison](../development.md) explains how to reproduce the case.

## After review

Each assistant could then take as much time as needed to submit a complete set of ten. Review times include the first selection. The two sets run separately on the same faults.

| Program | Standard faults | Standard time | Persona faults | Persona time |
|---|---:|---:|---:|---:|
| [Rail tickets](cases/rail/brief.md) | [31](rerun/submissions/t11/review.json) | 246.087 s | [33](rerun/submissions/t12/review.json) | 272.158 s |
| [Store orders](cases/stock/brief.md) | [46](rerun/submissions/t22/review.json) | 277.620 s | [44](rerun/submissions/t21/review.json) | 275.116 s |
| [Streaming](cases/streaming/brief.md) | [46](rerun/submissions/t31/review.json) | 327.255 s | [44](rerun/submissions/t32/review.json) | 261.968 s |
| [Water bills](cases/water/brief.md) | [45](rerun/submissions/t42/review.json) | 285.885 s | [47](rerun/submissions/t41/review.json) | 271.552 s |
| **Total** | **168 / 192** | **1136.847 s** | **168 / 192** | **1080.794 s** |

**Both caught 168 of 192 after review.** Project Persona gained two detections on rail, lost one on stock and lost four on streaming. Its water score stayed at 47. The table below counts the faults the two methods caught in common and the faults only one caught.

| Selection | Both caught | Standard only | Persona only | Both missed |
|---|---:|---:|---:|---:|
| First | 150 | 7 | 21 | 14 |
| Review | 161 | 7 | 7 | 17 |

## How to read these results

The [first trial](study.md) gave Standard 164 detections and Project Persona 152 on first delivery. After review they scored 168 and 166. We kept [all its submissions](submissions), [scores](results.json) and [graph](../../../docs/faults-over-time.svg). We used these public tasks, program scores and descriptions of missed faults to improve the selector. A uniform random choice of ten different inputs per task would catch an expected 85.7 of the 192 faults. The repeat measures performance on known programs. It does not establish a general advantage on new software.

We [froze the implementation and protocol](https://github.com/Master0fFate/project-persona/commit/2ac7c40b3ab55ca84df576d0a33009deaff77328) before the repeat. Two assistants reviewed algorithm choices. Eight fresh assistants of the same model then worked in four pairs. Standard used no skills. Project Persona used the [test selector](../../../skills/project-persona/references/replay.md). Both could use local Python. Neither received fault definitions, scores or other submissions. We alternated launch order and kept every submission.

The same [input hashes](inputs.json), [assignment](assignment.txt), [clock](clock.py) and [grader](../score.py) apply to both trials. The timer includes reading, computation and model latency from task reveal to submission. It excludes agent startup and grading. Summed times can include work that ran concurrently. One pair per task cannot establish statistical significance. The [input order check](../development.md#check-the-effect-of-input-order) measures a separate source of variation.

## Reproduce the results

Use Python 3.12 from the repository root in a disposable environment. Review the trusted code first. The verifier checks the input manifest, submission hashes, clock sequence and scores. With `--suites` it builds 16 executable test suites, checks them on the approved programs and verifies all 768 runs against changed copies.

```sh
cd benchmarks/selection/timed
python3 -m unittest
python3 verify.py --rerun --suites
python3 chart.py --rerun --check
```

Omit `--rerun` to verify the first trial. Use `python3 prepare.py <empty-directory>` and the [collection procedure](protocol.md#collection) for a fresh comparison.

[All detections and timings](rerun/results.json) · [Task files](cases) · [Protocol](protocol.md#repeat-on-the-published-tasks) · [Run the selector alone](../development.md)
