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
      const list = items.some((i) => i.str.trim()) ? await page.getOperatorList() : null;
      if (!list) doc.leave("pages", String(n));
      if (items.some((i) => ARABIC.test(i.str))) mend(items, list, lib.OPS);
      const words = items.map((i) => placed(i, lib.Util.transform(view.transform, i.transform)));
      layout([...(list ? apart(words, signs(list, lib, view.transform, (name) => (page.commonObjs.has(name) ? page.commonObjs.get(name) : null))) : words), ...typed(await page.getAnnotations(), view, doc)], doc);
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

// ---------------------------------------------------------------- words
/**
 * PDF.js joins what stands closer than about half a letter's height, so two cells of a narrow table come out as one word: "9412783 Coupeur".
 * The list of what is drawn says where every sign stands: { s, x0, x1, y, moved }. moved: the pen was put
 * there on purpose, it didn't just go on; 2: for a new piece of text (BT), as programs do for each cell.
 */
function signs({ fnArray, argsArray }, { OPS, Util }, base, font) {
  const out = [], kept = [];
  let s = { ctm: base, tm: [1, 0, 0, 1, 0, 0], x: 0, y: 0, lx: 0, ly: 0, size: 1, unit: 0.001, tc: 0, tw: 0, tz: 1, lead: 0, rise: 0 }, moved = 2, note = 0;
  const go = (x, y) => { s.x = s.lx += x; s.y = s.ly += y; moved ||= 1; };
  fnArray.forEach((fn, k) => {
    const a = argsArray[k];
    switch (fn) {
      case OPS.save: kept.push({ ...s }); break;
      case OPS.restore: case OPS.paintFormXObjectEnd: s = kept.pop() ?? s; break;
      case OPS.transform: s.ctm = Util.transform(s.ctm, a); break;
      case OPS.paintFormXObjectBegin: kept.push({ ...s }); if (a[0]) s.ctm = Util.transform(s.ctm, a[0]); break;
      case OPS.beginAnnotation: note++; break;                          // read apart from the page, see typed()
      case OPS.endAnnotation: note--; break;
      case OPS.beginText: s.tm = [1, 0, 0, 1, 0, 0]; s.x = s.y = s.lx = s.ly = 0; moved = 2; break;
      case OPS.setTextMatrix: s.tm = a.length === 1 ? a[0] : a; s.x = s.y = s.lx = s.ly = 0; moved ||= 1; break;
      case OPS.moveText: go(a[0], a[1]); break;
      case OPS.setLeadingMoveText: s.lead = a[1]; go(a[0], a[1]); break;
      case OPS.nextLine: go(0, s.lead); break;
      case OPS.setLeading: s.lead = -a[0]; break;
      case OPS.setCharSpacing: s.tc = a[0]; break;
      case OPS.setWordSpacing: s.tw = a[0]; break;
      case OPS.setHScale: s.tz = a[0] / 100; break;
      case OPS.setTextRise: s.rise = a[0]; break;
      case OPS.setFont: s.size = a[1]; s.unit = font(a[0])?.fontMatrix?.[0] || 0.001; break;
      case OPS.showText: {
        if (note || !Array.isArray(a[0])) break;
        const [ta, tb, tc, td, te, tf] = Util.transform(s.ctm, s.tm), at = (x) => [ta * x + tc * (s.y + s.rise) + te, tb * x + td * (s.y + s.rise) + tf];
        for (const g of a[0]) {
          if (typeof g === "number") { s.x -= g * s.size * s.tz / 1000; if (g < -100) moved ||= 1; continue; }
          if (typeof g?.unicode !== "string") continue;
          const w = g.width * s.unit * s.size * s.tz, [x0, y] = at(s.x), [x1] = at(s.x + w);
          out.push({ s: plain(g.unicode), h: Math.abs(s.size) * Math.hypot(tc, td), x0: Math.min(x0, x1), x1: Math.max(x0, x1), y, moved });
          s.x += w + (s.tc + (g.isSpace ? s.tw : 0)) * s.tz; moved = 0;
          if (g.isSpace) out.at(-1).x1 = at(s.x)[0];
        }
      }
    }
  });
  return out;
}
const plain = (s) => s.normalize("NFKC").replace(/[\s\p{Cf}]/gu, ""), sorted = (s) => [...s].sort().join("");
/**
 * What lies between two signs beside each other. room: more than between two letters; cell: the pen was moved here and no space leads up to it
 * (Word draws one after each cell, too). A program that starts a piece of text for each cell may leave no room at all.
 */
