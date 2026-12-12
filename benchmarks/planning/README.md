# Planning within a fixed test budget

Can an assistant cover the interactions between features without scheduling more manual tests? Four product briefs specify the task, test settings, exclusions and exact number of rows. A **pair** means two values from different settings that can occur together. For example, an offline inspection with a saved draft is one pair. A QR scan with a blocked camera is excluded in that product.

| Brief | Checks per plan | Feasible pairs | Standard, runs 1 and 2 | Project Persona, runs 1 and 2 |
|---|---:|---:|---:|---:|
| [Classroom editor](cases/classroom_editor.json) | 12 | 150 | 150 / 150 | 150 / 150 |
| [Field inspections](cases/field_inspections.json) | 14 | 189 | 189 / 189 | 189 / 189 |
| [Hotel reservations](cases/hotel_reservations.json) | 12 | 208 | 208 / 208 | 208 / 208 |
| [Media player](cases/media_player.json) | 14 | 225 | 225 / 225 | 225 / 225 |

**Coverage tied.** Each condition used 104 valid rows over two runs. Both covered 772 of 772 pairs in each run. There were no invalid or repeated rows within any plan. The standard runs missed no pairs, so there was no reduction in gaps to claim.

Project Persona includes a reusable [planner](../../skills/project-persona/scripts/matrix.py). It can reserve mandatory journeys, omit impossible combinations and identify gaps under a fixed budget. Standard runs could use local code too. The scorer independently enumerates every allowed configuration. It does not import the planner.

This study counts planned coverage. It does not establish that the tests were executed or that they catch every issue. Three-way interactions and different business risks can require further checks.

## Reproduce the scores

Run `python3 benchmarks/planning/score.py` from the repository root using Python 3.10 or later. Each run reads the unchanged submissions and rewrites results.json.

[Protocol](protocol.md) · [All 16 submissions](plans) · [Coverage by plan](results.json) · [Separate timing study](timing/README.md)
