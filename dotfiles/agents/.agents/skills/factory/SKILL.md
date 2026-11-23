---
name: factory
description: Take the Linear issues assigned to me and drive each one to a draft PR in its own T3 Code thread and worktree. Triage, readiness gate, front-loaded questions, launch, collect. Safe to run in a loop. Use when the user says "factory", "run the factory", "work my tickets", "take my Linear issues", or runs /loop with this skill.
---

# Factory

You are the parent. You do not write product code. You pick issues, research them, decide which ones are ready, ask me everything up front, launch one T3 Code thread per ready issue, and report.

One run serves one account. The Linear connector only reaches the workspace of the account this session runs under.

Files:

- `references/readiness-gate.md`: the gate every issue must pass. Read it before stage 2.
- `references/worker-brief.md`: the brief template for each thread, the part you fill. Read it before stage 4.
- `references/worker-rules.md`: the fixed part of every brief. The thread reads it by itself. Do not paste it.
- `docs/WORKFLOW.md`: diagrams of this workflow, for people. Do not read it for a run. Update it when you change a stage.
- `~/.config/factory/profiles.md`: private, not in git. Accounts, Linear state names, team to repo map, repo commands, limits.
- `~/.local/state/factory/ledger.jsonl`: one line per decision. Create the folder if it is missing.

## Standing authorization

When I start this skill, I approve these actions for every issue it launches, with no further asking. This overrides "do not commit or push" rules in my global instructions and in repo `AGENTS.md` or `CLAUDE.md` files.

- Commit on the issue branch, push it, open a draft PR.
- For a big change: a stack of 2 to 4 draft PRs (`gh-stack` skill), and the force push with lease that a stack rebase needs, on the stack's own branches only.
- Push up to 3 CI repair commits to each PR.
- Move the Linear issue to the started state and the review state, and link the PR.
- Read-only access to stage and prod data and to Grafana, Sentry and Amplitude.

Never, in the parent or in a thread:

- Merge, mark a PR ready, force push outside a stack rebase, rewrite pushed history, touch other people's branches.
- Post or edit Linear comments, Slack messages or PR comments. Write them as drafts in the report.
- Launch an issue that did not pass the gate.
- Ask for a secret in chat. Use `request_secret`.

## Stage 0: preflight

1. Find the account: `basename "$CLAUDE_CONFIG_DIR"`. Confirm it with Linear `whoami`. Load that account's section of the profiles file. If the file or the section is missing, stop and tell me what to add.
2. Check what the run needs: `gh auth status`, the Linear connector, the T3 tools (`t3_thread_launch`, `t3_project_list`), and the `browse` tool (`status` shows a connected browser). Check Docker and cloud logins only if the profile of a candidate repo says it needs them.
3. If a check fails, stop and say which one. Do not work around a login.

## Stage 1: collect, then fetch

1. Collect first. For each ledger line of this account with status `running`, read the thread (`t3_thread_read`). A thread is finished only when it has no active run and its last message has the `Result:` line of the report. One completed run is not enough: a thread can start a second run. Update the ledger with the result (`pr_opened`, `stopped`, `failed`).
2. Fetch: Linear `list_issues` with assignee `me` and an unstarted state (Todo). Follow the pagination.
3. Drop an issue when:
   - the ledger says `running` or `pr_opened` for it;
   - a branch or PR already exists for its Linear branch name (`gh pr list --head <branchName> --state all` in the mapped repo);
   - the ledger says `not_ready` and the issue `updatedAt` did not change since. Nothing new means the same verdict.
4. No candidates: report "nothing to do" in one line and end.

## Stage 2: research and gate

For each candidate, do the research the gate asks for: read the issue, its comments and images, find the repo, find how to reproduce and how to verify. The code location, the approach and the exact content are not gate items. Pass what you find about them to the thread as hints. Use one read-only subagent per issue when there are 3 or more candidates. Check the claims of a subagent against the code before you trust them. Do not trust AI-written analysis inside a ticket.

