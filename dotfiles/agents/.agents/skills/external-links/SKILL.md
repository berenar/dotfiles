---
name: external-links
description: How to fetch linear.app, github.com, gitlab, notion.so and sentry.io URLs. Use when a message contains one, before WebFetch.
---

## How to fetch each service

- **Linear** (`https://linear.app/*`): Use the Linear MCP. If it's not enabled in the current session, ask the user to enable it first, then retry. Do not WebFetch — the page requires auth. When implementing a plan derived from a Linear issue, you should create a branch named like `Issue.branchName` suggests. Request that field when you fetch the issue (`RetrieveEntities`). To see the images in an issue, pass its description as returned to `ExtractImages`. The same works for comment bodies.
- **GitHub** (`https://github.com/*`): Use the GitHub CLI (`gh`) for everything — issues, PRs, files, comments, runs. Run `gh --help` if you need to discover the right subcommand. Do not WebFetch.
- **GitLab**: No MCP configured. Try WebFetch first in case the link is public. For private repos, ask the user to paste the content directly.
- **Notion** (`https://www.notion.so/*`): Use the Notion MCP. If not enabled, ask the user to enable it, then retry. Do not WebFetch.
- **Sentry**: Use the Sentry MCP. If not enabled, ask the user to enable it, then retry.
