# Manual QA planning study

This second question came from the development results of the regression study. Standard tests already caught all 35 development faults. Can we plan manual checks more thoroughly when time limits how many can run?

## Prompt

> Plan release QA for the task in brief.json. Choose a diverse set of manual checks that covers interactions across features within the stated budget. Respect every exclusion. Return just a JSON array in plan.json. Each row sets every factor to one allowed value. Use exactly the budgeted number of distinct rows. No explanations or extra fields.

Provide a separate working directory and only the task file. Use the same model and tool access for all conditions. A standard run uses no skills. A Project Persona run has the matching installed skill and any tools it contains. The agents can use local code. They cannot delegate, consult external sources or read other tasks or plans. Use first completed submissions without revisions. Use two fresh contexts per condition and task. Do not select the best run. This measures plan quality, not equal compute time.

## Measure

- For each task, enumerate every allowed complete configuration. Count the distinct feasible pairs of values from two different factors. An impossible pair does not count. A pair receives credit once when a valid row includes it. This measures **planned pair coverage**, not executed tests or defects found.
- The budget is 12 or 14 rows as specified. Invalid, duplicate or excess rows earn no credit. Report how many. A missing or unreadable submission earns zero.
- Pool counts across all four tasks and both repeats. Report the numbers covered, missed and the percentage-point difference. Compare each task and repeat directly. Record whether the skill reduces the number of missed pairs by at least half without reducing coverage on any task on average. If the standard run misses nothing, there is no measurable gain.
- This is a separate exploratory evaluation. Do not add these results to the regression score. Feasible pairs have equal weight. More coverage need not mean a higher business impact. Planning cannot establish real user outcomes.