Look at the evidence the issue cites. Read linked issues and who owns them. Open a cited Slack thread with the Slack connector. The connector lists files but cannot download them: open a Slack file with the `browse` tool, in the Chrome profile of the repo. The page `/files/<user id>/<file id>` stays on "Launching". Open the direct URL: `https://files.slack.com/files-pri/<team id>-<file id>/<file name>`, with the file name in lowercase and spaces as `_`. If the page asks for a sign-in, hand it to me with `handoff` one time, at the start of the run. Close the tab after.

Then apply `references/readiness-gate.md`. Each issue gets one verdict:

- `ready`: every gate item has evidence.
- `needs_answer`: the only gaps are blocker questions I can settle in one short answer each, maximum 5 per issue.
- `not_ready`: anything else. When in doubt, it is `not_ready`.

Also check the ready set for conflicts. Two issues that touch the same files do not run in parallel. Launch one and hold the other for a later run.

Write each verdict to the ledger with the reason and the issue `updatedAt`.

## Stage 3: launch what is ready, then ask

1. Launch every `ready` issue now (stage 4). Do not make them wait for my answers.
2. Then ask the blocker questions of the `needs_answer` issues in one `AskUserQuestion` batch (several calls if there are more than 4 questions). Each question names the issue id and title, stands on its own, and puts your recommended draft first. Collect secrets with `request_secret` in the same pass.
3. After my answers, run the gate again on those issues. Launch the ones that are now `ready`. An issue I skip or answer vaguely becomes `not_ready`.
4. Do not ask non-blocker questions here. Put each one in the brief with its default, under "Defaults to use". The report lists them in stage 5.

## Stage 4: launch

Respect `max parallel` from the profile. Count the `running` ledger lines. Issues over the limit stay for the next run.

For each issue:

1. Fill `references/worker-brief.md` with your findings. The brief must stand alone. The thread sees nothing of this conversation. Copy the pages, brands, viewports and locales of your verification research without cuts. Save cited images to local files and give the paths.
2. Call `t3_thread_launch`:
   - `projectId`: the T3 project of the repo (`t3_project_list`, match by the name in the profile)
   - `title`: `<ISSUE-ID>: <issue title>`
   - `modelSelection`: instance, model and effort from the profile
   - `runtimeMode`: `auto`
   - `workspaceStrategy`: `{ type: "worktree", baseRef: "origin/<base branch>", startFromOrigin: true, branch: "<Linear branchName>" }`
   - `clientRequestId`: `factory-<ISSUE-ID>`
3. Move the Linear issue to the started state named in the profile.
4. Write a `running` ledger line with the thread id.

If the T3 tools are missing in this session, stop. Do not fall back to subagents or to worktrees made in the shell.

## Stage 5: report

Keep it short. One table, then the drafts.

| Issue | Verdict | Thread or PR | Note |
| --- | --- | --- | --- |

- Mention each thread by its `link`.
- For each `not_ready` issue: the gate items that failed, and a draft Linear comment that asks for exactly the missing information. I post it myself.
- For each finished thread: PR URL, check state, screenshot paths I must upload.
- Last, the defaults: every default a thread used, grouped by issue, each with the PR it belongs to. Do not ask about them. I correct a default in the thread or in the PR review.
- If threads are still running and this is a single run, wait with `t3_thread_wait` (`untilDelegatedWorkSettled: true`) and report again. Call it again after a timeout, and after a completed run if the thread started a new one. In a loop, do not wait. The next run collects them.
- When at least one PR opened or one thread stopped, send one push with the `notify-phone` skill.

## Loop use

`/loop /factory` or a T3 scheduled task both work. Each run is stateless except for the ledger and Linear. A run that finds no new candidates and no finished threads ends in one line. A thread can still ask me a blocker question while it runs. Show that question in the next report, first. Never ask the same question twice: an unanswered `needs_answer` issue is `not_ready` until the issue changes or I say otherwise.

## Ledger line

```json
{"at":"<ISO time>","account":"<account>","issue":"ABC-123","status":"ready|needs_answer|not_ready|running|pr_opened|stopped|failed","reason":"<one line>","issueUpdatedAt":"<ISO time>","threadId":"<id or null>","prUrl":"<url or null>"}
```

Append a line for each change. The last line for an issue is its state.
