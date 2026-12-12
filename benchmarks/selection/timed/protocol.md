# Timed regression selection

Can an assistant deliver a stronger set of ten checks in less time? Measure time and detection on the **same submission**.

## Design

Two independent agents wrote two programs each. Each program has 1,800 eligible inputs, a contract, an approved implementation and 48 hand-written changes. Validate each change over the whole pool with the existing [scorer](../score.py). Every change must have a nonempty, distinct set of inputs that produce different JSON. Require zero exceptions in the fixtures. Use all four tasks and all 192 changes. These are synthetic problems.

Use the published selection tasks for development. Freeze the new tasks, method, scoring rules and protocol before collecting submissions. Keep the new fault definitions out of selection and development. Eight fresh contexts of the same default model complete four pairs. No author selects cases. Each pair gets the same public materials, time request and access to local Python. Only the Project Persona condition gets the skill. Both can write helpers. The participants know which tools they have. Separate folders and instructions limit access. They do not enforce isolation at the operating system level.

## Collection

1. Run `python3 prepare.py <empty-directory>` here. Follow the printed order (rail, stock, streaming, water). Start Standard first for rail and streaming, Project Persona first for stock and water. The two assistants in a pair may run concurrently.
2. Give each fresh assistant only this launch message, replacing the path.

   > Work only in <folder>. As your first action, run `cd <folder> && python3 clock.py start` before reading any files. Follow the instructions it prints. No other sources, delegation or external actions.

3. The clock reveals the condition and [task](assignment.txt). Allow one first set and one reviewed set. Never disclose a score before both phases and all pairs finish. Keep all submissions, including late or unchanged sets. Recheck with `python3 prepare.py <directory> --check`. Archive the two JSON arrays and their receipts per folder.
4. Times run from reveal through each submission, including model and tool latency. Exclude agent launch, chat after submission and independent grading. Review time includes the first pass. Do not add the two phases together.

## Decision

- The primary comparison uses each first delivery. One minute per program is a target. Score late sets as submitted and report their actual times. The practical targets are at least 10 percentage points more detections and at least 20% less total time. Report each measure separately. Require all eight selections to be valid for a speed claim.
- The second comparison tests whether any advantage lasts after unrestricted review. Score the reviewed set alone under the same ten-check limit. Report all four pairs, even regressions. The same 192 changes recur. Never pool the phases or choose the better submission.
- A detection requires a different public JSON result on at least one selected input. No credit for exceptions or duplicate detections. Score an invalid set zero. Use the same grader for both arms. Verify with executable snapshot tests on the clean and changed code. Publish paired outcomes, missed changes and the uniform random expectation.
- For each arm, accumulate elapsed seconds and detected faults in task order. Each point represents a completed selection. The chart plots time spent preparing checks, excluding test execution. Use exact timestamps before rounding. This is a descriptive trial with one pair per program. It cannot establish significance, production defect rates or a general speedup.

## Repeat on the published tasks

The repeat uses these same four public programs as a development benchmark. We examined descriptions of missed faults and compared several general probe families, priorities and tie breakers using program scores. The selector receives only the approved function and candidate inputs. It has no task names, stored answers or fault files. The repeat tests performance on known programs. It cannot measure transfer to unseen programs.

Freeze the implementation and this protocol before collecting submissions. Use eight fresh contexts, the same paired launch order, assignment, clock, input manifest, ten checks, scoring rules and two phases. Two other assistants reviewed general algorithm choices before the freeze. They do not select tests. Do not send any trial participant a score, another submission or a development result.

Report the first selection against both the fresh Standard and the published Standard score of 164. The comparison with fresh Standard determines the paired result and the two practical targets above. Report review separately. Keep every submission under `rerun/submissions` and use `verify.py --rerun` and `chart.py --rerun` for that archive. Keep the two trials separate.