const between = (last, g, space) => {
  if (space) return { room: true, cell: !!g.moved && g.x0 - space.x1 > (g.moved === 2 ? 0.12 : 0.3) * g.h };
  const gap = g.x0 - last.x1, own = g.moved === 2 && !ARABIC.test(g.s) && Math.abs(gap) > 0.012 * g.h, room = own || gap > 0.1 * g.h;
  return { room, cell: room && !!(g.moved || (last.moved && ARABIC.test(g.s))) };
};
/**
 * The words of PDF.js cut where the page leaves room between two signs. free: a cell can start here, see above; cell: so one does. Where the two
 * lists don't agree, the word stays as it is.
 */
function apart(words, list) {
  const at = new Map();
  let line = [], spaces = 0, cells = 0, small = 0;
  const close = () => {
    let last = null, space = null;
    line.sort((p, q) => p.x0 - q.x0 || p.x1 - q.x1);
    for (const g of line) {
      if (!g.s) { space = g; spaces++; continue; }
      Object.assign(g, last ? between(last, g, space) : { room: true, cell: false });
      if (g.cell && g.x0 - last.x1 < g.h) { cells++; if (/^\p{Ll}/u.test(g.s)) small++; }
      last = g; space = null;
    }
    line = [];
  };
  list.forEach((g, n) => { g.n = n; });
  for (const g of [...list].sort((p, q) => p.y - q.y)) {
    if (line.length && g.y - line[0].y > 0.2 * g.h) close();
    line.push(g); at.set(Math.round(g.y), line);
  }
  close();
  const out = words.flatMap((word, run) => {
    const i = { ...word, rx: word.x, rw: word.w };
    if (!i.level || !i.str.trim() || twoIn(i.str)) return [i];
    const y = Math.round(i.y), str = plain(i.str), near = [...new Set([at.get(y - 1), at.get(y), at.get(y + 1)])].flatMap((l) => (l ? l.slice(from(l, i.x - i.h), from(l, i.x + i.w + i.h)) : [])).filter((g) => g.s && Math.abs(g.y - i.y) < 0.2 * i.h);
    const pieces = [], add = (g, room, cell) => { if (!pieces.length || room) pieces.push({ x: g.x0, x1: g.x1, s: g.s, cell }); else { const p = pieces.at(-1); p.s += g.s; p.x1 = Math.max(p.x1, g.x1); } };
    /** From here on, in the order they were drawn: are these the signs of this word? */
    const reads = (g) => { let got = "", n = g.n; while (got.length < str.length && n < list.length) got += list[n++].s; return got === str ? list.slice(g.n, n) : null; };
    const own = ARABIC.test(str) ? null : near.filter((g) => Math.abs(g.x0 - i.x) < 0.1 * i.h && str.startsWith(g.s)).map(reads).find(Boolean);
    let last = null, space = null;
    if (own) for (const g of own) {
      if (!g.s) { space = g; continue; }
      const { room, cell } = last ? between(last, g, space) : g;
      add(g, room, cell); last = g; space = null;
    } else for (const g of near) {
      const x = (g.x0 + g.x1) / 2;
      if (x < i.x - 0.05 * i.h || x > i.x + i.w + 0.05 * i.h || (last && last.s === g.s && Math.abs(last.x0 - g.x0) < 0.1 * i.h)) continue;   // the same sign drawn twice, to look bold
      add(g, g.room, g.cell); last = g;
    }
    pieces.forEach((p, n) => { if ([-2, -1, 0].some((k) => [0, 1, 2].every((j) => pieces[n + k + j]?.s.length === 1))) p.cell = false; });   // F A C T U R E
    if (pieces.length === 1) return [{ ...i, run, free: pieces[0].cell }];
    const whole = pieces.reduce((all, p) => { const q = all.at(-1); if (q && !p.cell) { q.s += p.s; q.x1 = p.x1; } else all.push({ ...p }); return all; }, []);
    for (const some of whole.length > 1 ? [pieces, whole] : [pieces]) for (const order of ARABIC.test(str) ? [[...some].reverse(), some] : [some]) {
      const cut = order.length && slices(i.str, order);
      if (cut) return order.map((p, n) => ({ ...i, str: cut[n], x: p.x, w: p.x1 - p.x, run, free: p.cell }));
    }
    return [i];
  });
  if (spaces * 4 >= cells || (spaces * 20 >= cells && small * 5 <= cells)) for (const i of out) i.cell = i.free;   // some programs draw no spaces, or few: then room between two words says nothing
  return out;
}
/** The first sign of a line that stands at x or after it. */
function from(line, x) { let a = 0, b = line.length; while (a < b) { const m = (a + b) >> 1; if (line[m].x0 < x) a = m + 1; else b = m; } return a; }
/** The text cut into as many pieces as there are, each with the signs of its own piece; null when they don't agree. */
function slices(str, pieces) {
  const out = [];
  let at = 0;
  for (const p of pieces) {
    const want = plain(p.s).length;
    let to = at, got = "";
    while (to < str.length && plain(got).length < want) got += str[to++];
    while (to < str.length && !plain(str[to])) to++;
    if (sorted(plain(got)) !== sorted(p.s)) return null;
    out.push(str.slice(at, to)); at = to;
  }
  return at === str.length ? out : null;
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
    if (last && columns.length > 1) { const cut = l.parts.flatMap((p) => split(p, columns)); if (fit(columns, cut)) l.parts = cut; }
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
  for (const i of items.sort((p, q) => (p.rx ?? p.x) - (q.rx ?? q.x) || p.x - q.x)) {   // rx, rw: of the whole word that this is a piece of
    const last = out.at(-1), before = last?.items.at(-1);
    const same = before && i.run !== undefined && i.run === before.run, covers = before && !same && (i.rw ?? i.w) > h && (before.rw ?? before.w) > h && i.x - (before.rx ?? before.x) > h && i.x < last.x1 - 0.2 * h && before.str !== i.str;   // a cell too narrow for its text, with the next one drawn over its end
    if (covers || (last && i.cell && i.x > last.x0 && i.x < last.x1)) last.x1 = i.x;
    if (last && !covers && !i.field && !before.field && i.x - last.x1 <= h && !i.cell && !(!same && /^\s*-?\p{Nd}/u.test(i.str) && i.x - last.x1 > -0.5 * h && AMOUNT_ENDS.test(last.items.at(-1).str))) { last.items.push(i); last.x1 = Math.max(last.x1, i.x + i.w); } else out.push({ x0: i.x, x1: i.x + i.w, items: [i] });
  }
  return out.map((p) => ({ ...p, h, rtl, str: joined(p.items, h, rtl) }));
}
function joined(items, h, page) {
  const text = items.map((i) => i.str).join(""), rtl = mostlyArabic(text) || (page && ARABIC.test(text)), list = rtl ? [...items].reverse() : items;
  let out = "";
  list.forEach((i, n) => {
    const p = list[n - 1], gap = p ? (rtl ? p.x - (i.x + i.w) : i.x - (p.x + p.w)) : 0;
    out += ((gap > 0.15 * h || gap < -0.5 * h) && !(p && p.run !== undefined && p.run === i.run && !i.cell) && !/\s$/.test(out) && !/^\s/.test(i.str) ? " " : "") + i.str;
  });
  return out.trim();
}
/** A long word can come so close to the next column that both read as one part. The lines above know better. */
function split(part, columns) {
  const glued = (i, n) => n && i.run !== undefined && i.run === part.items[n - 1].run && !i.free;
  const starts = (i, n) => n && !glued(i, n) && i.x - part.items[n - 1].x - part.items[n - 1].w > 0.03 * part.h && columns.some((c) => Math.abs(c.x0 - i.x) < 0.1 * part.h);   // exactly where the cells above start
  if (columns.filter((c) => over(c, part)).length < 2 && !part.items.some(starts)) return [part];
  const out = [];
  let last = null;
  for (const [n, i] of part.items.entries()) {
    const box = { x0: i.x, x1: i.x + i.w }, own = columns.findIndex((c) => over(c, box));
    if (out.length && (glued(i, n) || ((own < 0 || own === last) && !starts(i, n)))) { const p = out.at(-1); p.items.push(i); p.x1 = Math.max(p.x1, box.x1); } else { out.push({ ...box, h: part.h, rtl: part.rtl, items: [i] }); last = own; }
  }
  return out.map((p) => ({ ...p, str: joined(p.items, p.h, p.rtl) }));
}
const over = (a, b) => a.x0 < b.x1 - 0.01 && b.x0 < a.x1 - 0.01;
const merge = (columns, parts) => { const out = []; for (const p of [...columns, ...parts].map(({ x0, x1 }) => ({ x0, x1 })).sort((a, b) => a.x0 - b.x0)) { const last = out.at(-1); last && p.x0 < last.x1 - 0.01 ? last.x1 = Math.max(last.x1, p.x1) : out.push(p); } return out; };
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
  columns = paired(rows, columns);
  const from = goesOn(doc, columns);
  if (!from && rows.length === 1 && !rows[0].parts.some((p, i, all) => i && (p.x0 - all[i - 1].x1 > 2 * p.h || p.items[0].cell || p.items[0].field || all[i - 1].items[0].field))) return one();
  const cells = rows.map((r) => columns.map((c) => r.parts.filter((p) => over(c, p)).map((p) => p.str).join(" "))), turned = mostlyArabic(cells.flat().join(""));
  const texts = columns.map((_, c) => cells.map((r) => r[c]).filter(Boolean)), prose = (list) => list.length > 3 && list.reduce((n, s) => n + s.length, 0) / list.length > 24 && list.filter((s) => /\p{L}{2}.*\p{L}{2}/u.test(s)).length > list.length * 0.8;
  if (rows.length > 4 && texts.every(prose)) {   // two columns of text, not a table: one after the other
    for (const list of turned ? texts.reverse() : texts) doc.group(list.map((s) => [say(s)]));
    return;
  }
  const out = [], step = rows.slice(1).map((r, i) => r.y - rows[i].y).sort((a, b) => a - b)[(rows.length - 1) >> 1] ?? 0;
  rows.forEach((r, i) => { if (i && r.y - rows[i - 1].y > 1.6 * step) out.push(Array(columns.length).fill(-1)); out.push(cells[i].map((s, c) => label(say(s), r.parts.filter((p) => over(columns[c], p)).flatMap((p) => p.items)))); });
  const way = (r) => (turned ? [...r].reverse() : r);
  if (from) {
    doc.heads[doc.groups.length] = from.table.rows.map((r) => way(from.at.flatMap((ks) => (ks.length ? ks.map((k) => r[k] ?? -1) : [-1]))));
    if (from.at.some((ks) => ks.length > 1)) doc.views[doc.groups.length] = out.map((r) => way(r.flatMap((i, c) => Array(Math.max(1, from.at[c].length)).fill(i))));   // a cell that reaches into two columns stands in both
  }
  remember(doc, columns, out.filter((r) => r.some((i) => i >= 0)), from);
  doc.group(out.map(way));
}
/**
 * A number stands at the right of its cell and the title at the left, so in a wide column neither is above the other. Two columns beside each
 * other, one with a title and nothing below, the other with values and no title, are one.
 */
function paired(rows, columns) {
  const has = columns.map((c) => rows.map((r) => r.parts.filter((p) => over(c, p)))), top = has.map((l) => l.findIndex((p) => p.length)), end = has.map((l) => l.findLastIndex((p) => p.length));
  const under = (t, v) => top[t] < top[v] && end[t] < top[v] && end[t] < 3, taken = new Set(), out = columns.map((c) => ({ ...c }));
  for (let v = 0; v < columns.length; v++) {
    const left = v > 0 && !taken.has(v - 1) && under(v - 1, v), right = v + 1 < columns.length && under(v + 1, v);
    if (!left && !right) continue;
    const parts = has[v].flat(), spread = (k) => Math.max(...parts.map((p) => p[k])) - Math.min(...parts.map((p) => p[k]));
    const t = left && (!right || (parts.length > 1 ? spread("x1") <= spread("x0") : /\p{Nd}/u.test(parts[0].str))) ? v - 1 : v + 1;
    out[t] = { x0: Math.min(columns[t].x0, columns[v].x0), x1: Math.max(columns[t].x1, columns[v].x1) }; out[v] = null; taken.add(t);
  }
  return out.filter(Boolean);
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
