---
name: audit-lighthouse
description: Audit the Lighthouse scores (performance, accessibility, best practices, SEO) of a frontend web project and suggest ranked, code-specific fixes. Later, on request, loop fixes until each category reaches a target score. Use when the user says "lighthouse", "audit lighthouse", "lighthouse score", "pagespeed", "core web vitals", "improve the performance score", or "loop improvements until score X".
---

# Audit Lighthouse scores

This skill has two modes:

1. **Audit** (default). Measure, explain and suggest. Do not edit files.
2. **Improve loop**. Start it only when the user gives targets, for example "loop improvements until performance 95 and a11y 100". Use the last audit as the baseline.

Read the project's agent instructions (`AGENTS.md`, `CLAUDE.md`, `README.md`) first. Project rules beat this skill. Examples: a required `noindex` before launch, design tokens, "ask before adding dependencies", or forbidden visual patterns.

## The helper script

`scripts/run-lighthouse.ts` runs Lighthouse sequentially and prints JSON. For each page and form factor, it gives the median scores, the performance score of every run, and the failing audits of the median run with up to 3 offending selectors or URLs. It needs Node 22.18 or newer (older Node needs `--experimental-strip-types`), `npx` and a local Chrome. On the first run, `npx` downloads the pinned Lighthouse CLI. Tell the user before that first run. The script does not add a dependency to the project.

```bash
node <skill-dir>/scripts/run-lighthouse.ts \
  --url http://127.0.0.1:4321/ --url http://127.0.0.1:4321/menu/ \
  --form-factor both --runs 3
```

| Flag            | Default              | Meaning                                                                                                                             |
| --------------- | -------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `--url`         | required, repeatable | Page to audit.                                                                                                                      |
| `--form-factor` | `both`               | `mobile`, `desktop` or `both`. Mobile uses Lighthouse's simulated slow 4G and CPU throttling.                                       |
| `--runs`        | `3`                  | Runs per page and form factor. The median run is the run with the median performance score.                                         |
| `--out`         | OS temp folder       | Folder for the full JSON reports. Open one in the Lighthouse viewer (googlechrome.github.io/lighthouse/viewer) to see it as a page. |

Compare the scores with the targets yourself. Keep reports out of the repository. Do not run two Lighthouse processes at the same time, because CPU contention makes performance scores wrong.

## Audit procedure

1. **Serve a production build.** Find the build and preview commands (`make help`, then `package.json` scripts). Prefer `make` targets when a Makefile exists. Build, then start the preview server in the background and wait for HTTP 200. Never audit a dev server: it serves unminified code, HMR clients and unoptimized assets, so its scores mean nothing. If the user gives a deployed URL (for example a preview deployment), you can audit it as well or instead.
2. **Pick the pages.** Audit one page per distinct template, plus the home page. Find templates from the routes folder, the sitemap or the router config. Keep the list to about 3 to 6 URLs. For a site with locales, audit the other locales only when their layout differs. Ask the user when the important pages are not clear.
3. **Run the script** with `--runs 3 --form-factor both`.
4. **Map each failing audit to the code.** Lighthouse names the element or the URL. Find the component, style, asset or config that causes it. Name the file and the change. Do not only repeat the Lighthouse title. Group duplicates: one shared component often fails the same audit on every page.
5. **Sort out what is not a real problem.** Mark these items as "expected" and keep them out of the suggestions:
   - Intentional project choices, for example `noindex` before launch (this fails `is-crawlable` and lowers SEO).
   - Local preview artifacts that the production host fixes: no HTTP/2, no text compression, no cache headers, no HTTPS. Check the host config (for example `vercel.json`, `netlify.toml`, `nginx.conf`) before you claim the host fixes it.
   - Third-party scripts or embeds that the user cannot change without a product decision.
6. **Report** in the format below. Then stop the preview server and ask for target scores.

### Audit report format

```markdown
## Lighthouse audit

Build: <command>. Server: <url>. Runs: 3 per page (median). Lighthouse <version>.

| Page | Form factor | Perf | A11y | Best practices | SEO |
| ---- | ----------- | ---- | ---- | -------------- | --- |

Performance runs: <scores of each run>, to show the noise.

### Suggestions (highest impact first)

1. **<category>: <short problem>** (<audit-id>, pages: <list>, impact: <weight or savings>)
   Cause: <file:line and what it does>
   Fix: <concrete change>
   Risk: <visual change / needs confirmation / none>

### Expected, not fixed

- <audit-id>: <reason>

Reports: <out folder>. Suggested targets: <what is realistic and why>.
```

Give realistic targets. Accessibility, best practices and SEO are mostly deterministic, so 100 is often possible. Mobile performance varies between runs, so a target of 100 can be noise-bound.

## Improve loop

Inputs: a target per category, and the form factors it applies to. When the user does not name a form factor, apply the targets to mobile and desktop. Apply them to every audited page unless the user names pages.

Before the first iteration:

- Run `git status`. Note the files that already had changes. Never edit, revert or stash those changes.
- Re-run the audit when the code changed since the last audit.

For each iteration:

1. **Choose one change.** Take the unmet category with the largest gap. In that category, pick the failing audit with the best impact for the smallest change. One iteration is one focused change (one cause, possibly in several files).
2. **Check the change against the guardrails** below. When a change needs a decision from the user, put it on a "needs decision" list and choose the next change.
3. **Apply the change.** Follow the project's code style.
4. **Verify it.** Run the project checks (type check, lint, tests, and visual regression tests when the project has them). Rebuild and restart the preview server.
5. **Measure it.** Re-run the script on the affected pages with `--runs 3`.
6. **Keep or revert.** Keep the change when the audit now passes or the category score goes up, and no other category drops by more than the noise level. Otherwise revert only your own edits for this iteration, and note why.
7. **Log the iteration**: change, files, scores before and after, kept or reverted.

Noise: a performance score on the same build can move by about 5 points between runs. Treat a change of less than 3 points as noise. When a performance target looks met, confirm it with `--runs 5` on all audited pages before you stop.

Stop when one of these is true:

- All targets are met and the confirmation run agrees.
- 3 iterations in a row gave no kept gain.
- Only "needs decision" items are left.
- You reach 10 iterations. Report and ask whether to continue.

### Guardrails

Do not game the score. These changes are not allowed:

- Detecting Lighthouse or headless Chrome (user agent, `navigator.webdriver`) to serve different content.
- Removing or hiding content or features, or deferring content so it loads only after the audit ends.
- `aria-hidden`, `role="presentation"` or empty `alt` on content that is meaningful.
- Disabling, skipping or loosening tests, lint rules or visual baselines.
- Removing a required project setting, for example `noindex` before launch.

Ask the user before these changes:

- A visible design change, for example colors for contrast, font sizes, spacing or layout. Show the old and new values.
- A copy or content change.
- A new dependency, a removed third-party script, or a change to the host or CDN config.
- Image quality reductions that a person can see.

Do not commit or push. The user reviews the result.

### Loop report format

```markdown
## Lighthouse improve loop

Targets: <targets>. Result: <met / not met>. Iterations: <n>.

| #   | Change | Files | Before | After | Result |
| --- | ------ | ----- | ------ | ----- | ------ |

Final scores (confirmation run, median of 5):
<score table>

Needs decision:

- <item>: <why, and the suggested change>

Checks run: <commands and results>.
```

## Notes about local scores

- Local scores are usually better than real-user data, because the server is on the same machine. Use the scores to compare builds, not as a promise of field Core Web Vitals.
- Lighthouse is one tool. An accessibility score of 100 does not prove WCAG compliance. Say so when the user targets accessibility.
