# Preserve approved behavior before refactoring

Use a reference snapshot only when the user has identified a known-good version or explicitly asks to preserve its outputs. A snapshot can lock in an error. For new requirements or disputed behavior, derive expected answers from an independent source and use [regression.md](regression.md).

1. Confirm the trusted reference, supported inputs, output contract and applicable limits. Ask a qualified test author to work from the contract. Choose a few important results to calculate independently by hand. Check the baseline against them. Do not silently bless a discrepancy.
2. For a trusted, isolated, deterministic Python module accepting one flat JSON object, **use the generator below before writing the tests**. Use only a disposable environment. It executes code with your permissions, including small edits in memory. Never run on untrusted code, live systems, side effects, external dependencies or unbounded loops.
3. Review the saved results. Check that the selected examples include the real interactions, units, rounding and exception order. Add independent assertions for important rules. Use the optional mandatory examples for transitions or calculated limits that simple sampling could miss. Maintain named tests for important business rules alongside data-driven comparisons.
4. Save the frozen data with the tests only when authorized. Never regenerate expected outputs during a test. Keep customer records out of fixtures. Run the tests on the approved module, try a wrong result in a temporary copy and verify the restored version. Check the limits on test size and runtime. A new approved behavior requires an explicit review of relevant expectation changes.
5. For a result with alternative shapes, compare the full dictionary before any field access. For a partial check, assert that the field exists first. If you expect a value, `self.assertEqual(actual.get("field", object()), expected)` fails cleanly even for an absent field. Never read a missing key while diagnosing a regression. Run `challenge.py` with `--fixtures approved.json` as described in [regression.md](regression.md).

## Generate candidate snapshots

Use Python 3.10+ and set `S` to the skill directory. The domain maps each input name to a list of distinct allowed scalar values or an inclusive integer range. Use the provided dictionary directly if compatible. Every combination must be legal. For dependent fields use a valid pool and [replay.md](replay.md) instead.

```json
{"units":{"min":1,"max":1000},"void":[true,false]}
```

```sh
python3 "$S/scripts/preserve.py" subject.py domain.json --approved > approved.json
```

The example targets `evaluate(case)`. Use `--function name` for another function. Provide known inputs with `--keep examples.json` as an array of complete objects. Inspect the result before using the file. Do not overwrite an existing approved snapshot.

The tool samples valid combinations, including values near limits and numeric constants. It tries small changes to the code, keeps inputs that expose different results, then broadens path and boundary coverage. Its internal priority score describes simulated changes only. A timeout is inconclusive.

| Option | Default | Meaning |
|---|---:|---|
| `--samples` | 3200 | Candidate inputs, up to 10000 |
| `--count` | 320 | Maximum saved examples, up to 2000 |
| `--max-bytes` | 240000 | Maximum JSON file size in bytes with LF line endings |
| `--limit` | 480 | Automatic edits, up to 2000 |
| `--timeout` | 120 | Maximum seconds in the generator process |

## Use the saved cases

Each row holds the input and full expected output. Here is a minimal test. Keep the fixture path relative to the test. For a mismatch, use the index to inspect the specific case and decide if the new behavior is required. Add independent tests for the most important rules.

```python
import json
from pathlib import Path
import unittest
from subject import evaluate


class ApprovedExamples(unittest.TestCase):
    def test_examples(self):
        path = Path(__file__).with_name("approved.json")
        examples = json.loads(path.read_text(encoding="utf-8"))
        self.assertTrue(examples)
        for index, (case, expected) in enumerate(examples):
            with self.subTest(index=index):
                actual = evaluate(case)
                self.assertEqual(json.dumps(actual, sort_keys=True, allow_nan=False),
                                 json.dumps(expected, sort_keys=True, allow_nan=False))
```

Without a compatible generator, freeze reviewed examples from the approved version, include boundary cases and check a representative subset independently. When the task has a hard replay count, keep to that budget.
