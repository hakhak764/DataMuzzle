// SPDX-License-Identifier: MIT
// Office files are ZIP files with XML in them. Both are taken apart with what the browser has built in: DecompressionStream and
// DOMParser, which runs and loads nothing. The file is treated as hostile: sizes are counted while unpacking, never believed.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const MAX_UNPACKED = 80_000_000, MAX_PART = 40_000_000, MAX_PARTS = 5000;

/** The file can't be read. reason: a key of core/strings.js, "why.<reason>". The message never quotes the file. */
class Refused extends Error { constructor(reason) { super(reason); this.reason = reason; } }
const damaged = () => new Refused("damaged");

class Zip {
  constructor(bytes) {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength), size = bytes.length;
    this.bytes = bytes; this.left = MAX_UNPACKED; this.parts = new Map(); this.opened = new Set();
    let end = size - 22;
    const isEnd = (at) => view.getUint32(at, true) === 0x06054b50 && at + 22 + view.getUint16(at + 20, true) === size;   // the list of parts ends where the file ends: with two lists, programs disagree on which one counts
    while (end >= 0 && end > size - 22 - 65536 && !isEnd(end)) end--;
    if (end < 0 || !isEnd(end)) throw damaged();
    const count = view.getUint16(end + 10, true);
    let at = view.getUint32(end + 16, true);
    if (count > MAX_PARTS || at === 0xffffffff) throw new Refused("large");
    for (let n = 0; n < count; n++) {
      if (at + 46 > size || view.getUint32(at, true) !== 0x02014b50) throw damaged();
      const flags = view.getUint16(at + 8, true), method = view.getUint16(at + 10, true), packed = view.getUint32(at + 20, true);
      const nameSize = view.getUint16(at + 28, true), local = view.getUint32(at + 42, true);
      const name = new TextDecoder().decode(bytes.subarray(at + 46, at + 46 + nameSize)).toLowerCase();
      if (flags & 1) throw new Refused("password");
      if (packed === 0xffffffff || local === 0xffffffff) throw new Refused("large");
      if (local + 30 > size || view.getUint32(local, true) !== 0x04034b50 || this.parts.has(name)) throw damaged();   // two parts of one name: which one would Excel show?
      const start = local + 30 + view.getUint16(local + 26, true) + view.getUint16(local + 28, true);
      if (start + packed > size) throw damaged();
      this.parts.set(name, { method, start, end: start + packed, crc: view.getUint32(at + 16, true) });
      at += 46 + nameSize + view.getUint16(at + 30, true) + view.getUint16(at + 32, true);
    }
  }
  has(name) { return this.parts.has(name.toLowerCase()); }
  names(pattern) { return [...this.parts.keys()].filter((n) => pattern.test(n)); }

  /** The parts nobody has opened, but for those that are only looks: named in the notes, because the original has more than was read. */
  unopened(looks) { return [...this.parts.keys()].filter((n) => !this.opened.has(n) && !n.endsWith("/") && !looks.test(n)); }

  async unpack(name) {
    const part = this.parts.get(name.toLowerCase());
    if (!part) throw damaged();
    this.opened.add(name.toLowerCase());
    const out = await this.inflate(part);
    if (crc32(out) !== part.crc) throw damaged();
    return out;
  }
  async inflate(part) {
    const packed = this.bytes.subarray(part.start, part.end);
    if (part.method === 0) { this.spend(packed.length, packed.length); return packed; }
    if (part.method !== 8) throw damaged();
    const reader = new Blob([packed]).stream().pipeThrough(new DecompressionStream("deflate-raw")).getReader(), chunks = [];
    let size = 0;
    for (;;) {
      let step;
      try { step = await reader.read(); } catch { throw damaged(); }
      if (step.done) break;
      size += step.value.length;
      try { this.spend(step.value.length, size); } catch (e) { reader.cancel().catch(() => {}); throw e; }
      chunks.push(step.value);
    }
    const out = new Uint8Array(size);
    let at = 0;
    for (const c of chunks) { out.set(c, at); at += c.length; }
    return out;
  }
  spend(now, part) { this.left -= now; if (this.left < 0 || part > MAX_PART) throw new Refused("large"); }

  async xml(name) {
    const b = await this.unpack(name), head = String.fromCharCode(...b.subarray(0, 200));
    const label = b[0] === 0xff && b[1] === 0xfe ? "utf-16le" : b[0] === 0xfe && b[1] === 0xff ? "utf-16be" : /^[^<]*<\?xml[^>]*encoding=["']([\w\-]+)["']/.exec(head)?.[1] ?? "utf-8";
    let text;
    try { text = new TextDecoder(label, { fatal: true }).decode(b); } catch { throw damaged(); }
    if (/<!(?:DOCTYPE|ENTITY)/i.test(text)) throw damaged();   // Office never writes one; it is how XML is made to grow without end
    let doc;
    try { doc = new DOMParser().parseFromString(text, "application/xml"); } catch { throw damaged(); }
    if (!doc?.documentElement || all(doc, "parsererror").length) throw damaged();
    return doc.documentElement;
  }

  /** What a part points to: Map of id -> { type, part, outside }. */
  async links(name) {
    const cut = name.lastIndexOf("/") + 1, dir = name.slice(0, cut), list = `${dir}_rels/${name.slice(cut)}.rels`, out = new Map();
    if (!this.has(list)) return out;
    for (const r of all(await this.xml(list), "Relationship")) {
      const target = r.getAttribute("Target") ?? "", outside = r.getAttribute("TargetMode") === "External";
      out.set(r.getAttribute("Id"), { type: (r.getAttribute("Type") ?? "").split("/").at(-1), outside, part: outside ? null : join(target[0] === "/" ? "" : dir, target) });
    }
    return out;
  }
}
/** "xl/" + "../xl/worksheets/sheet1.xml", without the dots. */
function join(dir, target) {
  const out = [];
  for (const p of (dir + target).split("/")) if (p === "..") out.pop(); else if (p && p !== ".") out.push(p);
  return out.join("/").toLowerCase();
}

