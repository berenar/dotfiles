// Records a page as single frames with timestamps, and every click with its position.
const fs = require("fs"),
  path = require("path"),
  { chromium } = require("playwright");
const DEVICES = {
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2 },
  mobile: {
    viewport: { width: 390, height: 844 },
    deviceScaleFactor: 3,
    isMobile: true,
    hasTouch: true,
  },
};
exports.start = async ({ device, out, context = {}, init, routes }) => {
  fs.rmSync(out, { recursive: true, force: true });
  fs.mkdirSync(out, { recursive: true });
  const d = DEVICES[device];
  const browser = await chromium.launch({
    args: ["--force-device-scale-factor=" + d.deviceScaleFactor],
  }); // without the flag the frames have no retina size

  const ctx = await browser.newContext({
    ...d,
    serviceWorkers: "block",
    ...context,
  });
  if (init) await ctx.addInitScript(init.fn, init.arg);
  if (routes) await routes(ctx);
  const page = await ctx.newPage();
  page.setDefaultTimeout(25000);
  const cdp = await ctx.newCDPSession(page);
  const frames = [],
    events = [],
    scenes = [];
  let writes = [];
  cdp.on("Page.screencastFrame", ({ data, metadata, sessionId }) => {
    const f = `f${String(frames.length).padStart(5, "0")}.jpg`;
    frames.push({ t: metadata.timestamp, f });
    writes.push(
      fs.promises.writeFile(path.join(out, f), Buffer.from(data, "base64")),
    );
    cdp.send("Page.screencastFrameAck", { sessionId }).catch(() => {});
  });
  await cdp.send("Page.startScreencast", {
    format: "jpeg",
    quality: 93,
    maxWidth: d.viewport.width * d.deviceScaleFactor,
    maxHeight: d.viewport.height * d.deviceScaleFactor,
    everyNthFrame: 1,
  });
  const now = () => Date.now() / 1000,
    log = (type, x) => events.push({ t: now(), type, ...x });
  const wait = (ms) => page.waitForTimeout(ms);
  const scrollTo = async (y, ms = 1100) =>
    page.evaluate(
      ([y, ms]) =>
        new Promise((r) => {
          const a = scrollY,
            b = Math.max(
              0,
              Math.min(y, document.documentElement.scrollHeight - innerHeight),
            ),
            t0 = performance.now();
          const e = (k) =>
            k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
          (function f(n) {
            const k = Math.min(1, (n - t0) / ms);
            window.scrollTo({ top: a + (b - a) * e(k), behavior: "instant" });
            k < 1 ? requestAnimationFrame(f) : r();
          })(t0);
        }),
      [y, ms],
    );
  const show = async (l, ms) => {
    const y = await l.evaluate(
      (e, top) => e.getBoundingClientRect().top + scrollY - top,
      device === "mobile" ? 150 : 120,
    );
    await scrollTo(y, ms);
  };
  const inView = async (l) => {
    const b = await l.boundingBox();
    if (
      b &&
      (b.y < 60 || b.y + b.height > d.viewport.height - 30) &&
      !(await l.evaluate((e) => !!e.closest("[role=dialog]")))
    ) {
      await scrollTo(
        await l.evaluate(
          (e, h) => e.getBoundingClientRect().top + scrollY - h / 2,
          d.viewport.height,
        ),
        900,
      );
      await wait(150);
    } else if (b && (b.y < 0 || b.y + b.height > d.viewport.height)) {
      await l.scrollIntoViewIfNeeded();
      await wait(250);
    }
  };
  const point = async (l, extra = {}) => {
    await l.waitFor();
    await inView(l);
    const b = await l.boundingBox();
    const c = {
      x: b.x + Math.min(b.width / 2, extra.maxX ?? 1e9),
      y: b.y + b.height / 2 + (extra.below ? b.height * 0.9 : 0),
    };
    log("move", { ...c, box: b });
    await wait(650);
    if (device === "desktop") await page.mouse.move(c.x, c.y);
    await wait(120);
    return { b, c };
  };
  const click = async (l, extra = {}) => {
    const { b, c } = await point(l, extra);
    log("click", { ...c, box: b });
    await wait(130);
    await l.click(extra.position ? { position: extra.position } : {});
  };
  const type = async (l, text, delay = 45) => {
    await click(l, { maxX: 90 });
    await l.pressSequentially(text, { delay });
  };
  const choose = async (l, label) => {
    await click(l);
    await wait(250);
    await l.selectOption(label);
  };
  const scene = async (id, seconds, f) => {
    const s = { id, start: now() };
    scenes.push(s);
    await f(async (sec) => {
      const ms = (s.start + sec - now()) * 1000;
      if (ms > 0) await wait(ms);
    });
    const left = (s.start + seconds - now()) * 1000;
    if (left > 0) await wait(left);
    s.end = now();
    console.log(
      device,
      id,
      "planned",
      seconds.toFixed(1),
      "took",
      (s.end - s.start).toFixed(1),
    );
  };
  const stop = async () => {
    await wait(300);
    await cdp.send("Page.stopScreencast");
    await Promise.all(writes);
    fs.writeFileSync(
      path.join(out, "rec.json"),
      JSON.stringify({ device, viewport: d.viewport, frames, events, scenes }),
    );
    await browser.close();
    console.log(device, "frames", frames.length);
  };
  return {
    page,
    ctx,
    device,
    log,
    wait,
    scrollTo,
    show,
    point,
    click,
    type,
    choose,
    scene,
    stop,
  };
};

/** Runs in the page: blurs each row with an email that is not in `visible`, and hides rows until they are checked. */
exports.blurPrivate = ({ rows, visible }) => {
  const style = document.createElement("style");
  style.textContent = `:is(${rows})[data-demo=private]{filter:blur(7px)}:is(${rows}):not([data-demo]){visibility:hidden}`;
  const check = () => {
    if (!style.isConnected && document.head) document.head.append(style);
    document.querySelectorAll(rows).forEach((row) => {
      const emails = row.innerText.match(/[^\s@]+@[^\s@]+/g) || [];
      const state = emails.some((email) => !visible.includes(email))
        ? "private"
        : "ok";
      if (row.dataset.demo !== state) row.dataset.demo = state;
    });
  };
  new MutationObserver(check).observe(document, {
    childList: true,
    subtree: true,
    characterData: true,
  });
  document.addEventListener("DOMContentLoaded", check);
};
