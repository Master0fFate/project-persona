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

Choose your agent if prompted. For all your projects on this machine, add `-g`. See the [Skills CLI](https://github.com/vercel-labs/skills) for supported agents. Python 3 is optional for roster search and validation.

## Try it

Paste this into your agent with a project open.

> Use Project Persona. Get people who rarely use a phone to try booking an appointment. Find the first point where they need help. Have a developer fix it, then ask a different person to check the result.

| Ask in your own words | What you get |
|---|---|
| “Plan the smallest version of this idea we can ship.” | A release plan with owners, dependencies and a test for completion. |
| “Build a return form for a busy stockroom.” | A working form, a task for the picker and a check of the saved result. |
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

## Benchmark

**What happens when the only instruction is “Run QA”?** We gave two runs the same five short cases. Both found all 15 known issues. Project Persona supplied a concrete retest and expected result for **15 of 15**. The standard run did so for **13 of 15**.

![Cumulative issues with a retest. Both runs reach 9 after three cases. Project Persona finishes at 15 and the standard run at 13.](docs/retests.svg)

The difference came from one sales report. Both answers corrected its figures. Project Persona also suggested how to check the conversion and refund calculations after a change.

This small trial measures written QA reports. It does not establish a general improvement in software quality. [Read the cases, scoring rules and all ten responses.](benchmarks/README.md)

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
