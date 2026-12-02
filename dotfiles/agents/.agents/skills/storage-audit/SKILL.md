---
name: storage-audit
description: Analyse disk usage on this Mac with the mole CLI (`mo analyze`), list the biggest contributors to low free space, and suggest cleanups ordered by gain. Report-first, never deletes without confirmation. Use when the user says "storage audit", "disk is full", "low on storage", "what uses my disk", "free up space", "I should have more free storage", or asks what the biggest folders on the computer are.
---

# Storage audit

Find out where the disk space went, then suggest cleanups from the biggest gain to the smallest.
This skill is report-only until the user picks a cleanup.

## 1. Scan

Run the scan script. It takes about 3 minutes, so give it a 600s timeout. Save the output to the scratchpad.

```bash
python3 -I ~/.agents/skills/storage-audit/scripts/scan.py > <scratchpad>/storage-report.txt 2>&1
```

The report has four parts:

- **Disk**: total, used and free space of the data volume.
- **Mole overview**: the machine-wide view. `[insight]` rows are items mole knows how to clean.
- **Home tree**: every folder of 1GB or more, drilled into folders of 3GB or more.
- **Git worktree folders**: each worktree with its size, age in days, and count of uncommitted files.

If `mo` is missing, tell the user to run `brew install mole` and stop.

## 2. Extra checks

Run these in parallel while you read the report:

- `mo purge --dry-run < /dev/null | tail -20`: old build output and `node_modules` that mole can remove.
- `docker system df` if the OrbStack or Docker image is big. If the daemon is not running, say so. Do not start it without asking.
- For the biggest clean worktrees (dirty = 0), check if the branch has unpushed or unmerged commits:
  `git -C <worktree> log --oneline @{upstream}..HEAD 2>/dev/null | wc -l` and `git -C <worktree> branch --show-current`.

Do not run `mo clean`, `mo installer` or `mo uninstall`. They are interactive or need sudo.

## 3. Report

Start with one line: total, used, free.

Then show a table of the **biggest contributors**, at most 10 rows. Group related folders into one row when they share a cause:

- All worktree folders together (show the total and the split per parent folder).
- Package manager stores and caches together (pnpm, npm, yarn, uv, Homebrew).
- App data per app (Claude, Chrome, Raycast and so on).

Columns: size, what it is (in plain words), path. Do not count a folder twice: a parent row must not include a child that has its own row.

## 4. Suggestions

List the cleanups in order of gain, biggest first. For each one give:

1. The estimated gain in GB.
2. The risk: **safe** (cache, can be rebuilt), **check first** (may hold work), or **your call** (personal files).
3. The exact command or the action in an app.

Use [REFERENCE.md](REFERENCE.md) for the usual cause and the right command for each kind of item.

End with the total gain if the user does all **safe** items, and ask which ones to do.

## Rules

- Never delete, prune or empty anything without explicit confirmation for that item.
- Use `trash`, not `rm`. Emptying the Trash is permanent: say so before you suggest it.
- Remove git worktrees with `git worktree remove <path>` from the main checkout, then `git worktree prune`. Do not trash a worktree folder directly.
- Never touch a worktree with uncommitted files or unpushed commits unless the user says so for that worktree.
- Sizes come from mole in decimal GB. A sparse disk image (OrbStack, Docker, VMs) can show a size bigger than its real use. Say so when it matters.
