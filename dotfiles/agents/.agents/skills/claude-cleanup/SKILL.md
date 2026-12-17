---
name: claude-cleanup
description: Check how the user really uses Claude Code and clean up unused, duplicated or broken plugins, skills, MCP servers and connectors. Use for "clean up my claude" or "what is using my context".
disable-model-invocation: true
---

# Claude cleanup

Find the plugins, skills, MCP servers and connectors that the user never or rarely uses, and turn off only what they approve. The setup must keep working as it does today. Saving tokens is the bonus, not the goal.

## Rules

- Suggest removing only what the usage data shows as never or rarely used. Keep what the user uses regularly, even if it costs a lot of context.
- If you are not sure, keep it and ask.
- Change nothing until the user approves it item by item. "Looks good" on the report is not approval for every item.
- Prefer turning off to uninstalling. Uninstall only what the user explicitly names.
- Never change these, only mention problems: `CLAUDE.md` and other instruction files, hooks, permissions, model and effort settings, project-level config (a repo's `.claude/` or `.mcp.json`), and anything managed by the company.
- Never print tokens, API keys or env values. Print only names and keys.

## 1. Measure (read-only)

1. Run the usage script in this skill's folder. It prints no secrets and changes nothing:

   ```bash
   python3 <skill-dir>/scripts/usage.py --days 90
   ```

   It counts skills, typed slash commands, MCP calls and agents, also inside subagents. It also lists the MCP servers, their scopes and the installed plugins. If it warns that the history is short, do not call anything unused.
2. Run `claude -p "/context"` for the active items and their context cost. Some connectors load late, so say if the numbers look incomplete.
3. Before you call an item unused, check these:
   - The lifetime counts from `.claude.json`. If two sources disagree, trust the one that shows more use.
   - Plugins that work without visible calls: hooks, a status line, a language server.
   - Other skills, agents or instruction files that refer to it.
4. Look for duplicates, and compare the uses of each copy:
   - One service connected more than once: a claude.ai connector, a local MCP server, or a plugin with its own MCP server. Compare URLs and commands, not only names.
   - One MCP server in several scopes.
   - One skill as the user's copy, a plugin copy and a claude.ai copy, also under a slightly different name.
   - Different tools for the same job, such as several browser tools.
   - One plugin in two versions or from two marketplaces.
5. Look for broken things and leftovers:
   - Servers that fail or wait for a sign-in. Run `claude mcp list`, but report only names and status, because its output can contain secrets.
   - Plugins that are disabled but still installed, marketplaces that no plugin uses, empty or broken skill folders.
   - Settings and hooks that point to missing files.
6. Note these, but do not change them: plugins or hooks that make their own model calls, plain-text secrets in config (file and key name only), and instruction files that repeat or contradict each other.

## 2. Report, then stop

Show uses, last use, context cost and source for each item, in this order:

1. **Duplicates:** the copies, their uses, and what only one of them can do. Suggest keeping the most used one that works and is signed in. Two tools for one job can have different purposes (a headless browser and the user's real browser), so ask first. If a plugin has both skills and an MCP server, say what else goes away with it.
2. **Broken things and leftovers:** ask whether to fix or turn off each broken item. Broken does not mean unused.
3. **Suggest to turn off:** no uses, not installed recently, and nothing depends on it. Say what the user loses and how to turn it on again.
4. **Ask me:** 1 to 3 uses, recently installed, probably seasonal, or used by something else. One short question each.
5. **Largest context costs:** the top 5, also if used. For the user's own skills, offer a shorter description that keeps every trigger word, and show the old and new text.
6. **For your information:** the findings from step 1.6, one line each.
7. **Keep:** names only.

Do not promise a token saving that you did not measure. All skill descriptions share one budget, so when one goes away, the others can grow into its space.

Wait for the user's answers.

## 3. Apply only what was approved

1. Copy every file that you will change to a backup folder, and say where it is.
2. Check the current Claude Code docs, then turn things off:
   - **Skills:** `skillOverrides` in `settings.json`. Prefer `"user-invocable-only"`, which keeps the slash command, to `"off"`. It does not work for marketplace plugin skills.
   - **Plugins:** `false` in `enabledPlugins`.
   - **MCP servers and connectors:** `deniedMcpServers`, for example `{"serverName": "claude.ai Slack"}`. This blocks it in all projects. For only some projects, point the user to the switch in `/mcp`.
3. Start a new session. Check that it loads without errors and that the kept items are still there. Compare `/context` before and after.
4. List each change with the exact step to undo it, and say what did not improve. Do not commit or push.
