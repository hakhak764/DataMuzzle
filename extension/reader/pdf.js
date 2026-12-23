// SPDX-License-Identifier: MIT
// PDF files, read with Mozilla's PDF.js (vendor/pdfjs). A PDF places letters on a page and knows no lines or tables, so both are
// rebuilt from where the words stand. Written: a plain text file. Pictures, notes, attachments and file properties are not copied,
// and named in the notes.
"use strict";
(() => {
const DM = globalThis.DataMuzzle;
const { Refused } = DM.office;
const MAX_PAGES = 500, ARABIC = /[\p{Script=Arabic}\p{M}]/u, LETTERS = /\p{L}/gu, NO_LETTER = /[\ue000-\uf8ff\ufffd\0-\x08\x0e-\x1f\x80-\x9f]/g;

async function read(bytes, doc, author) {
  const lib = DM.pdfjs, pictured = /\/Subtype\s*\/Image/.test(new TextDecoder("latin1").decode(bytes));   // before PDF.js takes the bytes
  const task = lib.getDocument({ data: bytes, verbosity: 0, disableFontFace: true, useSystemFonts: false, useWasm: false, useWorkerFetch: false, isOffscreenCanvasSupported: false, isImageDecoderSupported: false, maxImageSize: 1, enableXfa: false });
  try {
    const pdf = await task.promise, { info } = await pdf.getMetadata();
    if (pdf.numPages > MAX_PAGES) throw new Refused("large");
    author(doc, info?.Author);
    if (await pdf.getAttachments()) doc.leave("files");
    if (pictured) doc.leave("pictures");
    doc.pages = [];
    let letters = 0, unknown = 0;
    for (let n = 1; n <= pdf.numPages; n++) {
      const page = await pdf.getPage(n), from = doc.groups.length, size = doc.size;
      const { items } = await page.getTextContent();
      if (items.some((i) => ARABIC.test(i.str))) mend(items, await page.getOperatorList(), lib.OPS);
      layout(items.map((i) => placed(i, lib.Util.transform(page.getViewport({ scale: 1 }).transform, i.transform))), doc);
      if (n === 1 && info?.IsXFAPresent && /please wait|patienter/i.test(doc.cells.join(" "))) throw new Refused("format");   // a form of another kind inside the PDF
      const text = doc.cells.slice(doc.first ?? 0).join("");
      letters += (text.match(LETTERS) ?? []).length; unknown += (text.match(NO_LETTER) ?? []).length;
      doc.first = doc.cells.length;
      if (doc.size === size) doc.leave("pages", String(n));
      fields(await page.getAnnotations(), doc);
      doc.pages.push([from, doc.groups.length]);
      page.cleanup();
    }
    if (!doc.cells.length) throw new Refused("scan");
    if (unknown > 5 && unknown > (letters + unknown) * 0.1) throw new Refused("garbled");   // the letters are drawn, but the file does not say which they are
  } catch (e) {
    throw e instanceof Refused ? e : new Refused(e?.name === "PasswordException" ? "password" : "damaged");
  } finally { task.destroy().catch(() => {}); }
}

// ---------------------------------------------------------------- Arabic
/**
 * PDF.js turns Arabic round letter by letter, because a PDF holds it as seen from the left. One sign that stands for two letters
 * (lam-alef) is turned round inside as well: "نجلاء" comes out as "نجالء". The list of drawn signs says where that happened.
 */
function mend(items, { fnArray, argsArray }, OPS) {
  const runs = [];
  let run = null, joined = false;
  fnArray.forEach((fn, k) => {
    if (fn !== OPS.showText) return;
    for (const g of argsArray[k][0]) {
      if (typeof g?.unicode !== "string") continue;
      let s = g.unicode.normalize("NFKC");
      if (!s || !ARABIC.test(s[0])) { run = null; continue; }
      if (/^[اأإآ]ل$/.test(s)) s = s[1] + s[0];                       // some programs already write this sign back to front
      if (s.length > 1) joined = true;
      if (!run) runs.push(run = []);
      run.push(s);
    }
  });
  if (!joined) return;
  const table = runs.map((r) => [r.map((s) => [...s].reverse().join("")).reverse().join(""), [...r].reverse().join("")]);   // [as PDF.js gives it, as it should be]
  let at = 0;
  for (const item of items) item.str = item.str.replace(/[\p{Script=Arabic}\p{M}]+/gu, (word) => {
    for (let n = 0; n < table.length; n++) {
      const k = (at + n) % table.length, i = table[k][0].indexOf(word);
      if (i >= 0) { at = k; return table[k][1].slice(i, i + word.length); }
    }
    return word;
  });
}

// ---------------------------------------------------------------- from places to lines and tables
const placed = ({ str, width }, [a, b, c, d, x, y]) => ({ str, x, y, w: width, h: Math.hypot(c, d) || 1, level: Math.abs(b) < 0.2 * Math.abs(a) && a > 0 });
const mostlyArabic = (s) => (s.match(/\p{Script=Arabic}/gu) ?? []).length * 2 > (s.match(LETTERS) ?? []).length;

function layout(items, doc) {
  const seen = new Set(), words = items.filter((i) => i.str.trim() && (i.w || i.str.length > 1) && !(seen.has(`${i.str}|${Math.round(i.x)}|${Math.round(i.y)}`) || !seen.add(`${i.str}|${Math.round(i.x)}|${Math.round(i.y)}`)));   // fake bold: the same word drawn twice
  const lines = [];
  for (const i of words.filter((x) => x.level).sort((p, q) => p.y - q.y || p.x - q.x)) {
    const last = lines.at(-1);
    last && i.y - last.y <= 0.45 * Math.max(i.h, last.h) ? (last.items.push(i), last.h = Math.max(last.h, i.h)) : lines.push({ y: i.y, h: i.h, items: [i] });
  }
  for (const l of lines) l.parts = parts(l);

  // Lines whose parts stand below each other are rows of a table. A part that reaches into two columns ends it.
  let rows = [], columns = [];
  const close = () => { if (rows.length) emit(rows, columns, doc); rows = []; columns = []; };
  for (const l of lines) {
    const last = rows.at(-1);
    if (last && columns.length > 1 && !fit(columns, l.parts)) { const cut = l.parts.flatMap((p) => split(p, columns)); if (fit(columns, cut)) l.parts = cut; }
    if (last && (l.y - last.y > 5 * l.h || !fit(columns, l.parts))) close();
    rows.push(l);
    columns = merge(columns, l.parts);
  }
  close();
  const turned = words.filter((x) => !x.level);   // text on its side
  if (turned.length) doc.group(turned.map((i) => [doc.add(i.str)]));
}
/** The words of a line, joined where they are close. Two that overlap are two cells of a narrow table, printed over each other. */
function parts({ h, items }) {
  const out = [];
  for (const i of items.sort((p, q) => p.x - q.x)) {
    const last = out.at(-1);
    if (last && i.x - last.x1 <= h) { last.items.push(i); last.x1 = Math.max(last.x1, i.x + i.w); } else out.push({ x0: i.x, x1: i.x + i.w, items: [i] });
  }
  return out.map((p) => ({ ...p, h, str: joined(p.items, h) }));
}
function joined(items, h) {
  const rtl = mostlyArabic(items.map((i) => i.str).join("")), list = rtl ? [...items].reverse() : items;
  let out = "";
  list.forEach((i, n) => {
    const p = list[n - 1], gap = p ? (rtl ? p.x - (i.x + i.w) : i.x - (p.x + p.w)) : 0;
    out += ((gap > 0.15 * h || gap < -0.5 * h) && !/\s$/.test(out) && !/^\s/.test(i.str) ? " " : "") + i.str;
  });
  return out.trim();
}
/** A long word can come so close to the next column that both read as one part. The lines above know better. */
function split(part, columns) {
  if (columns.filter((c) => over(c, part)).length < 2) return [part];
  const out = [];
  let last = null;
  for (const i of part.items) {
    const box = { x0: i.x, x1: i.x + i.w }, own = columns.findIndex((c) => over(c, box));
    if (out.length && (own < 0 || own === last)) { const p = out.at(-1); p.items.push(i); p.x1 = Math.max(p.x1, box.x1); } else { out.push({ ...box, h: part.h, items: [i] }); last = own; }
  }
  return out.map((p) => ({ ...p, str: joined(p.items, p.h) }));
}
const over = (a, b) => a.x0 < b.x1 && b.x0 < a.x1;
const merge = (columns, parts) => { const out = []; for (const p of [...columns, ...parts].map(({ x0, x1 }) => ({ x0, x1 })).sort((a, b) => a.x0 - b.x0)) { const last = out.at(-1); last && p.x0 < last.x1 ? last.x1 = Math.max(last.x1, p.x1) : out.push(p); } return out; };
/** Would this line leave the columns apart? Lines of one part each are ordinary text and go together too. */
const fit = (columns, parts) => (columns.length === 1 && parts.length === 1) || (columns.length > 1 && parts.every((p) => columns.filter((c) => over(c, p)).length <= 1));

function emit(rows, columns, doc) {
  const say = (text) => (text ? doc.add(text) : -1);
  const one = () => doc.group(rows.map((r) => [say(joined(r.items, r.h))]));
  if (columns.length < 2) return one();
  if (rows.length === 1 && !rows[0].parts.some((p, i, all) => i && p.x0 - all[i - 1].x1 > 2 * p.h)) return one();
  const cells = rows.map((r) => columns.map((c) => r.parts.filter((p) => over(c, p)).map((p) => p.str).join(" "))), full = cells.flat().filter(Boolean);
  if (mostlyArabic(full.join(""))) for (const r of cells) r.reverse();
  if (rows.length > 4 && full.reduce((n, s) => n + s.length, 0) / full.length > 28) {   // two columns of text, not a table: one after the other
    for (let c = 0; c < columns.length; c++) doc.group(cells.map((r) => r[c]).filter(Boolean).map((s) => [say(s)]));
    return;
  }
  const out = [], step = rows.slice(1).map((r, i) => r.y - rows[i].y).sort((a, b) => a - b)[rows.length >> 1] ?? 0;
  rows.forEach((r, i) => { if (i && r.y - rows[i - 1].y > 1.6 * step) out.push(Array(columns.length).fill(-1)); out.push(cells[i].map(say)); });
  doc.group(out);
}

/** What was typed into a form, or onto the page. */
function fields(list, doc) {
  const rows = [];
  for (const a of list) {
    const value = [a.fieldValue].flat().filter((v) => typeof v === "string" && v.trim()).join(", ");
    if (a.subtype === "Widget") {
      if (!value || a.fieldType === "Btn" || a.fieldType === "Sig") continue;
      if (a.hidden || a.password) doc.leave("hiddenText"); else rows.push([doc.add(a.alternativeText || a.fieldName || "-"), doc.add(value)]);
    } else if (a.subtype === "FreeText") { const s = (a.textContent?.join("\n") || a.contentsObj?.str || "").trim(); if (s) rows.push([doc.add(s), -1]); }
    else if (a.subtype === "FileAttachment") doc.leave("files");
    else if (a.contentsObj?.str?.trim() && a.subtype !== "Link") doc.leave("comments");
  }
  doc.group(rows);
}

// ---------------------------------------------------------------- writing
async function write({ pages, groups, cells }) {
  const text = pages.map(([from, to], n) => (pages.length > 1 ? `--- ${n + 1} / ${pages.length} ---\n` : "") +
    groups.slice(from, to).map((rows) => rows.map((r) => r.map((i) => (i < 0 ? "" : cells[i].replace(/\s*\n\s*/g, " "))).join("\t").trimEnd()).join("\n")).join("\n\n")).join("\n\n");
  return new TextEncoder().encode((/[^\x00-\x7f]/.test(text) ? "\ufeff" : "") + text + "\n");   // the mark at the start tells older programs that it is UTF-8
}

DM.pdf = { read, write };
})();
