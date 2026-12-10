---
name: delegate-down
description: Run a big task with three tiers of agents. Main decides, one orchestrator coordinates, workers do the parallel work. Once loaded, it stays on for the rest of the session. Use when the user says "delegate down", "tiered agents", "use an orchestrator", "fan out workers", or a task splits into many independent pieces.
---

## Session mode

Loading this skill turns on delegate mode for the rest of the session, not only for the current message.

- Apply these tiers to every later request, including follow-ups, fixes and "one more thing" asks. Don't wait for the user to say "delegate down" again.
- Main stays a coordinator. It reads to scope, decides, dispatches and checks. It does not do bulk edits, searches or test runs itself.
- Reuse the orchestrator model and effort chosen the first time. Don't ask again unless the user changes it.
- A small request (one or two files, a quick answer) goes straight to one worker. Main does it alone only for a trivial lookup or a one-line answer with no edits.
- Delegate mode ends only when the user says so ("stop delegating", "do it yourself", "delegate off").

## Tiers

- **Main** (this session): scopes the task, starts the orchestrator, checks the result. No bulk work.
- **Orchestrator** (model chosen by the user): splits the work, dispatches workers in parallel, merges their output, returns a short summary.
- **Workers**: one narrow brief each. Parallel editors get `isolation: "worktree"`. Workers never spawn agents or commit.

Pick the cheapest worker model that fits, and go one step up if a worker fails:

- `haiku`: search, reading, mechanical edits.
- `sonnet`: normal implementation, tests, bug fixes.
- `opus`: design judgement or tricky shared logic.

## Steps

1. Main: define the goal and a done check. Read the code and docs first.
2. Main: ask every open question in one `AskUserQuestion` call: blockers, unclear requirements, and the orchestrator model (offer `opus` medium first, then `opus` high). Pick defaults for the rest.
3. Main: start the orchestrator with `Agent`, the chosen `model` and `effort`, `run_in_background: false`, and a brief with every answer and default.
4. Orchestrator: dispatch the workers. If it has no `Agent` tool, it returns the briefs and main dispatches them. Don't ask the user again: pick the safest option and record it. Stop only a unit that needs the user, and keep the rest running.
5. Main: spot check the riskiest change, run the done check, and report what changed, the decisions taken and any stopped units. No commit unless asked.

Skip the orchestrator for one or two workers.
