---
name: testing
description: Rules for tests. Use when you write, fix or run tests, or touch *.test.*, *.spec.* or __tests__ files.
---

## Testing rules

- Check the existing tests before you create one, and match their style, helpers and patterns.
- Never delete an existing test to make the suite pass. If a test looks unnecessary or wrong, ask the user before deleting.
- When fixing a specific test, run that test file alone first (saves time). Only after it passes, run the full suite to check for regressions.
- When the task is only to write or fix tests, do not change production code to make them pass. If a bug in the code makes a test fail, report it. When the task is to fix or build the code, change it as needed.
