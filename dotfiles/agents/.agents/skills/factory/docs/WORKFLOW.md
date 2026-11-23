# Factory workflow

Diagrams of what the `factory` skill does. They are for people. A run does not read this file. Update it when a stage changes.

## The short version

```mermaid
flowchart LR
    issues["My Linear issues<br/>in Todo"] --> gate["The parent checks<br/>that each issue is ready"]
    gate --> thread["One thread<br/>per ready issue"]
    thread --> pr["One draft PR<br/>per issue"]
    pr --> report["A report<br/>for me"]
```

Two roles do the work:

| Role | What it is | What it does |
| --- | --- | --- |
| Parent | The session where I type `/factory` | Picks issues, researches them, asks me questions, launches threads, reports. It writes no product code. |
| Thread | One T3 Code thread with its own worktree, one per issue | Reproduces, implements, verifies, opens the draft PR. |

## The parent

The numbers are the stages of `SKILL.md`.

```mermaid
flowchart TD
    start(["/factory"]) --> preflight["0. Preflight<br/>logins and tools work"]
    preflight --> collect["1. Collect<br/>read the threads of earlier runs"]
    collect --> fetch["1. Fetch<br/>my Linear issues in Todo"]
    fetch --> research["2. Research each new issue<br/>and apply the readiness gate"]
    research --> verdict{"Verdict"}

    verdict -->|ready| launch["4. Launch<br/>one thread and worktree per issue"]
    verdict -->|needs_answer| ask["3. Ask me the blocker questions<br/>in one batch"]
    verdict -->|not_ready| skip["Skip the issue<br/>draft a Linear comment"]

    ask -->|clear answer| launch
    ask -->|no answer, or vague| skip

    launch --> threads[["The threads work in parallel"]]
    threads --> report["5. Report"]
    skip --> report
```

Details that the diagram leaves out:

- A failed preflight check stops the run.
- The `ready` issues launch first. They do not wait for my answers.
- After my answers, the gate runs again on those issues.
- No new issues: the report shows the finished threads only.
- In a loop, the parent does not wait for the threads. The next run collects them.

## The readiness gate

Three questions, in this order. The first "no" decides.

```mermaid
flowchart TD
    issue(["Issue"]) --> q1{"1. Is it a type of work<br/>the factory can do?"}
    q1 -->|no| notReady(["not_ready"])
    q1 -->|yes| q2{"2. Do all 6 gate items<br/>have evidence?"}
    q2 -->|yes| q3{"3. How big is it?"}
    q2 -->|"no, but short answers<br/>from me close the gaps"| needsAnswer(["needs_answer"])
    q2 -->|"no, and they do not"| notReady
    q3 -->|"up to about 300 lines"| single(["ready: one PR"])
    q3 -->|"up to about 1200 lines"| stack(["ready: stack of 2 to 4 PRs"])
    q3 -->|more| notReady
```

| Question | What it checks |
| --- | --- |
| 1. Type of work | Not an investigation, a proof of concept, a change in several repos, a problem that only shows in prod, or a matter of taste with no reference. The repo has a profile. |
| 2. The 6 gate items | Expected result (cited screenshots seen), scope (related issues read), reproduction, verification, access, and the facts of the issue hold. |
| 3. Size | A stack also needs clear layers. |

`needs_answer` allows a maximum of 5 questions per issue. Each one must close with one short answer.

The code location, the approach and the exact content are not gate items. The thread works them out. The parent passes what it found as hints.

## Blocker or non-blocker

Each open question is one of two types.

| | Blocker | Non-blocker |
| --- | --- | --- |
| Test | A wrong guess costs more than about 15 minutes, or changes the result for the user | Everything else: a text, a name, a detail of the approach |
| What happens | The parent asks me before the launch | The thread uses the default and records it |
| Where I see it | In the question batch | At the end of the report, next to the PR |

## One thread

The numbers are the steps of `references/worker-rules.md`.

```mermaid
flowchart TD
    brief(["Brief from the parent"]) --> understand

    subgraph understand["Understand"]
        direction TB
        s1["1. Read the issue and the repo docs"] --> s2["2. Bootstrap the worktree"]
        s2 --> s3["3. Reproduce<br/>before screenshot, 20 minutes maximum"]
    end

    subgraph build["Build"]
        direction TB
        s4["4. Implement the smallest diff"] --> s5["5. Tests, lint, typecheck"]
        s5 --> s6["6. Review by a fresh subagent"]
        s6 --> s7["7. Verify in the real target<br/>after screenshots"]
    end

    subgraph ship["Ship"]
        direction TB
        s8["8. Commit, push, draft PR"] --> s9["9. Linear: review state, PR link"]
        s9 --> s10["10. Watch CI<br/>3 repair pushes maximum per PR"]
        s10 --> s11["11. Stop own servers and browsers"]
    end

    understand --> build
    build --> ship
    ship --> result(["12. Report: pr_opened"])
```

For a stack, "Build" runs one time for each layer, bottom first. "Ship" then opens one draft PR per layer.

A thread can stop at any step. It then opens no PR, leaves the branch as it is, and reports `stopped` with one clear question. It stops when:

- the brief does not match what it finds;
- the problem does not reproduce in 20 minutes;
- a decision has no safe default;
- the change is too big, or needs another repo or a new dependency;
- a secret, login or service is missing;
- two fix attempts failed.

## What never happens

- Merge, or mark a PR ready.
- Force push, except the rebase of the thread's own stack.
- A Linear, Slack or PR comment. They are drafts in the report.
- A launch of an issue that did not pass the gate.
- A secret typed in chat.

## Where the state lives

| What | Where |
| --- | --- |
| Accounts, Linear states, repo commands, limits | `~/.config/factory/profiles.md` (private, not in git) |
| Decisions and thread status | `~/.local/state/factory/ledger.jsonl` |
| Issue state | Linear |
| Code | one T3 worktree per issue |
