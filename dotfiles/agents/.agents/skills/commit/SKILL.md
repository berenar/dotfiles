---
name: commit
description: Split pending changes into atomic commits. Use whenever the user asks to commit, or a requested workflow (push, PR) needs a commit.
model: sonnet
allowed-tools: Bash(git add:*) Bash(git commit:*) Bash(git status:*) Bash(git diff:*) Bash(git log:*)
---

## Repository context

Recent commit style:
!`git log --oneline -20`

Current status:
!`git status`

Unstaged changes:
!`git diff`

Staged changes:
!`git diff --staged`

## Task

1. Commit only the work you did. There may be unrelated WIP changes: leave them unstaged.
2. Group the changes by reason, looking at hunks and not only at files. Each commit has one reason to exist. A bug fix, a refactor, a formatting pass and a feature are separate commits, also when they are in the same file (stage by patch). Changes that only make sense together stay together.
3. Write a short title for each commit that explains **why** the change was made. If the "why" is obvious from the diff, the title can just name the change.
4. Match the existing repo style (see the recent commits above): Conventional Commits, ticket IDs (e.g. `ABC-123:` prefix) and so on.
5. Write titles in plain language, the way you'd tell a teammate what you did.
   - Good: `fix login redirect on expired session`, `drop unused stripe webhook handler`, `cache user lookup, it was hitting the db on every render`
   - Bad: `enhance authentication flow robustness`, `various improvements to error handling`
6. Title max 100 characters. No description body unless the user explicitly asks for one.
7. Show the commit plan: a numbered list of titles with one plain sentence each.
   - If the user asks only to commit, wait for confirmation of the plan before committing.
   - If committing is part of a larger requested workflow ("commit and push", "send a PR"), show the plan and go on. That request authorizes the commits it needs, and only for its related changes.
8. Stage selectively for each commit and inspect `git diff --staged` before committing.
9. Never push unless the user explicitly asks.
