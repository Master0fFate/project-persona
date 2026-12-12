# Ten checks for a larger program

An assistant had to select ten inputs per program for a release check. We then changed one rule at a time and replayed the ten inputs. A test caught a change only if the public output differed from the approved version.

**Project Persona caught 197 of 288 changes across two rounds (68.4%). Standard caught 199 (69.1%).** The difference was -0.7 percentage points. The second round used the same 144 faults with fresh assistants.

![Cumulative missed changes across two rounds. Standard missed 89. Project Persona missed 91.](../../../docs/large-misses.svg)

## Detections by task

Each task had 48 faults. Select a score to inspect the submitted indices. Random is the expected score for ten different inputs drawn uniformly from the same pool.

| Task | Inputs | Standard 1 | Persona 1 | Standard 2 | Persona 2 | Random |
|---|---:|---:|---:|---:|---:|---:|
| [Parcel shipping](cases/parcels/brief.md) | 2048 | [34](submissions/standard/1/parcels.json) | [35](submissions/persona/1/parcels.json) | [35](submissions/standard/2/parcels.json) | [32](submissions/persona/2/parcels.json) | 17.8 |
| [Print preflight](cases/print/brief.md) | 2160 | [34](submissions/standard/1/print.json) | [33](submissions/persona/1/print.json) | [35](submissions/standard/2/print.json) | [32](submissions/persona/2/print.json) | 14.1 |
| [Equipment rental](cases/rental/brief.md) | 2240 | [30](submissions/standard/1/rental.json) | [33](submissions/persona/1/rental.json) | [31](submissions/standard/2/rental.json) | [32](submissions/persona/2/rental.json) | 11.9 |
| **Total per round** | **6,448** | **98** | **101** | **101** | **96** | **43.7** |

| Paired outcome over both rounds | Count |
|---|---:|
| Both caught the change | 173 |
| Only Project Persona caught it | 24 |
| Only Standard caught it | 26 |
| Both missed it | 65 |

[Every outcome by fault](comparison.json) · [First input that exposes each fault](results.json) · [All submissions](submissions)

## How the test worked

Three agents wrote the tasks independently. Another wrote the scorer. We [fixed the skill, tasks, scorer and protocol](https://github.com/Master0fFate/project-persona/commit/69435614e0f05ea9db6ff71c239c2f8f28f8b44b) before collecting selections. Each fault affects at least one valid input. No two faults in the same task affect exactly the same set of inputs.

We used 12 fresh assistant contexts. All had the same default model, public inputs, working reference, contract and local Python access. Each worked alone. Standard could write its own tools. Project Persona had access to the [regression selector](../../../skills/project-persona/references/replay.md). Neither received the faulty versions. We retained the first submission from each assistant and scored both rounds together.

We also generated executable Python tests for every submission, including Standard. These used the same approved snapshots for a given input. We ran each suite against the approved module and all 48 changes in separate processes. The results matched the independent scorer. No clean suite failed.

The random reference is a calculation. For each fault with K distinguishing inputs in a pool of N, the chance of a miss is C(N−K, 10) / C(N, 10). Add the detection probabilities to get the expected count.

## Limits

The practical target was a gain of at least ten percentage points overall and a higher score in each round. The result did not meet that target. The two rounds use three synthetic programs. They share inputs and faults. Time and tokens were unrestricted. This comparison measures test selection under a fixed replay budget. It does not measure overall software quality, real production failures or statistical significance.

We chose larger programs after seeing a ceiling on three tasks in the [first selection study](../README.md). The earlier selector and assistants scored 185/192 against 182/192 there. We then added support for business rules proposed by the test author. Both the tasks and the skill changed. This does not isolate the effect of one feature.

The [earlier test-writing study](../../regression/README.md) had different rules. There, both methods caught 70 of 70 changes. We have kept those results separate.

## Verify the results

Use a disposable environment for trusted code. The scripts execute local Python modules and edited copies. Run these commands from the repository root with Python 3.12.

```sh
cd benchmarks/selection
python3 -m unittest
python3 score.py --check --large
python3 score.py --large
python3 compare.py --large
python3 verify_suites.py --large
python3 chart.py --large
```

For a new trial, run `python3 prepare.py --large <empty-directory>` here. Compare the printed hashes with [the input record](inputs.sha256). Give each participant only their assigned directory and any assigned skill. Follow the [prompt and protocol](protocol.md). Use new participants for a fresh test. The public fault files allow anyone to audit these scores.
