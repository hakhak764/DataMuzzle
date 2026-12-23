// SPDX-License-Identifier: MIT
// What is private in a spreadsheet, a Word file or a PDF. The reader (reader/) takes the file apart into cells; this file says what
// to hide in them. Pure functions: no page, no browser API.
//
// doc = { cells: ["Nom", "Trabelsi", ...], numbers: [index, ...], groups: [[[index, index, -1], ...], ...], views: {}, heads: {} }
// A group is a table (rows of cells, -1 where one is empty) or a run of paragraphs (rows of one cell). numbers: cells that hold a
// number and not text; amounts: those shown as an amount, 12 500 000 or 25 DT. views[n]: group n as the detector should see it: a title over two columns stands in both, hidden titles are
// there. heads[n]: the first rows of the table that group n may go on from, after a page or a line across it.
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
  if (type !== "DOB" && DAY.test(value)) return false;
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

// Titles that say nothing private. After "Nom et prénom" they are the next title, not a name.
const ORDINARY = /^(?:noms?|pr[ée]noms?|name|الاسم|اللقب|fonctions?|qualification|poste|emploi|grade|[ée]chelon|cat[ée]gorie|service|d[ée]partement|sexe|genre|matricule|situation(?: familiale| de famille)?|contrat|type|nature|statut|site|ville|agence|banque|montant|d[ée]bit|cr[ée]dit|solde|total|base|taux|quantit[ée]|prix(?: unitaire)?|salaire(?: de base| brut| net)?|brut|net(?: [àa] payer)?|jours?|heures?|p[ée]riode|mois|ann[ée]e|date|libell[ée]|d[ée]signation|rubrique|observations?|remarques?|signature|n[°o]|r[ée]f(?:[ée]rence)?|position|job(?: title)?|department|gender|sex|city|amount|salary|status|notes?|question(?: secr[èe]te)?|raison sociale|d[ée]nomination(?: sociale)?|clients?|adresse|repr[ée]sentant(?: l[ée]gal)?|(?:(?:salaire|montant|total|solde|mois de) )?(?:janv|f[ée]vr?|mars|avr|mai|juin|juil|ao[ûu]t|sept?|oct|nov|d[ée]c)(?:ier|r|il|let|embre|obre)?(?: \d{2,4})?|الوظيفة|الصفة|الجنس|الرتبة|القسم|المصلحة|المدينة|البنك|المبلغ|المدين|الدائن|الرصيد|المجموع|الراتب|الأجر|الأجر الخام|الأجر الصافي|الصافي|التاريخ|الشهر|السنة|البيان|الملاحظات|ملاحظات|الإمضاء|التوقيع|العدد|الرقم|ع\/ر)$/iu;
// Titles of French and Arabic office forms that the detector's own list does not know yet.
const FORMS = [
  ["DOB", /naissance|(?<!\p{L})n[ée]\(?e?\)? (?:le|en|[àa])|birth|(?<!\p{L})born(?!\p{L})|ولاد|مولود|مواليد|ميلاد/iu],
  ["PER", /^nom (?:et pr[ée]noms? )?(?:de naissance|de jeune fille|d['’ ]usage|d['’ ][ée]pouse|marital|patronymique)$/iu],
  ["SECRET", /^(?:code|cl[ée]) (?:d['’ ])?acc[èe]s(?!\p{L})|رمز (?:ال)?(?:عبور|دخول|ولوج)/iu],
  ["NATID", /^(?:n[°o]?|num[ée]ro) ?(?:d['’ ])?(?:assur[ée]|affiliation|immatriculation|matricule cnss)|^(?:عدد|رقم) (?:ال)?(?:انخراط|تسجيل|مضمون)/iu],
  ["ACCOUNT", /^(?:compte|ccp|n[°o]? ?compte) ?(?:ccp|postal|bancaire)|^الحساب (?:الجاري|البريدي|البنكي)/iu],
];
const memo = (fn) => { const seen = new Map(); return (s) => { let v = seen.get(s); if (v === undefined) { if (seen.size > 5000) seen.clear(); seen.set(s, v = fn(s)); } return v; }; };
const form = (s) => { const t = s.replace(/[\s:*]+/g, " ").trim(), own = FORMS.find(([, rx]) => rx.test(t)); return own && !/\p{Nd}{4}/u.test(t) && t.split(" ").length <= 7 ? (own[0] === "DOB" && /^nom/i.test(t) ? "PER" : own[0]) : null; };
/** What a title says its cells are, or null. */
const titleKind = memo((s) => { if (s.length > 60) return null; const k = DM.named.kindOf(s); return form(s) ?? (k && !k.maybe ? k.kind : DM.titleKind(s)); });   // "?": "Nom" can be the name of a product
const named = (s) => { const k = DM.named.kindOf(s)?.kind; return (NUMBERED.has(k) || k === "SECRET") && !/\p{Nd}{3}/u.test(s) && s.split(/\s+/).length < 6; };
const isTitle = memo((s) => s.length <= 60 && (DM.isTitle(s) || named(s) || ORDINARY.test(s.replace(/[\s:*.]+/g, " ").trim()) || form(s) !== null));
const DATE = /^(?=.{6,40}$)\s*(?:\p{Nd}{1,2}[/.\-]\p{Nd}{1,2}[/.\-]\p{Nd}{2,4}|\p{Nd}{4}[/.\-]\p{Nd}{1,2}[/.\-]\p{Nd}{1,2})(?!\p{Nd})/u;

/**
 * A second, plainer look at the same tables, for a title that stands in the middle of another table's rows: what is below a cell
 * that says "Mot de passe", up to the next title or empty line, and any number of the right shape after a cell that says "CIN".
 * On a form this also hides the label below "Mot de passe". A label too many is better than a password too few.
 */
function* underTitles(doc, rows, numbers) {
  const cells = doc.cells, width = widest(rows), kinds = new Map();
  const kindOf = (i) => { if (!kinds.has(i)) kinds.set(i, isTitle(cells[i]) ? titleKind(cells[i]) ?? "" : null); return kinds.get(i); };
  const ok = (kind, i) => (kind === "DOB" ? DATE.test(cells[i]) || (numbers.has(i) && /^\p{Nd}{4,5}$/u.test(cells[i])) : kind === "PER" ? fits(kind, cells[i]) && !/\p{Nd}/u.test(cells[i]) && cells[i].trim().split(/\s+/).length < 6
    : fits(kind, cells[i], numbers.has(i)) && (kind === "SECRET" || !/\p{L}{4}/u.test(cells[i])));   // a sentence with a number in it is not the number
  const isLabel = (r, c) => [rows[r - 1]?.[c], rows[r + 1]?.[c]].some((i) => i >= 0 && kindOf(i) !== null);   // other titles above or below: the values stand beside it
  for (const [r, row] of rows.entries()) {
    let kind = null, all = false;
    const pair = row.filter((i) => i >= 0).length === 2;
    for (const [c, i] of row.entries()) if (i >= 0) {
      const k = kindOf(i);
      if (k !== null) { kind = k; all = k === "SECRET" && (pair || isLabel(r, c)); }
      else if (kind === "SECRET" ? all || /[\p{Nd}!@#$%&*?]/u.test(cells[i]) : NUMBERED.has(kind) && ok(kind, i)) yield [kind, i];
    }
  }
  const people = new Set(rows.filter((row) => row.some((i) => i >= 0 && kindOf(i) && kindOf(i) !== "?")));   // rows of titles in which "Nom" is the name of a person
  for (let c = 0; c < width; c++) {
    let kind = null;
    for (const row of rows) {
      const i = row[c] ?? -1;
      if (i < 0) { if (!row.some((x) => x >= 0)) kind = null; continue; }
      const k = kindOf(i);
      if (k !== null) kind = NUMBERED.has(k) || k === "SECRET" || k === "PER" ? k : k === "?" && people.has(row) ? "PER" : null;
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
        const kind = last >= 0 && !titleKind(doc.cells[i]) && !isTitle(doc.cells[i]) ? titleKind(doc.cells[last]) : null;
        if (last >= 0) text += kind && fits(kind, doc.cells[i], numbers.has(i)) ? " : " : " ; ";   // "Nom | Trabelsi" on a form reads "Nom : Trabelsi"; "CNSS | 169.9" doesn't
        at[i] = text.length; text += doc.cells[i]; last = i;
      }
      text += row.length > 1 || /\p{Nd}\s*$/u.test(doc.cells[last] ?? "") ? " ;\n" : "\n";   // two amounts below each other are no phone number either
    }
    text += "\n";
  }
  return { text, at };
}

/** A title over all columns stands in the first one only; the title of a few columns stays in each of them. */
const spread = (rows) => rows.map((r) => { const own = r.filter((i) => i >= 0); return own.length > 1 && own.every((i) => i === own[0]) ? r.map((i, c) => (c === r.indexOf(own[0]) ? i : -1)) : r; });
const inOrder = (at) => [...at.keys()].filter((i) => at[i] >= 0).sort((a, b) => at[a] - at[b]);

/** What stands under the title of a column or beside a label: titled. found: what the detector saw. */
function* inGroups(doc, at, found) {
  const numbers = new Set(doc.numbers), names = found.filter((e) => e.type === "PER");
  const owner = inOrder(at), named = new Map();   // cell -> where a name starts in it
  let n = 0;
  for (const e of [...names].sort((a, b) => a.start - b.start)) {
    while (n + 1 < owner.length && at[owner[n + 1]] <= e.start) n++;
    if (owner.length && !named.has(owner[n])) named.set(owner[n], e.start - at[owner[n]]);
  }
  for (const [g, given] of doc.groups.entries()) {
    const view = doc.views?.[g] ? spread(doc.views[g]) : given, head = doc.heads?.[g];
    const group = head && !given[0].some((i) => i >= 0 && isTitle(doc.cells[i])) ? [...head, ...view] : view;
    const table = group.some((r) => r.length > 1), parts = table ? blocks(group) : [], own = new Set();   // own: the cells of tables that come with their titles
    if (parts.length > 1) for (const p of parts) if (p.length > 1 && p[0].some((i) => i >= 0 && isTitle(doc.cells[i]))) for (const r of p) for (const i of r) own.add(i);
    if (table) for (const [type, i] of underTitles(doc, group, numbers)) if (at[i] >= 0) yield { type, start: at[i], end: at[i] + doc.cells[i].length, value: doc.cells[i], sure: true, titled: true };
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
      for (const e of DM.reading.inTables(text, seen, table ? "\t" : undefined)) {   // where the cells are is known: a comma in an amount is no new column
        let lo = 0, hi = starts.length;
        while (lo < hi) { const m = (lo + hi) >> 1; if (starts[m] <= e.start) lo = m + 1; else hi = m; }
        for (let k = Math.max(0, lo - 1); k < ids.length && starts[k] < e.end; k++) {
          const cell = doc.cells[ids[k]], a = Math.max(0, e.start - starts[k]), b = Math.min(cell.length, e.end - starts[k]);
          if (a < b && at[ids[k]] >= 0 && !(rows === group && own.has(ids[k])) && fits(e.type, cell.slice(a, b), numbers.has(ids[k]))) yield { ...e, titled: true, start: at[ids[k]] + a, end: at[ids[k]] + b, value: cell.slice(a, b) };
        }
      }
    }
  }
}

/** "TRABELSI Mehdi" on one sheet and "Mehdi Trabelsi" on the next are one person: a cell with the words of a name found elsewhere. */
function* sameNames(doc, at, found) {
  const key = (s) => { const w = s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().match(/\p{L}+/gu) ?? []; return w.length > 1 && w.length < 7 ? w.sort().join(" ") : ""; };
  const names = new Set(found.filter((e) => e.type === "PER").map((e) => key(e.value)));
  names.delete("");
  if (names.size) for (const [i, cell] of doc.cells.entries()) if (at[i] >= 0 && cell.length <= 100) {
    const start = /^(?:[^:]*:)?\s*(?:(?:m|mr|mme|mlle|dr|me)\.?\s+)?/i.exec(cell)[0].length, value = cell.slice(start).trimEnd();
    if (names.has(key(value))) yield { type: "PER", start: at[i] + start, end: at[i] + start + value.length, value, sure: true };
  }
}

const DAY = /^\s*(?:0?[1-9]|[12]\d|3[01])[/.\-](?:0?[1-9]|1[0-2])[/.\-](?:(?:19|20)\d\d|\d\d)(?:\s+\d{1,2}(?::\d\d){0,2})?\s*$/, LIMIT = 30_000;
const DECIMAL = /^\s*-?(?:\p{Nd}{1,3}(?:[ \u00a0\u202f,]?\p{Nd}{3})*[.,]\p{Nd}{1,3}|\p{Nd}{3,}[.,]\p{Nd}+)\s*$/u;
/** What the detector takes for something else because it doesn't know that it reads a cell. */
function mistaken(e, cell, number, amount) {
  if (amount && !e.titled && NUMBERED.has(e.type)) return true;
  number = (number && cell.includes(".")) || DECIMAL.test(cell);
  if (e.type === "SECRET" && isTitle(cell) && /\S\s+\S/.test(cell)) return true;       // "N° assuré social" below "Mot de passe" on a form; one word alone might be the password
  if (e.type === "PER") return isTitle(cell);                                     // "الاسم واللقب" at the top of a column is the title for names
  if (e.type === "PHONE") return DAY.test(e.value) || number;     // 31/12/2026
  return number && (NUMBERED.has(e.type) || (e.type === "SECRET" && !e.titled));   // 1520.2496321 is a result, not a card
}

/**
 * { items, cells() }: items as in plan.scanLong; cells() gives the tags out and returns the cells that change, as [index, text].
 */
async function scan(doc, vault, allowed, settings, pause) {
  const { text, at } = flatten(doc), until = performance.now() + LIMIT;
  const tables = (_, seen) => { const list = [...inGroups(doc, at, seen)]; for (const e of sameNames(doc, at, [...seen, ...list])) list.push(e); return list; };
  const breathe = async () => { await pause(); if (performance.now() > until) throw Object.assign(new Error("slow"), { reason: "slow" }); };
  const found = await DM.plan.scanLong(text, vault, allowed, settings, breathe, undefined, undefined, tables);
  const order = inOrder(at), numbers = new Set(doc.numbers), amounts = new Set(doc.amounts);
  let n = 0, c = 0;
  for (const e of found.items) {
    while (c + 1 < order.length && at[order[c + 1]] <= e.start) c++;
    if (!mistaken(e, doc.cells[order[c]], numbers.has(order[c]), amounts.has(order[c]))) found.items[n++] = e;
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
