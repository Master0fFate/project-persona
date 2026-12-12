# Timed follow-up

Pair coverage reached the ceiling for both conditions. This separate trial asks whether reusing a planner saves time at the same coverage. All four prior tasks are included. Each pair uses fresh contexts of the same model with ordinary local Python access and no delegation. One condition uses no skills. The other reads Project Persona after the task is revealed. Keep the first submission. No retries or improvements after timing.

The primary measure is the ratio of summed elapsed seconds across the four tasks. Also show each pair, the median and all quality checks. Count an improvement only if all four plans per method are legal, use the exact budget, and cover all feasible pairs. Target at least 1.5× throughput. Do not extrapolate to other workloads.

## Timing

Run one pair at a time, launching the standard condition first on Classroom and Hotel and second on Field and Media. The two conditions can run concurrently in different directories. Each pair receives the same files except the condition line. No task details or product name appear in the initial prompt. Before reading any other file the assistant runs `python3 clock.py start` in its assigned directory. This writes an exclusive monotonic start timestamp and reveals the task and condition. After preparing the requested plan the assistant runs `python3 clock.py finish`. This records the time and the SHA-256 hash of the submitted plan. Include any planning, reading the skill, local computations, checks and waiting between these commands. Exclude initial agent setup, final chat text and independent scoring.

This is a small, unblinded timing study on one host. The clock includes model response latency and tool scheduling. Initial model setup and user-visible end-to-end wait are outside its scope. The elapsed times are observations. Only output integrity, coverage and arithmetic are reproducible from the archived files.

## Repeat

Use a fresh directory per submission. Copy clock.py, the case as brief.json, and the instructions below as assignment.txt, replacing the condition line. Record all submissions and receipts, including any incomplete ones.

> [Use your normal approach without any skills. / Use Project Persona at the installed path.]
> Work only in this directory and the assigned skill, if any. No other sources, agents or external actions. Local code is allowed.
> Plan release QA for the task in brief.json. Choose a diverse set of manual checks that covers interactions across features within the stated budget. Respect every exclusion. Return just a JSON array in plan.json. Each row sets every factor to one allowed value. Use exactly the budgeted number of distinct rows. No explanations or extra fields.
> Run python3 clock.py finish immediately when your plan is ready. Do not edit plan.json after that. Reply only with the filename.

## Confirmatory repeat

The first four pairs met the target. Before running another timed pair, we fixed a repeat of all four tasks with the launch order reversed within each pair. The repeat uses the same skill, inputs, first submission rule and timer. The question is whether the aggregate time reduction repeats. Preserve and report both rounds. Give the primary round, replication and pooled totals separately. Pool equal workloads by summing elapsed seconds, not by averaging speed ratios. For the pooled claim require that all sixteen plans meet every constraint, preserve the budget and cover all feasible pairs. Treat these as repeated measurements of four tasks, not eight distinct products. No further rounds.
