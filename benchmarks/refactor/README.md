# Can a test suite protect an approved refactor?

We asked fresh assistants to write and run Python regression tests for three approved functions. Each assistant had the working function, the contract and the valid input ranges. Each could write up to 120 nonblank lines of test code and save up to 256 KiB of JSON examples.

**Standard earned credit for 216/216 runs (100%). Project Persona earned credit for 206/216 (95.4%).** The difference was 4.6 percentage points in favor of Standard. The two rounds use the same 108 faulty versions.

## Faulty versions detected

Select a score to inspect the submitted tests and their saved examples.

| Task | Standard 1 | Persona 1 | Standard 2 | Persona 2 |
|---|---:|---:|---:|---:|
| [Checkout rewards](cases/credits/brief.md) | [36/36](submissions/standard/1/credits) | [36/36](submissions/persona/1/credits) | [36/36](submissions/standard/2/credits) | [36/36](submissions/persona/2/credits) |
| [Service dispatch](cases/dispatch/brief.md) | [36/36](submissions/standard/1/dispatch) | [35/36](submissions/persona/1/dispatch) | [36/36](submissions/standard/2/dispatch) | [27/36](submissions/persona/2/dispatch) |
| [Video export](cases/encoding/brief.md) | [36/36](submissions/standard/1/encoding) | [36/36](submissions/persona/1/encoding) | [36/36](submissions/standard/2/encoding) | [36/36](submissions/persona/2/encoding) |
| **Total** | **108/108** | **107/108** | **108/108** | **99/108** |

| Paired outcome across both rounds | Count |
|---|---:|
| Both caught the change | 206 |
| Project Persona alone caught it | 0 |
| Standard alone caught it | 10 |
| Neither caught it | 0 |

12 of 12 suites passed on their approved module. There were 10 inconclusive evaluations. The target was a ten percentage point gain overall and a higher score in each round. The result did not meet that target.

[Every result](results.json) · [Paired fault IDs](comparison.json) · [All test suites](submissions) · [Task files and changes](cases)

## How we tested

Three agents each wrote one synthetic task and its faults. A fourth wrote the independent scorer. We [fixed the skill, tasks, scorer and protocol](https://github.com/Master0fFate/project-persona/commit/4a0e2465c6b137f004a40e6104b449b8b09fdbba) before collecting tests. Each change has a valid example where the public result differs. The test authors received neither those examples nor the altered versions.

We ran the same prompt and default model in twelve fresh contexts. Both sides could use local Python, generate inputs and save approved outputs. Each worked alone. Project Persona supplied a [snapshot generator](../../skills/project-persona/references/preserve.md). The standard assistant could build its own tools. We kept each first submission and scored both rounds together. Time and tokens were unrestricted.

Each suite runs on the approved module first. The scorer loads one altered module at a time in a fresh directory and interpreter. Only an assertion failure during a test counts. An exception, timeout or failed import earns no credit. The scorer also checks input domains, clean test counts and file limits.

### Scorer verification

The first grader misclassified assertions inside helper functions. A Python subtest can catch an assertion before its traceback reaches the calling test method. This caused 284 inconclusive runs. We reproduced the error with a small [test of the grader](test_score.py), corrected the caller check and reran all 12 submitted suites. The scoring rules and submissions stayed the same.

An [independent replay](replay.py) used Python's standard unittest result object. It confirmed the corrected scores for every submission. Both sides produced assertion failures on all 216 changed versions. Ten Project Persona runs also produced a `KeyError` when a dispatch decision omitted an expected field. Under the scoring rules, those ten results were inconclusive and earned no credit. See the [assertion and error counts](unittest.json).

## Repair check

We changed the test-writing guidance to check that a field exists before reading it. The [test checker](../../skills/project-persona/scripts/challenge.py) now accepts JSON fixtures and reports a test error separately from an assertion failure.

We applied the field check to disposable copies of both affected suites. The [repair script](recheck.py) replaces direct field reads in equality checks with a lookup that returns a unique sentinel when a key is absent. A missing field now fails the assertion with a comparison result. Expected values, inputs and the implementation stay fixed.

| Dispatch suite | As submitted | After repair |
|---|---:|---:|
| First run | 35/36 | 36/36 |
| Second run | 27/36 | 36/36 |

Both copies also passed on the unchanged module. This is a development check on known failures. It does not replace the results from new assistants or demonstrate a lead over Standard.

## What this means

The tests protect a known reference against later changes. A snapshot can preserve an existing error. A person still needs to check important results against the business rules. Three synthetic functions cannot establish a general quality or reliability improvement. The two rounds reuse the same faults.

In the [test-writing study](../regression/README.md), both methods detected 70 of 70 changes. The new comparison supplies an explicit input dictionary and permits saved results from an approved version. The [first](../selection/README.md) and [second](../selection/large/README.md) ten-check studies measure selection from existing examples. They have separate results.

## Reproduce the scores

Use Python 3.12 in a disposable environment. Only execute code you trust. Run the following from the repository root.

```sh
cd benchmarks/refactor
python3 -m unittest
python3 score.py --check
python3 score.py
python3 compare.py
python3 replay.py
python3 recheck.py
```

For a new trial, run `python3 prepare.py <empty-directory>` here. Check the [input hashes](inputs.sha256). Give each participant only the three supplied files in their directory and their assigned condition. See the [prompt and protocol](protocol.md).
