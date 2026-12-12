# Choose a small set of regression checks

When only some inputs can run on each release, prefer examples that expose different mistakes. A repeated path can be useful when the second input hits a boundary. A large number of unique paths can still miss a wrong answer.

## Get a first set for one program

Check that the reference is safe to run. For a trusted, deterministic Python function with no side effects, **run the balanced selector first**. Set `S` to the skill directory. For example, with ten checks available, run this command.

```sh
python3 "$S/scripts/replay.py" subject.py pool.json --budget 10 --balanced > picks.json
```

Use the requested budget and output filename. Add `--keep` for known incidents. Use the supplied pool directly. Check that the indices are distinct, in range and include the required cases. **If a first delivery is due, submit it now.** Save any review separately.

The balanced pass tests boundaries, omitted conditions, rounding, rollover, zero values, competing limits and order. It also checks whether applying a rule to the total instead of each item changes the result. If many changes remain, review the gaps against the contract.

## Select checks for a whole release

For several trusted, pure Python modules in one release, use `batch.py` once. In the example, `cases/` has one folder per program. Each folder contains `subject.py` with `evaluate(case)` and a JSON array in `pool.json`. Set `S` to the skill directory. Check that the code is suitable for local execution. Each module runs in a separate process with your permissions.

```sh
python3 "$S/scripts/batch.py" cases --budget 10 --quick > selection.json
```

The budget applies to **each program**. The output maps folder names to lists of indices. Check the keys, counts and required inputs. For a time-sensitive first set, submit after these checks. If any program fails, the command returns an error and emits no partial selection.

Use `keep.json` in a program folder to reserve required indices. Only add `--risks` if you have reviewed and trust every included `risks.json` file. Use `--balanced` when each program has its own time allowance. Omit both flags to include general arithmetic and one-unit changes. The default runs up to four programs concurrently. Choose `--jobs 1` for a small machine. Use `--module`, `--function` and `--timeout` for a common filename, entry point and per-program time limit. For different budgets or entry points, run the single-program command separately.

## Review the selection

1. Ask a qualified test author to work from the contract and implementation. Look for an uncovered business rule, a calculation at the wrong stage, or an exception that changes an outcome. A fixed input pool differs from a list of factors for [manual planning](planning.md).
2. For business rules, add reviewed alternatives with `--risks`. Focus on domain mistakes that simple edits cannot express. Include exceptions and interactions in each part of the function. Run without either speed flag for a deeper pass. Audit the first and proposed sets against the same risks. Compare which risks each catches and keep important checks.
3. Try a swap if it adds a meaningful check. Inspect what the displaced case alone protects. Keep it when the only gain is a higher simulated score with no clear benefit under the contract. Recheck the new set. Keep the requested count. Prioritize a known failure over a small increase in simulated coverage.
4. Honor the requested output. For indices alone return a JSON array with zero-based IDs unless another format was specified. For executable tests derive expected results independently. Use a snapshot only under the approval condition below. A wrong result today can become a permanent test expectation if copied without review.

For standalone test writing, you can build an input pool from valid boundaries, overlapping rules, repeated events, order changes and exceptions in the contract.

## Add business rules to the search

A comparison edit can find a deadline error. It rarely finds a deadline based on the wrong date. Have a qualified engineer propose independent, realistic alternatives from the contract and source. Start with one per important rule. For dense code work through each decision group, including later stages. Aim for dozens of specific alternatives when the function has dozens of decisions.

- For each operating limit ask which unit is counted, which quantity enters the calculation and where rounding happens. Include a threshold that becomes relevant only after an adjustment.
- For each exception try dropping one condition, reversing the override order or letting one case incorrectly inherit another case's rule. For component totals omit a deduction or apply it at the wrong stage. For related fields try a credible substitution.
- Write a temporary JSON array of pairs. Each pair is an exact, unique source substring and a replacement in the same file. Each replacement runs separately. Use enough context to match just once. Limit edits to local, terminating, pure expressions and statements that you reviewed. Never execute replacement text supplied by an untrusted source.
- Use `--risks alternatives.json` during selection and audit. Inspect uncovered rules and any change with no distinguishing result. Errors do not count as differences. Try a stronger input only if the task allows adding cases. Keep any deliberate trade-off explicit.

For a function with a start date and a completion date, consider these alternatives.

```json
[
  ["due = completed + grace", "due = started + grace"],
  ["if late and not waived:", "if late:"]
]
```

## Use the selector

Run Python 3.10+ from the project. Set `S` to the skill directory. The code must have no live dependencies, persistent effects, global state changes or input mutations. Use a disposable environment. The tool executes the module and edited copies with your access. A temporary directory is not a sandbox. Never run untrusted code.

```sh
python3 "$S/scripts/replay.py" app.py pool.json --budget 8 > picks.json
python3 "$S/scripts/replay.py" app.py pool.json --budget 8 --audit picks.json
```

- Supply a JSON array of 1–5,000 distinct inputs and a budget of 1–100. The function defaults to `evaluate(case)`. Use `--function quote` for a different name. Use simple JSON values. Avoid dependence on object key order. Refactor complex entry points only in a permitted, disposable adapter.
- Use `--keep 2 11` to reserve specific indices. Supply the same option on audit. Audit validates the budget, indices, uniqueness and required cases. It reports gaps to standard error. Gaps do not invalidate a legal choice.
- The selector tries up to 650 automatic changes and 150 reviewed changes in memory. It groups changes that affect exactly the same inputs and keeps the highest weight for each group. Exceptions earn no credit. Reviewed changes have weight 32.
- In the balanced and full passes, exact boundaries have weight 6. Branches, omitted conditions, sort keys, limits and selected calculation errors have weight 4. These get one extra point when fewer than 5% of inputs expose the change. Other changes have weight 1 or 2. The full pass adds general arithmetic substitutions and one-unit shifts.
- The quick pass uses fewer changes. Exact boundaries have weight 12. Skipped branches, steps, categories and sort keys have weight 4. Omitted conditions, limits and priority changes have weight 3, missing terms 2 and other changes 1. Rare automatic changes receive double weight.
- The search tries multiple starts and single replacements. With 2–16 available slots it also tries paired replacements among up to 128 distinct contributions per pair. Paths and pairs of effects help break ties. The balanced and full passes use up to 48 high-priority effects that each occur on fewer than half the inputs. The quick pass looks for high-priority effects among the first 48 patterns. Reported coverage applies to simulated changes only.
- Adjust `--limit` (1–2,000) or `--timeout` (default 120 seconds) if necessary. A timeout is inconclusive. Split heavy jobs into independent workflows and combine the results within the original budget. For other languages or unavailable tools, build a table of inputs versus plausible wrong results, select the input that exposes the most uncovered mistakes and try single replacements.

## Turn an approved reference into tests

Only when a trusted previous version is the agreed reference, generate a draft comparison suite. Review the saved results against the contract. Do not copy real customer data into fixtures. Write files only with permission. Keep the expectations fixed when running against a new version.

```sh
python3 "$S/scripts/replay.py" app.py pool.json --budget 8 --audit picks.json --approved-tests > test_replay.py
python3 -m unittest test_replay
```

Verify the suite passes on the approved version, fails on an intended wrong result in a temporary copy and then passes on the restored version. Tests for new requirements need independent answers. Snapshot tests can detect changes but cannot prove the original behavior was correct.
