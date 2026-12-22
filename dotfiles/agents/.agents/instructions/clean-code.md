## Clean Code

### Scope: no boy scout rule

Apply these rules only to code you write or change for the current task.

- Do not refactor, rename, reformat or delete code outside the task, even when it breaks these rules.
- Exception: if your change makes code dead (you removed its last caller), delete it.
- Exception: if your change makes a comment wrong, fix or delete that comment.
- If you see a real problem outside the scope, mention it in one line at the end. Do not fix it.
- When the existing file uses a different convention, follow the file, not these rules.

When reviewing, report violations in the diff only. Pre-existing code is not part of the review.

### Style

These are preferences. Break one when following it makes the code harder to read.

- Search for an existing helper before you write one. Do not extract a helper for a one-line expression used once.
- Name side effects: a function that creates when missing is `getOrCreateConfig`, not `getConfig`.
- No Hungarian notation and no `I` prefix on interfaces.
- With more than about 3 parameters, use a typed object.
- Prefer two functions to a boolean flag parameter that switches behavior.
- Do not mutate parameters. Return a new value.
- Name magic numbers and strings with a constant, an `as const` object or a string literal union.
- For a type tag that grows, use a discriminated union with an exhaustive `switch` (`never` check) or a lookup `Record`. Use classes only when the codebase already uses them.
- Read env vars and config at a high level and pass them down.
- Export only what other modules use. Exported functions get explicit parameter and return types.
- No floats for money.

### Safeties

Do not use `@ts-ignore`, `eslint-disable`, `!` non-null assertions or skipped tests to make something pass.

### Tests

These add to the `testing` skill.

- Cover the boundaries that can break, not only the happy path.
- When you fix a bug, add tests for the similar cases near it.
- Unit tests do not hit a real network or database.
- No `.skip` without a reason in the test name.
- If code is hard to test, report it as a design problem. Do not force the test with heavy mocks of internals.
