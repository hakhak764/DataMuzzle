// SPDX-License-Identifier: MIT
// PDF files, read with Mozilla's PDF.js (vendor/pdfjs). A PDF places letters on a page and knows no lines or tables, so both are
// rebuilt from where the words stand. Written: a plain text file. Pictures, notes, attachments and file properties are not copied,
// and named in the notes.
"use strict";
(() => {
const DM = globalThis.DataMuzzle;
const { Refused } = DM.office;
const MAX_PAGES = 500, UNKNOWN = /[\ue000-\uf8ff\ufffd\0-\x08\x0e-\x1f\x80-\x9f]{2}/, ARABIC = /[\p{Script=Arabic}\p{M}]/u, LETTERS = /\p{L}/gu, NO_LETTER = /[\ue000-\uf8ff\ufffd\0-\x08\x0e-\x1f\x80-\x9f]/g;

async function read(bytes, doc, author) {
  const lib = DM.pdfjs, raw = new TextDecoder("latin1").decode(bytes), pictured = /\/Subtype\s*\/Image/.test(raw);   // before PDF.js takes the bytes
  const saves = raw.split("%%EOF").length - 1 - (/\/Linearized\s/.test(raw.slice(0, 2048)) ? 1 : 0);   // a PDF that was changed can keep every earlier state
  const task = lib.getDocument({ data: bytes, verbosity: 0, stopAtErrors: true, disableFontFace: true, useSystemFonts: false, useWasm: false, useWorkerFetch: false, isOffscreenCanvasSupported: false, isImageDecoderSupported: false, maxImageSize: 1, enableXfa: false });
  try {
    const pdf = await task.promise, { info, metadata } = await pdf.getMetadata();
    if (pdf.numPages > MAX_PAGES) throw new Refused("large");
    author(doc, ...[info?.Author, info?.Title, info?.Subject, info?.Keywords, ...Object.values(info?.Custom ?? {}), ...[...(metadata ?? [])].filter(([k]) => /^(?:dc:(?:creator|contributor|title|subject|description)|pdf:keywords)$/i.test(k)).flatMap(([, v]) => v)].filter((v) => typeof v === "string" && !/^D:\d/.test(v)));
    if (await pdf.getAttachments()) doc.leave("files");
    if (await pdf.hasJSActions()) doc.leave("macros");
    if (saves > 1) doc.leave("deleted");
    if (info?.IsXFAPresent || (await pdf.getOutline())?.length) doc.leave("other", null, "other");   // a second form inside the PDF; bookmarks
    if (pictured) doc.leave("pictures");
    doc.pages = []; doc.tables = [];
    let letters = 0, unknown = 0;
    for (let n = 1; n <= pdf.numPages; n++) {
      const page = await pdf.getPage(n), from = doc.groups.length, view = page.getViewport({ scale: 1 });
      const { items } = await page.getTextContent();
      if (items.some((i) => ARABIC.test(i.str))) mend(items, await page.getOperatorList(), lib.OPS);
      if (!items.some((i) => i.str.trim())) doc.leave("pages", String(n));
      layout([...items.map((i) => placed(i, lib.Util.transform(view.transform, i.transform))), ...typed(await page.getAnnotations(), view, doc)], doc);
      if (n === 1 && info?.IsXFAPresent && /please wait|patienter/i.test(doc.cells.join(" "))) throw new Refused("format");   // a form of another kind inside the PDF
      const text = doc.cells.slice(doc.first ?? 0).join("");
      if (UNKNOWN.test(text)) doc.leave("letters", String(n));
      letters += (text.match(LETTERS) ?? []).length; unknown += (text.match(NO_LETTER) ?? []).length;
      doc.first = doc.cells.length;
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
  for (let n = 0; n < words.length; n++) {
    const i = words[n], cut = i.level && !i.field && twoIn(i.str), first = cut ? i.str.slice(0, cut).trimEnd() : "", wide = i.w / i.str.length;
    if (cut) words.splice(n, 1, { ...i, str: first, w: wide * first.length }, { ...i, str: i.str.slice(cut).trimStart(), x: i.x + wide * cut, w: wide * (i.str.length - cut) });
  }
  const lines = [];
  for (const i of words.filter((x) => x.level).sort((p, q) => p.y - q.y || p.x - q.x)) {
    const last = lines.at(-1);
    last && i.y - last.y <= 0.45 * Math.max(i.h, last.h) ? (last.items.push(i), last.h = Math.max(last.h, i.h)) : lines.push({ y: i.y, h: i.h, items: [i] });
  }
  const rtl = mostlyArabic(words.map((i) => i.str).join(""));   // the direction of the page: one line can hold more French than Arabic
  for (const l of lines) { l.rtl = rtl && ARABIC.test(l.items.map((i) => i.str).join("")); l.parts = parts(l); }
  centred(lines);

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
/** In a row where one cell takes two lines and the others are centred beside it, the lines lie closer than text can and never above each other. They are one row. */
function centred(lines) {
  for (let n = 0; n < lines.length; n++) {
    const band = [lines[n]];
    while (lines[n + 1] && lines[n + 1].y - band.at(-1).y < 0.9 * Math.min(lines[n + 1].h, band.at(-1).h) && !lines[n + 1].parts.some((p) => band.at(-1).parts.some((q) => over(p, q)))) band.push(lines[++n]);
    if (band.length < 2) continue;
    const all = band.flatMap((l) => l.parts), columns = merge([], all), rtl = band.some((l) => l.rtl), h = band[0].h;
    const row = { y: band[0].y, h, rtl, items: band.flatMap((l) => l.items), parts: columns.map((c) => { const own = all.filter((p) => over(c, p)); return { ...c, h, rtl, items: own.flatMap((p) => p.items), str: own.map((p) => p.str).join(" ") }; }), rows: true };
    n -= band.length - 1; lines.splice(n, band.length, row);
  }
}
/** "1,825.482 08005422058791589062", "1 250 450,751 185 200,10": PDF.js reads two cells that come close as one word. Where does the second one start? */
const AMOUNT = (n) => `-?(?:\\d{1,3}(?:[ \u00a0\u202f]\\d{3})+|\\d{1,3}(?:[.,]\\d{3})+|\\d+)[.,]\\d{${n}}`, TWO = [2, 3].map((n) => new RegExp(`^(${AMOUNT(n)}\\s*)(?:${AMOUNT(n)}\\s*)+$`)), NUMBER_AFTER = new RegExp(`^(${AMOUNT("2,3")}\\s+)\\d{8,}`);
const twoIn = (s) => { if (!/\d[.,]\d/.test(s) || s.length > 80) return 0; const m = TWO.map((rx) => s.match(rx)).filter(Boolean); return (m.length === 1 ? m[0] : m.length ? null : s.match(NUMBER_AFTER))?.[1].length ?? 0; };
const AMOUNT_ENDS = /(?:^|\s)-?(?:\p{Nd}[\p{Nd} \u00a0\u202f]*|\p{Nd}{1,3}(?:[.,]\p{Nd}{3})+)[.,]\p{Nd}{2,3}$/u;
/** The words of a line, joined where they are close. An amount with its decimals is complete: a digit after it is the next column, however close. */
function parts({ h, rtl, items }) {
  const out = [];
  for (const i of items.sort((p, q) => p.x - q.x)) {
    const last = out.at(-1), before = last?.items.at(-1);
    const covers = before && i.w > h && before.w > h && i.x - before.x > h && i.x < last.x1 - 0.2 * h && before.str !== i.str;   // a cell too narrow for its text, with the next one drawn over its end
    if (covers) last.x1 = i.x;
    if (last && !covers && !i.field && !before.field && i.x - last.x1 <= h && !(/^\s*-?\p{Nd}/u.test(i.str) && i.x - last.x1 > -0.5 * h && AMOUNT_ENDS.test(last.items.at(-1).str))) { last.items.push(i); last.x1 = Math.max(last.x1, i.x + i.w); } else out.push({ x0: i.x, x1: i.x + i.w, items: [i] });
  }
  return out.map((p) => ({ ...p, h, rtl, str: joined(p.items, h, rtl) }));
}
function joined(items, h, page) {
  const text = items.map((i) => i.str).join(""), rtl = mostlyArabic(text) || (page && ARABIC.test(text)), list = rtl ? [...items].reverse() : items;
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
    if (out.length && (own < 0 || own === last)) { const p = out.at(-1); p.items.push(i); p.x1 = Math.max(p.x1, box.x1); } else { out.push({ ...box, h: part.h, rtl: part.rtl, items: [i] }); last = own; }
  }
  return out.map((p) => ({ ...p, str: joined(p.items, p.h, p.rtl) }));
}
const over = (a, b) => a.x0 < b.x1 && b.x0 < a.x1;
const merge = (columns, parts) => { const out = []; for (const p of [...columns, ...parts].map(({ x0, x1 }) => ({ x0, x1 })).sort((a, b) => a.x0 - b.x0)) { const last = out.at(-1); last && p.x0 < last.x1 ? last.x1 = Math.max(last.x1, p.x1) : out.push(p); } return out; };
/** Would this line leave the columns apart, with one part in each? Lines of one part each are ordinary text and go together too. */
function fit(columns, parts) {
  if (columns.length === 1) return parts.length === 1;
  const own = parts.map((p) => columns.flatMap((c, k) => (over(c, p) ? [k] : [])));
  return own.every((k) => k.length <= 1) && new Set(own.flat()).size === own.flat().length;
}

function emit(rows, columns, doc) {
  const say = (text) => (text ? doc.add(text) : -1);
  const label = (i, items) => { for (const { field } of items) if (field && i >= 0 && doc.labels.length < 20_000) for (const name of field) doc.labels.push([name.slice(0, 200), i]); return i; };
  const one = () => doc.group(rows.map((r) => [label(say(r.rows ? r.parts.map((p) => p.str).join(" ") : joined(r.items, r.h, r.rtl)), r.items)]));
  if (columns.length < 2) return one();
  const from = goesOn(doc, columns);
  if (!from && rows.length === 1 && !rows[0].parts.some((p, i, all) => i && (p.x0 - all[i - 1].x1 > 2 * p.h || p.items[0].field || all[i - 1].items[0].field))) return one();
  const cells = rows.map((r) => columns.map((c) => r.parts.filter((p) => over(c, p)).map((p) => p.str).join(" "))), turned = mostlyArabic(cells.flat().join(""));
  const texts = columns.map((_, c) => cells.map((r) => r[c]).filter(Boolean)), prose = (list) => list.length > 3 && list.reduce((n, s) => n + s.length, 0) / list.length > 24 && list.filter((s) => /\p{L}{2}.*\p{L}{2}/u.test(s)).length > list.length * 0.8;
  if (rows.length > 4 && texts.every(prose)) {   // two columns of text, not a table: one after the other
    for (const list of turned ? texts.reverse() : texts) doc.group(list.map((s) => [say(s)]));
    return;
  }
  const out = [], step = rows.slice(1).map((r, i) => r.y - rows[i].y).sort((a, b) => a - b)[rows.length >> 1] ?? 0;
  rows.forEach((r, i) => { if (i && r.y - rows[i - 1].y > 1.6 * step) out.push(Array(columns.length).fill(-1)); out.push(cells[i].map((s, c) => label(say(s), r.parts.filter((p) => over(columns[c], p)).flatMap((p) => p.items)))); });
  const way = (r) => (turned ? [...r].reverse() : r);
  if (from) {
    doc.heads[doc.groups.length] = from.table.rows.map((r) => way(from.at.flatMap((ks) => (ks.length ? ks.map((k) => r[k] ?? -1) : [-1]))));
    if (from.at.some((ks) => ks.length > 1)) doc.views[doc.groups.length] = out.map((r) => way(r.flatMap((i, c) => Array(Math.max(1, from.at[c].length)).fill(i))));   // a cell that reaches into two columns stands in both
  }
  remember(doc, columns, out.filter((r) => r.some((i) => i >= 0)), from);
  doc.group(out.map(way));
}
/** The end of the page, a sum or a line across the table cuts it in two. The titles stand above the first part only: which earlier table has the same columns? */
function goesOn(doc, columns) {
  let found = null;
  for (const table of doc.tables) {
    const shared = columns.map((c) => table.columns.map((o) => Math.min(o.x1, c.x1) - Math.max(o.x0, c.x0))), best = shared.map((w) => { const most = Math.max(...w); return most > 0 ? w.indexOf(most) : -1; });
    const at = shared.map((w, c) => w.flatMap((x, k) => (k === best[c] || (!best.includes(k) && x > 0.3 * (table.columns[k].x1 - table.columns[k].x0)) ? [k] : [])));   // a cell that reaches under a title that no other column has
    const size = new Set(best.filter((k) => k >= 0)).size;
    if (size > Math.max(1, table.columns.length / 2, found?.size ?? 0) && at.filter((ks) => !ks.length).length < 2) found = { table, at, size };
  }
  return found;
}
/** The first rows of the last few tables, the latest first: the table as it goes on, and this part of it, which may be the titles of a new one. */
function remember(doc, columns, rows, from) {
  const own = { columns, rows: rows.slice(0, 8) };
  if (from) {
    const { table, at } = from;
    own.rows = [...table.rows.map((r) => at.map((ks) => ks.map((k) => r[k] ?? -1).find((i) => i >= 0) ?? -1)).filter((r) => r.some((i) => i >= 0)).slice(0, 12), ...own.rows];
    for (const r of rows.slice(0, 3)) { const row = Array(table.columns.length).fill(-1); at.forEach((ks, c) => { if (r[c] >= 0) for (const k of ks) row[k] = r[c]; }); table.rows.push(row); }
    if (table.rows.length > 40) table.rows.splice(8, 3);
  }
  doc.tables = [own, ...(from ? [from.table] : []), ...doc.tables.filter((t) => t !== from?.table)].slice(0, 8);
}

/** What was typed into a form, or onto the page, as words that stand where the page shows them. field: what the form calls it, which can be the only label. */
function typed(list, view, doc) {
  const out = [];
  const put = (a, lines, field) => {
    const [x0, y0] = spot(view.transform, a.rect[0], a.rect[1]), [x1, y1] = spot(view.transform, a.rect[2], a.rect[3]), top = Math.min(y0, y1), tall = Math.abs(y1 - y0), wide = Math.abs(x1 - x0);
    const size = a.defaultAppearanceData?.fontSize, h = Math.max(4, Math.min(size > 0 ? size : 10, tall / lines.length || 10)), start = lines.length > 1 || a.multiLine ? top + h : top + tall / 2 + 0.35 * h;
    lines.forEach((str, n) => { if (str.trim()) out.push({ str, x: Math.min(x0, x1), y: start + n * 1.2 * h, w: Math.min(wide || 1, str.length * 0.6 * h), h, level: true, field }); });
  };
  for (const a of list) {
    const value = [a.fieldValue].flat().filter((v) => typeof v === "string" && v.trim()).join(", ");
    if (a.subtype === "Widget") {
      if (a.fieldType === "Sig" || a.options?.length > 1) doc.leave("other", null, "other");   // what a signature shows; what else could have been chosen
      if (a.checkBox || a.radioButton) { if (!a.hidden) put(a, [value && value !== "Off" && value === (a.checkBox ? a.exportValue : a.buttonValue) ? "☒" : "☐"], []); continue; }
      if (!value || a.fieldType === "Btn" || a.fieldType === "Sig") continue;
      if (a.hidden || a.password) doc.leave("hiddenText"); else put(a, value.split(/\r\n?|\n/), [a.alternativeText, a.fieldName].filter((s) => typeof s === "string" && s));
    } else if (a.subtype === "FreeText") { const lines = a.textContent?.length ? a.textContent : (a.contentsObj?.str ?? "").split(/\r\n?|\n/); if (lines.some((s) => s.trim())) put(a, lines); }
    else if (a.subtype === "FileAttachment") doc.leave("files");
    else if (a.subtype === "Link") { if (a.url || a.unsafeUrl) doc.leave("links"); }
    else { if (a.contentsObj?.str?.trim()) doc.leave("comments"); if (a.subtype === "Stamp") doc.leave("pictures"); }
  }
  return out;
}
const spot = ([a, b, c, d, e, f], x, y) => [a * x + c * y + e, b * x + d * y + f];

// ---------------------------------------------------------------- writing
async function write({ pages, groups, cells }) {
  const text = pages.map(([from, to], n) => (pages.length > 1 ? `--- ${n + 1} / ${pages.length} ---\n` : "") +
    groups.slice(from, to).map((rows) => rows.map((r) => r.map((i) => (i < 0 ? "" : cells[i].replace(/\s*\n\s*/g, " "))).join("\t").trimEnd()).join("\n")).join("\n\n")).join("\n\n");
  return new TextEncoder().encode((/[^\x00-\x7f]/.test(text) ? "\ufeff" : "") + text + "\n");   // the mark at the start tells older programs that it is UTF-8
}

DM.pdf = { read, write };
})();
