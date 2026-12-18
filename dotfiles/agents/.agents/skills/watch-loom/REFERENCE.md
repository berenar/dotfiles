# watch-loom: running loom-fetch.js per browser tool

`loom-fetch.js` is one JavaScript expression. Run it in the signed-in Loom tab.

- By default it resolves to the full result: `{ videoId, title, video: { url } | { error }, transcript: { text } | { error } }`.
- If `globalThis.WATCH_LOOM_DOWNLOAD` is true, it saves the result as `watch-loom-<id>.json` in the browser's downloads folder. It resolves only to a short status: `{ video, transcript, downloaded }`.

Use download mode when the tool can't write files. Then the signed URL and the transcript don't pass through the context. A part that failed has `error` and the other part still works.

## browse MCP (`execute`)

It can read and write files under `/private/tmp` and `$TMPDIR` only, so keep `$W` there (the SKILL.md default is fine).

```js
const result = await page.evaluate(await files.read("<W>/loom-fetch.js", "utf8"));
await files.write("<W>/loom.json", JSON.stringify(result));
return { video: result.video.error ?? "ok", transcript: result.transcript.error ?? "ok" };
```

- `files.read` needs `"utf8"`, or it does not return a string.
- `location` and `fetch` exist only inside `page.evaluate`.
- Close the tab with the `tabs` tool (`action: "close"`). `page.close()` throws in `execute` and leaves the tab open.

Then run `loom-prepare.sh "$W"`.

## Tools that can't write files

Read `loom-fetch.js` and wrap its content in one expression. A statement in front of it (like `x = 1; <file content>`) does not work in every tool:

```js
(async () => { globalThis.WATCH_LOOM_DOWNLOAD = true; try { return await <file content>; } finally { globalThis.WATCH_LOOM_DOWNLOAD = false; } })()
```

| Tool | Call |
| --- | --- |
| claude-in-chrome | `javascript_tool` with that expression |
| Playwright MCP | `browser_evaluate` with `() => <that expression>` |
| Chrome DevTools MCP | `evaluate_script` with `() => <that expression>` |

Then pick the newest download (the browser adds ` (1)` if the name exists) and pass it to prepare:

```bash
"$S/loom-prepare.sh" "$W" "$(ls -t ~/Downloads/watch-loom-<id>*.json | head -1)"
```

If no file appears, the browser asks where to save, or blocks downloads. Then run the code without the first line. It returns the full result: save it as `$W/loom.json` with a file write, and don't repeat the signed URL in replies.

## agent-browser

Works only if its browser session is signed in to Loom. It prints the result as JSON on stdout, so write it straight to the file:

```bash
agent-browser eval --stdin <"$S/loom-fetch.js" >"$W/loom.json"
"$S/loom-prepare.sh" "$W"
```
