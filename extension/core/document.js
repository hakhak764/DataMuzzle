// SPDX-License-Identifier: MIT
// What is private in a spreadsheet, a Word file or a PDF. The reader (reader/) takes the file apart into cells; this file says what
// to hide in them. Pure functions: no page, no browser API.
//
// doc = { cells: ["Nom", "Trabelsi", ...], numbers: [index, ...], groups: [[[index, index, -1], ...], ...] }
// A group is a table (rows of cells, -1 where one is empty) or a run of paragraphs (rows of one cell). numbers: cells that hold a
// number and not text.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const digits = (v) => (v.match(/\p{Nd}/gu) ?? []).length;
const AMOUNTS = /(?<![\p{Nd}.,])\p{Nd}{1,3}(?:[ \u00a0\u202f']?\p{Nd}{3})*[.,\u066b]\p{Nd}{1,3}(?![\p{Nd}.,])/gu;   // 1850.5, 1 520,250
const ARABIC = /\p{Script=Arabic}/u;
const NUMBERED = new Set(["NATID", "ACCOUNT", "CARD", "PASSPORT", "TAXID", "PHONE", "DOB"]);

/**
 * The title of a column, or the label beside a cell, says what the cell is: "CNSS". On a payslip "CNSS" also stands beside an
 * amount and above other labels. An amount and a word without digits are no identity number, and accounts are of no use without them.
 */
function fits(type, value, number) {
  if (type === "PER" || type === "LOC") return /\p{L}/u.test(value) && !isTitle(value);
  if (!NUMBERED.has(type)) return true;
  if (type === "CARD") return digits(value) >= 3;                       // the three digits on the back
  if (number) return /^\p{Nd}{6,}$/u.test(value);                        // 8452196: a CIN whose first zero Excel has dropped
  return digits(type === "PHONE" ? value : value.replace(AMOUNTS, "")) >= 4;
}

const widest = (rows) => rows.reduce((n, r) => Math.max(n, r.length), 0);
/** Rows and columns without an empty line through them: tables that stand side by side or below each other come apart. */
function blocks(rows, out = []) {
  const filled = (r) => r.some((i) => i >= 0);
  const cut = (full, take) => { for (let a = 0; a < full.length; a++) if (full[a]) { let b = a; while (full[b]) b++; take(a, b); a = b; } };
  const lines = rows.map(filled);
  if (lines.includes(false)) { cut(lines, (a, b) => blocks(rows.slice(a, b), out)); return out; }
  const width = widest(rows), columns = Array.from({ length: width }, (_, c) => rows.some((r) => r[c] >= 0));
  if (columns.includes(false)) { cut(columns, (a, b) => blocks(rows.map((r) => r.slice(a, b)), out)); return out; }
  if (rows.length) out.push(rows);
  return out;
}

const titleKind = (s) => (s.length <= 60 ? DM.titleKind(s) : null);
const isTitle = (s) => s.length <= 60 && DM.isTitle(s);
const DATE = /^\s*(?:\p{Nd}{1,2}[/.\-]\p{Nd}{1,2}[/.\-]\p{Nd}{2,4}|\p{Nd}{4}[/.\-]\p{Nd}{1,2}[/.\-]\p{Nd}{1,2})\s*$/u;

/**
 * A second, plainer look at the same tables, for a title that stands in the middle of another table's rows: what is below a cell
 * that says "Mot de passe", up to the next title or empty line, and any number of the right shape after a cell that says "CIN".
 * On a form this also hides the label below "Mot de passe". A label too many is better than a password too few.
 */
function* underTitles(doc, rows, numbers) {
  const cells = doc.cells, width = widest(rows), kinds = new Map();
  const kindOf = (i) => { if (!kinds.has(i)) kinds.set(i, isTitle(cells[i]) ? titleKind(cells[i]) ?? "" : null); return kinds.get(i); };
  const ok = (kind, i) => (kind === "DOB" ? DATE.test(cells[i]) : fits(kind, cells[i], numbers.has(i)) && (kind === "SECRET" || !/\p{L}{4}/u.test(cells[i])));   // a sentence with a number in it is not the number
  for (const row of rows) {
    let kind = null;
    for (const i of row) if (i >= 0) { const k = kindOf(i); if (k !== null) kind = k; else if (NUMBERED.has(kind) && ok(kind, i)) yield [kind, i]; }
  }
  for (let c = 0; c < width; c++) {
    let kind = null;
    for (const row of rows) {
      const i = row[c] ?? -1;
      if (i < 0) { if (!row.some((x) => x >= 0)) kind = null; continue; }
      const k = kindOf(i);
      if (k !== null) kind = NUMBERED.has(k) || k === "SECRET" ? k : null;
      else if (kind && ok(kind, i)) yield [kind, i];
    }
  }
}

/** All cells as one text, for the detector: { text, at: where each cell starts }. Cells are kept apart so that two amounts never read as one phone number. */
function flatten(doc) {
  let text = "";
  const at = new Int32Array(doc.cells.length).fill(-1), numbers = new Set(doc.numbers);
  for (const rows of doc.groups) {
    for (const row of rows) {
      let last = -1;
      for (const i of row) if (i >= 0) {
        const kind = last >= 0 && !titleKind(doc.cells[i]) ? titleKind(doc.cells[last]) : null;
        if (last >= 0) text += kind && fits(kind, doc.cells[i], numbers.has(i)) ? " : " : " ; ";   // "Nom | Trabelsi" on a form reads "Nom : Trabelsi"; "CNSS | 169.9" doesn't
        at[i] = text.length; text += doc.cells[i]; last = i;
      }
      text += row.length > 1 ? " ;\n" : "\n";
    }
    text += "\n";
  }
  return { text, at };
}

const inOrder = (at) => [...at.keys()].filter((i) => at[i] >= 0).sort((a, b) => at[a] - at[b]);

/** What stands under the title of a column or beside a label. names: where the detector saw names. */
function* inGroups(doc, at, found) {
  const numbers = new Set(doc.numbers), names = found.filter((e) => e.type === "PER");
  const owner = inOrder(at), named = new Map();   // cell -> where a name starts in it
  let n = 0;
  for (const e of [...names].sort((a, b) => a.start - b.start)) {
    while (n + 1 < owner.length && at[owner[n + 1]] <= e.start) n++;
    if (owner.length && !named.has(owner[n])) named.set(owner[n], e.start - at[owner[n]]);
  }
  for (const group of doc.groups) {
    const table = group.some((r) => r.length > 1), parts = table ? blocks(group) : [], own = new Set();   // own: the cells of tables that come with their titles
    if (parts.length > 1) for (const p of parts) if (p.length > 1 && p[0].some((i) => i >= 0 && isTitle(doc.cells[i]))) for (const r of p) for (const i of r) own.add(i);
    if (table) for (const [type, i] of underTitles(doc, group, numbers)) yield { type, start: at[i], end: at[i] + doc.cells[i].length, value: doc.cells[i], sure: true };
    // In a PDF or a sheet that was not turned round, the label of an Arabic value may stand on its other side.
    const arabic = table && ARABIC.test(group.flat().map((i) => (i < 0 ? "" : doc.cells[i])).join(" ").slice(0, 5000));
    for (const rows of [group, ...(parts.length > 1 ? parts : []), ...(arabic ? [group.map((r) => [...r].reverse())] : [])]) {
      let text = "";
      const starts = [], ids = [], seen = [];
      for (const row of rows) {
        row.forEach((i, c) => {
          if (c) text += "\t";
          if (i < 0) return;
          starts.push(text.length); ids.push(i);
          if (named.has(i)) seen.push({ type: "PER", start: text.length + named.get(i), end: text.length + named.get(i) + 1 });
          text += table ? doc.cells[i].replace(/[\t\r\n"]/g, " ") : doc.cells[i];
        });
        text += "\n";
      }
      for (const e of DM.reading.inTables(text, seen)) {
        let lo = 0, hi = starts.length;
        while (lo < hi) { const m = (lo + hi) >> 1; if (starts[m] <= e.start) lo = m + 1; else hi = m; }
        for (let k = Math.max(0, lo - 1); k < ids.length && starts[k] < e.end; k++) {
          const cell = doc.cells[ids[k]], a = Math.max(0, e.start - starts[k]), b = Math.min(cell.length, e.end - starts[k]);
          if (a < b && !(rows === group && own.has(ids[k])) && fits(e.type, cell.slice(a, b), numbers.has(ids[k]))) yield { ...e, start: at[ids[k]] + a, end: at[ids[k]] + b, value: cell.slice(a, b) };
        }
      }
    }
  }
}

/**
 * { items, cells() }: items as in plan.scanLong; cells() gives the tags out and returns the cells that change, as [index, text].
 */
async function scan(doc, vault, allowed, settings, pause) {
  const { text, at } = flatten(doc);
  const found = await DM.plan.scanLong(text, vault, allowed, settings, pause, undefined, undefined, (_, seen) => [...inGroups(doc, at, seen)]);
  const order = inOrder(at);
  let n = 0, c = 0;
  for (const e of found.items) {   // "الاسم واللقب" at the top of a column looks like a name, and is the title for names
    while (c + 1 < order.length && at[order[c + 1]] <= e.start) c++;
    if (!(e.type === "PER" && isTitle(doc.cells[order[c]]))) found.items[n++] = e;
  }
  found.items.length = n;
  const cells = () => {
    const edits = found.edits(), out = [];
    let e = 0;
    for (const i of order) {
      const start = at[i], end = start + doc.cells[i].length, mine = [];
      while (e < edits.length && edits[e].end <= start) e++;
      for (let k = e; k < edits.length && edits[k].start < end; k++) mine.push({ start: Math.max(edits[k].start, start) - start, end: Math.min(edits[k].end, end) - start, to: edits[k].to });
      if (mine.length) out.push([i, DM.plan.apply(doc.cells[i], mine)]);
    }
    return out;
  };
  return { items: found.items, cells };
}

DM.document = { scan, flatten, blocks, fits };
})();
