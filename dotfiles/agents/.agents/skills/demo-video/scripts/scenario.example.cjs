// node scenario.cjs <desktop|mobile> video.json
// The same steps for both devices. Every scene id is also in script.json.
const fs = require("fs");
const { start, blurPrivate } = require("./recorder.cjs");
const { at, len } = require("./timing.cjs");

const [, , device, configFile] = process.argv;
const config = JSON.parse(fs.readFileSync(configFile));

(async () => {
  const r = await start({
    device,
    out: `rec/${config.take}/${device}`,
    // For a site with basic auth: { httpCredentials: { username, password } } from env vars
    context: {},
    // Rows with an email that is not in `visible` are blurred before they are seen
    init: {
      fn: blurPrivate,
      arg: { rows: "main li, main tr", visible: config.visible },
    },
  });
  const { page } = r;
  await page.goto(`${config.base}/login`);

  try {
    await r.scene("intro", len("intro"), async () => {});
    await r.scene("access", len("access"), async (until) => {
      r.log("address"); // highlights the address bar
      await until(at("access", 1)); // waits for the second spoken line
      await r.type(page.getByLabel("Email"), config.visible[0]);
      await r.type(page.getByLabel("Password"), process.env.DEMO_PASSWORD);
      await r.click(page.getByRole("button", { name: "Sign in" }));
    });
    await r.scene("outro", len("outro") + 1.2, async () => {});
  } catch (error) {
    console.log(device, "FAILED", error.message);
    await page.screenshot({ path: `rec/${config.take}/${device}-failed.png` });
    process.exitCode = 1;
  }
  await r.stop();
})();
