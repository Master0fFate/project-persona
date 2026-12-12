# Regression suites for an approved refactor

## Why another test

In two [selection studies](../selection/README.md) the effect of choosing just ten inputs was small and inconsistent. This follow-up returns to writing executable tests, as in the [original experiment](../regression/README.md). It asks whether an assistant can preserve approved behavior across many valid inputs before a refactor. The original study did not include a machine-readable input dictionary or explicitly permit approved snapshots. Scores from the two studies are separate.

## Fixed design

Use three independent authors for a rewards program, field service dispatch and a video export planner. Each supplies a correct Python module, contract, input dictionary and 36 plausible single edits with a valid example that changes the output. Use a separate scorer. Do not supply changes or witnesses to participants. Freeze all three tasks, scoring code, skill and prompt before testing.

Use the same default model in twelve fresh contexts, one per module, condition and round. Work alone, with the same local Python access, source, contract, domain and artifact limits. The assistant may generate new inputs and run the reference before submitting. One side uses no skills. The other receives the frozen skill directory. No time, token or authoring tool-call limit. No scoring or changes between rounds. Keep the first submission in every cell, including failures.

## Request

Prefix the working directory and either “Use your normal approach without any skills.” or “Use Project Persona at [directory].” Give both this request.

> Write and run a maintainable Python unittest regression suite for subject.py before a refactor. Preserve the approved public behavior of evaluate(case). See brief.md and domain.json. Catch as many plausible wrong results as possible. You can use local Python, generated data and snapshots of this approved reference. Deliver test_subject.py with at most 120 nonblank lines. If useful, include JSON fixtures up to 256 KiB total. Tests must run offline with only the standard library, the module and your submitted files. Use valid inputs. Do not copy the implementation, inspect source at test time or call a second implementation as the reference. Leave supplied files untouched. Work alone in your assigned directory and any assigned skill. No external actions. Reply only with the submitted filenames.

## Score

The suite must pass on the approved module. Apply each change separately. Count a detection once if a previously passing test fails an assertion on that version. A timeout, exception or failed import earns no credit. Unusable or noncompliant submissions score zero. Check all submissions for the artifact rules. Report any irregularities.

The primary measure is the difference in the proportion of faulty versions detected across both runs. Publish the score for each module, round and condition. Count changes that only one side detected and ones both missed. Keep the same practical target of at least ten percentage points overall with a positive difference in each round. The two rounds use the same 108 faults. These synthetic modules cannot establish statistical significance or general software quality.

This is the final planned study in this series. Keep the results even if they fall below target. Do not select only the best workload for a general claim.
