// When each spoken line starts inside its scene. The recording and the final video use the same numbers.
const voice = require("./voice.json"),
  GAP = 0.5,
  LEAD = 0.8,
  TAIL = 1;
const lines = (id) => voice.filter((v) => v.scene === id);
exports.at = (id, i) =>
  LEAD +
  lines(id)
    .slice(0, i)
    .reduce((s, v) => s + v.dur + GAP, 0);
exports.len = (id) => exports.at(id, lines(id).length) - GAP + TAIL;
