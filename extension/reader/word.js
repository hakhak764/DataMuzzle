// SPDX-License-Identifier: MIT
// Word files (.docx, .docm). Read: the text of the body, its tables, text boxes and footnotes, as it stands with all changes accepted.
// Written: a new file with this text and nothing else. Hidden text, deleted text, comments, headers, pictures and file properties are
// not copied, and named in the notes.
"use strict";
(() => {
const DM = globalThis.DataMuzzle;
const { Refused, pack, wrapper, escape, XML, all, kids, kid, attr, isOn } = DM.office;
// Signs from fonts of their own: boxes and ticks, and in "Symbol" the signs of a formula, where the same number means another one.
const row = (from, signs) => Object.fromEntries([...signs].map((c, n) => [from + n, c]));
const SYMBOLS = {
  symbol: { ...row(0x20, " !∀#∃%&∋()∗+,−./0123456789:;<=>?≅ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖ[∴]⊥_"), ...row(0x61, "αβχδεφγηιϕκλμνοπθρστυϖωξψζ{|}∼"), ...row(0xa0, "€ϒ′≤⁄∞ƒ♣♦♥♠↔←↑→↓°±″≥×∝∂•÷≠≡≈…"), 0xc6: "∅", 0xce: "∈", 0xd0: "∠", 0xd2: "®", 0xd3: "©", 0xd4: "™", 0xd5: "∏", 0xd6: "√", 0xd8: "¬", 0xde: "⇒", 0xe5: "∑", 0xf2: "∫" },
  wingdings: { 0x6f: "☐", 0x71: "☐", 0xa8: "☐", 0xfb: "✗", 0xfc: "✓", 0xfd: "☒", 0xfe: "☑", 0xdf: "←", 0xe0: "→", 0xf0: "→" },
  "wingdings 2": { 0x4f: "✗", 0x50: "✓", 0x51: "☒", 0x52: "☑", 0x53: "☒", 0x54: "☒", 0xa3: "☐" },
};
/** A bullet for the ornaments; \ufffd where a sign of "Symbol", which can be part of a number, is not known. */
const symbol = (font, code) => { const f = (font ?? "").trim().toLowerCase(); return SYMBOLS[f]?.[code & 0xff] ?? (f === "symbol" ? "\ufffd" : "•"); };
const MAX_WIDTH = 1000;   // Word itself stops at 63 columns
const SKIP = new Set(["pPr", "rPr", "tblPr", "trPr", "tcPr", "tblGrid", "sectPr", "sdtPr", "sdtEndPr", "instrText", "proofErr", "rt"]);
const DELETED = new Set(["del", "moveFrom"]), MARKS = { tab: "\t", br: "\n", cr: "\n", noBreakHyphen: "-", ptab: "\t" };

const written = (root) => all(root, "t").some((t) => t.textContent.trim()) || all(root, "textpath").some((t) => attr(t, "string"));   // textpath: letters as a drawing, a watermark

/** The numbers Word draws in front of the paragraphs of a list: a function from (list, level) to the next one. */
function counter(root) {
  if (!root) return () => "";
  const levels = new Map(all(root, "abstractNum").map((a) => [attr(a, "abstractNumId"), kids(a, "lvl")])), lists = new Map(kids(root, "num").map((n) => [attr(n, "numId"), attr(kid(n, "abstractNumId"), "val")])), counts = new Map();
  const roman = (n) => [[1000, "m"], [900, "cm"], [500, "d"], [400, "cd"], [100, "c"], [90, "xc"], [50, "l"], [40, "xl"], [10, "x"], [9, "ix"], [5, "v"], [4, "iv"], [1, "i"]].reduce((s, [v, c]) => { while (n >= v) { s += c; n -= v; } return s; }, "");
  const letter = (n) => String.fromCharCode(97 + ((n - 1) % 26)).repeat(Math.ceil(n / 26));
  const shown = { decimal: String, decimalZero: (n) => String(n).padStart(2, "0"), lowerLetter: letter, upperLetter: (n) => letter(n).toUpperCase(), lowerRoman: roman, upperRoman: (n) => roman(n).toUpperCase() };
  return (id, level) => {
    const own = levels.get(lists.get(id)), rule = (k) => own?.find((l) => Number(attr(l, "ilvl")) === k), kind = (k) => attr(kid(rule(k), "numFmt"), "val") ?? "decimal", first = (k) => Number(attr(kid(rule(k), "start"), "val") ?? 1);
    if (!rule(level) || kind(level) === "none") return "";
    if (!Object.hasOwn(shown, kind(level))) return "•";
    const key = lists.get(id), at = counts.get(key) ?? [];
    counts.set(key, at);
    at[level] = (at[level] ?? first(level) - 1) + 1; at.length = level + 1;
    return (attr(kid(rule(level), "lvlText"), "val") ?? "").replace(/%([1-9])/g, (_, k) => (Object.hasOwn(shown, kind(k - 1)) ? shown[kind(k - 1)](Math.min(9999, at[k - 1] ?? first(k - 1))) : ""));
  };
}

async function read(zip, main, body, doc, author) {
  const links = await zip.links(main), kinds = new Set([...links.values()].map((l) => l.type)), part = (type) => [...links.values()].find((l) => l.type === type)?.part;
  if (kinds.has("vbaProject")) doc.leave("macros");
  if (kinds.has("comments")) doc.leave("comments");
  if (kinds.has("image") || kinds.has("chart") || kinds.has("diagramData")) doc.leave("pictures");
  for (const l of links.values()) if (l.type === "hyperlink" && l.outside) doc.leave("links");
  if (part("settings") && kids(await zip.xml(part("settings"))).some((n) => n.localName === "docVars" || n.localName === "mailMerge")) doc.leave("other", null, "other");
  if (all(body, "sdtPr").some((p) => kid(p, "dropDownList") ?? kid(p, "comboBox")) || all(body, "ffData").some((f) => all(f, "ddList").length)) doc.leave("other", null, "other");   // what else could have been chosen
  if (all(body, "instrText").some((t) => /HYPERLINK|INCLUDE|DATABASE|\bLINK\b/i.test(t.textContent)) || all(body, "fldSimple").some((f) => /HYPERLINK|INCLUDE|DATABASE/i.test(attr(f, "instr") ?? ""))) doc.leave("links");
  for (const name of ["ins", "del", "moveFrom", "moveTo"]) for (const n of all(body, name)) if (attr(n, "author")) author(doc, attr(n, "author"));
  if (kinds.has("oleObject") || kinds.has("package") || kinds.has("aFChunk")) doc.leave("files");
  for (const l of links.values()) if ((l.type === "header" || l.type === "footer") && written(await zip.xml(l.part))) doc.leave("headers");

  // styles that hide their text
  const styles = part("styles") ? all(await zip.xml(part("styles")), "style") : [], unseen = new Set();
  for (let more = true; more; ) {
    more = false;
    for (const s of styles) { const id = attr(s, "styleId"); if (!unseen.has(id) && (isOn(kid(kid(s, "rPr"), "vanish")) || unseen.has(attr(kid(s, "basedOn"), "val")))) { unseen.add(id); more = true; } }
  }
  const hidden = (props) => { const v = kid(props, "vanish"); return v ? isOn(v) : unseen.has(attr(kid(props, "rStyle") ?? kid(props, "pStyle"), "val")); };

  // lists: the number of a paragraph can come from its style
  const count = counter(part("numbering") ? await zip.xml(part("numbering")) : null), byId = new Map(styles.map((s) => [attr(s, "styleId"), s]));
  const listOf = (props) => {
    let own = kid(props, "numPr");
    for (let s = byId.get(attr(kid(props, "pStyle"), "val")), n = 0; s && n < 20 && !kid(own, "numId"); s = byId.get(attr(kid(s, "basedOn"), "val")), n++) own = kid(kid(s, "pPr"), "numPr") ?? own;
    const id = attr(kid(own, "numId"), "val");
    return id && id !== "0" ? count(id, Number(attr(kid(own, "ilvl"), "val") ?? 0)) : "";
  };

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
      else if (name === "textpath") { if (attr(n, "string")) out.push(attr(n, "string")); }
      else if (name === "sym") away || out.push(symbol(attr(n, "font"), parseInt(attr(n, "char") ?? "", 16)));
      else if (name === "checkBox") away || out.push(isOn(kid(n, "checked") ?? kid(n, "default")) ? "☒" : "☐");
      else if (name === "ddList") { const list = kids(n, "listEntry"), pick = list[Number(attr(kid(n, "result") ?? kid(n, "default"), "val") ?? 0)]; if (pick && !away) out.push(attr(pick, "val") ?? ""); }
      else if (name === "f" && kid(n, "num") && kid(n, "den")) { words(kid(n, "num"), later, out, away); if (!away) out.push("/"); words(kid(n, "den"), later, out, away); }   // a fraction in an equation
      else if (name === "AlternateContent") { const pick = kid(n, "Choice") ?? kid(n, "Fallback"); if (pick) words(pick, later, out, away); }   // one drawing, written twice
      else if (name === "r") {
        const from = out.length, props = kid(n, "rPr");
        words(n, later, out, away || hidden(props));
        for (let k = from; k < out.length; k++) if (/[\uf020-\uf0ff]/.test(out[k])) out[k] = out[k].replace(/[\uf020-\uf0ff]/g, (c) => symbol(attr(kid(props, "rFonts"), "ascii"), c.charCodeAt(0)));
        if (/^su[pb]/.test(attr(kid(props, "vertAlign"), "val") ?? "") && /\p{Nd}$/u.test(out[from - 1] ?? "") && /^\p{Nd}/u.test(out[from] ?? "")) out[from] = ` ${out[from]}`;   // 1 850,500 with a raised 1 is not 1 850,5001
      }
      else if (!SKIP.has(name)) words(n, later, out, away);
    }
    depth--;
    return out;
  }
  /** The text of a paragraph, and the number Word shows in front of it. A number that holds words, "Mot de passe 1 :", is text like any other. */
  function paragraph(p, later) {
    const props = kid(p, "pPr"), mark = listOf(props), text = words(p, later, [], hidden(props)).join("");
    return /\p{L}{2}|\p{Nd}{4}/u.test(mark.replace(/\s+/g, "")) ? [`${mark} ${text}`, ""] : [text, mark && `${mark} `];
  }

  function blocks(node) {
    if (++depth > 200) throw new Refused("damaged");
    for (const n of kids(node)) {
      if (n.localName === "p") {
        const later = [], [text, mark] = paragraph(n, later);
        if (text.trim()) { const i = doc.add(text); prose.push([i]); doc.blocks.push({ i, mark }); }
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
    const rows = [], view = [], later = [];   // view: the same rows, but a title over two columns stands in both
    for (const tr of inside(node, "tr")) {
      const props = kid(tr, "trPr");
      if (kid(props, "del")) { doc.leave("deleted"); continue; }
      if (isOn(kid(props, "hidden"))) { doc.leave("hiddenText"); continue; }
      const row = Array(Math.min(63, Number(attr(kid(props, "gridBefore"), "val")) || 0)).fill(-1), wide = [...row];
      for (const tc of inside(tr, "tc")) {
        const lines = [];
        (function open(cell) { for (const n of kids(cell)) if (n.localName === "p") { const [text, mark] = paragraph(n, later); lines.push(text.trim() && mark + text); } else if (n.localName === "tbl") later.push(n); else if (DELETED.has(n.localName)) doc.leave("deleted"); else if (!SKIP.has(n.localName)) open(n); })(tc);
        const text = lines.join("\n").trim();
        row.push(text ? doc.add(text) : -1); wide.push(row.at(-1));
        for (let n = Math.min(63, Number(attr(kid(kid(tc, "tcPr"), "gridSpan"), "val")) || 1); n > 1; n--) { row.push(-1); wide.push(wide.at(-1)); }
        if (row.length > MAX_WIDTH) throw new Refused("large");
      }
      rows.push(row); view.push(wide);
    }
    if (rows.some((r) => r.some((i) => i >= 0))) { doc.views[doc.groups.length] = view; doc.group(rows); doc.blocks.push({ rows }); }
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
    ["word/document.xml", `${XML}<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>${blocks.map((b) => (b.rows ? table(b.rows) : p(b.mark + cells[b.i]))).join("")}</w:body></w:document>`],
  ]);
}

DM.word = { read, write };
})();
