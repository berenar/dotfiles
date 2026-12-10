---
name: delegate-down
description: Run a big task with three tiers of agents. The main session (current model) owns decisions, one orchestrator subagent (model chosen by the user) coordinates, and workers (models picked per task) do the parallel work. Use when the user says "delegate down", "tiered agents", "use an orchestrator", "fan out workers", or a task splits into many independent pieces.
---

## Tiers

- **Main** (the current session model): scopes the task with the user, starts the orchestrator, checks the result. No bulk work.
- **Orchestrator** (asked to the user): splits the work, briefs and dispatches workers in parallel, verifies and merges their output, returns a short summary.
- **Workers** (picked by the orchestrator per unit): one narrow brief each, short report back. Parallel editors get `isolation: "worktree"`. Workers never spawn agents or commit.

## Worker models

Pick the cheapest model that fits each unit:

- `haiku`: search, reading, mechanical edits with an exact spec.
- `sonnet`: normal implementation, tests, bug fixes in known code.
- `opus`: units that need design judgement or touch tricky shared logic.

Escalate a unit one step if its worker fails or returns a wrong result.

## Steps

All user interaction happens up front. After step 3, run autonomously to the end.

1. Main: define goal, constraints and a done check. Run `git status`. Read the code and docs, and answer what you can from them.
2. Main: find the blockers before any work starts: missing access, credentials, services that must run, unclear requirements, decisions with real trade-offs. Resolve them with the user now, in one `AskUserQuestion` call. Include the orchestrator model and effort: offer `opus` medium (recommended, first) and `opus` high, plus any other option that fits. Pick defaults for everything else and state them in one line.
3. Main: `Agent` with that `model` and `effort`, `run_in_background: false`, and a brief that includes every answer and default.
4. Orchestrator: pick worker models and dispatch the workers. If it has no `Agent` tool, it returns the briefs with their models, and main dispatches them. Nobody asks the user from here on. When a new question comes up, pick the safest reasonable option, record it, and continue. Stop a unit only when it can't continue without the user (for example, a missing credential), and keep the other units running.
5. Main: spot check the riskiest change, run the done check, report to the user: what changed, the decisions taken on their behalf, and any stopped units. No commit unless asked.

Skip the orchestrator when there are only one or two workers.
