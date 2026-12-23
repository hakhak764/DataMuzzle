// SPDX-License-Identifier: MIT
// Takes a file apart and puts a new one together. This page runs in a hidden frame that belongs to the extension: the site can't look
// into it, it has no access to the network (content_security_policy in the manifest), and it is thrown away after each file.
"use strict";
(() => {
const DM = globalThis.DataMuzzle;
const { Refused, Zip, kids, attr } = DM.office;
const MAX_TEXT = 1_500_000;

/** What was read: cells, and how they stand together (see core/document.js). notes: what the copy will not hold: Map of key -> { n, names }. */
class Doc {
  constructor(kind) { this.kind = kind; this.cells = []; this.numbers = []; this.groups = []; this.views = {}; this.heads = {}; this.notes = new Map(); this.changed = new Set(); this.size = 0; this.counted = new Set(); }
  add(text, number = false) {
    if ((this.size += text.length) > MAX_TEXT) throw new Refused("large");
    if (number) this.numbers.push(this.cells.length);
    return this.cells.push(text) - 1;
  }
  group(rows) { if (rows.length) this.groups.push(rows); }
  /** Something of the original that the copy does not hold. once: counted a single time. */
  leave(key, name = null, once = null) {
    if (once !== null) { if (this.counted.has(once)) return; this.counted.add(once); }
    const note = this.notes.get(key) ?? { key, n: 0, names: [] };
    note.n++;
    if (name && note.names.length < 20) note.names.push(name.slice(0, 80));
    this.notes.set(key, note);
  }
}

const NOBODY = /^(?:microsoft(?: office)?(?: user)?|untitled|sans titre|utilisateur(?: windows| de microsoft office)?|windows user|user|admin(?:istrat(?:or|eur))?|openpyxl|python-docx|apache poi|libreoffice.*|pc|hp|dell|lenovo|asus|acer|un-?named|unknown|inconnu)?$/i;
/** Who made the file, and what its properties say, unless it is only the name of a program. */
function author(doc, ...names) { for (const n of new Set(names.map((x) => (x ?? "").trim()))) if (!NOBODY.test(n)) doc.leave("author", n); }

const starts = (b, ...list) => list.every((x, i) => b[i] === x);
const latin = (b) => { let s = ""; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192)); return s; };
// Parts of an Office file that nobody has read or named yet, by the folder they stand in. What is only looks needs no note.
const LOOKS = /^\[content_types\]\.xml$|\.rels$|\/(?:theme|styles|stylewitheffects|styleswitheffects|fonttable|websettings|calcchain|printersettings|metadata)\d*\.(?:xml|bin)$|\/(?:theme|printersettings|fonts|tables)\//;
const PARTS = [["pictures", /\/(?:media|drawings|charts|chartsheets|diagrams|ink)\/|^docprops\/thumbnail/], ["comments", /comments/], ["headers", /\/(?:header|footer)\d*\.xml$/], ["macros", /vba|activex|ctrlprops|macrosheets|dialogsheets/], ["files", /\/embeddings\//], ["pivot", /pivot|slicer|timeline/], ["outside", /externallinks|querytables|connections|\/model\//]];
async function remains(zip, doc) {
  for (const n of zip.unopened(/$^/).filter((n) => /\/(?:persons\/[^/]*|people)\.xml$/.test(n))) for (const p of kids(await zip.xml(n))) author(doc, attr(p, "displayName") ?? attr(p, "author"));
  for (const n of zip.unopened(LOOKS)) { const key = PARTS.find(([, rx]) => rx.test(n))?.[0] ?? "other"; if (!doc.notes.has(key)) doc.leave(key, null, key); }
}
async function read(bytes) {
  let doc;
  if (!starts(bytes, 0x50, 0x4b) && latin(bytes.subarray(0, 1024)).includes("%PDF-")) { doc = new Doc("pdf"); await DM.pdf.read(bytes, doc, author); }
  else if (starts(bytes, 0xd0, 0xcf, 0x11, 0xe0)) throw new Refused(latin(bytes).includes("E\0n\0c\0r\0y\0p\0t\0e\0d\0P\0a\0c\0k\0a\0g\0e\0") ? "password" : "format");   // the box of old .xls and .doc files, and of locked new ones
  else if (starts(bytes, 0x50, 0x4b)) {
    const zip = new Zip(bytes), links = [...(await zip.links("")).values()], part = (type) => links.find((l) => l.type === type)?.part, main = part("officeDocument");
    if (!main || !main.endsWith(".xml")) throw new Refused("format");   // a plain .zip, .odt, .xlsb
    const root = await zip.xml(main);
    if (root.localName === "workbook") { doc = new Doc("sheet"); await DM.sheet.read(zip, main, root, doc); }
    else if (root.localName === "document") { doc = new Doc("word"); await DM.word.read(zip, main, root, doc, author); }
    else throw new Refused("format");
    const props = [];
    for (const type of ["core-properties", "extended-properties", "custom-properties"]) if (part(type))
      for (const p of kids(await zip.xml(part(type)))) if (type === "custom-properties" || /^(?:creator|lastModifiedBy|title|subject|description|keywords|category|contentStatus|Manager|Company|HyperlinkBase)$/.test(p.localName)) props.push(p.textContent);
    author(doc, ...props);
    await remains(zip, doc);
  } else throw new Refused("format");
  if (!doc.cells.some((c) => /[\p{L}\p{N}]/u.test(c))) throw new Refused("empty");
  return doc;
}
const KINDS = { sheet: ["xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"], word: ["docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"], pdf: ["txt", "text/plain"] };
/** changes: [[index, new text], ...] -> { bytes, ext, type } of a new file. */
async function write(doc, changes) {
  for (const [i, text] of changes) { doc.cells[i] = text; doc.changed.add(i); }
  const [ext, type] = KINDS[doc.kind];
  return { bytes: await DM[doc.kind].write(doc), ext, type };
}
DM.reader = { read, write, Doc };

// ---------------------------------------------------------------- talking to the guard
// The page can find this frame and post to it too. All it gets is its own file read back to it: nothing is kept here between files.
let used = false;
globalThis.addEventListener?.("message", async (e) => {
  const port = e.ports?.[0];
  if (used || e.source !== globalThis.parent || !port || e.data?.type !== "read") return;
  used = true;
  const answer = async (work) => { try { port.postMessage(await work()); } catch (err) { port.postMessage({ refused: err instanceof Refused ? err.reason : "damaged" }); } };
  let doc = null;
  port.onmessage = ({ data }) => { if (doc && data?.type === "write") answer(async () => write(doc, data.changes)); };
  await answer(async () => { doc = await read(new Uint8Array(e.data.bytes)); const { kind, cells, numbers, groups, views, heads, notes } = doc; return { kind, cells, numbers, groups, views, heads, notes: [...notes.values()] }; });
});
})();
