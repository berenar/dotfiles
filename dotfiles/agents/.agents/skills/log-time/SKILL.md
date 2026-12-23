---
name: log-time
description: Draft and write MVST OS time entries from calendar, Linear, GitHub and Slack. Use for "log my time", "fill my hours" or the daily scheduled run.
---

# Log time

Main coordinates. Subagents fetch, merge and write. Never write to MVST OS before the user approves.

Flow: 1 Scope, 2 Fetch, 3 Merge, 4 Present, 5 Write, 6 Learn.

Privacy: send nothing about the user to outside services beyond the tools named here. Do not paste private Slack or meeting content into entries. Descriptions are short work summaries.

## 1. Scope

- Default range is today (Europe/Madrid). Accept ranges like "since Monday" or "since 1st of december".
- Load the time tracking tools of the MVST OS connector, then the source tools.
- For each week in the range, get the time tracking week from MVST OS (`time_tracking_week`) with `weekStartsOn` = Monday. Keep:
  - existing entries (ids and all fields)
  - the project list with ids
  - `days[].expectedMinutes` and `days[].off` (holidays and off days)
- If `references/learned.md` does not exist (it is gitignored, so a new machine starts without it), create it with this content:

  ```markdown
  # Learned preferences

  Rules the user taught this skill through corrections. They win over the general schedule rules when they conflict. The Learn step in SKILL.md edits this file.

  Format: one rule per line, `- <pattern> -> <outcome> (learned YYYY-MM-DD)`.

  Keep it under about 60 rules. Rules hold project names, keywords and patterns only. No Slack text, meeting content or personal details about people.

  ## Project mapping

  ## Classification

  ## Durations and rounding

  ## Descriptions

  ## Sources and evidence
  ```

- Read [references/learned.md](references/learned.md). Pass it to the merge subagent. Learned rules win over the general schedule rules when they conflict.
- After reading the weeks, if `~/.local/state/log-time/last-run.json` exists, compare it with the current entries for those ids and dates. Hand edits in MVST OS since the last run are candidate lessons for step 6.

## 2. Fetch

Spawn one sonnet subagent per source, all in one message, `run_in_background: false`, read-only. Source recipes are in [references/sources.md](references/sources.md). Put the range and the recipe for that source in each brief.

Sources: Google Calendar, Linear, GitHub, Slack, AI session history, and the meeting notes connector if there is one.

Each subagent returns a compact per-day list. Each item has:

- local time window (Europe/Madrid)
- client or project guess
- one-line topic
- evidence link or id

If a tool is missing or needs auth, the subagent says so and the run continues. Main notes the missing source in the proposal.

## 3. Merge

Spawn one sonnet subagent. Give it all fetcher reports, the existing MVST OS entries, the project list and the schedule rules below. It must:

- deduplicate (same meeting from calendar and meeting notes, same thread from T3 Code and Claude Code, same PR seen in GitHub, Linear and Slack)
- map each item to an MVST OS project id
- link Linear issues with `time_tracking_search_issues`
- propose a schedule per day

If a client has several MVST OS projects (for example a web app, a middleware and a supplier portal), ask the user once which one and remember the answer for the run.

## Schedule rules

- Blocks of about 1h. Minimum 30 min. Round to 15 min.
- Each workday should have at least 8h on client (billable, non-internal) projects.
- Internal time is logged on top of that. Internal means `Dev - Internal`: 1on1s, internal meetings, mvst-agentic, mvst-os, skills, dotfiles.
- Do not invent hours. If the evidence does not support 8h of client work, say so and show the gap.
- Reading time and long agent runs are not in the session data. Modest rounding up of a client block that has evidence is allowed. Flag it as rounded.
- Testing a skill against a client site (for example test-as-user on a client website) is `Dev - Internal`, not client work.
- Personal work (side projects, padel app, personal website, disk cleanup) is never logged.
- No overlaps with each other or with existing entries. Use the real time windows from the evidence.
- Keep existing entries unless they are wrong. Propose changes as explicit updates (id and new fields). Never propose deletes unless the user asks.
- Holidays and off days (`days[].off`) get no entries unless the user asks. Mention work found on them.
- Pass `calendarEventId` for calendar meetings so they are not suggested again.
- Link the Linear issue when there is one.

## 4. Present

Main shows, per day, a table with: project, start-end, hours, description, Linear issue. Show durations and totals in hours (for example 0.5h, 2h), never in minutes.

Then:

- totals per day (total and client)
- gaps (days under 8h client, with what is missing)
- open questions

The user refines it in chat. Iterate until the user says it is good. Do not write before explicit approval.

## 5. Write

After approval, spawn one sonnet subagent. Give it the approved entries only.

- Use `time_tracking_create` for new entries. The create schema needs the Linear issue title as well as its id.
- Use `time_tracking_update` for changes. It replaces the whole entry, so send every field, not only the changed ones.
- After writing, re-read the weeks with `time_tracking_week`, check for overlaps, and report per-day totals and any failures.
- After the write succeeds, save a snapshot of the written entries to `~/.local/state/log-time/last-run.json` (create the folder). Fields per entry: id, date, project id, start, end, minutes, description, Linear id. It lives outside the repo on purpose, because it holds work details.

Main relays the result to the user.

Then main opens the logged days in MVST OS, so the user can check them: `open "https://os.mvst.co/timesheet?view=day&date=YYYY-MM-DD"`. For a range of more than one day, open the week view once per week instead: `open "https://os.mvst.co/timesheet?view=week&date=<Monday>"`. Put the links in the reply too.

## 6. Learn

Details and rules are in [references/learned.md](references/learned.md). Steps:

- Compare the first proposal with the approved version. Each change the user asked for in chat (project moved, block resized, entry dropped, description reworded, item added) is a candidate lesson.
- Read the conversation too, to find the reason the user gave for each change. Build the rule from the reason, not only from the diff. Example: two days of work on a client site moved to Dev - Internal "because I was testing the test-as-user skill" gives a rule about skill testing on client sites, not about that client.
- If the user gave no reason and the pattern is unclear, ask one short question at the end of the run instead of guessing.
- Add the candidates from the last-run.json comparison done in step 1. There is no conversation for hand edits in MVST OS, so ask the user for the reason when the pattern is unclear.
- Turn candidates into general rules, not one-off facts. Skip a change that only fixes a one-time mistake with no pattern.
- Merge with existing rules. Update or replace a conflicting rule instead of adding a duplicate. Keep the file under about 60 rules, dropping the oldest least-used ones.
- Write the updates to references/learned.md automatically. Date new rules.
- Show the user a short diff of added, changed and removed rules. The user can say "undo" to revert them.
- Never commit the file. It is gitignored because it can hold private client data.
- Privacy: rules hold project names, keywords and patterns only. No Slack text, meeting content or personal details about people.

## Daily schedule

The daily run is a T3 Code scheduled task (`schedule_task`) on weekdays at 17:00. Its prompt is `/log-time today`.

The run is interactive. It stops after the proposal and waits for the user. It never writes on its own.
