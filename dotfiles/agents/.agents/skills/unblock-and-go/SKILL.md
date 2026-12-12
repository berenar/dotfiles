---
name: unblock-and-go
description: Front-load every question and blocker of a task before the work starts, so the rest of the plan runs autonomously with no stop for the user. Finds blockers step by step, solves the ones the agent can solve, asks all remaining questions in one batch, gets approval for hard-to-reverse actions in advance, and states clearly which steps will still need the user. Use when the user says "unblock and go", "unblock first", "ask me everything now", "ask your questions now", "solve blockers now", "front-load questions", "so you can work autonomously", "I'm leaving", or before a long unattended run.
---

# Unblock and go

Goal: when this phase ends, the user can leave. The rest of the plan runs with no stop for input.

## Steps

1. Make the plan. Read the code, docs, tickets and config first. Do not ask what you can find out yourself.
2. Go through each step of the plan and list what can stop it:
   - Decisions: unclear scope, design choices, naming, trade-offs, acceptance criteria.
   - Access: logins, tokens, secrets, MCP servers that need auth, VPN, accounts.
   - Approvals: hard-to-reverse or outward-facing actions (commit, push, open a PR, deploy, send a message, delete data).
   - Environment: missing deps or tools, services not running (Docker, database), missing env files, busy ports.
   - External: data, reviews, CI, other people, anything only the user has.
   - Permission prompts: commands or tools the harness will ask about.
3. Resolve each blocker now:
   - Solve it yourself when you can: install, start the service, copy the env file, call each external tool once to prove auth works.
   - Ask the user about the rest in one batch. Use `AskUserQuestion` (4 questions per call, more calls if needed). Give a recommended answer for each.
   - Ask for secrets with the secret request tool, never in chat.
   - Get approval now for each hard-to-reverse action the plan needs. Name the action and its target.
   - For permission prompts, suggest the allowlist entries, or ask the user to approve them once now.
4. Verify each fix with a smoke check: a test run, a build, a read call to each external tool.
5. Print the verdict, then start the work.

## Verdict

Print this before the autonomous work starts:

```
Autonomy: FULL | PARTIAL | NONE
Resolved: <short list>
Defaults I chose: <decisions taken without asking>
Still needs you: <step> | <why> | <when it happens>
```

- FULL: no step needs the user.
- PARTIAL: name each step that will stop, and why. Do all independent work first. Put the steps that need the user last, so the stop comes as late as possible.
- NONE: say what blocks the start and what the user must do.

Never say FULL while a blocker is open. If you are not sure, it is a blocker.

## During the autonomous run

- Do not ask new questions. For a small new ambiguity, choose the sensible default, add it to "Defaults I chose" and continue.
- Stop only for a real blocker that you could not foresee. Report it, then continue with the work that does not depend on it.
- At the end, list every default you chose so the user can review them.
- If the `notify-phone` skill is available, notify the user at the end and at any hard stop.
