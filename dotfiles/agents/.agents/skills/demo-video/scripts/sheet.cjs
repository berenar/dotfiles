const fs = require("fs"),
  { createCanvas, loadImage } = require("@napi-rs/canvas");
(async () => {
  const [, , dir, ...ts] = process.argv;
  const W = 960,
    H = 540,
    k = createCanvas(W * 2, H * Math.ceil(ts.length / 2)),
    g = k.getContext("2d");
  let i = 0;
  for (const t of ts) {
    g.drawImage(
      await loadImage(`${dir}/still-${t}.png`),
      (i % 2) * W,
      Math.floor(i / 2) * H,
      W,
      H,
    );
    i++;
  }
  fs.writeFileSync(`${dir}/sheet.png`, k.toBuffer("image/png"));
})();
