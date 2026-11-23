# Worker brief template

Fill every `<...>`. Delete a line that does not apply. Paste the result as the `message` of `t3_thread_launch`. The fixed part (authorization, steps, rules, stop conditions, report format) is in `worker-rules.md`. Do not copy it into the brief.

---

You own one Linear issue from start to draft PR: `<ISSUE-ID>` "<issue title>" (<issue URL>).
Repo: `<owner/repo>`. Base branch: `<base>`. You are in a fresh worktree on branch `<Linear branchName>`.
Linear review state: "<review state>".

Before anything else, read `~/.agents/skills/factory/references/worker-rules.md` in full. It holds your authorization, the steps, the rules, when to stop and the report format. Follow it. If you cannot read it, stop and say so.

## What the parent already found

Confirmed with the issue or with me:

- Expected result: <one or two sentences>
- In scope: <list>
- Out of scope: <list>
- Decisions I already made: <question and my answer, verbatim>
- How to reproduce: <steps, URL, flag, data>
- How to verify: <commands; pages, brands, viewports, locales>
- Estimated size: <lines, files>
- Shape: <single PR | stack of N: one line per layer, bottom first>

Hints, not verified. You decide these. Check them against the code and replace them when they are wrong:

- Likely location: <file:line and what happens there, or "not searched">
- Possible approach: <the approach, and the existing pattern to follow>
- Content drafts: <texts per language, values>

Defaults to use. These are open questions that do not block you. Use the default, and list it in your report so that I can confirm it later:

- <question>: <default>

## Repo profile

- Bootstrap: <env symlinks, install, codegen>
- Run locally: <command, port notes>
- Checks: <test, lint, typecheck commands>
- Commit style: <rule and example>
- PR: <title rule, template notes, base>
- Notes: <architecture rules, local skills, known flaky checks>
