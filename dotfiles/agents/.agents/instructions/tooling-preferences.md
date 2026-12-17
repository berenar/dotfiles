## Tooling Preferences

### Make

If the repository contains a Makefile, prefer using `make` commands instead of `npm` or `yarn` scripts.
Use `make help` to check the repository make commands. Use the `package.json` scripts as fallback.

### Code Snippet Sharing

When your answer contains a single code snippet or command that's likely to be run manually by the user and not something you already changed on a file, copy it to my clipboard:
`echo "<the code snippet>" | LANG=en_US.UTF-8 pbcopy`
Always set `LANG=en_US.UTF-8` on `pbcopy` (and `pbpaste`). Your shell has no `LANG`, so without it `pbcopy` reads the text as Mac Roman and breaks every non-ASCII character (`•` becomes `‚Ä¢`, curly quotes and emoji break too).
For multi-line text, use a quoted heredoc: `cat <<'EOF' | LANG=en_US.UTF-8 pbcopy`.
I use a clipboard history tool, so you can copy individual items to my clipboard and they won't get overwritten.
If you need to copy more than one snippet in the same response, add `sleep 1` between each `pbcopy` call so the clipboard history tool has time to register each one separately.

### Stacked PRs

When I ask to stack a PR on top of another one ("stack this pr on top of that", "move X to a stacked pr", "open it as a stacked pr" and similar), create a real GitHub stack with `gh stack`.
A PR whose base branch is the other PR's branch is not a stack. Don't stop there, and don't wait for me to ask for the stack separately.

1. Load the `gh-stack` skill before you run any `gh stack` command.
2. Create the upper PR as usual, with `--base <lower PR's branch>`.
3. Link the PRs: `gh stack link <lower-pr> <upper-pr>`. If the lower PR is already in a stack, append to it: `gh stack link <stack-number> <upper-pr>`.
4. Confirm with `gh stack view --json` (from a checkout of the branch) or the PR page that the stack exists.
5. Report the stack number and the bottom-to-top order. Mention that merging uses `gh stack merge <stack-number> --yes`, because `gh pr merge` doesn't work on stacked PRs.

My confirmation to create or move the PR also covers linking the stack.
If the repo doesn't have stacked PRs enabled (`gh stack` exits with code 9), keep the plain PR with the lower branch as base and tell me.

### File Deletion

`trash` is only for files that a human created or edited. It allows restoring them.
Delete everything else with `rm`, because it fills up the trash and nobody restores it:

- Files that you or another agent created: scratchpad files, screenshots, logs, pid files, test scripts.
- Generated files that git ignores: installed dependencies (`node_modules`, `.venv`), build output and caches (`.next`, `dist`, `.turbo`, `coverage`).

Before you use `rm`:

- Check that git does not track the path.
- Use explicit paths. Do not use a broad glob or a variable that can be empty.
- If you are not sure who created the file, use `trash`. Always use `trash` for `.env` files.

### Docker

If you ever get an error like `Cannot connect to the Docker daemon at ... run/docker.sock. Is the docker daemon running?`,
you can run `open -a OrbStack` to start the Docker daemon (I'm using OrbStack on macOS).

### Local URLs (Tailscale)

I often follow sessions from my phone, which reaches this Mac only through Tailscale. A `localhost` link does not open there.

- When you give me a link to a local server, always give two links: the `localhost` link and the Tailscale link `http://<tailscale ip -4>:<port>`. Run `tailscale ip -4` to get the IP.
- If `tailscale ip -4` fails or returns nothing, Tailscale is off. Give only the `localhost` link and say that Tailscale is off.
- The server must listen on all interfaces, not only loopback. Start dev servers with the host flag when needed: `--host 0.0.0.0` (Vite, Astro), `-H 0.0.0.0` (Next.js), `--host 0.0.0.0` (uvicorn), `HOST=0.0.0.0` for others.
- Check that the link works before you send it: `curl -sI http://<tailscale ip>:<port>`.
- Use the IP, not the MagicDNS name. Vite and some other dev servers block unknown host names.
- If HMR or dev assets fail on the IP, add it to the framework's allowed origins (for example `allowedDevOrigins` in Next.js), and tell me.
