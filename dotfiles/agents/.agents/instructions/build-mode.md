## Build Mode

Do not commit any changes unless the user has explicitly requested it.
Do not push any changes unless the user has explicitly requested it. A message that says "push", "open a pr", "create a pr" or "deploy" is the request and the confirmation. Do not ask again.
When the user asks to commit WIP changes, invoke the `commit` skill before staging or committing.

### Subagent models

Use `sonnet` at low effort for simple subagent work, such as search, reading and mechanical edits. Use `opus` at low effort for the rest. Do not use `haiku`. A model or effort that I name wins.

Use the `worker` agent for every subagent that needs no MCP tool and no skill. In Workflow scripts, pass it as `agent(prompt, { agentType: 'worker' })`. Use `general-purpose` only when the task needs an MCP tool or a skill.

A subagent never runs a command, `sleep` or poll loop longer than 4 minutes. For a longer wait (CI, build, deploy, long tests) it ends its turn and says what to check. The main thread does the waiting.

### Check UI work in a browser

Before you say a UI change is done, or give me a local or preview URL, open the page with `agent-browser`. Click through the changed flow and check the console for errors. Fix the errors before you report.

### After a deploy to prod

When a deploy to prod finishes, suggest a regression check in one line (the `regression-check` skill). Do not run it unless I say yes, because it uses a lot of tokens.

### Working tree vs worktree

Before you change files for a new task, run `git status`.

- Clean tree: work in the current checkout.
- Uncommitted changes that you made earlier in this session for the same task: keep working in the current checkout.
- Uncommitted changes that are not yours or not related to the task: another session is probably working in this checkout. In T3 Code, move this thread to a new worktree with the T3 worktree handoff tool and do all the work there. Outside T3 Code, stop and ask me. Do not run `git worktree add` yourself.

Never stash, reset, commit or edit the unrelated changes. If you are not sure whether the changes are related, ask.
