// SPDX-License-Identifier: MIT
// Tables (CSV, TSV, Markdown): the label of a value stands at the top of its column, not next to it, so the detector does not see
// that "tournesol" under "Mot de passe" is a password. This is a port of gateway/rules/tables.py, function by function
// and with the same names; read the reasons there. The patterns are not ported by hand: table-rules.js is generated from the
// Python file. extension-tools/py2js.py stops the build when that file changes, and tests/test_extension_parity.py compares both.
"use strict";
(() => {
const DM = globalThis.DataMuzzle;
const R = DM.tableRules, { split } = DM.py;
const FIRST_LINES = 5, MAX_WORK = 3_000_000;

// ---------------------------------------------------------------- the few Python behaviours used here
const at = (rx) => (rx.at ??= new RegExp(rx.source, "duy"));                        // the pattern, at one place only
const search = (rx, s) => { rx.lastIndex = 0; return rx.test(s); };
const matchAt = (rx, s, i = 0) => { const y = at(rx); y.lastIndex = i; return y.exec(s); };
const full = (rx, s) => { const y = at(rx); y.lastIndex = 0; return y.test(s); };   // for patterns generated with fullmatch: they end in $
const sub = (rx, to, s) => { rx.lastIndex = 0; return s.replace(rx, to); };
const spanOf = (m, g) => m.indices.groups?.[g] ?? m.indices[g.slice(1)];
const isSpace = (c) => search(R.SPACE, c);
const DIGIT = /[\p{Nd}\u00b2\u00b3\u00b9\u1369-\u1371\u19da\u2070\u2074-\u2079\u2080-\u2089\u2460-\u2468\u2474-\u247c\u2488-\u2490\u24ea\u24f5-\u24fd\u24ff\u2776-\u277e\u2780-\u2788\u278a-\u2792]/u;
const DIGITS = new RegExp(DIGIT.source, "gu"), LETTER = /\p{L}/u, ALNUM = /[\p{L}\p{N}]/u;
const strip = (s, chars) => { let a = 0, b = s.length; while (a < b && chars.includes(s[a])) a++; while (a < b && chars.includes(s[b - 1])) b--; return s.slice(a, b); };
const lstrip = (s, chars) => { let a = 0; while (a < s.length && chars.includes(s[a])) a++; return s.slice(a); };
const rstrip = (s, chars) => { let b = s.length; while (b && chars.includes(s[b - 1])) b--; return s.slice(0, b); };
const trim = (s) => s.slice(..._trim(s, 0, s.length));
const words = (s) => split(s);
const times = (s, c) => s.split(c).length - 1;
const range = (n) => Array.from({ length: n }, (_, i) => i);
/** Keeps the last answers, and forgets them all when there are many. */
const cached = (fn) => { const seen = new Map(); return (s) => { let v = seen.get(s); if (v === undefined) { if (seen.size > 10000) seen.clear(); seen.set(s, v = fn(s)); } return v; }; };

// ---------------------------------------------------------------- titles
const _plain = cached((title) => {
  title = [...title.normalize("NFKC")].map((c) => R._FOLD.get(c) ?? c).join("");
  return trim(sub(R.NOT_WORD, " ", sub(R.CAMEL, " ", title))).toLowerCase();
});
const _bare = (title) => {
  title = sub(R.MD_LINK, "$1", strip(sub(R.HTML_TAG, " ", title), "*_`~ "));
  return "([".includes(title[0] ?? "") ? strip(title, "()[]") : sub(R.BRACKETS, " ", title);
};
const _kind = cached((title) => {
  if (full(R._FIGURES, title)) return null;
  for (const [kind, rx] of R._TITLES) if (search(rx, title)) return kind;
  return search(R._MAYBE_NAME, title) && !search(R._NOT_A_PERSON, title) ? "?" : null;
});
const named = (kind) => ({ LONGID: "COMPANYID", LICENCE: "NATID" })[kind] ?? kind;
const _score = (kinds) => kinds.reduce((t, k) => t + (k ? 2 - (k === "?") : 0), 0);

// ---------------------------------------------------------------- lines and cells
/** A row: { start, end, cells: [[a, b], ...], afterBlank }. quotes: a quoted cell may hold the delimiter and line ends. */
function _rows(text, start, delimiter, quotes = true) {
  const d = delimiter === "|" ? "\\|" : delimiter;
  const quoted = new RegExp(` *"(?=(?<q>[^"]*(?:""[^"]*)*))\\k<q>" *(?=[${d}\\r\\n]|$)`, "duy"), plain = new RegExp(`[^${d}\\r\\n]*`, "duy");
  const out = [];
  let begin = start, cells = [], afterBlank = false, i = start;
  for (;;) {
    quoted.lastIndex = plain.lastIndex = i;
    const q = quotes ? quoted.exec(text) : null, m = q ?? plain.exec(text);
    let [a, b] = _trim(text, ...(q ? q.indices.groups.q : m.indices[0]));
    if (!quotes && b - a > 1 && text[a] === '"' && text[b - 1] === '"') { a++; b--; }
    cells.push([a, b]);
    i = m.index + m[0].length;
    if (i < text.length && text[i] === delimiter) { i++; continue; }
    out.push({ start: begin, cells, afterBlank, end: i });
    const gap = matchAt(R.LINE_ENDS, text, i)[0];
    if (i + gap.length >= text.length) return out;
    begin = i += gap.length; cells = []; afterBlank = !["\n", "\r", "\r\n"].includes(gap);
  }
}
function _trim(text, a, b) {
  while (a < b && isSpace(text[a])) a++;
  while (a < b && isSpace(text[b - 1])) b--;
  return [a, b];
}
function* lines(text, from = 0) { R._LINE.lastIndex = 0; for (const m of text.slice(from).matchAll(R._LINE)) yield [m.index + from, m[0]]; }
const lineEnd = (text, i) => { const m = matchAt(R._LINE, text, i); return m ? i + m[0].length : i; };
const isSeparator = (text, row) => full(R._SEPARATOR, text.slice(row.start, row.end));

/**
 * The cells of every column whose title names personal data or a secret: [[type, start, end], ...]. found: what the detector saw.
 * message = true is for a text that goes to an AI, where the Python file is for documents (each place is marked "message:"):
 * a table may stand below any greeting, its columns may be lined up with spaces, and tags are in it from the check before.
 */
function tableSpans(text, found, message = false, delimiters = null) {   // delimiters: given by core/document.js, which has cells and not text
  if (!delimiters) text = text.replace(/[┃┆║،؛；，｜]/g, (c) => R._SAME.get(c));
  if (message) text = text.replace(/(?<!\p{L})ال(?=موبايل)/gu, "  ");   // message: usual in Egypt; the same length, so every place stays right
  const start = text[0] === "\ufeff" ? 1 : 0, first = new Set(), marked = new Set();
  let n = 0;
  for (const [i, line] of lines(text, start)) {
    if (++n <= FIRST_LINES) first.add(i);
    if (search(R._ANY, _plain(line)) || (message && ADDED.some(([, , rx]) => rx.test(_plain(line))))) marked.add(i);
  }
  if (!marked.size) return [];
  const names = found.filter((e) => e[0] === "PER").map((e) => e[1]).sort((a, b) => a - b);
  const spans = [..._oneColumn(start ? " " + text.slice(1) : text, message), ...(message ? [] : _labels(text))];   // message: core/named.js reads values beside their name
  const read = (text, delimiter, rows) => {
    const [tables, pairs] = _tables(text, rows, delimiter, first, marked, message);
    for (const p of pairs) spans.push(p);
    for (const table of tables) for (const p of _columns(text, table, names, message)) spans.push(p);
  };
  if (message && !delimiters && /[^\s.!?:,;][ \xa0]{2,}\S/.test(text)) {   // message: columns lined up with spaces; a tab in the place of the first one keeps every position
    const tabbed = text.replace(/(?<=[^\s.!?:,;])[ \xa0]{2,}(?=\S)/g, (m) => "\t" + m.slice(1));
    read(tabbed, "\t", _rows(tabbed, start, "\t", false));
  }
  for (const delimiter of delimiters ?? "\t;│|,") {
    if (!text.includes(delimiter)) continue;
    const read_ = message && delimiter === "," ? text.replace(R._LINE, pointed) : text, readings = [_rows(read_, start, delimiter)];
    if (readings[0].some((row) => row.end > row.start && lineEnd(read_, row.start) < row.end)) readings.push(_rows(read_, start, delimiter, false));
    for (const rows of readings) read(read_, delimiter, rows);
  }
  return spans.map(([kind, a, b]) => [named(kind), a, b]);
}

// message: titles the Python file doesn't know: [kind, the whole title, somewhere in a line]
const ADDED = Object.entries({
  NATID: String.raw`(?:matricules?|matr|(?:employee|emp|staff|worker|payroll|personnel|member(?:ship)?|patient|student|insured|badge) ?(?:ids?|n(?:o|um|umber|r)?|code)|n(?:um[eé]ro)? (?:d |de )?(?:salari[eé]e?|employ[eé]e?|assur[eé]e?|adh[eé]rent|allocataire|dossier)|titre de sejour|(?:ال)?رقم (?:ال)?(?:وظيفي|تاجير|ملف|انخراط))`,
  DOB: String.raw`(?:dates? (?:de )?(?:naiss?(?:ance)?)|(?:dates?|jour) (?:et lieux? )?de naissance|naiss(?:ance)?|ddn|d d n|n[ée]e?(?: e)? le|birth ?(?:day|date)|date (?:and place )?of birth|born(?: on)?|dob|(?:تاريخ )?(?:ال)?(?:ميلاد|ولاده)|تاريخ ومكان (?:ال)?(?:ميلاد|ولاده))`,
  PER: String.raw`(?:(?:(?:noms?|names?|liste)(?: et pr[eé]noms?)?(?: (?:du|de la|des|de l|of|d))? ?)?(?:salari[eé]e?s?|employ[eé]e?s?|employees?|collaborat(?:eur|rice)s?|assur[eé]e?s?|patiente?s?|intervenante?s?|stagiaires?|apprentie?s?|locataires?|chauffeurs?|conducteurs?|[eé]l[eè]ves?|[eé]tudiante?s?|allocataires?|ayants? droit)|noms?(?: et| ou)? pr[eé]noms?|pr[eé]noms?(?: et| ou)? noms?|noms? (?:de naissance|d usage|marital|de jeune fille|patronymique|d epouse?)|(?:first|last|full|family|given|maiden|birth|married) names?|surnames?|الموظف|المريض|الطالب|التلميذ)`,
  "?": String.raw`(?:personnes?|identit[eé]s?|responsables?|managers?|g[eé]rante?s?|membres?|members?|participante?s?|participants?|attendees?|candidate?s?|vendeu(?:r|se)s?|technicien(?:ne)?s?|enseignante?s?|livreurs?|formateurs?|consultante?s?|agents?|students?|teachers?|drivers?|workers?|players?|tenants?|adh[eé]rente?s?|interlocuteurs?|signataires?|المسؤول|المشارك|المستخدم)`,
}).map(([kind, words]) => [kind, new RegExp(`^${words}$`, "u"), new RegExp(`(?<![\\p{L}\\p{N}_])${words}(?![\\p{L}\\p{N}_])`, "u")]);
const added = (title) => ADDED.find(([, whole]) => whole.test(title))?.[0] ?? null;
// message: a column called "Nom" names people when the one beside it is about their pay or their work
const ABOUT_THEM = /(?<![\p{L}\p{N}_])(?:net|brut|gross|salaires?|salary|wages?|pay|paie|paye|primes?|bonus|heures?|hours?|cong[eé]s?|absences?|cp|rtt|acomptes?|cotisations?|montants?|amount|virements?|poste|fonction|emploi|job|position|grade|âge|sexe|gender|embauche|hired?|contrat|cdd|cdi|moyenne|الراتب|الاجر|المبلغ|الصافي|الوظيفه|العمر)(?![\p{L}\p{N}_])/u;
const AMOUNT = /^[-+(]?\p{Nd}{1,3}(?:(?:[ \u00a0\u202f]?\p{Nd}{3})*[.,]\p{Nd}{1,3}|(?:\.\p{Nd}{3})+,\p{Nd}{1,3}|(?:,\p{Nd}{3})+\.\p{Nd}{1,3})\)?(?: ?(?:€|%|\p{L}{1,3}))?$/u;   // message: "Sécurité sociale  3 400,00" is what was paid, not a number of insurance
/** message: "1 640,12" holds no two cells. The same line with points, unless its commas stand between cells. */
const pointed = (line) => (/\p{Nd}[ \u00a0\u202f]\p{Nd}{3},\p{Nd}{2}(?!\p{Nd})/u.test(line) || !/(?<!\p{Nd}),|,(?!\p{Nd}{1,3}(?!\p{Nd}))/u.test(line) ? line.replace(/(?<=\p{Nd}),(?=\p{Nd}{1,3}(?!\p{Nd}))/gu, ".") : line);   // dinars have three decimals

const _isShort = (value, most) => words(value).length <= most || (value.length <= 40 && 2 * times2(value) >= value.length - times(value, " "));
const times2 = (value) => (value.match(DIGITS) ?? []).length;

function _labels(text) {
  const spans = [];
  for (const pattern of [R._LABEL, R._JSON_LABEL]) {
    pattern.lastIndex = 0;
    for (const m of text.matchAll(pattern)) {
      const { g1: label, g2: value } = m.groups;
      if (!search(R._ANY, _plain(label)) || !_sureCell(label) || !_isShort(value, 2) || full(R._TYPES, value) || _likeATitle(value) || search(R._CODE, value)) continue;
      const kind = _kind(_plain(_bare(label)));
      if (_isValue(kind, value) && (pattern === R._JSON_LABEL || trim(label).includes(" ") || kind !== "SECRET")) spans.push([kind, ...spanOf(m, "g2")]);
    }
  }
  return spans;
}

const NO_TITLE = /_[A-Z]{3}\d+\]|\p{Nd}{3}|=\s*$/u;   // message: "PIN: 4821" and "password: [SECRET_KQT1]" have their value beside them, not below, and "API_KEY=" has none
function _oneColumn(text, message) {
  const spans = [];
  let kind = null, rows = 0, n = -1;
  for (const [i, line] of lines(text)) {
    n++;
    const from = spanOf(matchAt(R._BULLET, line), "g1")[0], [a, b] = _trim(text, i + from, i + line.length);
    if (a === b) continue;
    const some = words(text.slice(a, Math.min(b, a + 300)));
    if (kind === null || !rows) {
      const plain = _plain(_bare(text.slice(a, Math.min(b, a + 200))));
      const certain = !search(R.SEPARATED, rstrip(text.slice(a, b), ' ;,|│\t"')) && (text[a] !== "#" || matchAt(R.HEADING_LIST, text.slice(a, a + 400)) !== null) && full(R._CERTAIN, plain) && !(message && (from > 0 || NO_TITLE.test(line) || _isCodeLine(line)));
      if (kind && some.length === 1 && !certain && !full(R._NOT_BESIDE, text.slice(a, b)) && !_kind(plain)) rows = 1;
      else {
        kind = certain && n < FIRST_LINES ? _kind(plain) : null;
        if (n >= FIRST_LINES) return spans;
        continue;
      }
    }
    if (some.length > 6) return spans;   // a text
    if (some.length <= 3 && _isValue(kind, text.slice(a, b), message)) spans.push([kind, a, b]);
  }
  return spans;
}

// ---------------------------------------------------------------- which rows belong to which titles
/** message: a line with a title such as "Password", and as many cells in the line below: a table, wherever it stands. */
function _isTop(text, rows, n) {
  const row = rows[n], below = rows.slice(n + 1, n + 4).find((r) => r.cells.some(([a, b]) => a < b));
  return row.cells.length > 1 && below?.cells.length === row.cells.length && row.cells.some(([a, b]) => _sureCell(strip(text.slice(a, Math.min(b, a + 200)), "*_`~ ")) === 2);
}
function _tables(text, rows, delimiter, first, marked, message) {
  const tables = [], pairs = [];
  let table = null, missed = 0, work = 0, under = new Set(), empty = false, linesBefore = 0;
  for (let n = 0; n < rows.length; n++) {
    let row = rows[n];
    if (delimiter === "|" && text.startsWith("||", row.start))   // Jira: ||login||password||
      row = rows[n] = { ...row, cells: [row.cells[0], ...row.cells.slice(1, -1).filter((c) => c[0] < c[1]), row.cells.at(-1)] };
    const width = row.cells.length, filled = row.cells.filter(([a, b]) => a < b);
    if (delimiter === "|" && isSeparator(text, row)) { linesBefore++; continue; }
    if (!filled.length) { empty = true; continue; }
    const above = linesBefore, afterBlank = row.afterBlank || empty;
    linesBefore = 0; empty = false;
    if (afterBlank) under = new Set();
    let loose = false, other = false;
    if (delimiter === "," && width > 1) {
      const line = sub(R.QUOTED, "", text.slice(row.start, row.end)), others = Math.max(times(line, "\t"), times(line, ";")), commas = Math.max(1, times(line, ","));
      other = "|│".includes(lstrip(line, " >")[0] ?? "x") || others > commas;
      loose = other || others === commas || row.cells.slice(1).some(([a, b]) => a < b && text[a - 1] === " ");
    }
    other ||= delimiter !== "|" && lstrip(text.slice(row.start, row.start + 20), " >")[0] === "|";
    const after = rows[n + 1] ?? null, ruled = delimiter === "|" && width > 1 && after !== null && isSeparator(text, after), inFirst = first.has(row.start) || (message && marked.has(row.start) && _isTop(text, rows, n));
    let kinds = null, sure = 0;
    if (width > 1 && !other && (marked.has(row.start) || lineEnd(text, row.start) < row.end)) {
      [kinds, sure] = _titles(text, rows, n, delimiter, under.has(width), ruled, inFirst, message);
      const framed = ruled || above > 0 || inFirst || (table !== null && table.ruled);
      if ((delimiter === "|" && !framed && sure < 2) || (delimiter === "," && !inFirst && (loose || !sure))) { kinds = null; sure = 0; }
      if (!loose && !(message && _isCodeLine(text.slice(row.start, Math.min(row.end, row.start + 400))))) for (const p of _pair(text, row, delimiter, sure > 0 && !under.has(width), message)) pairs.push(p);
    }
    const noNumbers = !filled.some(([a, b]) => DIGIT.test(text.slice(a, Math.min(b, a + 200)))), underBefore = under.has(width);
    if (noNumbers && filled.length > 1) under.add(width);

    // Certainly a new table, sensitive or not: a Markdown title line after an empty line, or the top of a new frame
    if (ruled && (table === null || above > 1 || (table.ruled && afterBlank))) {
      table = { kinds: kinds ?? Array(width).fill(null), widths: new Set([width]), ruled: true, sure, loose: false, rows: [] };
      missed = 0;
      tables.push(table);
      continue;
    }
    if (table && (afterBlank || missed || width === 1 || table.ruled)) {
      const fits = width > 1 && [...table.widths].some((w) => Math.abs(width - w) <= 1) && (!loose || table.loose);
      missed = fits ? 0 : missed + 1;
      if (missed > 10) table = null;
    }
    if (table && kinds && !((sure && (afterBlank || noNumbers || inFirst || sure > table.sure)) || (afterBlank && noNumbers) || (inFirst && _score(kinds) > _score(table.kinds)))) kinds = null;
    if (kinds && sure && !ruled) {
      const inFrame = table !== null && table.ruled && !afterBlank;
      if (_isData(text, rows, n, delimiter, inFrame || underBefore, inFrame, inFirst)) kinds = null;
    }
    if (table && !(kinds && sure && afterBlank && kinds.every(Boolean))) {
      const [a, b] = row.cells[0];
      if (width > 1 || (R._SURE_KINDS.has(table.kinds[0]) && b - a <= 60 && (!search(R.SPACE, text.slice(a, b)) || (table.sure === 2 && missed <= 1 && "\t;".includes(delimiter))))) table.rows.push(row);
    }
    if (kinds) {   // Is it a new line of titles, or a row that looks like one? Mask for both.
      const old = table ? table.kinds : [];
      const both = range(Math.max(kinds.length, old.length)).map((i) => { const a = kinds[i] ?? null, b = old[i] ?? null; return a === null || a === "?" ? b || a : a; });
      missed = 0;
      work += both.length;
      if (work > MAX_WORK) throw new RangeError("too many lines of titles");
      if (table && both.length === old.length && both.every((k, i) => k === old[i])) { table.widths.add(width); continue; }
      table = { kinds: both, widths: new Set([width, ...(table ? table.widths : [])]), ruled: !!table?.ruled, sure: Math.max(sure, table ? table.sure : 0), loose: loose || !!table?.loose, rows: [] };
      tables.push(table);
    }
  }
  return [tables, pairs];
}

const _numbers = (text, row) => row.cells.map(([a, b]) => { const cell = trim(_bare(text.slice(a, Math.min(b, a + 200)))); return DIGIT.test(cell) && (DIGIT.test(cell[0]) || !cell.includes(" ")) && !full(R.YEAR, cell); });
const _likeATitle = cached((cell) => {
  const plain = _plain(_bare(cell.slice(0, 200)));
  return words(plain).length <= 4 && (_kind(plain) !== null || full(R.YEAR, plain) || full(R._NOT_BESIDE, strip(cell, "*_`~ :")));
});
function _isForm(text, row) {
  const cells = row.cells.filter(([a, b]) => a < b).map(([a, b]) => text.slice(a, b));
  return cells.length > 3 && cells.length % 2 === 0 && cells.every((c, i) => (i % 2 ? !(_likeATitle(c) || _sureCell(c)) : _likeATitle(c)));
}

function _isData(text, rows, n, delimiter, titlesAbove, ruled, first) {
  const row = rows[n], cells = row.cells.filter(([a, b]) => a < b).map(([a, b]) => strip(text.slice(a, b), "*_`~ "));
  const label = _sureCell(cells[0]) > 0 && !cells.slice(1).some(_sureCell);
  if (label && "|\t".includes(delimiter) && cells.slice(1).some((c) => full(R._TYPES, c))) return true;
  if (_isForm(text, row) && n + 1 < rows.length && _isForm(text, rows[n + 1])) return true;
  if (!titlesAbove) return false;
  const others = cells.filter((c) => !_sureCell(c));
  if (!others.length) return cells.length > 1 && new Set(cells.map((c) => _kind(_plain(_bare(c))))).size === 1;
  const lettered = others.filter((c) => LETTER.test(c[0] ?? ""));
  if (lettered.length && lettered.every(_likeATitle)) return false;
  const numbers = _numbers(text, row);
  if (numbers.some(Boolean) && [rows[n - 1], rows[n + 1]].some((r) => r && String(_numbers(text, r)) === String(numbers))) return true;
  if (others.every(_likeATitle)) return false;
  if (ruled || !first) return true;
  const below = n + 1 < rows.length ? rows[n + 1].cells.find(([a, b]) => a < b) : null;
  return label && _likeATitle(below ? text.slice(...below) : "");
}

const _sureCell = cached((cell) => {
  const title = trim(_bare(cell.slice(0, 300))), plain = _plain(title);
  return words(plain).length > 12 || search(R._EVENT, plain) ? 0 : _sure(title, plain, _kind(plain));
});
function _sure(title, plain, kind) {
  if (!R._SURE_KINDS.has(kind) || matchAt(R._CODE, title) || search(R._CODE, rstrip(title, " ?")) || title.at(-1) === "," || (title.includes(" ") && full(R._TYPES, words(title).at(-1)))) return 0;
  return full(R._CERTAIN, plain) ? 2 : 1;
}

function _pair(text, row, delimiter, header, message) {
  const filled = row.cells.filter(([a, b]) => a < b).map(([a, b]) => [a, b, strip(text.slice(a, Math.min(b, a + 200)), "*_`~ ,;")]);
  if (filled.length < 2 || filled.some((c) => full(R._TYPES, c[2]) || (message && /^(?:u?int|float|double|byte)\d*$/.test(c[2]))) || (R._CODE_LINE.has(delimiter) && matchAt(R._CODE_LINE.get(delimiter), text, row.start))) return [];
  const form = _isForm(text, row), spans = [];
  filled.slice(0, -1).forEach(([a, b, cell], i) => {
    const sure = b - a <= 60 && (i === 0 || (form && i % 2 === 0)) ? _sureCell(cell) : 0;
    const kind = _kind(_plain(_bare(cell)));
    if (!sure || ((message || (delimiter === "," && R._OFFICE.has(kind))) && times2(cell) > 2)) return;   // "Matricule 4512 net 950,500 DT"
    const values = form ? filled.slice(i + 1, i + 2) : filled.slice(i + 1), others = values.map((v) => _likeATitle(v[2]));
    if (header && others.some(Boolean)) return;
    const most = sure === 2 && delimiter !== "," ? 2 : 1;
    values.forEach(([s, e, value], j) => { if (!others[j] && _isShort(value, most) && _isValue(kind, value, message)) spans.push([kind, s, e]); });
  });
  return spans;
}

const NOTHING = [null, 0];
// message: people paste code too, and its indentation or its aligned columns are no table
const CODE_LINE = /[;{(\[]\s*$|^\s*[)}\]]|^\s*(?:\/\/|\/\*|\*[ \/]|#\s*include)|\s(?::=|=>|==|->|&&|\|\||=)\s|\w\((?:\)|[^)\n]*[.,*&"'=\[(:])|\s(?:[*&]|\[\d*\])\w[\w.]*(?:\s|$)/;
const KEYWORD = /^\s*(?:func|type|var|const|return|if|for|def|class|import|package|case|from|export|public|private)[ (]+\S/;   // "type;login;password" is a line of titles
const _isCodeLine = (line) => search(CODE_LINE, line) || KEYWORD.test(line);
const LABELLED = /\p{L}\s*[:：]\s*[\p{L}\p{N}]/u;   // message: "Nom : Karim Haddad      CIN : 08452196" holds the values, not the titles of what stands below
const TYPED = /^(?:['`]|[*&\[\]]+\w|(?:u?int\d+|u?int|float\d*|double|byte|rune|error|struct)\b)/;
const CODE_TITLE = /\w\.[A-Za-z]{2}|[=;{}<>@$]|&(?! )|\w\((?:\)|[^)]*[.,*&"'=\[(])/;
function _isCode(text, rows, n, delimiter) {
  const near = rows.slice(n, n + 6).filter((r) => r.end > r.start).map((r) => rstrip(text.slice(r.start, Math.min(r.end, r.start + 400)), delimiter + " ")), top = _isTop(text, rows, n), odd = near.slice(top ? 1 : 0).filter(_isCodeLine);
  return search(CODE_LINE, near[0]) || (!top && KEYWORD.test(near[0])) || /^\s*(?:[([]|\{(?!["'])|(?:#|\/\/|--|\*|>)\s)/.test(near[0]) || odd.length >= 2 || rows[n].cells.some(([a, b]) => { const c = text.slice(a, Math.min(b, a + 100)); return (search(CODE_TITLE, c) && _kind(_plain(_bare(c)))) || (delimiter === "\t" && (TYPED.test(c) || full(R._TYPES, c))); });
}
function _ofACustomer(kinds, titles) {
  if (kinds.includes("CLIENTID") && titles.some((t) => full(R._TRADE, t))) kinds = kinds.map((k, i) => (titles[i] === "cif" ? null : k));
  if (!kinds.includes("BALANCE") && !kinds.includes("CLIENTID")) return kinds;
  const books = titles.some((t) => full(R._BOOKS, t)) || (titles.includes("compte") && (titles.includes("libellé") || titles.includes("libelle")));
  return kinds.map((k, i) => (k === "BALANCE" ? (books ? null : k) : !k && !books && kinds.includes("CLIENTID") && full(R._BARE_BALANCE, titles[i]) ? "BALANCE" : k));
}
function _titles(text, rows, n, delimiter, underTitles, ruled, first, message) {
  const row = rows[n], line = text.slice(row.start, Math.min(row.end, row.start + 2000));
  if (n + 1 === rows.length || matchAt(R._LOG_LINE, line) || (R._CODE_LINE.has(delimiter) && matchAt(R._CODE_LINE.get(delimiter), line))) return NOTHING;
  const next = row.cells.slice(1).filter(([a, b]) => a < b), spaced = delimiter === "," && next.length > 0 && next.every(([a]) => text[a - 1] === " ");
  if ((spaced && search(R._CALL, line)) || (delimiter === "\t" && "\t ".includes(line[0]) && search(R.TAB_CODE, line))) return NOTHING;
  const raw = row.cells.map(([a, b]) => text.slice(a, Math.min(b, a + 300))), titles = raw.map((t) => trim(_bare(t)));
  let plain = titles.map(_plain);
  let kinds = _ofACustomer(plain.map((p, i) => { const own = _kind(p) || _kind(_plain(raw[i])), more = message && (!own || own === "?") ? added(p) : null; return more && more !== "PER" ? more : own ?? (more && "?"); }), plain);   // "Employee ID" is no name
  if (delimiter === ",") {   // "Mr Ellis, employee no 4471" has its number: the "1,987.63" of the next line is not a column of numbers
    plain = plain.map((p, i) => (R._OFFICE.has(kinds[i]) && times2(titles[i]) > 2 ? "" : p));
    kinds = kinds.map((k, i) => (plain[i] ? k : null));
  }
  if (!kinds.some(Boolean) || (message && (_isCode(text, rows, n, delimiter) || raw.some((c) => LABELLED.test(c))))) return NOTHING;
  const below = rows.slice(n + 1, n + 21).filter((r) => r.cells.some(([a, b]) => a < b) && !(delimiter === "|" && isSeparator(text, r)));
  if (!below.length) return NOTHING;
  if (!plain.some((p) => full(R._AWAY, p))) kinds = kinds.map((k, i) => k ?? (full(R._HOME, plain[i]) && !below.some((r) => r.cells[i] && full(R._PAID, text.slice(...r.cells[i]))) ? "LOC" : null));
  if (kinds.includes("LOC")) kinds = kinds.map((k, i) => k ?? (full(R._TOWNS, plain[i]) ? "LOC" : null));
  const people = (i) => { const cells = below.map((r) => r.cells[i]).filter((c) => c && c[0] < c[1]).map(([a, b]) => text.slice(a, b)); return 2 * cells.filter((c) => c.length < 60 && /^(?:\p{Lu}[\p{L}\p{M}'’.\- ,]+|\p{Lo}[\p{L}\p{M} ]+)$/u.test(c)).length >= Math.max(1, cells.length); };
  if (message) kinds = kinds.map((k, i) => (k === "?" && (added(plain[i]) === "PER" || plain.some((p, j) => j !== i && ABOUT_THEM.test(p))) && people(i) ? "PER" : k));
  if (plain.includes("pass") && plain.some((p) => full(R.TEST_RESULT, p))) {   // test results
    const i = plain.indexOf("pass");
    if (!below.some((r) => r.cells[i] && LETTER.test(text.slice(r.cells[i][0], Math.min(r.cells[i][1], r.cells[i][0] + 200))))) kinds[i] = null;
  }

  let sures = plain.map((p, i) => _sure(titles[i], p, _kind(p)));
  if (spaced) {   // a sentence with commas?
    const following = text.slice(...trimEnd(text, below[0].start, below[0].end));
    if (search(R.SENTENCE_END, line) || search(R.PUNCTUATED, line.replaceAll(", ", " ")) || search(R.AND_OR, line) || (search(R.FOLLOWING_END, following) && !(message && Math.max(...sures) === 2 && below[0].cells.length === titles.length))) return NOTHING;   // message: a password may end in "!"
    if (Math.max(...plain.map((p) => words(p).length)) > 4 && !(Math.max(...sures) === 2 && titles.length > 2 && below[0].cells.length === titles.length)) sures = sures.map(() => 0);
  }
  plain.forEach((p, i) => {   // a row such as "Ada;Sfax;mot de passe oublié"
    if (sures[i] === 1 && (search(R._EVENT, p) || search(R.TWO_SENTENCES, titles[i]) || words(p).length > (underTitles && !first ? 4 : ["?", "؟", ":"].includes(rstrip(raw[i], "* ").at(-1)) ? 30 : 12))) sures[i] = 0;
  });
  const sure = Math.max(...sures), filled = range(raw.length).filter((i) => raw[i]);
  if (message && delimiter === "\t" && filled.length < 2 && !raw[0] && below[0].cells[0][0] === below[0].cells[0][1]) return NOTHING;   // an indented line
  if (filled.length < 2) {   // one title only: fine when the column beside it, numbers perhaps, just has no name
    const besides = below.slice(0, 3).filter((r) => r.cells.some(([a, b], i) => a < b && !filled.includes(i)));
    let beside = besides.length > 0;
    if (delimiter === ",") {   // not the "'--token'," of a program
      const start = ALNUM.test(raw[filled[0]][0]);
      if (!(first && start)) beside = besides[0] === below[0] && Math.abs(below[0].cells.length - titles.length) <= 1 && (sure === 2 || (start && raw[filled[0]].includes(" ")));
    }
    if (!sure || !(ruled || (row.cells[0][0] === row.start && row.cells[0][1] === row.start && delimiter !== "\t") || beside)) return NOTHING;
  }
  const widths = below.map((r) => r.cells.length).filter((w) => w > 1);
  if (sure) {
    const alone = R._SURE_KINDS.has(kinds[0]) && below[0].cells.length === 1 && words(text.slice(...below[0].cells[0])).length === 1;
    if (!(alone || (sure === 2 && (ruled || first) && delimiter !== ",") || below.slice(0, 3).some((r) => (delimiter === "," ? titles.length - 1 : 2) <= Math.max(2, r.cells.length) && Math.max(2, r.cells.length) <= titles.length + 1 && r.cells.length > 1))) return NOTHING;
    for (let i = 1; i < kinds.length; i++) if (!raw[i] && R._SURE_KINDS.has(kinds[i - 1])) kinds[i] = kinds[i - 1];   // one title over two columns
    return [kinds, sure];
  }
  kinds = kinds.map((k, i) => (titles[i].length <= 40 ? k : null));
  // "1,email" under "id,channel" is a row of that table.
  if (!widths.length || !kinds.some(Boolean) || Math.max(...titles.map((t) => t.length)) > 40 || titles.some((t) => search(R._NOT_TITLES, t)) || [line, ...raw].some((t) => search(R._STATEMENT, t))
    || (underTitles && !kinds.every((k, i) => k || !titles[i]))) return NOTHING;
  const counts = new Map();
  for (const w of widths) counts.set(w, (counts.get(w) ?? 0) + 1);
  let usual = 0, count = 0;
  for (const [w, c] of counts) if (c > count) { usual = w; count = c; }
  const fits = (usual === titles.length || (Math.abs(usual - titles.length) === 1 && count >= 3)) && widths.length - count <= Math.max(1, 0.2 * widths.length);
  return [fits ? kinds : null, 0];
}
const trimEnd = (text, a, b) => { while (a < b && isSpace(text[b - 1])) b--; return [a, b]; };

function _columns(text, table, names, message) {
  let { kinds } = table;
  if (kinds.some((k) => k && k !== "?")) kinds = kinds.map((k) => (k === "?" ? "PER" : k));
  else {
    const filled = Array(kinds.length).fill(0), hits = Array(kinds.length).fill(0), capital = Array(kinds.length).fill(0);
    for (const row of table.rows) row.cells.slice(0, kinds.length).forEach(([a, b], i) => {
      if (!kinds[i] || a >= b) return;
      filled[i]++;
      let lo = 0, hi = names.length;
      while (lo < hi) { const mid = (lo + hi) >> 1; if (names[mid] < a) lo = mid + 1; else hi = mid; }
      if (lo < names.length && names[lo] < b) hits[i]++;
      if (message && DM.people.surname(text.slice(a, b))) capital[i]++;
    });
    kinds = kinds.map((k, i) => (k && (hits[i] >= Math.max(1, 0.3 * filled[i]) || capital[i] >= Math.max(2, 0.6 * filled[i])) ? "PER" : null));
  }
  const size = kinds.length, following = Array(size + 1).fill(size), spans = [], low = Math.min(...table.widths), high = Math.max(...table.widths);
  for (let i = size - 1; i >= 0; i--) following[i] = kinds[i] ? i : following[i + 1];
  for (const row of table.rows) row.cells.forEach(([a, b], i) => {
    // In a row with a cell too many or too few, nobody knows where it went wrong: every column it could be counts.
    const w = row.cells.length, shifts = w > 1 ? [i, i - w + low, i - w + high] : [i], k = following[Math.min(size, Math.max(0, Math.min(...shifts)))];
    if (k <= Math.max(...shifts) && k < size && _isValue(kinds[k], text.slice(a, b), message)) spans.push([kinds[k], a, b]);
  });
  return spans;
}

function _isValue(kind, cell, message) {
  if (kind === "BALANCE") return full(R._PAID, strip(cell, " -+()€$£"));
  if (message && kind !== "SECRET" && (R._SURE_KINDS.has(kind) ? !DIGIT.test(cell) || AMOUNT.test(cell) || ((/^(?:NATID|LICENCE)$/.test(kind) || R._OFFICE.has(kind)) && !/^(?:ACCOUNT|RIB)$/.test(kind) && /(?<![\p{L}\p{N}])\p{L}{4,}(?![\p{L}\p{N}])/u.test(cell)) : kind === "PER" ? !LETTER.test(cell) : kind === "DOB" && !DIGIT.test(cell))) return false;
  if (message && /^(?:NATID|LICENCE|PASSPORT|PLATE)$/.test(kind) && times2(cell) < (kind === "PLATE" ? 3 : 4)) return false;   // "License: BSD-3"
  if (message && /^(?:LICENCE|PLATE)$/.test(kind) && full(R._ORDINARY, cell)) return false;   // "Licence;2025", "Plaque;12"
  if (cell.length <= 9 && R._NO_VALUE.has(trim(sub(R.NOT_WORD, " ", cell)).toLowerCase())) return false;
  if (times2(cell) < (R._LEAST_DIGITS.get(kind) ?? 0)) return false;
  return ALNUM.test(cell) || (kind === "SECRET" && [...cell].some((c) => !" -–—_.".includes(c)));   // "!!??" is a password
}

DM.tableSpans = tableSpans;
const OFFICE = { SOCIALID: "NATID", STAFFID: "NATID", COMPANYID: "TAXID", LONGID: "TAXID", LICENCE: "NATID", CLIENTID: "NATID" };   // named.js, titles.js and document.js know two kinds of these numbers
DM.titleKind = (title) => { const kind = _kind(_plain(_bare(title))); return OFFICE[kind] ?? kind; };   // what a title, or the name of a field, says the value is
DM.isTitle = (cell) => {   // a title, and nothing else in the cell
  const plain = _plain(_bare(cell));
  return full(R._CERTAIN, plain) || [...R._TITLES].some(([, rx]) => { rx.lastIndex = 0; return rx.exec(plain)?.[0].length === plain.length; });
};
})();
