// node compose.cjs <config.json> [still seconds...]   Puts both recordings side by side and renders the video.
const fs = require("fs"),
  path = require("path"),
  { spawn, spawnSync } = require("child_process"),
  { createCanvas, loadImage, GlobalFonts } = require("@napi-rs/canvas");
const ffmpeg = require("ffmpeg-static");
const [, , cfgFile, ...rest] = process.argv;
const c = JSON.parse(fs.readFileSync(cfgFile)),
  v = c.video;
for (const [n, f] of Object.entries(v.fonts))
  GlobalFonts.registerFromPath(f, n);
const voice = require("./voice.json"),
  script = require("./script.json");
const T = require("./timing.cjs");
const W = 1920,
  H = 1080,
  FPS = 60,
  rec = {};
for (const d of ["desktop", "mobile"])
  rec[d] = JSON.parse(fs.readFileSync(`rec/${c.take}/${d}/rec.json`));
let total = 0;
const slots = script.map((s) => {
  const len = Math.max(
    ...Object.values(rec).map((r) => {
      const x = r.scenes.find((x) => x.id === s.id);
      return x.end - x.start;
    }),
  );
  const o = { ...s, start: total, len };
  total += len;
  return o;
});
const says = voice.map((x) => {
  const s = slots.find((s) => s.id === x.scene);
  const start = s.start + T.at(x.scene, x.i);
  return { ...x, start, end: start + x.dur };
});
const PANEL = {
  desktop: { x: 80, y: 126, w: 1280, h: 800 },
  mobile: { x: 1440, y: 84, w: 390, h: 844 },
};
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)),
  ease = (k) => {
    k = clamp(k);
    return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
  };
