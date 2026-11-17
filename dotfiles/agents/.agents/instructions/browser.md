## Browser

Use the `browse` MCP server (OpenCode Browse) when a task needs my real Chrome session: logins, cookies or extensions.
Use `agent-browser` for clean, logged-out testing of local apps.

My Chrome has one profile per context. Each profile is a separate `browse` browser with a fixed id.
Pick the profile from the owner of the repo's git remote (`git remote get-url origin`):

| Remote owner                | Chrome profile | `browser` id                   |
| --------------------------- | -------------- | ------------------------------ |
| `mvstgmbh`, `mvst-h`        | MVST           | `chrome-bernats-macbook-pro-2` |
| `kartenmacherei`            | Celebrate      | `chrome-bernats-macbook-pro-3` |
| any other owner, or no repo | Personal       | `chrome-bernats-macbook-pro`   |

Pass the matching id as `browser` on every call that opens a tab. Without it, tabs open in Personal.
Never open a tab in a profile that does not match the repo.
If the matching id is not in the `status` output, stop and ask me.
