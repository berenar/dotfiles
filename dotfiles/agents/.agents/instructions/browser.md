## Browser

Use one of these two tools:

- `agent-browser` (CLI, headless) is the default: local apps, UI tests, screenshots and public pages. It does not open a window.
- `browse` MCP server (OpenCode Browse) controls my real Chrome. Use it only when I ask for my browser, or when the task needs my logins, cookies or extensions.

My Chrome has one profile per context. Each profile is a separate `browse` browser with a fixed id.
Pick the profile from the owner of the repo's git remote (`git remote get-url origin`):

| Remote owner                | Chrome profile | `browser` id                   |
| --------------------------- | -------------- | ------------------------------ |
| `mvstgmbh`, `mvst-h`        | MVST           | `chrome-bernats-macbook-pro-2` |
| any other owner, or no repo | Personal       | `chrome-bernats-macbook-pro`   |

Pass the matching id as `browser` on every call that opens a tab. Without it, tabs open in Personal.
Never open a tab in a profile that does not match the repo.
If the matching id is not in the `status` output, stop and ask me.
