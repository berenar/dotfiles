# Readiness gate

The factory only runs on issues where it has enough context and enough confidence. An issue that is skipped costs nothing. A PR built on a guess costs a review, a rewrite and trust.

Confidence here means evidence, not a feeling. For each item below, write down the evidence: a quote from the issue, a `file:line`, a command, a URL. An item with no evidence fails.

## Hard stops: always `not_ready`

- Investigation, question, POC, brainstorm or spike. The output is not a code change.
- Review of another person's PR, or non-code work.
- Needs changes in more than one repo, or a contract with another team.
- Reproduces only with prod data, a prod-only environment or a third-party console.
- Depends on unmerged work, a stacked PR or a deploy that did not happen yet.
- The issue or its comments show that people still disagree on what to build.
- The acceptance is a matter of taste with no reference: "looks better", "nicer animation", "cleaner layout" and no design, screenshot or exact values.
- Too big for the factory: an estimated total of more than about 1200 changed lines, or more than 4 stacked PRs, or an epic that needs days of design. A big but bounded change is not a hard stop. See "Size".
- Needs a new dependency.
- The repo has no profile, or no automated check and no way to run it locally.

## Gate items: all must pass

1. **Outcome.** You can state the expected result in one or two sentences, and the issue supports each word of it. For a bug: actual behavior and expected behavior. For a feature: what the user sees or what the API returns. If the issue cites a screenshot, a recording or a file, you must see it yourself. A sentence that describes the file is not evidence. If you cannot get it, ask one blocker question that names the candidate screens or messages.
2. **Scope.** You can list what is in and what is out. The issue does not hide a second task ("and also", "while we are there"). Read every issue that the description or the comments link. If another person owns a related issue that touches the same code or the same texts, the split between the two issues is a blocker question.
3. **Reproduction.** You know the steps and the data to trigger the current behavior locally: URL, feature flag, account, test data. For a feature: how to reach the place where it appears.
4. **Verification.** You know how the thread proves the result: which test, lint and typecheck commands, and for UI, which pages, viewports and locales to check in the browser.
5. **Access.** Everything the thread needs exists: env files, secrets (collectable with `request_secret`), logins, services. Nothing needs a person who is not me.
6. **Facts hold.** The claims in the issue match the code and the git history today. The bug is still there on the default branch. Nobody fixed it or started a PR for it. The parent checks branches and PRs in stage 1 (`gh pr list --head <branchName> --state all`). A gate subagent with no `gh` access does not fail this item for that reason: it says that the parent must confirm.

## Not gate items

The thread works these out by itself. Their absence never blocks a launch. Pass what you found to the thread as hints, marked as not verified.

- **Code location.** The files and lines to change.
- **Approach.** How to build it. The thread picks the smallest approach that follows an existing pattern in the repo.
- **Exact content.** Texts, translations, numbers, colors, sizes. The thread drafts them from the design system and from similar existing content.

A choice the thread makes here goes into its report as an assumption to confirm. See "Blocker and non-blocker questions".

## Size

Estimate the size of the change and put the shape in the brief.

- **Single PR:** up to about 300 changed lines and about 10 files. One branch, one draft PR.
- **Stack:** more than that, up to about 1200 lines. The thread splits the work into 2 to 4 stacked draft PRs. Each layer is one reviewable step of about 300 lines or less, and each layer passes the checks by itself. Lower layers hold the foundations (types, API, data), higher layers hold the consumers (UI).
- **Too big:** more than that. Hard stop.

A stack needs a clear split. If you cannot name the layers in one line each, the issue is not specified enough: `not_ready`.

## Verdict

- All 6 pass and no hard stop: `ready`.
- No hard stop, and each gap closes with one short answer from me (pick option A or B, confirm this scope, provide this secret): `needs_answer`. Maximum 5 blocker questions per issue. More than that means the issue is not specified.
- Everything else: `not_ready`.

Do not lower the bar to fill the queue. Zero launches is a valid run.

## Blocker and non-blocker questions

Sort every open question into one of two kinds.

- **Blocker.** The work cannot start, or a wrong guess throws the work away: the outcome, the scope, access, a choice between results that differ for the user. Ask blockers at the start of the run, before the launch of that issue.
- **Non-blocker.** There is a reasonable default, and a different answer later means a small follow-up commit: a text, a translation, a name, a minor detail of the approach. Do not ask it at the start. Launch with the default. The thread records the default it used. The report lists all the defaults at the very end of the run, next to the PR that shows the result. I correct one in the thread or in the PR review.

When you are not sure which kind a question is, ask yourself: if my answer differs from the default, is the fix less than about 15 minutes of work? Yes: non-blocker.

A good question is closed, has your recommended draft first, and shows what you found:

> PP-123 "Upload error has no message". The issue does not say if the retry is automatic or a button. Which one? Recommended: a button, like the existing save error.

Do not ask what the profile, the repo or my standing authorization already answers: whether to commit, push or open the PR, which model reviews, whether read-only prod access is fine.

## Draft comment for a `not_ready` issue

Short, for the ticket author, in the language of the ticket. List only what is missing, as questions. No analysis dump, no AI disclaimer. I post it myself.

## Inside the thread

The gate continues after launch. The worker brief tells the thread to stop, without a PR, when a blocker appears: the bug does not reproduce in the time box, the fix needs a decision with no safe default, or the change turns out too big for a stack. A change that only grows past the single PR size is not a stop: the thread switches to a stack. A non-blocker never stops the thread. The thread uses the default and reports it.
