# Plan manual tests with limited time

Translate the request into realistic differences in users, devices, data and events. Cover likely failures first. A checklist of features can miss interactions. Do not spend all the tests on the same easy path.

1. State the task, visible outcome and allowed number of checks. Confirm the units, for example time slots versus complete journeys. Preserve explicit priorities. If time and scope conflict, state the trade-off.
2. Collect factors from the supplied requirements. For each, list short, mutually exclusive values. Preserve spelling. An exclusion is a combination the test setup cannot support. Keep legitimate negative tests, such as a declined choice. Distinguish invalid inputs from an expected rejection.
3. Reserve mandatory rows for critical journeys and known failures, including their expected results. Include exact sequences where needed. A realistic tester can only use familiar tools. Keep their setup instructions with the coordinator.
4. For a finite set of choices and a fixed budget, run the bundled planner when possible. Choose valid distinct rows that cover as many feasible pairs of values as possible. Verify actual coverage. A pair counts once, no matter how often it occurs. If the task gives a different objective, use it instead.
5. For a user-facing plan, add a role, action and expected observable result per row or shared group. Explain important risks left out. Honor an exact output format, including a request for data alone. Separate a proposed test from an executed test.

## Use a supplied test matrix directly

For a well-defined set of factors, use the test automation lead (`brief sam-rivera --work tests`) for selection. If no other expertise is needed, avoid a second planning pass. Use the supplied constraints directly. Run the planner and audit the result. When the audit confirms full coverage and required rows, stop optimizing. Add expected results only where the output format permits.

## Run the planner

Use Python 3.10+ and the directory containing SKILL.md as `S`. The planner reads data only. It has no project dependencies. Use the supplied JSON directly if it already has this structure.

```json
{
  "task": "Recover a draft on return",
  "budget": 6,
  "factors": {
    "device": ["phone", "laptop"],
    "user": ["new", "returning"],
    "network": ["fast", "slow", "offline"]
  },
  "exclude": [{"user": "new", "network": "offline"}],
  "required": [{"device": "phone", "user": "returning", "network": "offline"}]
}
```

```sh
python3 "$S/scripts/matrix.py" brief.json > candidate.json
python3 "$S/scripts/matrix.py" brief.json --audit candidate.json
```

- The JSON array goes to standard output. Coverage and a sample of missing pairs go to standard error. Use a fresh candidate file. Check constraints, budget, outcome and missing combinations before delivery.
- Provide 2–12 factors, each with a list of distinct nonempty strings. Use 1–100 rows and at most 20,000 combinations before exclusions. Split larger tasks by workflow. An optional `exclude` list forbids all rows matching every entry in an exclusion. The optional `required` list fixes complete rows. Keep mandated rows even if they lower coverage. Never invent constraints to improve a score.
- The planner starts with greedy coverage and tries exchanges. It is deterministic at a fixed seed and Python version. It does not prove optimality. For important gaps try more rounds (up to 50) or another seed and compare actual coverage. Prefer a required high-risk scenario to a marginal score gain.
- If tools are unavailable, remove impossible rows, place required checks first and repeatedly choose a row covering the most untested pairs. A complete pair count still says nothing about untested sequences, interactions of three or more factors or real-world defect rates.
