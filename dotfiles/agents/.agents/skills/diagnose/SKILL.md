---
name: diagnose
description: Step-by-step diagnosis of hard bugs and performance regressions. Use for "diagnose this", "debug this" or something broken.
---

# Diagnose

## 1. Reproduce

Before you theorize, build a command that shows the bug with a clear pass or fail: a failing test, a script against the dev server, a browser script, a replayed request, or a `git bisect run`.

- It must show the failure the user described, not a similar one nearby. Note the exact symptom.
- Make it fast and deterministic. For a flaky bug, loop it until the failure rate is high enough to debug.
- If a person must click, copy `scripts/hitl-loop.template.sh` and drive them with it.
- If you cannot reproduce it, stop. Say what you tried, and ask for access, a captured artifact (HAR, logs, recording) or permission to add temporary instrumentation in production.

## 2. Find the cause

- List 3 to 5 ranked hypotheses, each with a prediction that can prove it wrong. Show me the list, then go on without waiting.
- Test one variable at a time. Prefer a debugger to logs.
- Give every temporary log a unique prefix, for example `[DEBUG-a4f2]`.
- For a performance regression, measure a baseline first, then bisect.

## 3. Fix

- Turn the reproduction into a regression test and watch it fail before you fix the bug. The test must exercise the real call pattern.
- If no place in the code allows such a test, report that as a finding. Do not write a shallow test instead.

## 4. Clean up and report

- Run the original reproduction again.
- Remove all `[DEBUG-...]` logs and throwaway files.
- Report the cause, the evidence for it, and what would have prevented the bug.
