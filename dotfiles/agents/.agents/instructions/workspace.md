## Workspace Map

Where my code lives on this Mac:

| Path | What | GitHub owner |
| --- | --- | --- |
| `~/mvst/repos` | MVST work repos | `mvstgmbh` |
| `~/Development` | Personal projects | `berenar` |
| `~/dotfiles` | My dotfiles, linked into `~` with stow | `berenar` |

- Clone a new MVST repo into `~/mvst/repos`, and a personal repo into `~/Development`.
- T3 Code makes and removes worktrees by itself, in `~/.t3/worktrees/<repo>/`. Do not run `git worktree add` yourself.
- To find a repo by name, look in these folders before you search the whole disk.

### Agent config lives in dotfiles

These paths are symlinks into `~/dotfiles/dotfiles/`. Edit and commit them there:

- `~/.agents` (instructions, skills, reports): `agents/.agents`
- `~/.claude-mvst/CLAUDE.md`, `settings.json`, `skills`, `hooks`: `claude/.claude`
- `~/.codex/AGENTS.md`: generated. After you change a file in `~/.agents/instructions`, run `~/dotfiles/scripts/build-codex-agents-md.sh`.

If the home folder is not `/Users/berenar`, this is a remote T3 Code machine. There, `~/dotfiles` is a copy that updates itself from `main`: do not edit or commit it. The repo paths above do not apply there.
