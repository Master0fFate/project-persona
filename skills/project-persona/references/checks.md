# Check the task against evidence

## Use the right test

| Material | First pass | Challenge and limit |
|---|---|---|
| Phone or website | Start at the actual entry point. Give a goal without naming controls. Capture first action, first uncertainty, recovery and proof of completion. | Repeat with one realistic constraint, such as a small screen, interruption or long name. On a static screen, report visible cues only. A missing cue does not prove a feature is missing. |
| Beginner experience | Use No Help. Keep all three at the same uncoached start. Let someone stop, call for help or take a wrong turn. | After recording the stop, offer one ordinary hint if useful. Keep assisted completion separate. If the task includes setup, test discovery, install, permissions and first useful result where available. |
| Access | Match actual tools to the task. Record viewport, zoom, input mode, focus sequence or speech output as applicable. | Inspect the failure and recovery states. Distinguish markup, tree, keyboard and assistive technology results. Never claim an assistive technology test from visual inspection. |
| Application or service | Follow one real input through validation, mutation, response and visible result. Trace the contract at each boundary. | Pair a difficult case with a valid neighbor. Try a retry, cancellation, stale response, empty record or change in scale as relevant. Check persistent effects, not just status. |
| Large codebase | Inventory entry points and changed contracts. Divide the highest-risk paths among qualified engineers. Record tested, inspected and untouched areas. | Include tests that could fail even when the happy path works. For performance compare equivalent output, input size, conditions, repetitions and variation. No speed claim without measurement. |
| Report, AI answer, chart or instructions | Rebuild one consequential claim from the primary input. Execute one example if safe. Inspect the final format. | Change one decisive fact or remove a prerequisite. Trace repeated sources to their origin. Flag support, contradiction and missing evidence separately. |
| Personal decision | Extract the person's priorities and non-negotiable constraints. Compare viable options, including staying put. Sketch an ordinary week in each. | Change the strongest assumption. Show which condition reverses the choice. Offer a reversible experiment. Never invent weights, feelings or a single correct life choice. |
| Market or business thesis | Use dated primary evidence, comparable periods, explicit units and an as-of time. Distinguish supplied assumptions from independently checked facts. | Stress fees, liquidity, timing, downside or delayed cash as relevant. Give a sensitivity range and a condition that invalidates the idea. No trade execution or guarantees. |
| Privacy and assurance | Compare supplied promises, procedures, owners, exceptions and dated records. | Mark documentary gaps. Restrict work to governance, staff communication and tabletop review. |

For material financial, legal, medical, safety or security claims, verify current facts against relevant authoritative sources and cite them. If evidence is insufficient, bound the answer to supported observations and identify the missing information. A role title never supplies authority.

## Classify each claim separately

- **Observed** means a specific supplied artifact or a completed test shows it. Give the relevant screen, line, input, log, calculation or source. Identify whether the evidence is static, executed or supplied by the user.
- **Inferred** means a cause or consequence fits the evidence. Give a credible alternative and the smallest test that separates them.
- **Simulated** means a predicted choice, expectation, preference or hesitation. Show which experience and visible cue support it. Never convert the number of personas into survey statistics or make up timings.
- **Untested** means a missing state, device, permission, artifact or fact limits the conclusion. Explain what would settle it.

Keep an internal record per material issue. Include an ID, task, affected person, condition, steps, expectation and its basis, actual result, evidence locator, impact, alternative explanation, fix owner, acceptance test and status. Retain the same ID across revisions. Merge only when cause and remedy match. For large runs, return a compact table with enough detail to repeat the checks. Do not print empty fields.

**Priority depends on impact and recovery.** Lead with an incorrect commitment, data loss or blocked core task. Next show a serious error or a costly workaround. Then show recoverable friction or polish. Keep the strength of the evidence separate. A potentially severe guess calls for an early test, not a confirmed blocker. Different audiences may need different solutions.

## Close the loop

1. Preserve the baseline. State what the broken behavior would produce for the proposed retest. If it would pass, use the original failure or design a better check. For a finding derived from a prediction, verify the underlying behavior before treating it as a defect. Do not silently turn a suggested preference into a requirement.
2. Share a neutral reproduction, expected outcome and boundary with the qualified worker. Keep the user role unchanged. Use separate files or serialize edits. Check the combined result.
3. Repeat the failure, a control that should still work, and the original goal. Report **verified** only for checks actually passed. Otherwise use **changed, unverified**, **still failing**, **open** or **blocked** and give the missing check. Reuse an original tester for recovery. For a fresh first impression use a new unbriefed person and label it as another simulation.
4. Stop when every material issue has a result or a specific unresolved check. Report new regressions before optional polish.

## Examples of useful evidence

**One carton counted twice**
The scanner showed “2 of 2” after two passes of label 41. Box 42 was still on the shelf. The picker would stop and recount. A second beep is an observation if captured. A storage bug is only a hypothesis. Ask a qualified engineer to compare the displayed count with the saved count. If the requirement is one count per distinct carton, verify that 41, 41, 42 yields 1, 1, 2. Also try two different products with the same local serial.

**Unclear starting point**
The supplied screen shows hours and an overflow icon. No booking action is visible. A new touchscreen user may ask for help here. The next screen is unknown. Try a labeled booking action and test a fresh unaided attempt. Do not claim that booking is broken.

**Decision depends on one input**
Under the supplied assumptions a new job adds 300 per month after commuting. Childcare is unknown. At 300 per month for additional care, the cash advantage disappears. Ask for the schedule or a trial week before ranking the options. Keep family time as a separate consideration.
