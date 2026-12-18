---
name: watch-loom
description: Watch a private Loom video (frames and transcript) through the user's signed-in browser, with any browser control tool. Use when a PR, ticket, chat message or task has a loom.com/share link, before you review, implement or act on it.
---

# watch-loom

Loom links are private. The browser is used only for the Loom sign-in. Everything else runs locally:

- `scripts/loom-fetch.js` runs in a signed-in Loom tab. It gets the title, the transcript and a signed mp4 URL.
- `scripts/loom-prepare.sh` writes `transcript.txt` and downloads `video.mp4`.
- `scripts/loom-frames.sh` picks frames at transcript cues, scene changes and long gaps, and tiles them 4 per sheet.

Do this for every `loom.com/share/<id>` link in the work.

## 0. Setup

Set `S` to the `scripts` folder next to this SKILL.md (its absolute path), and `W` to a private work dir:

```bash
S=<this skill's directory>/scripts
W="${TMPDIR:-/tmp}/watch-loom/<id>"
mkdir -p -m 700 "$W" && cp "$S/loom-fetch.js" "$W/"
"$S/loom-check.sh"
```

`loom-check.sh` needs `jq`, `curl`, `ffmpeg` and ImageMagick. On exit 2, stop the skill. Do not open the browser. Show the user the missing tools and the `brew install …` command it prints, and ask them to install. Don't install anything yourself, and don't watch the Loom in a reduced way. Continue only after the user says the tools are installed and the check passes.

## 1. Fetch in the browser

Open `https://www.loom.com/share/<id>` in a browser signed in to Loom. Follow the user's rules for which browser and profile to use. If Loom asks for a sign-in, hand off to the user, then continue. Don't click play.

Run `loom-fetch.js` in that tab so that its result ends up in `$W/loom.json`. How depends on the browser tool: see [REFERENCE.md](REFERENCE.md). Close the tab when done.

## 2. Transcript first

```bash
"$S/loom-prepare.sh" "$W"                       # loom.json already in $W
"$S/loom-prepare.sh" "$W" <downloaded-json>     # moves the browser download into $W
```

- `video: download failed` means the signed URL expired. Run step 1 again.
- `video: none (…)` means there is no video. Skip step 3, and say in the note that it is based on the transcript only.

Read `$W/transcript.txt` (in slices if it is long). Write down cue timestamps: page or screen changes, and moments when the author points ("look here", "as you can see", "notice"). If there is no transcript, skip the cues.

## 3. Frames as sheets

```bash
"$S/loom-frames.sh" "$W" --at 0:16,0:44,1:13     # cues from step 2
"$S/loom-frames.sh" "$W" --only-at 1:35,1:47     # full-size frames to zoom in
```

- Times are `ss`, `mm:ss` or `h:mm:ss`. A bad time or one past the end stops the script with a message.
- The overview mode keeps every cue, then adds scene changes, then fills gaps over 20s. `--max N` (default 24) caps scene changes and fillers, not cues. Use 40 for long videos.
- It prints each sheet with its 4 timestamps (reading order). Every tile has its timestamp as a label. Read every sheet.
- Sheet text is small. Use `--only-at` only where you need exact copy, numbers, URLs or errors.

## 4. Repo context

If the work runs in a git repo, connect the Loom to the code before you write the note:

- Read the `README`, `AGENTS.md` or `CLAUDE.md`, and the git remote, to learn the project and its terms.
- Search the repo for what the Loom shows: URLs and paths, component or block names, CMS story slugs, copy, error text.
- Name the files that render or control what is on screen. Name the code the author asks to change.

Keep it short: a few searches, not a full exploration.

## 5. What the Loom shows

Write a short note:

- the flow, step by step, with timestamps;
- what is on screen: URLs, UI states, copy, numbers, errors;
- what the author says it should do, and what they call unfinished or a known issue;
- from step 4: the files involved, and gaps between the Loom and the code.

Then use it:

- **Reviewing a PR:** check the diff does what the Loom shows. Look hardest at flows the Loom skips or that differ from the code. Never post about the Loom itself.
- **Implementing a ticket:** treat the Loom as part of the spec (expected behaviour, repro steps, target UI) and carry the note into the plan.

## 6. Clean up

Delete `$W` when you are done, and also when a step failed: it holds the video and a signed URL to it. Don't paste the signed URL into replies.
