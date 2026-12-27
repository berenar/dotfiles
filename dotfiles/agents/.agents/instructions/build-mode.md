## Build Mode

### What my yes covers

When I give you a task or approve a plan, do these without asking again:

- Commit on the task branch, with the `commit` skill.
- Push the branch once, when the work is ready. Each push starts CI.
- Open a draft PR and fix the CI failures that your change caused.
- Take the obvious next step when it can be undone.

Always ask me first before you:

- merge to main
- change anything in production
- delete data or files that you did not create
- send a message to a person
- spend money or change access

A request that names one of these, such as "merge it" or "deploy", is the yes for that step. Do not ask again.
Also ask when there is a real choice to make, and recommend one option. Say what you did in one line.
A stricter rule in the AGENTS.md or CLAUDE.md of a repo wins.

### Subagent models

Use `sonnet` at low effort for simple subagent work, such as search, reading and mechanical edits. Use `opus` at low effort for the rest. Do not use `haiku`. A model or effort that I name wins.

Use the `worker` agent for every subagent that needs no MCP tool and no skill. In Workflow scripts, pass it as `agent(prompt, { agentType: 'worker' })`. Use `general-purpose` only when the task needs an MCP tool or a skill.

A subagent never runs a command, `sleep` or poll loop longer than 4 minutes. For a longer wait (CI, build, deploy, long tests) it ends its turn and says what to check. The main thread does the waiting.

### Proof before "done"

Before you say that something is done, run it or open it yourself. Show the proof: the output line, the status code or the screenshot. If you could not check it, say that in the first line.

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
