# Score the Python test suites

Run `python3 score.py` from the project directory. The script uses the Python standard library. The scorer was checked with CPython 3.12. Use trusted Python files only. A temporary folder and a timeout do not prevent access to the host computer.

Use `python3 score.py --root DIR --timeout 4 --output results.json` to select the project directory, time limit in seconds per run, and output file. Relative output paths start at DIR. Read the report only after the command succeeds.

## Inputs

- Put each reference module in `cases/NAME/solution.py`. Define one public Python function.
- Put a JSON array in `cases/NAME/mutants.json`. Each object needs a unique `id`, a `description`, the exact source text in `old`, replacement text in `new`, and positional arguments in `witness`.
- Put one standard unittest module per case in `suites/GROUP/NAME.py`. Import the function from `solution`. Include groups named `baseline` and `persona`. Each additional group directory enters all comparisons.

The scorer changes one unique occurrence in the reference source per mutant. It rejects duplicate variants. The witness must change the return type, value representation, or exception type or arguments. Use deterministic functions and values with stable Python representations. The scorer stops if a witness fails validation.

## How to read results.json

Each reference run and mutant run starts a new Python process in a separate temporary directory. The hash seed and random seed are zero. A missing suite, a failed reference run, duplicate test IDs, or no passing tests makes a suite invalid. This gives it zero credit on that case.

A detection requires the same test ID to pass on the reference and fail or raise an error in the test method on a mutant. Subtests count under their parent method. Import failures, fixture errors, skips and timeouts cannot earn credit. If the run cannot confirm that all eligible tests still pass and it has no detection, its status is `inconclusive`. Review these runs before drawing conclusions.

- `summary` gives counts per group. Percentages use all mutants across all cases, including invalid and inconclusive runs.
- `cases` gives source hashes, witness outcomes, reference results, and the test IDs that detected each change.
- `paired` lists each pair of groups. It shows the case and mutant IDs detected by both, only A, only B, or neither. The difference is B's detection count minus A's. These counts describe the supplied cases. They do not measure performance on other tasks.
