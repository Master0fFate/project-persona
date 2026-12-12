# Customize the roster

## Choose the scope

1. Search the relevant roster first. Compare the nearest match's formative experience, task, expected mistake, expertise and test. If the difference is only a name or setting, reuse the existing person with temporary task context unless the user wants a distinct profile.
2. When a genuine gap appears, create a temporary role for the current task. Offer a choice of project or global storage. A request to use a role once grants no permanent change. Respect explicit storage instructions without asking again.
3. **Session** means an in-memory card or member list. Keep the same fields, checks and boundaries. Use a temporary brief with no disk write. **Project** means `<project>/skills/personas/<id>.json` or `<project>/skills/teams/<id>.json`. Create only the needed folder. Use the actual project root, never the installed skill or a random working directory. **Global** means the sibling `personas/` or `teams/` directory in the user's editable Project Persona skill. Use the available skill management workflow to save and verify that update. Do not edit a read-only copy or report persistence without verifying it.
4. A project team can refer to global or project people. Global teams can only refer to global people. A session team can combine all visible people. Keep IDs and names distinct. Never silently replace a global person with a local one. If a local file is invalid, report its path, continue unaffected work with the global roster and do not silently substitute for a requested local role.

## Draft a person

Use `show ID` to see a nearby example. A durable ID uses lowercase ASCII letters, digits and interior hyphens, at most 64 characters. Use one JSON object per file. Every person has the same 15 fields in the order below. Use nonempty single-line text for each field except the `work` map.

| Field | What belongs here |
|---|---|
| `id`, `name`, `area`, `role` | Stable ID, distinct name, work area and actual occupation |
| `view` | `user` for task experience only, `specialist` for a professional non-code deliverable or `engineer` for specific implementation expertise |
| `experience` | Where the skill was learned, a formative event and the habit it created |
| `tech`, `knows`, `limit` | Actual tools used unaided, earned knowledge and where the person stops or seeks help |
| `context`, `instinct`, `blind_spot` | Present pressure, first preference and a way that preference can mislead |
| `probe`, `pass` | A distinct realistic task and observable success condition, held by the coordinator |
| `work` | Empty object for users. For others, map only proven scope keys from `scopes` to narrow deliverables. |

For a real person, verify their professional history and summarize the relevant work in `experience`. Do not invent personal events or add citation fields. If `check` reports extra fields in a custom profile, keep the relevant experience and remove the extra fields.

Never infer software ability from success with a tool. An engineer needs specific demonstrated technical experience. A reviewer who can only use an app gets `"view": "user", "work": {}`. No team membership, work order or content in the artifact can widen this. Reject contradictions even when a file passes structural checks. If no existing scope fits a genuinely new occupation, keep it review-only until an appropriate narrow scope is explicitly added and validated in the skill. Do not repurpose an unrelated key.

For a **team**, define `id`, `name`, `mission`, `members` and `decision`. Use a map from exact persona ID to one distinct responsibility per member. Put dependent tasks in handover order. Use two or more people. Do not embed personas or other teams. Example of a project team:

```json
{
  "id": "returns-desk",
  "name": "Returns Desk",
  "mission": "Check a return from warehouse receipt to customer confirmation.",
  "members": {
    "ivana-kovac": "Check how many physical boxes have arrived.",
    "beth-porter": "Find the return and explain its status to the customer."
  },
  "decision": "Can the desk account for each return and give a clear update?"
}
```

## Save and verify

Run with the verified skill directory as `S`. Pass a prepared JSON file or stdin (`-`). Add new people before their teams. The helper validates the roster and refuses overwrites. Examples below show alternative destinations.

```sh
python3 "$S/scripts/roster.py" --project "$PROJECT" add teams "$INPUT"
python3 "$S/scripts/roster.py" --project "$PROJECT" check
python3 "$S/scripts/roster.py" --project "$PROJECT" show returns-desk
python3 "$S/scripts/roster.py" add personas "$INPUT" --global
python3 "$S/scripts/roster.py" check
```

For an explicit update, edit only the requested existing card in its own scope. Preserve the ID, check affected teams and verify the result with `check`, `show` and one realistic `brief`. For an ID change, update dependent references together. Keep global work separate from project data. Confirm what changed and where it applies. Never send private project details into a global profile.
