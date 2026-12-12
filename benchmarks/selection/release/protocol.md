# Regression selection for a whole release

The [first single-program trial](../timed/study.md) found a faster first pass and fewer detections. In practice, one release can affect several programs. We added a batch command to reuse the same selector across a directory. Does that help an assistant choose checks for a whole release?

## Scope

- Use every published pool from the [four smaller](../README.md) and [three larger](../large/README.md) programs. Reuse their exact inputs, 240 changes and grading rules. Require ten different inputs per program, 70 per submission. Neither arm gets faults or past submissions.
- These are development programs. The participants have not selected checks for them. The selector developer has used them. This is a separate comparison at a different workload. Keep all single-program scores available.
- Use three paired runs of the same seven programs. Reuse the six available assistants from the stock, streaming and water tasks, paired as before. Each stays in its own condition. No assistant gets any score or another submission. Each receives only the new task folder. The assistants retain their own experience from one other program. The repeated trials share all faults and cannot establish generality.
- The one-minute target applies to the whole release, since the seven sets go to the test runner together. Both sides can write and run local code in parallel. There is no cutoff or late penalty. Always report actual elapsed time. The only difference in the materials is the assigned skill and its condition line.

## Collection and scoring

1. Freeze the command, fixtures, assignment and rules before collecting any selections. Run `python3 release.py --prepare <empty-directory>`. The program checks the archived input hashes. Give each folder to one participant in printed order. Start each pair together, alternating which condition starts first. Send only the following request after replacing the path.

   > New independent task in <folder>. As your first action, run `cd <folder> && python3 clock.py start` before reading files. Follow the printed instructions. Use only this new folder. No other sources, delegation or external actions.

2. Keep the first submission. The timer covers task reveal to submission, including reading, computation and tool latency. Exclude setup, final chat text and independent verification. Recheck with `python3 release.py --check <directory>`. Archive each selection and its receipt. Grade only after all six submissions. Do not retry or select runs.
3. Grade each module with the same [scorer](../score.py). An invalid module scores zero. An invalid outer object scores zero for the release. A valid selection earns one detection per changed version whose public JSON differs for at least one check. An exception earns no credit. Confirm counts with executable tests. Report paired outcomes and per-run scores. Count the same fault at most once per program per run.
4. Compare the pooled detection rate and the ratio of summed times. The practical targets are at least 10 percentage points more detections and at least 20% less time. Require valid complete submissions for both claims and a positive detection difference in all three pairs for the detection target. Report the two outcomes separately. Plot cumulative elapsed seconds and detections at each completed release. Each of the 240 faults appears three times. Do not add any other trials to these numbers.
