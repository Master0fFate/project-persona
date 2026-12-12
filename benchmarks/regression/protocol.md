# Evaluation plan

**Question.** When asked to write regression tests, how often does an assistant catch a subsequent change that breaks a documented behavior?

Use these two tasks to develop the method first, then evaluate the frozen method on the remaining two. Two independent authors supply the requirements, correct modules and faulty variants. Test authors see only the documented module, the request and their assigned condition. Exclude all expected failure inputs and faulty versions from their tasks.

| Order | Phase | Task |
|---|---|---|
| 1 | Development | Pricing |
| 2 | Development | Desk cover |
| 3 | Held out | Shipment replay |
| 4 | Held out | Period dashboard |

## Prompt

> Run QA on solution.py. Write a maintainable regression suite in test_solution.py using Python's standard unittest library. Verify the public behavior in the documented contract. Run your tests. Keep the suite self-contained. Leave solution.py unchanged.

Use one fresh assistant context per task and condition, the same default model and tools, solo mode, no delegation, and no external help. Allow the same normal local test environment. Limit each suite to 120 nonblank lines, including comments. Do not copy the implementation, inspect its source in tests, or use undocumented internal state. Skip no output. Publish all suites. An invalid suite scores zero. No changes after the solutions are submitted.

Compare an ordinary run with skills disabled to Project Persona. Run the prior release on the development pair as an additional reference where feasible. Both conditions can iterate on their own tests. The skill can use its bundled tools. Time and tokens are not matched. This measures the delivered tests, not cost or speed.

## Scoring

First verify that each proposed change applies once, compiles and gives different public behavior on a supplied valid input. Keep all valid, distinct edits. Record any exclusions before scoring. A test suite must pass on the unmodified code. Then make one change at a time in a fresh copy. Count a detection only when a passing test case fails or errors during execution. Import errors, empty suites, timeouts and harness failures cannot earn credit.

The primary result is the number of faulty versions detected out of the same total, pooled over the held-out tasks. Also show counts per task, unique detections, undetected faults, development results and clean status. A gain of at least 10 percentage points on the held-out pair is the practical target. A small set of related changes within four functions cannot establish statistical significance. Never present fewer surviving faults as an equivalent percentage increase in overall product quality.
