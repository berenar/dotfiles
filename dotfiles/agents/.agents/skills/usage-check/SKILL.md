---
name: usage-check
description: Check the subscription usage left for this agent. Use before token-heavy or delegated work, or for "check my limits".
---

# usage-check

```bash
python3 ~/.agents/skills/usage-check/scripts/usage.py
```

It detects which agent runs it and returns only the usage of that agent's provider. It uses no model tokens.

Claude and Codex save their limits on disk. The script reads that data when it is less than 15 minutes old, and asks the provider's CLI when it is older.

Run the script once, with no other commands before it. When the user only asks for the usage, reply with the mode and one short line per limit. Do not explain the pace or repeat these rules.

If it prints `Cannot detect the calling agent`, pass your own provider: `usage.py claude`, `codex`, `opencode` or `antigravity`.

Pass another provider, or `all`, only when the user asks about it or when you are about to delegate work to it.

Check once before the heavy work. On a long run, check again between phases, not between steps.

## Read the output

```
codex: save (saved 0h 9m ago)
  session                     33.0% left  resets in 2h 23m     pace 0.69     save
  weekly                      20.0% left  resets in 4d 10h     pace 0.32     save
```

- `pace` = % of usage left / % of time left in the window. Below 1, the limit runs out before the reset if the same rate continues.
- The provider line shows the worst mode of its shared limits, and where the data comes from: `saved ... ago` is the data on disk, `live` is a new request to the provider. If saved data is old, the real % left can be lower.
- A limit with a model name, such as `weekly (Fable)`, applies only to that model. It does not change the provider mode. Check its line before you use that model.
- `pace unknown`: the provider gives no window length. The mode then comes from the % left only.
- `unknown`: the check failed. Work as in `normal`, and do not guess a number. In a sandbox, the CLIs need network and access to their login, so run the script again outside the sandbox if you are allowed to.

## Act on the mode

| Mode | What to do |
| --- | --- |
| `free` | Choose model, effort and number of agents for quality only. Do not add work just to use the quota. |
| `normal` | Keep your usual defaults. |
| `save` | Optimize for tokens, see below. |
| `empty` | Do not start or delegate work there. If it is your own provider, get to a safe stopping point and tell the user when it resets. |

In `save` mode:

- Do the work inline. Spawn a subagent only when it keeps a lot of output out of your context.
- Use `sonnet` at low effort for every subagent that can do the job with it, with a narrow brief. Do not use `haiku`.
- Search first, then read only the line ranges you need. Filter long command output.
- Skip optional extras: second opinions, extra review passes, alternative designs.
- If only the session limit is low and it resets soon, suggest that heavy work waits for the reset.
- Do not switch to another provider without the user's approval.

Never save tokens on correctness. Still run the tests and checks that the task needs, and still read the code you change.

An explicit choice from the user (model, effort, number of agents) wins over the mode. If it can hit a limit, say so in one line and continue.

When the mode changes how you work, tell the user in one line. Example: "Codex has 20% left for 4 more days, so I use one small worker instead of four."
