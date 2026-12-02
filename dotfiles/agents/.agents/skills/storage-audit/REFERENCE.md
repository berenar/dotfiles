# Cleanup reference

Usual causes of big folders on this Mac, and how to clean each one.

| Item | Typical path | Risk | Cleanup |
| --- | --- | --- | --- |
| Claude Code agent worktrees | `<repo>/.claude/worktrees/agent-*` | check first | `git -C <repo> worktree remove <path>` for each clean one, then `git -C <repo> worktree prune` |
| T3 Code worktrees | `~/.t3/worktrees/<repo>/<branch>` | check first | Archive the thread in T3 Code, or `git worktree remove` from the main checkout |
| Manual worktrees | `<repo>.worktrees/<slug>` | check first | `git -C <repo> worktree remove <path>` |
| Orca workspaces | `~/orca/workspaces/<repo>/<branch>` | check first | Remove the workspace in Orca, or `git worktree remove` |
| OrbStack / Docker data | `~/Library/Group Containers/HUAQ24HBR6.dev.orbstack/data` | check first | Start OrbStack, then `docker system df`, then `docker system prune -a` (add `--volumes` only if the user agrees to lose volume data). OrbStack gives the space back automatically |
| Trash | `~/.Trash` | your call | Empty the Trash in Finder. Permanent |
| Old downloads | `~/Downloads` | your call | List files older than 90 days: `find ~/Downloads -maxdepth 1 -mtime +90` |
| `node_modules` and build output | many repos | safe | `mo purge --dry-run`, then `mo purge` (interactive, the user runs it) |
| pnpm store | `~/Library/pnpm/store` | safe | `pnpm store prune`. Old store versions (`v3`, `v10` when `v11` is current) can go to the Trash |
| Package caches | `~/Library/Caches`, `~/.npm`, `~/.cache` | safe | `mo clean --dry-run`, then `mo clean` (the user runs it, it needs sudo) |
| Claude desktop VM | `~/Library/Application Support/Claude/vm_bundles` | check first | Used by Claude desktop features that run in a VM. Remove only if the user does not use them |
| Chrome on-device model | `~/Library/Application Support/Google/Chrome/OptGuideOnDeviceModel` | safe | Turn off the on-device AI in Chrome settings, or Chrome downloads it again |
| Raycast clipboard history | `~/Library/Application Support/com.raycast.macos/clipboard` | your call | Lower the history limit in Raycast settings |
| Android SDK images | `~/Library/Android/sdk/system-images` | check first | Remove old images in Android Studio SDK Manager |
| Xcode simulators | `~/Library/Developer/CoreSimulator/Devices` | safe | `xcrun simctl delete unavailable` |
| Local AI models (`.gguf` and similar) | app support folders | your call | Remove in the app that owns the model |
| Unused apps | `/Applications` | your call | `mo uninstall` (interactive, the user runs it). Remind the user to press `D` to also remove personal data |

Space that the report does not explain (used space minus the home tree and `/Applications`) is usually macOS system data, APFS snapshots or swap. Check snapshots with `tmutil listlocalsnapshots /`.
