## Coding Preferences

### General

Do not add code comments, except for a reason that the code cannot show, such as a workaround for a library bug.
Keep control flow flat: return early instead of nesting `if` blocks. A simple ternary is fine, a nested one is not.
Use built-in modules and avoid external dependencies where possible.
Ask me before you add a dependency.

### TypeScript and JavaScript

Prefer async/await to promise/then.
Prefer `import` to `require`, and named imports to default imports.
Don't use `any`. Use the correct type, or `unknown` as a last resort.
Prefer `const` to `let`.
