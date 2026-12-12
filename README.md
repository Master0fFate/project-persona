<p align="center">
  <img src="skills/project-persona/assets/icon.svg" width="112" height="112" alt="">
</p>
<h1 align="center">Project Persona</h1>
<p align="center"><strong>Describe the job. Your AI agent picks the team.</strong></p>
<p align="center">
  <a href="#install">Install</a> &nbsp; · &nbsp;
  <a href="#try-it">Try it</a> &nbsp; · &nbsp;
  <a href="docs/roster.md">76 people &amp; 30 teams</a> &nbsp; · &nbsp;
  <a href="#benchmark">Benchmark</a>
</p>

A warehouse picker scans one box twice. The screen says the order is complete. The second box is still on the shelf.

**Project Persona turns that moment into a job for the right people.** A picker spots the mismatch. A developer fixes the count. A tester tries to break the fix. You get the result and the evidence in one answer.

You can start with an idea, a broken app or a decision. Ask for a plan, a working change, a second opinion or all three. No team names to remember.

## Install

Run this in your project with [Node.js](https://nodejs.org/) and Git installed.

```sh
npx skills add Master0fFate/project-persona
```

Choose your agent if prompted. For all your projects on this machine, add `-g`. See the [Skills CLI](https://github.com/vercel-labs/skills) for supported agents. Use Python 3.10 or later for the optional test planner, regression checks and roster tools.

## Try it

Paste this into your agent with a project open.

> Use Project Persona. Get people who rarely use a phone to try booking an appointment. Find the first point where they need help. Have a developer fix it, then ask a different person to check the result.

| Ask in your own words | What you get |
|---|---|
| “Plan the smallest version of this idea we can ship.” | A release plan with owners, dependencies and a test for completion. |
| “Build a return form for a busy stockroom.” | A working form, a task for the picker and a check of the saved result. |
| “Plan 12 manual checks across these devices and network conditions.” | A set of valid combinations, with any coverage gaps identified. |
| “Keep ten of these 800 examples for the release check.” | A short list of cases that expose different mistakes, with runnable tests for an approved Python reference. |
| “Run QA.” | Two or three relevant people check the work. They add a specialist if a question remains open. |
| “Audit this weekly report before I send it.” | A check of the source figures, the chart and the claim they support. |
| “Verify yesterday’s fix. Leave the files alone.” | A read-only verdict on the original failure and a nearby case that should still work. |

## See the handoff

For the warehouse task, the requirement is one count per physical carton. Two cartons can contain the same product.

| Person | Contribution |
|---|---|
| **Ivana Kovač** · Warehouse picker | Compares the box in her hand with the count on the screen. She stops when they disagree. |
| **Vera Stein** · Backend engineer | Checks where the count changes. If the service counts the same carton twice, she repairs that path. |
| **Sam Rivera** · Test automation lead | Scans A, A, B, A. The saved counts must be **1, 1, 2, 2**. |

Each person has a work history, familiar tools and explicit limits. The picker can test the app. She cannot edit its code. A review stays read-only unless you ask for changes.

<details>
<summary><strong>How the test selector works</strong></summary>

A buyer has 30 days from delivery to return an item. Two orders arrive on the purchase date. A third arrives five days later. If an engineer starts the clock at purchase, only the third order can expose the mistake. Test the return 29 days after delivery. The approved rule accepts it. The changed rule rejects it.

The [selector](skills/project-persona/references/replay.md) tries small changes to a trusted Python function. A test author can add mistakes like this wrong date. The tool finds which examples expose each change, groups duplicate effects and looks for a small set that catches different errors. You can reserve checks for known failures.

> Use Project Persona. Pick ten cases from this pool. Keep the two customer incidents. Check the interaction between the deadline and the refund. Generate tests against the approved version, then run them on the new one.

</details>

## Benchmark

**36% less time to prepare QA plans, with the same coverage.** We asked the same model to plan tests for a classroom editor, a field app, a hotel site and a media player. Each task had a limit of 12 or 14 manual checks.

![Cumulative time over two rounds. Standard took 271.6 seconds. Project Persona took 173.7 seconds.](docs/planning-time.svg)

| Two rounds of four tasks | Standard | Project Persona |
|---|---:|---:|
| Total planning time | 271.6 s | **173.7 s** |
| Median time per plan | 33.6 s | **18.2 s** |
| Valid checks planned | 104 / 104 | 104 / 104 |
| Feasible pairs covered per round | 772 / 772 | 772 / 772 |

A pair is a combination such as *saved draft* and *offline*. Project Persona includes a [planner](skills/project-persona/scripts/matrix.py) that selects combinations and checks for gaps. Both assistants could run local code. Each worked alone.

Project Persona finished faster in **7 of 8 comparisons**. We reversed the launch order for round two. In that round the media player plan took 41.0 seconds with the skill and 38.6 seconds without it.

[Timing data and verification](benchmarks/planning/timing/README.md) · [Coverage study](benchmarks/planning/README.md)

### Can the tests catch a wrong result?

The speed result measures planning. We also ran submitted tests against deliberate changes to working code. **Project Persona caught three more changes in the first ten-check study. Standard caught two more on larger programs.**

| Faults detected | Standard | Project Persona |
|---|---:|---:|
| [Original test suites](benchmarks/regression/README.md) | 70/70 | 70/70 |
| [Ten checks per program](benchmarks/selection/README.md) | 182/192 | **185/192** |
| [Ten checks on larger programs](benchmarks/selection/large/README.md) | **199/288** | 197/288 |
| [Tests before a refactor](benchmarks/refactor/README.md) | **216/216** | 206/216 |

The last three studies each ran twice on the same faults. The tasks and skill versions differ. The results show no consistent lead in fault detection.

The refactor study led to a fix. Ten Project Persona runs caught the error but also tried to read a missing field. They earned no credit. After the repair, both affected suites passed on the original code and caught all 36 changes each. That [follow-up check](benchmarks/refactor/README.md#repair-check) used known cases and leaves the original scores intact.

[Original QA reports](benchmarks/README.md) · [How to preserve approved behavior](skills/project-persona/references/preserve.md)

## Make it yours

- **Describe a team.** Ask for people who work offline on construction sites. The agent can find the closest team or combine people across teams.
- **Name a team.** Ask for *No Help* to test first use, *UX Studio* to review a flow, or *Systems Council* to challenge an engineering decision.
- **Create a team.** Try “Save a Returns Desk team for this project with a warehouse picker and a support supervisor.” You can also keep a team for one session or reuse it across projects.

[Explore the roster](docs/roster.md) · [Customize profiles](skills/project-persona/references/customize.md) · [Read the work process](skills/project-persona/references/work.md)

<details>
<summary><strong>How separate agents work</strong></summary>

When the host allows delegation, each person gets a separate agent. A host that supports display names shows **Ivana Kovač – Warehouse picker**. A host that only accepts task IDs can use `ivana_kovac_warehouse_picker`. Hosts with fixed names keep their own IDs.

Without subagents, the assistant runs separate passes in sequence and labels them as simulations. It does not claim independent confirmation.

</details>

<details>
<summary><strong>What a simulated person can prove</strong></summary>

A simulated user can point to an unclear choice. A test can establish what the software actually did. Project Persona separates those claims. People based on public professional records are simulations. The named individuals have not participated in or endorsed these reviews.

</details>
