# Choose a small set of regression checks

When only some inputs can run on each release, prefer examples that expose different mistakes. A repeated path can be useful when the second input hits a boundary. A large number of unique paths can still miss a wrong answer.

## Choose the inputs

1. Ask a qualified test author, such as Sam Rivera with the `tests` scope, to inspect the contract, candidate inputs and implementation. Establish the budget, output format and any non-negotiable failures. Distinguish an input pool from a list of factors for [manual planning](planning.md).
2. Use the bundled selector below for trusted, deterministic, self-contained Python code. It takes one JSON input at a time and compares the full JSON return value. Use the supplied pool directly. For standalone test writing, you can build an input pool from valid boundaries, overlapping rules, repeated events, order changes and exceptions in the contract.
3. Keep required examples with `--keep`. Review the selection against the requirements. Look for an omitted interaction, an incorrect order of operations, or a business exception a small edit cannot model. Try a swap if it adds a meaningful check. Recheck the new set. Keep the requested count. Prioritize a known failure over a small increase in simulated coverage.
4. Honor the requested output. For indices alone return a JSON array with zero-based IDs unless another format was specified. For executable tests derive expected results independently. Use a snapshot only under the approval condition below. A wrong result today can become a permanent test expectation if copied without review.

## Use the selector

Run Python 3.10+ from the project. Set `S` to the skill directory. The code must have no live dependencies, persistent effects, global state changes or input mutations. Use a disposable environment. The tool executes the module and edited copies with your access. A temporary directory is not a sandbox. Never run untrusted code.

```sh
python3 "$S/scripts/replay.py" app.py pool.json --budget 8 > picks.json
python3 "$S/scripts/replay.py" app.py pool.json --budget 8 --audit picks.json
```

- Supply a JSON array of 1–5,000 distinct inputs and a budget of 1–100. The function defaults to `evaluate(case)`. Use `--function quote` for a different name. Use simple JSON values. Avoid dependence on object key order. Refactor complex entry points only in a permitted, disposable adapter.
- Use `--keep 2 11` to reserve specific indices. Supply the same option on audit. Audit validates the budget, indices, uniqueness and required cases. It reports gaps to standard error. Gaps do not invalidate a legal choice.
- The selector tries up to 400 small code changes in memory. It groups changes that affect exactly the same inputs. Exceptions earn no credit. It maximizes distinct observable changes using multiple starting sets and swaps. It prefers varied execution paths on ties. The result is a heuristic. Reported coverage applies to these simulated changes only.
- Adjust `--limit` (1–2,000) or `--timeout` (default 90 seconds) if necessary. A timeout is inconclusive. Split heavy jobs into independent workflows and combine the results within the original budget. For other languages or unavailable tools, build a table of inputs versus plausible wrong results, select the input that exposes the most uncovered mistakes and try single replacements.

## Turn an approved reference into tests

Only when a trusted previous version is the agreed reference, generate a draft comparison suite. Review the saved results against the contract. Do not copy real customer data into fixtures. Write files only with permission. Keep the expectations fixed when running against a new version.

```sh
python3 "$S/scripts/replay.py" app.py pool.json --budget 8 --audit picks.json --approved-tests > test_replay.py
python3 -m unittest test_replay
```

Verify the suite passes on the approved version, fails on an intended wrong result in a temporary copy and then passes on the restored version. Tests for new requirements need independent answers. Snapshot tests can detect changes but cannot prove the original behavior was correct.
