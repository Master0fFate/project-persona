# What changed when we asked for QA?

Five short cases. Three known issues per case. The same two words at the top of each prompt. **Run QA.**

We checked whether the assistant could identify each issue and tell a colleague how to verify the fix. Both runs found all 15 known issues. Project Persona supplied a retest with an expected result for 15. The standard run supplied one for 13.

![Cumulative issues with an explicit retest, 15 versus 13](../docs/retests.svg)

## Read every response

| Task | Standard | Project Persona | Issues with a retest |
|---|---|---|---|
| [Guest tickets](cases/01-ticket.txt) | [Report](reports/01-standard.md) | [Report](reports/01-persona.md) | 3 vs 3 |
| [Offline dispatch](cases/02-dispatch.txt) | [Report](reports/02-standard.md) | [Report](reports/02-persona.md) | 3 vs 3 |
| [Staff roster](cases/03-roster.txt) | [Report](reports/03-standard.md) | [Report](reports/03-persona.md) | 3 vs 3 |
| [Sales summary](cases/04-summary.txt) | [Report](reports/04-standard.md) | [Report](reports/04-persona.md) | 1 vs 3 |
| [Shared editor](cases/05-editor.txt) | [Report](reports/05-standard.md) | [Report](reports/05-persona.md) | 3 vs 3 |

## What the numbers mean

We wrote [the criteria](rubric.json) and cases before collecting reports. Each case had one run per condition, in a fresh Codex agent context with the same default model. Each run received the same task file and a limit of 180 words. Neither condition could delegate or take external actions. Only the Project Persona condition loaded the skill. It used the sequential mode. This trial preceded the addition of agent display names.

A separate model-based reviewer scored all ten reports against the criteria. It could see the writing style and role names. This was not a blinded human evaluation. The [score file](scores.csv) records a 1 for credit and a 0 for no credit in the order of issues listed in the rubric. One procedure can cover multiple issues if it states the expected results.

The entire difference came from the sales report. Both responses corrected the figures. The standard response only proposed a retest for the chart. Project Persona also suggested changing a payer and moving a refund to another week. The two extra checks earned credit for explicit actions and correct expected results. **A check can still be weak.** Those changed inputs could let the reported errors pass. Repeat the failing input as well.

The standard roster report received full credit because it specified a corrected schedule and compared all refreshed calendars against it. Neither answer could establish who was physically present off duty. The Persona editor report called the second device a teammate’s device. The owner was unknown. That inference received no separate credit.

This small, synthetic sample measures the contents of QA reports. It does not measure live defect rates, overall product quality, time saved, programming ability or superiority over other tools. Repeated runs can differ. The graph accumulates cases in file order. Its slope does not represent learning or growth over time.

## Repeat the comparison

1. Keep the rubric and other answers out of the responder’s context. Start a fresh session per case and condition. Use the same model, tools and budget.
2. Use the following wrapper. Replace the bracketed terms. For the standard condition use “Use your normal approach without any skills.” For the second use “Use Project Persona at [installed skill directory].”

   > Handle the user task in [case file]. [Condition] No subagents or external actions. Use only that task as evidence. Write the final response in English, at most 180 words, to [output file]. Return only the word count.

3. Save every answer. Score each issue with the published rubric before you compare totals. Keep new trials separate.
4. To reproduce the published chart from the recorded scores, run `python3 benchmarks/chart.py` from the repository root. This regenerates the visualization only.

## Related studies

The [release benchmark](selection/release/README.md) measures time and fault detection when one assistant selects checks for seven programs. The [timed regression comparison](selection/timed/README.md) gives each program one minute and ten checks. The [selector development checks](selection/development.md) compare the commands alone and test what happens when the inputs arrive in a different order.

The [refactor trial](refactor/README.md) checks complete test suites against 108 deliberate changes in two rounds. The [ten-check comparison](selection/README.md) measures which examples expose real output changes. The [larger follow-up](selection/large/README.md) uses three new programs with more interacting rules.

The [regression trial](regression/README.md) runs executable tests on faulty versions. The [planning trial](planning/README.md) checks coverage under a limited number of manual cases. The [timing trial](planning/timing/README.md) compares preparation time at matching coverage.
