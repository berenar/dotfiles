# Source recipes

Each recipe is for one read-only sonnet subagent. All times are returned in Europe/Madrid. Output is a compact per-day list: time window, client or project guess, one-line topic, evidence link or id. If the tool is missing or needs auth, report that and stop.

## Google Calendar

- List the events with the Google Calendar connector: primary calendar, timezone Europe/Madrid.
- Skip events the user declined.
- Skip all-day events. Holidays and out-of-office (OOO) events are day-off info only, not work time.
- Keep the response status (accepted, tentative, needs action).
- Note the user's own blocks (focus time, working sessions).
- Return the event id, so it can be passed as `calendarEventId`.

## Linear

- With the Linear connector, get my user id, then the issues assigned to me that changed in the range, then their comments.
- Return issue identifier and id, title, state changes in range, and the user's comments (topic only).

## GitHub

- Use the `gh` CLI. Examples:
  - `gh search prs --author @me --updated ">=YYYY-MM-DD"`
  - `gh search commits --author @me --committer-date ">=YYYY-MM-DD"`
  - `gh api users/<login>/events` for pushes, reviews and comments
  - reviews and comments on other people's PRs
- Limits: the events API only reaches back about 90 days and 300 events. Commit search caps at 100 results. Say so when the range is near those limits.
- Return PR or commit refs, repo, timestamps and a one-line topic.

## Slack

- Search public and private messages with the Slack connector.
- Query `from:me` with `on:`, `after:` and `before:` dates.
- Return messages per channel and time.
- Never copy message content beyond a short topic.

## AI session history

Count only human messages. Skip scheduled-task, compaction, delegated-task and subagent messages.

Claude Code transcripts:

- Folders: `~/.claude-mvst/projects`, `~/.claude/projects`.
- Files: `*.jsonl`. Each line has a UTC `timestamp` and a `cwd`.

T3 Code:

- Database: `~/.t3/userdata/statev2.sqlite`. Open it read-only: `sqlite3 -readonly`.
- Read threads, project names and message timestamps.

Codex:

- Folder: `~/.codex/sessions`.

Bursts:

- A gap over 30 min starts a new burst.
- Add 10 min per burst.

Merging:

- Merge T3 Code and Claude Code records of the same thread by timestamp.

Classification:

- Client work often lives in T3 Code projects whose workspace is a scratch folder (`~/.t3/scratch/...`), not a repo.
- Classify by T3 project name and thread title too, not only by repo `cwd`.
- Example: middleware work for a client was in a T3 project named "<client> Middleware proposal".

## Meeting notes (optional)

- Use the meeting notes connector, if there is one. If not, skip this source.
- Use it to find meetings that are not on the calendar.
- Return title, time window and attendees count. No transcript content.
