# Design tests that detect wrong results

For a qualified engineer writing regression tests against an approved reference before a refactor, start with [preserve.md](preserve.md). Use the bundled generator when the domain permits it.

For an engineering assignment, turn the public contract into executable checks. For a read-only review do this in memory or a disposable copy if allowed. Never leave changes in the project unless requested. A user persona can describe the effect. Only a qualified technical participant should write or run code.

When selecting existing inputs, reducing a suite or working with an approved reference, start with [replay.md](replay.md). A small selection should catch different failures. Apply the same rule to the witnesses below. If you generate many candidate inputs for a pure function, use the tool to find unusually informative candidates, then derive the expected answers independently.

## 1. Predict the result before testing it

- Extract the outcome, units, identities, boundaries, ordering, defaults, errors, persistence and side effects. Write a short rule → discriminating input → expected result map. Respect documented input limits. Mark genuinely ambiguous expectations.
- For each important rule, name a plausible *wrong* interpretation. Work backward to a small input on which the answers differ. Calculate the expected result independently of the current function. Use hand-worked examples, a clearer independent model or a required relation between runs. Never read the current output into a golden test without an independent check.
- Assign the domain person the meaning of success, the implementer the likely failure path and the test author the smallest counterexample. In solo mode separate these passes. Do not copy the implementer's algorithm into the expected result.

## 2. Make the cases distinguish the alternatives

Choose useful rows. Avoid mechanical checklists.

| Risk | Discriminating check |
|---|---|
| A threshold | Compare just below, exactly on and just above in the smallest allowed unit. Measure at the stage where the rule applies. Make a prior step push the value across the boundary. |
| Two rules overlap | Exercise A only, B only, both, neither. Choose values where A then B differs from B then A. Include an exception inside an otherwise valid case. |
| A collection or grouping | Combine two distinct identities sharing a value, one repeated identity, and a similar but unrelated record. When identity is exact, vary the grouping key and filter key separately. Try case, whitespace or type differences only when allowed. Permute irrelevant order. Check empty and nonempty results. |
| Time or range | Hit both endpoints, include a spanning interval, adjacent and overlapping intervals, and a gap. Confirm what happens when the final interval ends. |
| A calculation | Compare exact hand totals, component values and units. Include a halfway value, per-item versus aggregate rounding, and a value affected by caps or exclusions. Check missing versus zero. |
| State and retries | Start fresh per sequence. Compare ordinary use, failure → retry, repeat after a later action, reversed order and a second independent object. Check intermediate and terminal results. Try one more valid action after failure. |
| Side effects | Compare inputs before and after against a deep snapshot. Verify the saved result through a fresh view. Include a no-op that must leave the state intact. |

For a small domain, use tables, bounded combinations or sequences in increasing length. A short loop can exercise many cases with one clear invariant. Include identifying input in assertion failures. Check the full public result where feasible. For concurrency use a controlled handoff to exercise legal orders. A serial retry cannot prove a race.

**Example.** A drawing app accepts two distinct swatches. Adding an existing color must return `same` even when full. Compare red → green → red with red → green → blue. Both leave two colors. Only blue should return `full`. If saving red fails, adding red again must save it. A correct error message can hide a cache that suppresses the retry.

## Check the shape of the result

- A failure can replace a full result with a different set of fields. Compare the entire expected object before reading its fields. For a partial check, assert membership before each required lookup or use `self.assertEqual(result.get("total", object()), expected_total)`. A unique sentinel distinguishes missing from a valid null value. Check the type before comparing calculated values.
- Never wrap the call to the product in a broad exception handler. An implementation exception requires investigation. Diagnose and repair brittle tests that crash while reporting the mismatch.

## 3. Test the tests and repair gaps

1. Run the clean suite. Preserve genuine failures. Verify that tests actually ran. Check a representative failure manually.
2. When writing a regression suite for one **trusted, isolated, pure Python module** with standalone standard-library unittest tests, run the bundled check below if feasible. It makes small local edits in temporary copies and checks whether tests notice. It requires Python 3.9 or later. Each trial executes code with the current user's access. Temporary folders are not a sandbox. Never use on untrusted code, live systems, external services, or code with persistent side effects.
3. For each consequential unchallenged change, predict an input where that edit would matter. Add an independent assertion if the contract requires it. A surviving change can be equivalent, impossible on valid inputs or unspecified. Do not change the contract to chase a score. A different input on which the original error also passes is not sufficient.
4. Repeat on the same module and clean suite until specific gaps are closed or no useful distinction remains. For other stacks, use an existing local equivalent or manually try an incorrect result on a disposable fixture. Never change the actual product just to demonstrate a test failure.
5. Keep the final suite readable. Report checks, clean failures, untested paths and limits. Do not infer real-world reliability from a synthetic score.

```sh
python3 "$S/scripts/challenge.py" path/to/module.py path/to/test_module.py
```

The test file must import the module by its filename stem. It copies the module and suite. Add `--fixtures cases.json more.json` for explicitly selected data beside the tests. The tool uses isolated interpreters and reports source lines. A test error is inconclusive even if another assertion failed. Investigate test errors first. It tries up to 80 edits with a 4-second timeout per edit. Lower these with `--limit` and `--timeout` as needed. A timeout, changed test discovery or failed import is inconclusive. The tool changes ordinary comparison, control-flow, arithmetic and collection behavior. Also challenge domain-specific alternatives that mechanical edits cannot express.