// ---------------------------------------------------------------- XML, by local name: the two dialects of Office files differ in the namespace only
const all = (node, name) => [...node.getElementsByTagNameNS("*", name)];
const kids = (node, name) => { const out = []; for (let n = node?.firstChild; n; n = n.nextSibling) if (n.nodeType === 1 && (!name || n.localName === name)) out.push(n); return out; };
const kid = (node, name) => kids(node, name)[0] ?? null;
const attr = (node, name) => { for (const a of node?.attributes ?? []) if ((a.localName ?? a.name) === name) return a.value; return null; };
/** <w:b/>, <w:b w:val="1"/> and hidden="true" say yes; "0", "false" and "off" say no. */
const yes = (v) => v !== null && !/^(?:0|false|off)$/i.test(v);
const isOn = (node) => !!node && yes(attr(node, "val") ?? "1");

// ---------------------------------------------------------------- writing
const CRC = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n; });
const crc32 = (b) => { let c = ~0; for (const x of b) c = CRC[(c ^ x) & 255] ^ (c >>> 8); return ~c >>> 0; };
/** files: [[name, text], ...] -> the bytes of a new ZIP file. Dates are left at 1 January 1980. */
async function pack(files) {
  const chunks = [], list = [];
  let at = 0;
  const push = (to, b) => { to.push(b); return b.length; };
  for (const [name, text] of files) {
    const raw = new TextEncoder().encode(text), title = new TextEncoder().encode(name);
    const data = new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new CompressionStream("deflate-raw"))).arrayBuffer());
    const head = new DataView(new ArrayBuffer(26));   // the fields both headers share
    [[0, 20], [2, 0x800], [4, 8], [6, 0], [8, 0x21]].forEach(([o, v]) => head.setUint16(o, v, true));
    [[10, crc32(raw)], [14, data.length], [18, raw.length]].forEach(([o, v]) => head.setUint32(o, v, true));
    head.setUint16(22, title.length, true);
    const common = new Uint8Array(head.buffer), tail = new DataView(new ArrayBuffer(14)), start = at;
    tail.setUint32(10, start, true);
    at += push(chunks, Uint8Array.of(0x50, 0x4b, 3, 4)) + push(chunks, common) + push(chunks, title) + push(chunks, data);
    list.push(Uint8Array.of(0x50, 0x4b, 1, 2, 20, 0), common, new Uint8Array(tail.buffer), title);
  }
  const size = list.reduce((n, b) => n + b.length, 0), end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.length, true); end.setUint16(10, files.length, true);
  end.setUint32(12, size, true); end.setUint32(16, at, true);
  return new Uint8Array(await new Blob([...chunks, ...list, end.buffer]).arrayBuffer());
}
/** Text for XML: marked up, and without the few characters XML has no way to write. */
const escape = (s) => s.replace(/[\0-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]|[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/g, "\ufffd").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
/** The three small parts that make a ZIP an Office file. */
function wrapper(main, type, others = []) {
  const rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships", base = "application/vnd.openxmlformats-officedocument.";
  return [
    ["[Content_Types].xml", `${XML}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>` +
      [[main, type], ...others].map(([name, t]) => `<Override PartName="/${name}" ContentType="${base}${t}+xml"/>`).join("") + "</Types>"],
    ["_rels/.rels", `${XML}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="${rel}/officeDocument" Target="${main}"/></Relationships>`],
  ];
}

DM.office = { Refused, Zip, pack, wrapper, escape, XML, all, kids, kid, attr, yes, isOn };
})();
