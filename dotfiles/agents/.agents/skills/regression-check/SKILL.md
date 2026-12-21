---
name: regression-check
description: Compare a deployed prod or preview environment against a baseline and list regressions in content, structure, UI, console errors and performance. Use only after the user says yes to a suggested regression check, or asks to check a deploy, a preview or a PR stack for regressions. Never run it on your own after a deploy, only suggest it.
---

## Inputs

- Target: prod after a deploy, the preview URL of a PR, or the preview of the top PR in a stack.
- Baseline, in this order: stage, prod (when the target is a preview), the previous deploy.

If the target or the baseline is not clear, ask in one question before you start.

## Steps

1. Find the change set: the PR diff, the stack diff, or the PRs merged since the previous deploy.
2. List the pages or endpoints the change set touches. Add the home page. Keep the list to at most 10 items and show it.
3. For each item, open the target and the baseline with `agent-browser` (headless). Compare:
   - content: text, links, images, translations
   - structure: headings, sections, navigation
   - UI: one screenshot of each, at desktop and mobile width
   - console errors and failed network requests
   - load time
4. For an infra or backend change, compare the infra diff (for example `cdk diff`), the health checks and the main metrics, not pages.
5. Report one table: item, what differs, severity (broken, changed, same). Put the screenshots of each difference in `~/Downloads/regression-check/<date>/`.

Do not fix anything. Ask which differences to fix.
