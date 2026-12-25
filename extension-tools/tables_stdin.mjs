// Reads a JSON array of [text, found] on stdin, writes the spans of extension/detector/tables.js per text. For the parity test.
import { readFileSync } from "node:fs";
for (const f of ["runtime", "table-rules", "tables"]) await import(`../extension/detector/${f}.js`);
const cases = JSON.parse(readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(cases.map(([text, found]) => globalThis.DataMuzzle.tableSpans(text, found))));
