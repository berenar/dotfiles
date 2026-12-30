---
name: demo-video
description: Record a narrated demo video (mp4) of a real web app, with desktop and mobile side by side, a calm voice, live captions and highlighted clicks. Use for "demo video", "record a walkthrough", "show the feature in a video" or "video for the client". For an animated changelog without a recording, use create-changelog-video instead.
---

# demo-video

Records the real app with Playwright, speaks the text with a local voice model and puts everything together. Nothing goes to an outside service. It needs a Mac with Apple Silicon, `node` and `uv`.

The voice comes first: its length sets the time of every step, so the two recordings stay in step with each other and with the voice.

## 1. Plan

- Write `script.json`: one scene per feature, 1 to 3 short sentences each, in plain words. The first scene shows how to get access. About 150 words are one minute. Stay under 3 minutes.
- Say only what the video shows. Try each feature first.
- Record where the user asked for (staging, preview). Never production, unless the user asked for exactly that.
- Use demo people with invented names. Changes in the app are real changes, so make demo records and never touch the data of others.
- If the app sends emails, use an address that reaches nobody, such as `success+name@simulator.amazonses.com` for Amazon SES. Do not send to `example.com`: it bounces.
- To show the same data on both devices, reset the demo records between the two recordings.

## 2. Set up

```bash
bash <this skill>/scripts/setup.sh <work folder>
```

Use the scratchpad as the work folder, not the project. The first voice run downloads about 6 GB of models (Qwen3-TTS and Whisper, both free to use).

## 3. Voice

```bash
.venv/bin/python voice.py aiden
```

Writes `voice.json` and one wav per sentence. Whisper listens to each scene and compares it with the text, so a wrong word shows as a match below 1.0. For a name that is spoken wrong, add `say-as.json`: `{"Written": "Spoken"}`. `ryan` is a livelier voice.

## 4. Record

Adapt `scenario.cjs` and `video.json`. Rehearse on a local copy when there is one. Then:

```bash
node scenario.cjs desktop video.json
node scenario.cjs mobile video.json
```

Each scene prints the planned and the real time. If a scene took longer than planned, the other device waits on its last picture. That is fine for a second. For more, start the steps earlier or say more.

- `r.click`, `r.type`, `r.choose` and `r.point` move the cursor and save the position for the highlight.
- `await until(at("scene", 1))` waits for the second sentence of the scene.
- Pictures of other people's data: `blurPrivate` blurs rows with an unknown email. Check every page for data that it does not catch.
- Headless Chrome does not draw the open list of a native `<select>`. The value still changes.
- Pass passwords as env vars. They must not be in `video.json`.

## 5. Put it together

```bash
node compose.cjs video.json 5 20 40      # stills at these seconds, in out/<take>/
node sheet.cjs out/staging 5 20 40       # all stills in one picture
node compose.cjs video.json              # the video and the .srt file
```

Look at one still per scene before the full render: text not cut, no personal data, the highlight on the right button. Then check stills of the final mp4 too.

## 6. Hand over

- Give the path of the mp4 and embed it when the client can show it. Say how long it is and what is blurred or invented.
- You cannot hear the voice. Say that only Whisper checked it.
- Take away the access of demo accounts and tell the user what is left.
