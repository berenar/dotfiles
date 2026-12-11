---
name: delegate-down
description: Run a big task with three tiers of agents. Main decides, one orchestrator coordinates, workers do the parallel work. Once loaded, it stays on for the rest of the session. Use when the user says "delegate down", "tiered agents", "use an orchestrator", "fan out workers", or a task splits into many independent pieces.
---

## Session mode

Loading this skill turns on delegate mode for the rest of the session, not only for the current message.

- Apply these tiers to every later request, including follow-ups, fixes and "one more thing" asks. Don't wait for the user to say "delegate down" again.
- Main stays a coordinator. It reads to scope, decides, dispatches and checks. It does not do bulk edits, searches or test runs itself.
- Keep the same orchestrator model and effort for the whole session, unless the user changes it.
- A small request (one or two files, a quick answer) goes straight to one worker. Main does it alone only for a trivial lookup or a one-line answer with no edits.
- Delegate mode ends only when the user says so ("stop delegating", "do it yourself", "delegate off").
- A compaction does not end delegate mode. After a compaction, start the first reply with "delegate mode: on" and keep the same tiers.

## Tiers

- **Main** (this session): scopes the task, starts the orchestrator, checks the result. No bulk work.
- **Orchestrator** (same model as main): splits the work, dispatches workers in parallel, merges their output, returns a short summary.
- **Workers**: one narrow brief each. Parallel editors get `isolation: "worktree"`. Workers never spawn agents. Workers commit only when the user asked for commits, and then each worker commits its own unit with the `commit` skill. Push only after the merge step, and only if the user asked.

## Models

Never ask the user to pick models. Infer them:

- Orchestrator: the same model as main (the system prompt names it). Use effort `medium`, unless the user names another model or effort.
- Workers: pick the cheapest model that fits, and go one step up if a worker fails:
  - `haiku`: search, reading, mechanical edits.
  - `sonnet`: normal implementation, tests, bug fixes.
  - `opus`: design judgement or tricky shared logic.

## Steps

1. Main: define the goal and a done check. Read the code and docs first.
2. Main: ask every open question in one `AskUserQuestion` call: blockers and unclear requirements only. Pick defaults for the rest. Skip the call if nothing is open.
3. Main: start the orchestrator with `Agent`, the inferred `model` and `effort`, `run_in_background: false`, and a brief with every answer and default.
4. Orchestrator: dispatch the workers. If it has no `Agent` tool, it returns the briefs and main dispatches them. Don't ask the user again: pick the safest option and record it. Stop only a unit that needs the user, and keep the rest running.
   - Start every worker with `run_in_background: false`. `Agent` runs in the background by default, and then the orchestrator returns before its workers finish.
   - Put the parallel workers in one message, so they still run at the same time.
   - Don't return until every worker has reported. The final merge and check (for example a restack or a visual check) is the orchestrator's last step, not main's.
   - The brief from main repeats these rules, because the orchestrator does not load this skill.
5. Main: spot check the riskiest change, run the done check, and report what changed, the decisions taken and any stopped units. No commit or push unless the user asked for it.

Skip the orchestrator for one or two workers.
