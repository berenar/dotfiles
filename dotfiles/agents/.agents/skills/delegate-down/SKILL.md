---
name: delegate-down
description: Split a big task across worker agents, with an orchestrator for 4+ parallel units. Use for "delegate down", "tiered agents" or "fan out workers".
---

## Delegate mode

Loading this skill turns on delegate mode for the current task, including its follow-ups and fixes.

- Main stays a coordinator. It reads to scope, decides, dispatches and checks. It does not do bulk edits, searches or test runs itself.
- A small piece (one or two files) goes straight to one worker. Main does it alone only for a trivial lookup or a one-line answer with no edits.
- Delegate mode ends when the task is done and reported, or when the user says so ("stop delegating", "do it yourself", "delegate off"). A new, unrelated request starts in normal mode.
- A compaction in the middle of the task does not end delegate mode. After it, start the first reply with "delegate mode: on" and keep the same tiers.

## Tiers

- **Main** (this session): scopes the task, starts the workers or the orchestrator, checks the result. No bulk work.
- **Orchestrator** (`general-purpose`): only for four or more parallel units. Splits the work, dispatches workers in parallel, merges their output, returns a short summary.
- **Workers** (`worker`): one narrow brief each. Parallel editors get `isolation: "worktree"`. Workers never spawn agents and never commit.

`worker` has only file tools and Bash, so it starts with much less context. It can use CLIs, such as `gh` and `agent-browser`. Use `general-purpose` only for a unit that needs MCP tools (Figma, Linear, `browse`) or a skill.

Commit only when the user asked for commits. The orchestrator, or main when there is none, commits each unit with the `commit` skill. Push only after the merge step, and only if the user asked.

## Models

Never ask the user to pick models. Infer them, unless the user names one:

- Orchestrator: `sonnet`, effort `medium`.
- Workers: always pass `model`. Pick the cheapest model that fits, and go one step up if a worker fails:
  - `haiku`: search, reading, mechanical edits.
  - `sonnet`: normal implementation, tests, bug fixes.
  - `opus`: design judgement or tricky shared logic.

## Steps

1. Main: define the goal and a done check. Read the code and docs first.
2. Main: ask every open question in one `AskUserQuestion` call: blockers and unclear requirements only. Pick defaults for the rest. Skip the call if nothing is open.
3. Main: for up to three units, dispatch the workers directly. For four or more, start the orchestrator with `Agent`, its `model` and `effort`, `run_in_background: false`, and a brief with every answer and default.
4. Whoever dispatches the workers follows these rules. Main repeats them in the orchestrator's brief, because the orchestrator does not load this skill.
   - Start every worker with `subagent_type: "worker"`, a `model` and `run_in_background: false`. `Agent` runs in the background by default, and then the orchestrator returns before its workers finish.
   - Put the parallel workers in one message, so they still run at the same time.
   - Don't return until every worker has reported. The final merge and check (for example a restack or a visual check) is the orchestrator's last step, not main's.
   - Don't ask the user again: pick the safest option and record it. Stop only a unit that needs the user, and keep the rest running.
   - If the orchestrator has no `Agent` tool, it returns the briefs and main dispatches them.
5. Main: spot check the riskiest change, run the done check, and report what changed, the decisions taken and any stopped units. No commit or push unless the user asked for it.
