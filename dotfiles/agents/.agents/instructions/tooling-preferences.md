## Tooling Preferences

### Make

If a Makefile exists, check `make help` and prefer Make. Fall back to package.json scripts.

### Blocked links

When you cannot get the content of a link (blocked, 403, login wall, captcha page or empty body), load the `agent-reach` skill and try its route for that site before you tell me that you cannot open it. If that also reports a block or a login, stop and tell me. Do not use it for private or signed-in pages (Linear, Notion, Slack, client previews), because it can send the URL to an outside reader service.

### Code Snippet Sharing

Copy commands or snippets I’m likely to run manually unless you already applied them to a file. Always set `LANG=en_US.UTF-8` for both pbcopy and pbpaste.

- Single line: `echo "<snippet>" | LANG=en_US.UTF-8 pbcopy`
- Multiline: use a quoted heredoc starting with `cat <<'EOF' | LANG=en_US.UTF-8 pbcopy`.
- Separate clipboard entries with `sleep 1` so clipboard history catches each one.

### Stacked PRs

When I ask to create or move a stacked PR, that includes linking it. Load the `gh-stack` skill before any `gh stack` command.

1. Create the upper PR with `--base <lower branch>`.
2. Run `gh stack link <lower-pr> <upper-pr>`. For an existing stack use `gh stack link <stack-number> <upper-pr>`.
3. Verify with `gh stack view --json` from the branch or check the PR page. A base branch alone is insufficient.
4. Report the stack number and bottom-to-top order. Mention `gh stack merge <stack-number> --yes` because `gh pr merge` fails on stacked PRs.

If stacks are disabled (exit 9), keep the plain PR based on the lower branch and tell me.

### File Deletion

Use `trash` for human-created or edited files, uncertain ownership, and all .env files.
Use `rm` for agent-created files and ignored generated dependencies, builds and caches. First verify Git does not track the path. Use explicit paths. Avoid broad globs and variables that could be empty.

### Docker

If the Docker daemon is unreachable, start OrbStack with `open -a OrbStack`.

### Local URLs (Tailscale)

My phone reaches this Mac via Tailscale. Bind dev servers to all interfaces (Vite/Astro `--host 0.0.0.0`, Next.js `-H 0.0.0.0`, uvicorn `--host 0.0.0.0`, others `HOST=0.0.0.0`).

- Run `tailscale ip -4`. Send both localhost and `http://<IPv4>:<port>`. Use the IP, never MagicDNS.
- If the command fails or returns nothing, send only localhost and say Tailscale is off.
- Verify with `curl -sI http://<IPv4>:<port>` before sharing. If HMR or assets fail on the IP, add it to the framework's allowed origins (Next.js `allowedDevOrigins`) and tell me.
