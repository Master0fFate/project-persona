# Which ten tests would you keep?

An assistant had to select ten inputs per program for a release check. We then changed one rule at a time and replayed the ten inputs. A test caught a change only if the public output differed from the approved version.

**Project Persona caught 185 of 192 changes across two rounds (96.4%). Standard caught 182 (94.8%).** The difference was 1.6 percentage points. The second round used the same 96 faults with fresh assistants.

![Cumulative missed changes across two rounds. Standard missed 10. Project Persona missed 7.](../../docs/faults-missed.svg)

## Detections by task

Each task had 24 faults. Select a score to inspect the submitted indices. Random is the expected score for ten different inputs drawn uniformly from the same pool.

| Task | Inputs | Standard 1 | Persona 1 | Standard 2 | Persona 2 | Random |
|---|---:|---:|---:|---:|---:|---:|
| [Retail returns](cases/returns/brief.md) | 960 | [20](submissions/standard/1/returns.json) | [21](submissions/persona/1/returns.json) | [18](submissions/standard/2/returns.json) | [20](submissions/persona/2/returns.json) | 8.3 |
| [Job queue](cases/queue/brief.md) | 840 | [24](submissions/standard/1/queue.json) | [24](submissions/persona/1/queue.json) | [24](submissions/standard/2/queue.json) | [24](submissions/persona/2/queue.json) | 19.4 |
| [Transit fares](cases/transit/brief.md) | 900 | [24](submissions/standard/1/transit.json) | [24](submissions/persona/1/transit.json) | [24](submissions/standard/2/transit.json) | [24](submissions/persona/2/transit.json) | 16.6 |
| [Room booking](cases/booking/brief.md) | 840 | [24](submissions/standard/1/booking.json) | [24](submissions/persona/1/booking.json) | [24](submissions/standard/2/booking.json) | [24](submissions/persona/2/booking.json) | 20.2 |
| **Total per round** | **3,540** | **92** | **93** | **90** | **92** | **64.5** |

| Paired outcome over both rounds | Count |
|---|---:|
| Both caught the change | 181 |
| Only Project Persona caught it | 4 |
| Only Standard caught it | 1 |
| Both missed it | 6 |

[Every outcome by fault](comparison.json) · [First input that exposes each fault](results.json) · [All submissions](submissions)

## How the test worked

Four agents wrote the tasks independently. Another wrote the scorer. We [fixed the skill, tasks, scorer and protocol](https://github.com/Master0fFate/project-persona/commit/7c19daa44fa788f31a0fa5700dcb86039a624b16) before collecting selections. Each fault affects at least one valid input. No two faults in the same task affect exactly the same set of inputs.

We used 16 fresh assistant contexts. All had the same default model, public inputs, working reference, contract and local Python access. Each worked alone. Standard could write its own tools. Project Persona had access to the [first regression selector](https://github.com/Master0fFate/project-persona/blob/7c19daa44fa788f31a0fa5700dcb86039a624b16/skills/project-persona/references/replay.md). Neither received the faulty versions. We retained the first submission from each assistant and scored both rounds together.

We also generated executable Python tests for every submission, including Standard. These used the same approved snapshots for a given input. We ran each suite against the approved module and all 24 changes in separate processes. The results matched the independent scorer. No clean suite failed.

The random reference is a calculation. For each fault with K distinguishing inputs in a pool of N, the chance of a miss is C(N−K, 10) / C(N, 10). Add the detection probabilities to get the expected count.

## Limits

The practical target was a gain of at least ten percentage points overall and a higher score in each round. The result did not meet that target. The two rounds use four synthetic programs. They share inputs and faults. Time and tokens were unrestricted. This comparison measures test selection under a fixed replay budget. It does not measure overall software quality, real production failures or statistical significance.

The [earlier test-writing study](../regression/README.md) had different rules. There, both methods caught 70 of 70 changes. We have kept those results separate.

The [next study](large/README.md) keeps the ten-check budget. It uses three new programs and a revised selector that can try mistakes proposed by a domain reviewer.

## Verify the results

Use a disposable environment for trusted code. The scripts execute local Python modules and edited copies. Run these commands from the repository root with Python 3.12.

```sh
cd benchmarks/selection
python3 -m unittest
python3 score.py --check
python3 score.py
python3 compare.py
python3 verify_suites.py
python3 chart.py
```

For a new trial, run `python3 prepare.py <empty-directory>` here. Compare the printed hashes with [the input record](inputs.sha256). Give each participant only their assigned directory and any assigned skill. Follow the [prompt and protocol](protocol.md). Use new participants for a fresh test. The public fault files allow anyone to audit these scores.
