// SPDX-License-Identifier: MIT
// Word files (.docx, .docm). Read: the text of the body, its tables, text boxes and footnotes, as it stands with all changes accepted.
// Written: a new file with this text and nothing else. Hidden text, deleted text, comments, headers, pictures and file properties are
// not copied, and named in the notes.
"use strict";
(() => {
const DM = globalThis.DataMuzzle;
const { Refused, pack, wrapper, escape, XML, all, kids, kid, attr, isOn } = DM.office;
const SKIP = new Set(["pPr", "rPr", "tblPr", "trPr", "tcPr", "tblGrid", "sectPr", "sdtPr", "sdtEndPr", "instrText", "proofErr", "rt"]);
const DELETED = new Set(["del", "moveFrom"]), MARKS = { tab: "\t", br: "\n", cr: "\n", noBreakHyphen: "-", ptab: "\t" };

async function read(zip, main, body, doc) {
  const links = await zip.links(main), kinds = new Set([...links.values()].map((l) => l.type)), part = (type) => [...links.values()].find((l) => l.type === type)?.part;
  if (kinds.has("vbaProject")) doc.leave("macros");
  if (kinds.has("comments")) doc.leave("comments");
  if (kinds.has("image") || kinds.has("chart") || kinds.has("diagramData")) doc.leave("pictures");
  if (kinds.has("oleObject") || kinds.has("package") || kinds.has("aFChunk")) doc.leave("files");
  for (const l of links.values()) if ((l.type === "header" || l.type === "footer") && all(await zip.xml(l.part), "t").some((t) => t.textContent.trim())) doc.leave("headers");

  // styles that hide their text
  const styles = part("styles") ? all(await zip.xml(part("styles")), "style") : [], unseen = new Set();
  for (let more = true; more; ) {
    more = false;
    for (const s of styles) { const id = attr(s, "styleId"); if (!unseen.has(id) && (isOn(kid(kid(s, "rPr"), "vanish")) || unseen.has(attr(kid(s, "basedOn"), "val")))) { unseen.add(id); more = true; } }
  }
  const hidden = (props) => { const v = kid(props, "vanish"); return v ? isOn(v) : unseen.has(attr(kid(props, "rStyle") ?? kid(props, "pStyle"), "val")); };

  doc.blocks = [];
  let prose = [], depth = 0;
  const flush = () => { if (prose.length) doc.group(prose); prose = []; };

  /** The text of a paragraph or a run. later: the text boxes and tables met on the way. */
  function words(node, later, out = [], away = false) {
    if (++depth > 200) throw new Refused("damaged");
    for (const n of kids(node)) {
      const name = n.localName;
      if (name === "t") away ? n.textContent.trim() && doc.leave("hiddenText") : out.push(n.textContent);
      else if (Object.hasOwn(MARKS, name)) away || out.push(MARKS[name]);
      else if (DELETED.has(name)) all(n, "delText").concat(all(n, "t")).some((t) => t.textContent.trim()) && doc.leave("deleted");
      else if (name === "txbxContent") later.push(n);
      else if (name === "AlternateContent") { const pick = kid(n, "Choice") ?? kid(n, "Fallback"); if (pick) words(pick, later, out, away); }   // one drawing, written twice
      else if (name === "r") words(n, later, out, away || hidden(kid(n, "rPr")));
      else if (!SKIP.has(name)) words(n, later, out, away);
    }
    depth--;
    return out;
  }
  function paragraph(p, later) { const props = kid(p, "pPr"); return [words(p, later, [], hidden(props)).join(""), !!kid(props, "numPr")]; }

  function blocks(node) {
    if (++depth > 200) throw new Refused("damaged");
    for (const n of kids(node)) {
      if (n.localName === "p") {
        const later = [], [text, listed] = paragraph(n, later);
        if (text.trim()) { const i = doc.add(text); prose.push([i]); doc.blocks.push({ i, listed }); }
        later.forEach(blocks);
      } else if (n.localName === "tbl") { flush(); table(n); }
      else if (n.localName === "AlternateContent") { const pick = kid(n, "Choice") ?? kid(n, "Fallback"); if (pick) blocks(pick); }
      else if (DELETED.has(n.localName)) doc.leave("deleted");
      else if (!SKIP.has(n.localName)) blocks(n);
    }
    depth--;
  }
  /** Rows and cells can stand inside content controls and marks of changes. */
  function* inside(node, name) { for (const n of kids(node)) if (n.localName === name) yield n; else if (n.localName !== "tbl" && n.localName !== "p" && !SKIP.has(n.localName)) yield* inside(n, name); }
  function table(node) {
    const rows = [], later = [];
    for (const tr of inside(node, "tr")) {
      const props = kid(tr, "trPr");
      if (kid(props, "del")) { doc.leave("deleted"); continue; }
      if (isOn(kid(props, "hidden"))) { doc.leave("hiddenText"); continue; }
      const row = Array(Math.min(63, Number(attr(kid(props, "gridBefore"), "val")) || 0)).fill(-1);
      for (const tc of inside(tr, "tc")) {
        const lines = [];
        (function open(cell) { for (const n of kids(cell)) if (n.localName === "p") lines.push(paragraph(n, later)[0]); else if (n.localName === "tbl") later.push(n); else if (!SKIP.has(n.localName) && !DELETED.has(n.localName)) open(n); })(tc);
        const text = lines.join("\n").trim();
        row.push(text ? doc.add(text) : -1);
        for (let n = Math.min(63, Number(attr(kid(kid(tc, "tcPr"), "gridSpan"), "val")) || 1); n > 1; n--) row.push(-1);
      }
      rows.push(row);
    }
    if (rows.some((r) => r.some((i) => i >= 0))) { doc.group(rows); doc.blocks.push({ rows }); }
    for (const n of later) n.localName === "tbl" ? table(n) : blocks(n);   // a table in a cell is read as a table of its own, after this one
  }

  blocks(body);
  for (const type of ["footnotes", "endnotes"]) if (part(type)) for (const note of kids(await zip.xml(part(type)))) if (!attr(note, "type")) blocks(note);
  flush();
}

const RTL = /^[^\p{L}]*[\u0590-\u08ff\ufb1d-\ufefc]/u;
async function write({ blocks, cells }) {
  const run = (text) => escape(text).split(/(\n|\t)/).map((s) => (s === "\n" ? "<w:br/>" : s === "\t" ? "<w:tab/>" : s && `<w:t xml:space="preserve">${s}</w:t>`)).join("");
  const p = (text) => (RTL.test(text) ? `<w:p><w:pPr><w:bidi/></w:pPr><w:r><w:rPr><w:rtl/></w:rPr>${run(text)}</w:r></w:p>` : `<w:p><w:r>${run(text)}</w:r></w:p>`);
  const border = ["top", "left", "bottom", "right", "insideH", "insideV"].map((s) => `<w:${s} w:val="single" w:sz="4" w:space="0" w:color="auto"/>`).join("");
  const table = (rows) => {
    const width = rows.reduce((n, r) => Math.max(n, r.length), 0), rtl = RTL.test(cells[rows.flat().find((i) => i >= 0)]);
    return `<w:tbl><w:tblPr>${rtl ? "<w:bidiVisual/>" : ""}<w:tblW w:w="0" w:type="auto"/><w:tblBorders>${border}</w:tblBorders></w:tblPr><w:tblGrid>${"<w:gridCol/>".repeat(width)}</w:tblGrid>` +
      rows.map((r) => `<w:tr>${Array.from({ length: width }, (_, c) => `<w:tc>${(r[c] >= 0 ? cells[r[c]].split("\n") : [""]).map(p).join("")}</w:tc>`).join("")}</w:tr>`).join("") + "</w:tbl><w:p/>";
  };
  return pack([
    ...wrapper("word/document.xml", "wordprocessingml.document.main"),
    ["word/document.xml", `${XML}<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>${blocks.map((b) => (b.rows ? table(b.rows) : p((b.listed ? "• " : "") + cells[b.i]))).join("")}</w:body></w:document>`],
  ]);
}

DM.word = { read, write };
})();
