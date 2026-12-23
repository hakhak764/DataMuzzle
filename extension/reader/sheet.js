// SPDX-License-Identifier: MIT
// Excel workbooks (.xlsx, .xlsm). Read: what the person sees in the visible cells. Written: a new workbook with these cells and nothing else.
// What is hidden in the original (sheets, rows, columns, values under merged cells) and what stands around the cells (comments,
// headers, pictures, macros, file properties) is not copied, and named in the notes.
"use strict";
(() => {
const DM = globalThis.DataMuzzle;
const { Refused, pack, wrapper, escape, XML, all, kids, kid, attr, yes } = DM.office;
const MAX_CELLS = 250_000, MAX_GRID = 1_500_000;

// ---------------------------------------------------------------- numbers as they are shown
/** 1.20045678901235E+19 -> 12004567890123500000 */
function plainNumber(v) {
  const m = /^(-?)(\d+)(?:\.(\d+))?(?:[eE]([+\-]?\d{1,3}))?$/.exec(v.trim());
  if (!m) return v;
  const [, sign, int, part = "", power = "0"] = m;
  if (!Number(power)) return part ? String(Number(v)) : sign + int;
  const digits = int + part, point = int.length + Number(power);
  if (point <= 0) return `${sign}0.${"0".repeat(-point)}${digits}`;
  return sign + (point >= digits.length ? digits.padEnd(point, "0") : `${digits.slice(0, point)}.${digits.slice(point)}`).replace(/^0+(?=\d)/, "");
}
const DATES = new Set([14, 15, 16, 17, 22, 27, 28, 29, 30, 31, 34, 35, 36, 50, 51, 52, 53, 54, 55, 56, 57, 58]), TIMES = new Set([18, 19, 20, 21, 32, 33, 45, 46, 47]);
/** What a number format does: { hidden, date, time, pattern }. pattern: 0" "00" "00 as a list of placeholders and marks between them. */
function formatOf(id, code) {
  if (code === undefined) return { date: DATES.has(id), time: TIMES.has(id) };
  const parts = code.split(";");
  if (parts.length > 2 && parts.slice(0, 3).every((p) => !p.trim())) return { hidden: true };   // ;;; shows an empty cell
  const list = [];
  let normal = false;
  for (const m of parts[0].matchAll(/"([^"]*)"|\\(.)|\[[^\]]*\]|[_*].|([0#?])|([\s\S])/g)) {
    if (m[3]) list.push({ digit: m[3] });
    else if (m[4] !== undefined && /[^\s\-/()+|]/.test(m[4])) { normal = true; list.push({ letter: m[4] }); }
    else if (m[1] ?? m[2] ?? m[4]) list.push({ mark: m[1] ?? m[2] ?? m[4] });
  }
  const letters = list.map((x) => x.letter ?? "").join(""), date = /[dy]/i.test(letters) || /^[^hs]*m[^hs]*$/i.test(letters), time = /[hs]/i.test(letters) || /\[[hms]+\]/i.test(code);
  if (/^general$/i.test(letters)) return {};
  const places = list.filter((x) => x.digit);
  return { date: date && !/[0#]/.test(parts[0].replace(/"[^"]*"|\\.|\[[^\]]*\]/g, "").replace(/[.,]0+/g, "")), time, pattern: !normal && places.length > 1 && places[0].digit === "0" ? list : null };
}
/** 8452196 in a cell with the format 00000000 shows 08452196; 612345678 with 0#" "##" "##" "##" "## shows 06 12 34 56 78. */
function inPattern(digits, pattern) {
  let out = "", at = digits.length;
  const first = pattern.findIndex((x) => x.digit);
  for (let i = pattern.length - 1; i >= 0; i--) {
    const { digit, mark } = pattern[i];
    if (digit) { out = (at > 0 ? digits[--at] : digit === "0" ? "0" : "") + out; if (i === first) { out = digits.slice(0, at) + out; at = 0; } }
    else if (at > 0 || pattern.slice(0, i).some((x) => x.digit === "0") || i < first) out = mark + out;
  }
  return out.trim();
}
const two = (n) => String(n).padStart(2, "0");
/** A day number as Excel counts them, as 15/03/1985. */
function shownDate(serial, first) {
  const ms = Math.round((serial + (first === 1904 ? 1462 : serial < 60 ? 1 : 0)) * 86400000), d = new Date(Date.UTC(1899, 11, 30) + ms);
  if (Number.isNaN(d.getTime())) return null;
  const day = `${two(d.getUTCDate())}/${two(d.getUTCMonth() + 1)}/${d.getUTCFullYear()}`, clock = `${two(d.getUTCHours())}:${two(d.getUTCMinutes())}`;
  return serial < 1 ? clock : serial % 1 ? `${day} ${clock}` : day;
}

// ---------------------------------------------------------------- reading
const textOf = (node) => kids(node).filter((k) => k.localName === "t" || k.localName === "r").map((k) => (k.localName === "t" ? k.textContent : kids(k, "t").map((t) => t.textContent).join(""))).join("");   // not rPh, the reading aid of Japanese text
const column = (letters) => [...letters].reduce((n, c) => n * 26 + c.charCodeAt(0) - 64, 0);
const place = (ref) => { const m = /^\$?([A-Z]{1,3})\$?(\d{1,7})$/i.exec(ref ?? ""); return m ? [Number(m[2]), column(m[1].toUpperCase())] : null; };

async function styles(zip, part) {
  const root = await zip.xml(part), codes = new Map(kids(kid(root, "numFmts"), "numFmt").map((f) => [Number(attr(f, "numFmtId")), attr(f, "formatCode") ?? ""]));
  return kids(kid(root, "cellXfs"), "xf").map((x) => { const id = Number(attr(x, "numFmtId") ?? 0); return formatOf(id, codes.get(id)); });
}

async function read(zip, main, book, doc) {
  const links = await zip.links(main), first = yes(attr(kid(book, "workbookPr"), "date1904")) ? 1904 : 1900;
  const part = (type) => [...links.values()].find((l) => l.type === type)?.part;
  const strings = part("sharedStrings") ? kids(await zip.xml(part("sharedStrings")), "si").map(textOf) : [], formats = part("styles") ? await styles(zip, part("styles")) : [];
  if (part("vbaProject")) doc.leave("macros");
  if (zip.names(/pivotcache\/.*records/).length) doc.leave("pivot");
  doc.sheets = [];
  let total = 0;
  for (const s of kids(kid(book, "sheets"), "sheet")) {
    const name = attr(s, "name") ?? "", link = links.get(attr(s, "id"));
    if (!link?.part) throw new Refused("damaged");
    if (/hidden/i.test(attr(s, "state") ?? "")) { doc.leave("hiddenSheets", name); continue; }
    if (link.type !== "worksheet") { doc.leave("pictures"); continue; }   // a sheet that is one chart
    const root = await zip.xml(link.part);
    const sheet = { name: doc.add(name), cells: [], rtl: all(root, "sheetView").some((v) => yes(attr(v, "rightToLeft"))) };
    doc.group([[sheet.name]]);
    around(root, await zip.links(link.part), doc);

    const none = new Set(), merges = [], seen = new Set();
    for (const c of kids(kid(root, "cols"), "col")) if (yes(attr(c, "hidden")) || attr(c, "width") === "0")
      for (let n = Number(attr(c, "min")), to = Math.min(16384, Number(attr(c, "max"))); n <= to; n++) none.add(n);
    for (const m of kids(kid(root, "mergeCells"), "mergeCell")) { const [a, b] = (attr(m, "ref") ?? "").split(":").map(place); if (a && b) merges.push([...a, ...b]); }
    merges.sort((a, b) => a[0] - b[0]);
    let r = 0, open = [], next = 0;
    for (const row of kids(kid(root, "sheetData"), "row")) {
      const above = r, away = yes(attr(row, "hidden")) || attr(row, "ht") === "0";
      r = Number(attr(row, "r") ?? r + 1);
      while (merges[next]?.[0] <= r) open.push(merges[next++]);
      open = open.filter((m) => m[2] >= r);
      if (!(r > above) || open.length > 5000) throw new Refused("damaged");
      const merged = (c) => open.some(([r0, c0, , c1]) => c >= c0 && c <= c1 && !(r === r0 && c === c0));
      let c = 0;
      for (const cell of kids(row, "c")) {
        const ref = place(attr(cell, "r"));
        if (ref && ref[0] !== r) throw new Refused("damaged");
        c = ref?.[1] ?? c + 1;
        if (++total > MAX_CELLS) throw new Refused("large");
        const got = value(cell, strings, formats, first, doc);
        if (!got || !got.text.trim()) continue;
        if (away) { doc.leave("hiddenCells", null, `r${sheet.name}:${r}`); continue; }
        if (none.has(c)) { doc.leave("hiddenCells", null, `c${sheet.name}:${c}`); continue; }
        if (got.hidden || merged(c)) { doc.leave("hiddenCells", null, `x${sheet.name}:${r}:${c}`); continue; }
        if (seen.size === seen.add(r * 16385 + c).size) throw new Refused("damaged");   // one place, two values
        sheet.cells.push({ r, c, i: doc.add(got.text, got.kind === "number"), ...got });
      }
    }
    doc.sheets.push(sheet);
    doc.group(grid(sheet.cells));
  }
  if (!doc.sheets.some((s) => s.cells.length)) throw new Refused("empty");
}

function value(cell, strings, formats, first, doc) {
  const type = attr(cell, "t") ?? "n", v = kid(cell, "v")?.textContent, format = formats[Number(attr(cell, "s") ?? 0)] ?? {}, hidden = !!format.hidden;
  const formula = kid(cell, "f");
  if (formula) doc.leave("formulas");
  if (type === "inlineStr") return { kind: "text", text: textOf(kid(cell, "is")), hidden };
  if (v === undefined || v === "") return formula?.textContent ? { kind: "text", text: `=${formula.textContent}`, hidden } : null;   // written by a program that did not calculate it
  if (type === "s") { if (!/^\d+$/.test(v) || !(v in strings)) throw new Refused("damaged"); return { kind: "text", text: strings[v], hidden }; }
  if (type === "b") return { kind: "text", text: v === "1" ? "TRUE" : "FALSE", hidden };
  if (type !== "n") return { kind: "text", text: v, hidden };                // str, d (a date written out), e (an error)
  const number = plainNumber(v);
  if (!/^-?\d+(?:\.\d+)?$/.test(number)) return { kind: "text", text: number, hidden };
  if (format.date) {
    const text = shownDate(Number(number), first);
    if (text) return Number(number) < 1 ? { kind: "text", text, hidden } : { kind: "date", text, serial: Number(number) + (first === 1904 ? 1462 : 0), hidden };
  }
  if (format.time) { const minutes = Math.round(Number(number) * 1440); return { kind: "text", text: `${Math.floor(minutes / 60)}:${two(Math.abs(minutes % 60))}`, hidden }; }
  if (format.pattern && /^\d+$/.test(number)) return { kind: "text", text: inPattern(number, format.pattern), hidden };
  return { kind: "number", text: number, hidden };
}

/** What stands around the cells. */
function around(root, links, doc) {
  const kinds = new Set([...links.values()].map((l) => l.type));
  if (kinds.has("comments") || kinds.has("threadedComment")) doc.leave("comments");
  if (kinds.has("drawing") || kid(root, "picture")) doc.leave("pictures");
  if (kinds.has("oleObject") || kinds.has("package")) doc.leave("files");
  if (kid(root, "headerFooter")?.textContent.trim()) doc.leave("headers");
}

/** The cells as rows of the same length. A gap of any size becomes one empty row or column. */
function grid(cells) {
  const line = (numbers) => { const at = new Map(); let n = -1, last = null; for (const x of [...new Set(numbers)].sort((a, b) => a - b)) { n += last !== null && x > last + 1 ? 2 : 1; at.set(x, n); last = x; } return [at, n + 1]; };
  const [rows, height] = line(cells.map((x) => x.r)), [columns, width] = line(cells.map((x) => x.c));
  if (height * width > MAX_GRID) throw new Refused("large");
  const out = Array.from({ length: height }, () => Array(width).fill(-1));
  for (const x of cells) out[rows.get(x.r)][columns.get(x.c)] = x.i;
  return out;
}

// ---------------------------------------------------------------- writing
const letters = (n) => { let s = ""; for (; n > 0; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + ((n - 1) % 26)) + s; return s; };
/** A name Excel takes for a sheet: no []:*?/\, at most 31 characters, none twice. */
function sheetName(name, used) {
  const clean = name.replace(/[[\]:*?/\\]/g, " ").replace(/^['\s]+|['\s]+$/g, "").slice(0, 31) || "Sheet";
  let out = clean;
  for (let n = 2; used.has(out.toLowerCase()); n++) out = `${clean.slice(0, 27)} (${n})`;
  used.add(out.toLowerCase());
  return out;
}
async function write(doc) {
  const main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main", rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships", used = new Set(), { cells, changed } = doc;
  const sheets = doc.sheets.map((s) => {
    const rows = new Map();
    for (const x of s.cells) rows.has(x.r) ? rows.get(x.r).push(x) : rows.set(x.r, [x]);
    const cell = (x) => {
      const at = `<c r="${letters(x.c)}${x.r}"`;
      if (x.kind === "text" || changed.has(x.i)) return `${at} t="inlineStr"><is><t xml:space="preserve">${escape(cells[x.i])}</t></is></c>`;
      return x.kind === "date" ? `${at} s="${x.serial % 1 ? 2 : 1}"><v>${x.serial}</v></c>` : `${at}><v>${cells[x.i]}</v></c>`;
    };
    return `${XML}<worksheet xmlns="${main}"><sheetViews><sheetView workbookViewId="0"${s.rtl ? ' rightToLeft="1"' : ""}/></sheetViews><sheetData>` +
      [...rows].sort((a, b) => a[0] - b[0]).map(([r, list]) => `<row r="${r}">${list.sort((a, b) => a.c - b.c).map(cell).join("")}</row>`).join("") + "</sheetData></worksheet>";
  });
  const list = doc.sheets.map((s, n) => `<sheet name="${escape(sheetName(cells[s.name], used))}" sheetId="${n + 1}" r:id="rId${n + 1}"/>`).join("");
  const xf = (id) => `<xf numFmtId="${id}" fontId="0" fillId="0" borderId="0" xfId="0"${id ? ' applyNumberFormat="1"' : ""}/>`;
  return pack([
    ...wrapper("xl/workbook.xml", "spreadsheetml.sheet.main", [["xl/styles.xml", "spreadsheetml.styles"], ...sheets.map((_, n) => [`xl/worksheets/sheet${n + 1}.xml`, "spreadsheetml.worksheet"])]),
    ["xl/workbook.xml", `${XML}<workbook xmlns="${main}" xmlns:r="${rel}"><bookViews><workbookView/></bookViews><sheets>${list}</sheets></workbook>`],
    ["xl/_rels/workbook.xml.rels", `${XML}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${sheets.map((_, n) => `<Relationship Id="rId${n + 1}" Type="${rel}/worksheet" Target="worksheets/sheet${n + 1}.xml"/>`).join("")}<Relationship Id="rId${sheets.length + 1}" Type="${rel}/styles" Target="styles.xml"/></Relationships>`],
    ["xl/styles.xml", `${XML}<styleSheet xmlns="${main}"><fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>` +
      `<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="3">${xf(0)}${xf(14)}${xf(22)}</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>`],
    ...sheets.map((xml, n) => [`xl/worksheets/sheet${n + 1}.xml`, xml]),
  ]);
}

DM.sheet = { read, write, plainNumber, formatOf, inPattern, shownDate, sheetName };
})();
