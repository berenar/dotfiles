# Learned preferences

Rules the user taught this skill through corrections. They win over the general schedule rules when they conflict. The Learn step in SKILL.md edits this file.

Format: one rule per line, `- <pattern> -> <outcome> (learned YYYY-MM-DD)`.

Keep it under about 60 rules. Rules hold project names, keywords and patterns only. No Slack text, meeting content or personal details about people.

## Project mapping

- ZGONC middleware work -> ZGONC Middleware project, id 01c21ad2-08c8-4f6d-9bfa-ca709bc5125e (learned 2026-12-11)
- "New DDS Sync" meeting -> stays on ZGONC "Adapter/Shopify/Akeneo - DDS v2" (learned 2026-12-11)
- Supplier portal (Lieferantenportal) meetings -> ZGONC Lieferantenportal Web App (learned 2026-12-11)
- mywally.me work -> LifeWallet "Mobile App" (learned 2026-12-11)

## Classification

- test-as-user runs on client sites (bovensiepen.shop, GreenSolar) -> Dev - Internal, it is skill testing (learned 2026-12-11)
- All-day calendar events -> ignore, not work time (learned 2026-12-11)
- Repos under the personal GitHub account (berenar/*), for example bellver-legal-website and bernat-website -> personal, never logged. Do not mention any personal work in the proposal, also not under "left out" (learned 2026-12-14, updated 2026-12-16)
- CI speed, runner and cost work done across many repos -> Dev - Internal, except the PRs in suena and mywally repos: log those on suena energy Corp Website and LifeWallet "Mobile App", because the user is on those teams (learned 2026-12-16)

## Durations and rounding

- Different tasks -> separate entries, also when they share a project. Never join two tasks in one entry (learned 2026-12-16)
- Same task at several times in one day -> one entry in one slot, with the times added up (learned 2026-12-16)
- Start and end times do not need to match the real work windows, the hours must be correct -> place blocks freely, with no overlaps and lunch free (learned 2026-12-16)
- Run before the end of the day and the user names what they will work on for the rest of it, or marks a block as still ongoing -> extend that work until the day has 8h client, after the last entry, keeping the lunch break free (learned 2026-12-11, updated 2026-12-14)

## Descriptions

- All entry descriptions (client and internal) -> short, task level: "PR reviews", or "<LINEAR-ID> <issue title>" and nothing more. Without an issue, only a short task name. No sub-tasks, PR numbers, PR authors, people names or file-level details (learned 2026-12-14, updated 2026-12-16)
- Short Slack-only reviews (reading or answering a thread) -> leave them out of descriptions (learned 2026-12-14)

## Sources and evidence

- Accepted calendar event that conflicts with Slack or Granola evidence -> the calendar wins, log the event as attended (learned 2026-12-16)
- Git branch name holds a Linear id (for example liwa-387) -> link that issue to the matching entry (learned 2026-12-11)
- Client work can live in T3 scratch projects, not only in repos (learned 2026-12-11)