const C = v.colors;
const cache = {};
const image = async (d, t) => {
  const f = rec[d].frames;
  let a = 0,
    b = f.length - 1;
  while (a < b) {
    const m = (a + b + 1) >> 1;
    f[m].t <= t ? (a = m) : (b = m - 1);
  }
  const k = (cache[d] ??= {});
  if (k.i !== a) {
    k.i = a;
    k.img = await loadImage(`rec/${c.take}/${d}/${f[a].f}`);
  }
  return k.img;
};
const recTime = (d, t, s) => {
  const x = rec[d].scenes.find((x) => x.id === s.id);
  return Math.min(x.start + t - s.start, x.end);
};
const rr = (g, x, y, w, h, r) => {
  g.beginPath();
  g.roundRect(x, y, w, h, r);
};
const arrow = (g, x, y) => {
  g.save();
  g.translate(x, y);
  g.scale(1.45, 1.45);
  g.beginPath();
  [
    [0, 0],
    [0, 17],
    [4.2, 13.2],
    [7, 19.6],
    [10, 18.3],
    [7.2, 12],
    [12.8, 12],
  ].forEach(([a, b], i) => (i ? g.lineTo(a, b) : g.moveTo(a, b)));
  g.closePath();
  g.shadowColor = "rgba(0,0,0,.35)";
  g.shadowBlur = 5;
  g.shadowOffsetY = 2;
  g.fillStyle = "#111";
  g.fill();
  g.shadowColor = "transparent";
  g.lineWidth = 1.5;
  g.strokeStyle = "#fff";
  g.stroke();
  g.restore();
};
const pointer = (g, d, t) => {
  const ev = rec[d].events,
    p = PANEL[d],
    moves = ev.filter((e) => e.type === "move" && e.t <= t);
  for (const e of ev.filter(
    (e) =>
      (e.type === "click" || e.type === "focus") &&
      t >= e.t - 0.25 &&
      t <= e.t + (e.type === "focus" ? 4 : 0.75),
  )) {
    const o =
      e.type === "focus"
        ? clamp((t - e.t + 0.25) / 0.4) * clamp((e.t + 4 - t) / 0.5)
        : clamp((t - e.t + 0.25) / 0.2) * clamp((e.t + 0.75 - t) / 0.35);
    const b = e.box;
    if (b.width < p.w * 0.97) {
      g.save();
      g.globalAlpha = o;
      g.strokeStyle = C.highlight;
      g.lineWidth = 4;
      rr(
        g,
        p.x + b.x - 6,
        p.y + b.y - 6,
        b.width + 12,
        b.height + 12,
        Math.min(26, b.height / 2 + 6),
      );
      g.stroke();
      g.restore();
    }
  }
  if (moves.length) {
    const m = moves[moves.length - 1],
      q = moves[moves.length - 2] ?? { x: p.w * 0.62, y: p.h * 0.72 },
      k = ease((t - m.t) / 0.6),
      x = p.x + q.x + (m.x - q.x) * k,
      y = p.y + q.y + (m.y - q.y) * k;
    const click = ev.filter((e) => e.type === "click" && e.t <= t).pop();
    if (click && t - click.t < 0.7) {
      const r = (t - click.t) / 0.7;
      g.save();
      g.globalAlpha = (1 - r) * 0.9;
      g.fillStyle = C.highlight;
      g.beginPath();
      g.arc(
        p.x + click.x,
        p.y + click.y,
        8 + ease(r) * (d === "mobile" ? 34 : 44),
        0,
        7,
      );
      g.globalAlpha = (1 - r) * 0.35;
      g.fill();
      g.globalAlpha = (1 - r) * 0.9;
      g.strokeStyle = C.highlight;
      g.lineWidth = 3.5;
      g.stroke();
      g.restore();
    }
    if (d === "desktop") arrow(g, x, y);
    else {
      const tap = ev.find(
          (e) => e.type === "click" && e.t >= m.t && e.t <= m.t + 1.5,
        ),
        o = tap
          ? clamp((t - tap.t + 0.3) / 0.2) * clamp((tap.t + 0.45 - t) / 0.25)
          : 0;
      if (o > 0) {
        g.save();
        g.globalAlpha = o * 0.55;
        g.fillStyle = "#2A2015";
        g.beginPath();
        g.arc(p.x + m.x, p.y + m.y, 17, 0, 7);
        g.fill();
        g.globalAlpha = o;
        g.lineWidth = 2.5;
        g.strokeStyle = "#fff";
        g.stroke();
        g.restore();
      }
    }
  }
};
const wrap = (g, words, max) => {
  const l = [[]];
  for (const w of words) {
    const cur = l[l.length - 1];
    if (
      cur.length &&
      g.measureText([...cur.map((x) => x.w), w.w].join(" ")).width > max
    )
      l.push([w]);
    else cur.push(w);
  }
  return l;
};
const caption = (g, t) => {
  const s = says.find((s) => t >= s.start - 0.15 && t <= s.end + 0.35);
  if (!s) return;
  const o =
    clamp((t - s.start + 0.15) / 0.15) * clamp((s.end + 0.35 - t) / 0.2);
  g.save();
  g.font = `600 36px ${v.captionFont}`;
  g.textAlign = "left";
  let n = 0;
  const len = s.text.length,
    words = s.text.split(" ").map((w) => {
      const at = n / len;
      n += w.length + 1;
      return { w, at };
    });
  const k = (t - s.start) / s.dur;
  const heard =
    s.words?.length === words.length
      ? s.words.map((w) => w.start / s.dur)
      : undefined;
  words.forEach((w, i) => {
    if (heard) w.at = heard[i];
  });
  const lines = wrap(g, words, 1560),
    y0 = lines.length > 1 ? 986 : 1010;
  lines.forEach((l, i) => {
    const w = g.measureText(l.map((x) => x.w).join(" ")).width;
    let x = (W - w) / 2;
    for (const a of l) {
      g.globalAlpha =
        o * (0.45 + 0.55 * clamp((t - s.start - a.at * s.dur + 0.06) / 0.12));
      g.fillStyle = C.text;
      g.fillText(a.w, x, y0 + i * 46);
      x += g.measureText(a.w + " ").width;
    }
  });
  g.restore();
};
const card = (g, o, draw) => {
  if (o <= 0) return;
  g.save();
  g.globalAlpha = o;
  g.fillStyle = C.background;
  g.fillRect(0, 0, W, H);
  g.textAlign = "center";
  g.fillStyle = C.text;
  draw();
  g.restore();
};
const draw = async (g, t) => {
  const s = slots.find((s) => t < s.start + s.len) ?? slots[slots.length - 1];
  g.globalAlpha = 1;
  g.fillStyle = C.background;
  g.fillRect(0, 0, W, H);
  g.imageSmoothingEnabled = true;
  g.imageSmoothingQuality = "high";
  const dt = recTime("desktop", t, s),
    mt = recTime("mobile", t, s);
  const p = PANEL.desktop,
    m = PANEL.mobile;
  g.save();
  g.shadowColor = "rgba(0,0,0,.35)";
  g.shadowBlur = 36;
  g.shadowOffsetY = 12;
  g.fillStyle = C.frame;
  rr(g, p.x, p.y - 42, p.w, p.h + 42, 14);
  g.fill();
  g.fillStyle = "#17150f";
  rr(g, m.x - 11, m.y - 11, m.w + 22, m.h + 22, 54);
  g.fill();
  g.restore();
  ["#E5786D", "#E9BE6A", "#8DBB82"].forEach((k, i) => {
    g.fillStyle = k;
    g.beginPath();
    g.arc(p.x + 24 + i * 20, p.y - 21, 6, 0, 7);
    g.fill();
  });
  g.fillStyle = "#fff";
  rr(g, p.x + 110, p.y - 34, 560, 26, 13);
  g.fill();
  g.fillStyle = "#2A2015";
  g.font = `500 15px ${v.captionFont}`;
  g.textAlign = "left";
  const host = v.address.split("/")[0];
  g.fillText(host, p.x + 128, p.y - 16);
  const hw = g.measureText(host).width;
  g.font = `700 15px ${v.captionFont}`;
  g.fillText(
    "/" + v.address.split("/").slice(1).join("/"),
    p.x + 128 + hw,
    p.y - 16,
  );
  const ad = rec.desktop.events.find((e) => e.type === "address");
  if (ad && dt >= ad.t && dt <= ad.t + 3) {
    const o = clamp((dt - ad.t) / 0.3) * clamp((ad.t + 3 - dt) / 0.4);
    g.save();
    g.globalAlpha = o;
    g.strokeStyle = C.highlight;
    g.lineWidth = 4;
    rr(g, p.x + 107, p.y - 37, 566, 32, 16);
    g.stroke();
    g.restore();
  }
  g.save();
  rr(g, p.x, p.y, p.w, p.h, [0, 0, 14, 14]);
  g.clip();
  g.drawImage(await image("desktop", dt), p.x, p.y, p.w, p.h);
  pointer(g, "desktop", dt);
  g.restore();
  g.save();
  rr(g, m.x, m.y, m.w, m.h, 43);
  g.clip();
  g.drawImage(await image("mobile", mt), m.x, m.y, m.w, m.h);
  pointer(g, "mobile", mt);
  g.restore();
  if (s.title) {
    const o = clamp((t - s.start) / 0.35) * clamp((s.start + s.len - t) / 0.25);
    g.save();
    g.globalAlpha = o;
    g.fillStyle = C.text;
    g.textAlign = "left";
    g.font = `46px ${v.titleFont}`;
    g.fillText(s.title, p.x, 60);
    g.restore();
  }
  const first = slots[0],
    last = slots[slots.length - 1];
  card(g, clamp((first.start + first.len - 0.9 - t) / 0.7), () => {
    g.font = `96px ${v.titleFont}`;
    g.fillText(v.title, W / 2, 470);
    g.font = `500 32px ${v.captionFont}`;
    g.globalAlpha *= 0.8;
    g.fillText(v.subtitle, W / 2, 540);
  });
  card(g, clamp((t - last.start - 0.2) / 0.7), () => {
    g.font = `72px ${v.titleFont}`;
    g.fillText(v.title, W / 2, 230);
    const items = slots.filter((x) => x.title).map((x) => x.title),
      half = Math.ceil(items.length / 2);
    g.textAlign = "left";
    g.font = `500 34px ${v.captionFont}`;
    items.forEach((x, i) =>
      g.fillText(x, i < half ? 520 : 1040, 360 + (i % half) * 78),
    );
  });
  caption(g, t);
  g.globalAlpha =
    clamp(t / 0.4) < 1 ? 1 - clamp(t / 0.4) : clamp((t - total + 0.6) / 0.6);
  if (g.globalAlpha > 0) {
    g.fillStyle = "#000";
    g.fillRect(0, 0, W, H);
  }
  g.globalAlpha = 1;
};
const canvas = () => {
  const k = createCanvas(W, H);
  return [k, k.getContext("2d")];
};
const out = `out/${c.take}`;
fs.mkdirSync(out, { recursive: true });
(async () => {
  if (rest[0] === "part") {
    const [, i, n] = rest.map(Number),
      N = Math.round(total * FPS),
      a = Math.floor((N * i) / n),
      b = Math.floor((N * (i + 1)) / n);
    const [k, g] = canvas();
    const ff = spawn(
      ffmpeg,
      [
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-s",
        `${W}x${H}`,
        "-r",
        FPS,
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        `${out}/part${i}.mp4`,
      ],
      { stdio: ["pipe", "inherit", "inherit"] },
    );
    for (let f = a; f < b; f++) {
      await draw(g, f / FPS);
      if (!ff.stdin.write(Buffer.from(k.data())))
        await new Promise((r) => ff.stdin.once("drain", r));
    }
    ff.stdin.end();
    await new Promise((r) => ff.on("close", r));
    return;
  }
  if (rest.length) {
    for (const t of rest.map(Number)) {
      const [k, g] = canvas();
      await draw(g, t);
      fs.writeFileSync(`${out}/still-${t}.png`, k.toBuffer("image/png"));
    }
    console.log(
      "total",
      total.toFixed(1),
      slots.map((s) => s.id + "@" + s.start.toFixed(1)).join(" "),
    );
    return;
  }
  const n = 5;
  await Promise.all(
    [...Array(n).keys()].map(
      (i) =>
        new Promise((r, j) =>
          spawn(process.execPath, [__filename, cfgFile, "part", i, n], {
            stdio: "inherit",
          }).on("close", (x) => (x ? j(Error("part " + i)) : r())),
        ),
    ),
  );
  fs.writeFileSync(
    `${out}/list.txt`,
    [...Array(n).keys()].map((i) => `file part${i}.mp4`).join("\n"),
  );
  const stamp = (x) =>
    new Date(x * 1000).toISOString().slice(11, 23).replace(".", ",");
  fs.writeFileSync(
    `${out}/${v.file}.srt`,
    says
      .map(
        (s, i) =>
          `${i + 1}\n${stamp(s.start)} --> ${stamp(s.end + 0.2)}\n${s.text}\n`,
      )
      .join("\n"),
  );
  const mix =
    says
      .map(
        (s, i) =>
          `[${i + 1}:a]aresample=48000,adelay=${Math.round(s.start * 1000)}:all=1[a${i}]`,
      )
      .join(";") +
    ";" +
    says.map((_, i) => `[a${i}]`).join("") +
    `amix=inputs=${says.length}:normalize=0,apad=whole_dur=${total.toFixed(3)},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a]`;
  const r = spawnSync(
    ffmpeg,
    [
      "-y",
      "-loglevel",
      "error",
      "-f",
      "concat",
      "-i",
      `${out}/list.txt`,
      ...says.flatMap((s) => ["-i", s.file]),
      "-filter_complex",
      mix,
      "-map",
      "0:v",
      "-map",
      "[a]",
      "-c:v",
      "copy",
      "-c:a",
      "aac",
      "-b:a",
      "160k",
      "-movflags",
      "+faststart",
      "-shortest",
      `${out}/${v.file}.mp4`,
    ],
    { stdio: "inherit" },
  );
  console.log(
    "exit",
    r.status,
    "length",
    total.toFixed(1),
    (fs.statSync(`${out}/${v.file}.mp4`).size / 1e6).toFixed(1) + " MB",
  );
})();
