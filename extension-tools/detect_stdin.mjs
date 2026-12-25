// Reads a JSON array of texts on stdin, writes [[type, start, end], ...] per text, offsets counted in code points (as Python does).
import { readFileSync } from "node:fs";
await import("../extension/detector/runtime.js");
await import("../extension/detector/detector.js");
const { detect } = globalThis.DataMuzzle;
const texts = JSON.parse(readFileSync(0, "utf8"));
const out = texts.map((t) => {
  const cp = (n) => [...t.slice(0, n)].length;
  return detect(t).map((e) => [e.type, cp(e.start), cp(e.end)]);
});
process.stdout.write(JSON.stringify(out));
