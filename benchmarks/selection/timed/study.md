# First trial on the four programs

Each assistant chose ten inputs from 1,800 for each of four Python programs. We timed each selection. We then changed one rule at a time and ran those checks. Each program had 48 faults. A check had to show a different public result to catch a fault.

## First selection

Standard caught **12 more faults**. The difference was 6.25 percentage points. Project Persona took **56.9% less time** to choose checks. The practical targets were 10 percentage points more detections and 20% less time. Project Persona missed the detection target and met the time target.

![Cumulative faults caught and seconds spent choosing the first ten checks for each program. Project Persona caught 152 in 77.2 seconds. Standard caught 164 in 178.9 seconds.](../../../docs/faults-over-time.svg)

Each point adds one completed program, in table order. The lines connect submissions. We did not observe detections between submissions. Select a count to see the inputs and timing receipts.

| Program | Standard faults | Standard time | Persona faults | Persona time |
|---|---:|---:|---:|---:|
| [Rail tickets](cases/rail/brief.md) | [31](submissions/t11) | 37.738 s | [28](submissions/t12) | 31.193 s |
| [Store orders](cases/stock/brief.md) | [44](submissions/t22) | 48.457 s | [40](submissions/t21) | 18.794 s |
| [Streaming](cases/streaming/brief.md) | [44](submissions/t31) | 47.422 s | [43](submissions/t32) | 14.467 s |
| [Water bills](cases/water/brief.md) | [45](submissions/t42) | 45.324 s | [41](submissions/t41) | 12.753 s |
| **Total** | **164 / 192** | **178.940 s** | **152 / 192** | **77.207 s** |

The target was one minute per program. All eight first sets arrived within one minute. We scored every submission. A uniform random choice of ten different inputs per task would catch an expected 85.7 of 192 faults.

## After review

Each assistant could then take as much time as needed to check its choices and submit a complete set of ten. Standard caught **2 more faults**. The difference was 1.04 percentage points. These times include the first selection. The same 192 faults recur. The two sets never run together.

| Program | Standard faults | Standard time | Persona faults | Persona time |
|---|---:|---:|---:|---:|
| [Rail tickets](cases/rail/brief.md) | [29](submissions/t11) | 221.693 s | [30](submissions/t12) | 255.274 s |
| [Store orders](cases/stock/brief.md) | [46](submissions/t22) | 259.462 s | [44](submissions/t21) | 323.852 s |
| [Streaming](cases/streaming/brief.md) | [47](submissions/t31) | 248.706 s | [46](submissions/t32) | 336.949 s |
| [Water bills](cases/water/brief.md) | [46](submissions/t42) | 226.725 s | [46](submissions/t41) | 314.476 s |
| **Total** | **168 / 192** | **956.586 s** | **166 / 192** | **1230.551 s** |

| Selection | Both caught | Standard only | Persona only | Both missed |
|---|---:|---:|---:|---:|
| First | 145 | 19 | 7 | 21 |
| Review | 158 | 10 | 8 | 16 |

[All detections and timings](results.json) · [Task files](cases) · [Prompt](assignment.txt) · [Protocol](protocol.md)

## Limit on the possible gain

After grading, we found that no ten checks could catch more than 38 rail faults. There is a group of 30 faults for which each of the 1,800 inputs catches at most two. The [verifier](verify.py) checks this bound. Ten inputs can catch at most 20 from that group and 18 others. Even with perfect results on the other programs, that limits the total to 182. Once Standard caught 164, the largest possible lead was 18 of 192, or 9.375 percentage points. We kept the ten-point target and both scores unchanged.

## What the comparison measures

Two agents wrote the four programs and changes. We [fixed the skill, tasks, scorer and protocol](https://github.com/Master0fFate/project-persona/commit/ecad641ce82ce3734d70aa0a083767151eee599b) before collecting any selections. Eight fresh assistants of the same model worked alone. Standard used no skills. Project Persona had the [selector](https://github.com/Master0fFate/project-persona/blob/ecad641ce82ce3734d70aa0a083767151eee599b/skills/project-persona/references/replay.md). Both could use Python and write tools. Both got the same code, contract and input pool for a given task. Neither received the faulty versions. We alternated launch order and kept every submission.

The timer starts when the task appears. It includes reading, local computation, model latency and checks through submission. It excludes agent startup and independent grading. Times are sums across assignments that could overlap. Hashes verify the archived files. They cannot recreate latency or establish that a clock was accurate. This trial uses one pair per synthetic task. It cannot predict time savings or defect rates on another project.

The [grader](../score.py) compared all inputs with the approved code and each changed copy. Each fault changed a distinct, nonempty set of results within its task. No fault caused a crash. Each fault counts at most once per selection. For a fault exposed by K of N inputs, the chance of a random miss is C(N−K, 10) / C(N, 10). We summed detection probabilities across all faults.

## Reproduce the results

Use Python 3.12 from the repository root in a disposable environment. Review the trusted code first. The verifier runs local Python and changed copies. The suite check builds executable snapshot tests for every submission, verifies the clean runs and compares all 768 changed runs with the grader.

```sh
cd benchmarks/selection/timed
python3 -m unittest
python3 verify.py --suites
python3 chart.py --check
```

Use `python3 chart.py` to redraw the graph. For the same selector, check out the [trial commit](https://github.com/Master0fFate/project-persona/commit/ecad641ce82ce3734d70aa0a083767151eee599b) before using `python3 prepare.py <empty-directory>` and the [collection procedure](protocol.md#collection). The [input hashes](inputs.json) identify the exact tasks.
