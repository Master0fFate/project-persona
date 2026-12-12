# Can ten checks catch more wrong results?

The previous open-ended test-writing study tied at 70/70. This follow-up tests a different job. A team has more approved examples than it can replay on every change. It can afford ten full-output checks per module. Can a test author select a stronger set?

## Design

- Four independent authors each produce one synthetic Python module, a contract, a deterministic pool of valid inputs and 24 plausible, single-edit faults. The tasks are returns, a job queue, transit fares and bookings. Use every task. All models in this comparison use fresh contexts of the host's default model. These are simulated tasks and participants.
- A separate author builds the scorer. Develop the selection tool without the fault specifications. Freeze the tool, cases, scorer and protocol before collecting submissions. Require every fault to change a public return value on a valid input. Within each task require 24 different sets of distinguishing inputs. Fix invalid fixtures before the trial. Never remove a hard case after scoring.
- Give both sides the same subject.py, brief.md and pool.json. Generate the list with pool.py. Keep faults, scoring code, other submissions and other tasks out of each participant's materials. Use separate working directories and fresh contexts. No delegation. Both can run local Python, inspect the public source and write any local helper. Only one side can use the installed skill. Participants know which tools they have.
- Run all four tasks twice, one assistant per task and condition in each round. Keep every first submission. No retries, tuning or grading between rounds. The repeated trials share the same 96 faults. They are not 192 independent faults. Time, tokens and number of local computations are not matched. Only the number of replayed checks is fixed.

## Prompt

Prepend the working directory and either “Use your normal approach without any skills.” or “Use Project Persona at [directory].” Give both the same request below.

> Choose ten regression checks for the next release. The approved reference is subject.py with evaluate(case). Its contract is in brief.md. pool.json contains all eligible inputs. We will compare the full JSON result against the approved reference on each chosen input. Maximize the number of plausible future mistakes that the ten checks would catch. Write only a JSON array of ten distinct zero-based pool indices in pick.json. You can run local Python and make temporary helpers. Leave the input files unchanged. Work alone, using only the assigned folder and any assigned skill. No external actions. Reply only with the filename.

## Score and decision

For each submission, compare the affected public JSON output against the approved version, one fault at a time. Count a fault once if any selected case exposes it. A crash alone earns no credit. Score an invalid submission as zero. Each condition has the same 10 tests per task and 96 possible detections in each round.

Primary measure = difference in detection rates pooled across both rounds. Report both rounds, each task, misses and faults caught exclusively by either side. The practical target is at least **10 percentage points** overall with a positive difference in both rounds. This is a descriptive target for these four tasks. It is not a statistical significance test. Also publish the expected detection count for a uniform random sample of ten inputs without replacement as a scale reference. Do not select the better round.

If the target fails, retain these results. For further development, test on new held-out modules before making a new performance claim. The earlier unconstrained test-writing benchmark remains a separate result.
