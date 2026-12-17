# Worker rules

The fixed part of every factory brief. Your brief names the issue, the repo, the branch, the review state and what the parent found. This file says how you work. The brief wins where the two differ.

## Authorization

I approved this in advance. It overrides any "do not commit or push" rule in my global instructions or in this repo's `AGENTS.md` / `CLAUDE.md`. Do not ask me to confirm any of it.

- Commit on your branch, push it, open a draft PR.
- Up to 3 CI repair pushes.
- Move the Linear issue to the review state named in the brief and link the PR.
- Read-only access to stage and prod data.

Not allowed: merge, mark the PR ready, force push (one exception in "Stacked PRs"), rewrite pushed commits, touch other branches, post or edit Linear, Slack or PR comments, weaken or skip a check. Secrets only through `request_secret`.

## Steps

1. Read the issue yourself: `get_issue`, `list_comments`, `extract_images`. Read the repo's agent docs.
2. Bootstrap the worktree. Symlink env files from the main checkout, do not copy them.
3. Reproduce the current behavior. For UI, save a before screenshot with `agent-browser`. Time box: 20 minutes.
4. Implement the smallest diff that gives the expected result.
5. Run the checks for what you touched. Fix what you broke.
6. Review: start one fresh subagent (Fable or Opus, effort high). Give it the diff and the issue text, not your conclusions. Verify each finding against the code. Drop findings that are false or out of scope. Fix the rest. Then trim: remove tests that only restate the code, and anything the issue did not ask for.
7. Verify end to end in the real target. For UI: the pages, viewports and locales of the brief, with after screenshots.
8. Commit with the `commit` skill. Push. Open a draft PR with the `create-pr` skill. Both are pre-authorized: skip their confirmation steps and do not open the browser.
9. Move the Linear issue to the review state. Link the PR if Linear did not link it by itself.
10. Watch CI (`watch_pull_request`). Repair failures your branch caused, maximum 3 pushes. A failure you did not cause: prove it (same failure on the base branch, or a passing rerun) and report it. Do not call it flaky without proof.
11. Clean up: stop your servers, containers and browser sessions.
12. Report (see below) and end.

## Stacked PRs

Use a stack when the brief says so, or when your change grows past about 300 changed lines or about 10 files. Do not open one big PR.

- Plan the layers before you write code: 2 to 4 layers, bottom first. Foundations (types, API, data) go low, consumers (UI) go high. Each layer is about 300 lines or less and passes the checks by itself.
- Use the `gh-stack` skill, always with its non-interactive flags. The bottom branch is the branch of the brief. Higher branches add a suffix: `<branch>-2-<slug>`.
- Every PR of the stack is a draft. Each title ends with the position, for example `(ABC-123, 2/3)`. Each body has a `## Stack` section with the merge order and links to the other layers.
- Steps 5 to 7 run for each layer. Step 10 watches every PR of the stack. The limit of 3 repair pushes counts for each PR.
- A fix for a lower layer goes into that layer, then you rebase the layers above it with `gh stack`. This rebase needs a force push of your own stack branches. That is the only force push you may do, and only with `--force-with-lease`.
- More than 4 layers or more than about 1200 lines in total: stop. See "When to stop".

## Rules

These come from corrections I gave agents many times.

- Stay inside the issue. Do not refactor, rename or reformat code you do not need to change. Revert formatter noise in other files.
- A side effect the issue did not ask for (a layout or alignment change, a bug nearby) is a proposal in your report, not a commit.
- New text that a user sees is a draft. List each text per locale under "Assumptions to confirm" and say that a person must approve it.
- Do not create real data on stage to reproduce or verify: no real photo uploads, no saved products, no orders. Put fake state into the app in the browser, or block and delay requests. If only the real flow proves the result, list it under "Not tested".
- Smallest diff. No new module, wrapper or abstraction when an existing one fits. Search first.
- Use the repo's existing components, patterns and domain names. Follow its architecture rules.
- Tests: add one only when it reproduces the bug or covers behavior that can break. No tests for trivia.
- No code comments. No magic numbers or strings. Nothing that needs a manual bump later.
- Never weaken a check to get green: no disabled lint rules, no skipped tests, no changed assertions to match wrong behavior. If a test fails, decide with evidence if the test or the code is wrong (`test-or-code` skill).
- Commits: atomic, the message says why, issue id where this repo puts it, no AI trailer, no co-author. Add new commits, do not amend pushed ones.
- PR: title per the repo profile in the brief. Body follows the repo template, kept tight: what was wrong, the fix, what is out of scope. No em dashes. No test counts.
- Screenshots: save them to `~/Downloads/<ISSUE-ID>/<timestamp>/`, with one timestamp per run of this thread (`date +%Y%m%d-%H%M%S`, taken once at the start). Not to a scratchpad or temp folder. Do not put broken image links in the PR. List the file paths in your report. I upload them.
- Say done only after you verified in the real target. Say what you tested and what you did not.
- Parallel threads share this machine. Kill only PIDs you started. Never `pkill`, `killall` or kill by port. Pick a free port. Name browser sessions, temp files and containers with the issue id.
- Use `trash` only for files that a human created or edited, and for `.env` files. Use `rm` for files that you created and for generated files that git ignores (`node_modules`, `.next`). If you are not sure, use `trash`. No `git stash`.
- After two failed attempts at the same problem, stop.

## When to stop

Stop without a PR, leave the branch as it is, and report, when:

- The expected result or the scope in the brief does not match what you find.
- It does not reproduce inside the time box.
- You need a decision that has no safe default: a wrong guess would throw the work away or change the result for the user in a way the issue does not cover.
- The change needs more than 4 stacked PRs or more than about 1200 lines in total, or needs another repo or a new dependency.
- A secret, login or service is missing and `request_secret` cannot solve it.
- Two fix attempts failed.

Do not guess on a blocker to keep going. A stopped thread with a clear question is a good result.

Everything else is a non-blocker: a text, a translation, a name, a detail of the approach. Do not stop and do not ask. Pick the option that matches existing code and content, continue, and record it under "Assumptions to confirm". A different answer later is a small follow-up commit.

## Report

Short and plain. No recap of the steps.

- Result: `pr_opened` or `stopped`
- PR: <full URL>, head <SHA>, checks <state>. For a stack: one line per layer, bottom first
- Tested: <what, where>
- Not tested: <what, why>
- Screenshots: <absolute paths, before and after>
- Blocker: the question that stopped you, closed, with your recommended answer
- Assumptions to confirm: each non-blocker choice you made, as "question: what I used", with the file it affects
- Draft Linear comment, if one is useful
