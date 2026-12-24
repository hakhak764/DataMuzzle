// SPDX-License-Identifier: MIT
// What is private in a spreadsheet, a Word file or a PDF. The reader (reader/) takes the file apart into cells; this file says what
// to hide in them. Pure functions: no page, no browser API.
//
// doc = { cells: ["Nom", "Trabelsi", ...], numbers: [index, ...], groups: [[[index, index, -1], ...], ...], views: {}, heads: {}, labels: [] }
// A group is a table (rows of cells, -1 where one is empty) or a run of paragraphs (rows of one cell). numbers: cells that hold a
// number and not text; amounts: those shown as an amount, 12 500 000 or 25 DT. views[n]: group n as the detector should see it: a title
// over two columns stands in both, hidden titles are there. heads[n]: the first rows of the table that group n may go on from, after a
// page or a line across it. labels: [name, index], what a form calls the field that this cell was typed into.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const digits = (v) => (v.match(/\p{Nd}/gu) ?? []).length;
const AMOUNTS = /(?<![\p{Nd}.,])\p{Nd}{1,3}(?:[ \u00a0\u202f']?\p{Nd}{3})*[.,\u066b]\p{Nd}{1,3}(?![\p{Nd}.,])/gu;   // 1850.5, 1 520,250
const ARABIC = /\p{Script=Arabic}/u;
const NUMBERED = new Set(["NATID", "ACCOUNT", "CARD", "PASSPORT", "TAXID", "PHONE", "DOB"]);

// ---------------------------------------------------------------- titles
// The detector knows many titles (core/named.js, detector/tables.js). These are the words of French and Arabic office forms it doesn't know yet.
const WHO = "salari[ée]e?s?|employ[ée]e?s?|collaborat(?:eur|rice)s?|travailleurs?|ouvriers?|agents?|stagiaires?|assur[ée]e?|b[ée]n[ée]ficiaires?|titulaires?|destinataires?|locataires?|propri[ée]taires?|d[ée]clarante?|demandeu(?:r|se)|g[ée]rante?|dirigeante?|responsable|signataire|interlocut(?:eur|rice)|conjointe?|[ée]poux|[ée]pouse|p[èe]re|m[èe]re|repr[ée]sentante?(?: l[ée]gale?)?";
const FORMS = [
  ["DOB", /^(?:date (?:et lieu )?(?:de )?|lieu et date (?:de )?)?naiss(?:ance)?$|^n[ée]e? (?:le|en)(?!\p{L}).{0,12}$|^(?:date of )?birth(?: ?da(?:te|y))?$|^(?:تاريخ(?: و ?مكان)? )?(?:ال)?(?:ولادة|ميلاد)$|^(?:ال)?مولودة? (?:في|بتاريخ)$/iu],
  ["PER", new RegExp(`^(?:nom (?:et pr[ée]noms? )?)?(?:(?:du |de la |de l['’ ]|le |la |l['’ ])?(?:${WHO})(?: du compte)?)$|^nom (?:et pr[ée]noms? )?(?:de naissance|de jeune fille|d['’ ]usage|d['’ ][ée]pouse|marital|patronymique|de famille)$|^(?:repr[ée]sent[ée]e?|[ée]tablie?|v[ée]rifi[ée]e?|valid[ée]e?|sign[ée]e?|pr[ée]par[ée]e?|approuv[ée]e?|re[çc]ue?|visa|suivie?) par$|^signature (?:du|de la|de l['’ ]).{2,20}$|^(?:personne|contact)s? (?:[àa] (?:contacter|pr[ée]venir)|en cas d['’ ]urgence).{0,20}$|^(?:اسم )?(?:ال)?(?:أجير|موظف|عامل|حريف|عميل|مستفيد|ممضي|مسؤول)ة?$`, "iu")],
  ["SECRET", /^(?:codes?|cl[ée]s?|mots?) (?:d['’ ])?acc[èe]s(?!\p{L})|^r[ée]ponses?(?: secr[èe]tes?| [àa] la question.*)?$|^wi-?fi(?!\p{L})|^رمز (?:ال)?(?:عبور|دخول|ولوج)/iu],
  ["NATID", /^(?:n[°o]?|num[ée]ro|matricule) ?(?:de |d['’ ])?(?:assur[ée]|affiliation|immatriculation|matricule cnss|s[ée]cu(?:rit[ée])?(?: soc(?:iale|\.)?)?$|ss$|inscription au r[ée]pertoire|cnss|cnrps|cnam)|^immatriculation$|^(?:عدد|رقم) (?:ال)?(?:انخراط|تسجيل|مضمون)/iu],
  ["ACCOUNT", /^(?:compte|ccp|n[°o]? ?compte) ?(?:ccp|postal|bancaire)|^الحساب (?:الجاري|البريدي|البنكي)/iu],
  ["LOC", /^(?:demeurant|domicile|domicili[ée]e?|r[ée]sidence|si[èe]ge(?: social)?)(?: [àa])?$|libell[ée] de la voie$/iu],
];
// Titles that say nothing private. After "Nom et prénom" they are the next title, not a name.
const ORDINARY = new RegExp(`^(?:${["noms?|pr[ée]noms?|name|الاسم|اللقب|fonctions?|qualification|poste|emploi|grade|[ée]chelon|cat[ée]gorie|service|d[ée]partement|sexe|genre|matricule|situation|contrat|type|nature|statut|site|ville|localit[ée]|commune|pays|code postal|cp|agence|banque|bic|swift|montant|d[ée]bit|cr[ée]dit|solde|total|base|taux|quantit[ée]|qt[ée]|prix|salaire|brut|net(?: [àa] payer)?|jours?|heures?|p[ée]riode|mois|ann[ée]e|date|libell[ée]|d[ée]signation|rubriques?|observations?|remarques?|signature|n[°o](?: ?d['’ ]ordre)?|rang|r[ée]f(?:[ée]rence)?|position|job(?: title)?|department|gender|sex|city|amount|salary|status|notes?|clients?|adresse",
  "(?:(?:solde|exercice|montant|total|net|brut|cumul) )?n ?- ?\\d|question(?: secr[èe]te)?|raison sociale|d[ée]nomination(?: sociale)?|soci[ée]t[ée]|entreprise|employeur|[ée]tablissement|lieu de naissance|nationalit[ée]|anciennet[ée]|entr[ée]e|embauche|sortie|convention(?: collective)?|coefficient|paiement(?: le)?|pay[ée] le|identifiant|login|utilisateur|portail|application|url|lien",
  "(?:(?:salaire|montant|total|solde|mois de) )?(?:janv|f[ée]vr?|mars|avr|mai|juin|juil|ao[ûu]t|sept?|oct|nov|d[ée]c)(?:ier|r|il|let|embre|obre)?(?: \\d{2,4})?",
  "(?:sous-?total|total|totaux|net|brut|revenus?|r[ée]mun[ée]ration|versement|charges?|emploi|salaire|montant|solde|prix|taux|nombre|nbre|nb|dates?|codes?|type|nature|cumuls?|part|base|retenues?|cotisations?|indemnit[ée]s?|primes?|heures|jours|situation) [^\\d:]{2,40}",
  "الوظيفة|الصفة|الجنس|الرتبة|القسم|المصلحة|المدينة|البنك|المبلغ|المدين|الدائن|الرصيد|المجموع|الراتب|الأجر|الأجر الخام|الأجر الصافي|الصافي|التاريخ|الشهر|السنة|البيان|الملاحظات|ملاحظات|الإمضاء|التوقيع|العدد|الرقم|ع\\/ر"].join("|")})$`, "iu");
const memo = (fn) => { const seen = new Map(); return (s) => { let v = seen.get(s); if (v === undefined) { if (seen.size > 5000) seen.clear(); seen.set(s, v = fn(s)); } return v; }; };
/** A cell read as a title: { kind, sure }, or null. kind: a type, "?" for "Nom", which can be the name of a product, "" for one that says nothing private. sure: a title from its first word to its last; "Omar Rib" is not. */
const title = memo((s) => {
  if (s.length > 80) return null;
  const t = s.replace(/\([^()]{0,30}\)/g, " ").replace(/[\s:*.;،؛_\-–]+$/u, "").replace(/[\s*]+/g, " ").trim();
  if (!t || /[:=]\s*\S|\p{Nd}{3}/u.test(t) || t.split(" ").length > 8) return null;
  const own = FORMS.find(([, rx]) => rx.test(t))?.[0];
  if (own) return { kind: own, sure: true };
  const named = DM.named.kindOf(t), kind = named && !named.maybe ? named.kind : DM.titleKind(t), sure = DM.isTitle(t) || ORDINARY.test(t);
  return kind || sure ? { kind: kind ?? "", sure } : null;
});
const isTitle = (s) => title(s)?.sure === true;
const WHOM = new RegExp(`^(?:${WHO})$`, "iu");
const BESIDE = /^\s*(?:identifiants?|login|utilisateur|user(?:name)?|service|site|portail|url|dates?|n[°o]|observations?|remarques?|المستخدم|ملاحظات)(?!\p{L})/iu;   // what stands beside a password below "Accès"
const JOB = /^\s*(?:poste|emploi|fonction|qualification|grade|cat[ée]gorie|position|job|type|qualit[ée]|statut|الوظيفة|الصفة|الرتبة)(?!\p{L})/iu;   // below it, "Agent" and "Gérant" are no labels

// ---------------------------------------------------------------- what can stand under a title
/** A line above a table that says what is in all of it: "Mots de passe". */
const isHeading = (s) => s.length < 60 && !/\p{Nd}{3}|:\s*\S/u.test(s) && /^\s*(?:\S{1,8}\s+)?(?:mots de passe|mdps?|codes? (?:secrets|confidentiels|d['’ ]acc[èe]s)|cl[ée]s|acc[èe]s|identifiants|logins?|passwords|credentials|كلمات (?:ال)?(?:سر|مرور|عبور))(?!\p{L})/iu.test(s);
const DAY = /^\s*(?:0?[1-9]|[12]\d|3[01])[/.\-](?:0?[1-9]|1[0-2])[/.\-](?:(?:19|20)\d\d|\d\d)(?:\s+\d{1,2}(?::\d\d){0,2})?\s*$/;
const SUM = /^(?:sous-?\s?)?tota(?:l|ux)(?!\p{L})|^reports?(?!\p{L})|^(?:ال)?مجموع|^[\s\-–_./…]*$|^n(?:\/a|[ée]ant)$/iu;
/**
 * The title of a column, or the label beside a cell, says what the cell is: "CNSS". On a payslip "CNSS" also stands beside an
 * amount and above other labels. An amount and a word without digits are no identity number, and accounts are of no use without them.
 */
function fits(type, value, number = false) {
  if (SUM.test(value.trim())) return false;
  if (type === "PER") return /\p{L}{2}/u.test(value) && digits(value) < 3 && value.trim().split(/\s+/).length < 8;
  if (type === "LOC") return !number && /\p{L}/u.test(value) && (/\p{Nd}/u.test(value) || value.trim().split(/\s+/).length > 1);
  if (type === "EMAIL") return /@|^\S{5,}$/.test(value.trim());
  if (type === "DOB") return number ? /^\p{Nd}{4,5}$/u.test(value) : digits(value) > 1;   // 31121: a day as Excel counts them, in a cell without a format
  if (!NUMBERED.has(type)) return true;
  if (DAY.test(value)) return false;
  if (type === "CARD") return digits(value) >= 3;                       // the three digits on the back
  if (type === "PHONE") return digits(value) >= (number ? 6 : 4);
  if (number) return /^\p{Nd}{6,}$/u.test(value);                        // 8452196: a CIN whose first zero Excel has dropped
  return digits(value.replace(AMOUNTS, "")) >= 4 || /^[A-Z]{2}[- ]?\d{3}[- ]?[A-Z]{2}$/.test(value.trim());   // GH-482-KL, a car
}
/** The second line of a value that did not fit on one: "456 91" below "1 85 03 75 123". */
function goesOn(type, value) {
  if (type === "LOC") return value.trim().split(/\s+/).length < 9;
  if (type === "EMAIL" || type === "SECRET") return /^\S+$/.test(value.trim());
  return NUMBERED.has(type) && type !== "DOB" && digits(value) > 1 && !/\p{L}{4}|[.,]\p{Nd}{1,3}\s*$/u.test(value);
}

// ---------------------------------------------------------------- titles and the cells they speak of
const widest = (rows) => rows.reduce((n, r) => Math.max(n, r.length), 0);
/**
 * Reads a table from the top: Map of cell -> type. A row of titles speaks for the columns below it, until the next one; an empty row
 * or a line across the table does not end it. A title inside another row is a label: it speaks for the cells after it and, more
 * carefully, for those below it. In doubt a cell is hidden: a label too many is better than a password too few.
 * isName(cell): did the detector see a name there? heading: does a line above the table say that it holds passwords?
 * Returns { found, titles }: the rows that hold titles.
 */
function titled(cells, rows, isNumber, isName, heading = false) {
  const out = new Map(), titles = [], width = widest(rows), under = Array(width).fill(null);   // under[column]: { kind, strong, wide, used, row }
  const T = (i) => (i >= 0 ? title(cells[i]) : null);
  const full = rows.map((row) => row.flatMap((i, c) => (i >= 0 && row.indexOf(i) === c ? [c] : [])));   // the columns that hold something; a merged cell counts once
  const wordy = (r) => !!full[r]?.length && full[r].every((c) => !/\p{Nd}/u.test(cells[rows[r][c]]) && cells[rows[r][c]].length <= 30);
  const personal = rows.some((row) => row.some((i) => T(i)?.kind.length > 1));

  /** The titles of a row by column. One that is written over two or three lines is read whole: "N° Sécurité", "sociale". */
  function titlesIn(r) {
    const part = (k) => (wordy(k) && full[k].length < Math.max(2, full[r].length) ? rows[k] : []);
    const below = part(r + 1), above = part(r - 1).some((i, c) => i >= 0 && rows[r][c] >= 0) ? [] : part(r - 1);
    let two = false;
    const list = Array.from({ length: width }, (_, c) => {
      const i = rows[r][c] ?? -1, own = T(i), lines = [above[c], i, below[c]].filter((x) => x >= 0);
      const all = lines.length > 1 && !(own?.kind.length > 1) ? title(lines.map((x) => cells[x]).join(" ")) : null;
      if (all?.sure && all.kind) { if (below[c] >= 0) two = true; return all; }
      return own ?? (i < 0 ? T(above[c] ?? -1) : null);
    });
    return [list, two];
  }
  function isTop(r, list, at) {
    const row = rows[r], jobs = JOB.test(cells[row[at[0]]] ?? "") && !at.some((c, n) => n && list[c] && !WHOM.test(cells[row[c]]));   // "Fonction ; Agent ; Chauffeur": people across
    const own = at.filter((c, n) => list[c] && !(jobs && n)), rest = at.filter((c) => !own.includes(c));
    const twice = own.filter((c, n) => list[c].kind.length < 2 && row[c] !== row[c - 1] && own.findIndex((k) => cells[row[k]] === cells[row[c]]) < n), sure = own.length - twice.length;   // "Site ; Banque ; Sage ; Banque"
    if (top === r - 1 && at.filter((c) => under[c]?.wide).length > 1 && at.every((c) => under[c]?.wide || list[c] || row[c] === rows[r - 1][c]) && full[r - 1].some((c) => !under[c]?.wide && (row[c] === rows[r - 1][c] || (!(row[c] >= 0) && rows[r + 1]?.[c] >= 0))) && wordy(r)) return true;   // "CNSS", "Impôts" below "Mots de passe"
    const like = rest.filter((c) => { const i = rows[r + 1]?.[c] ?? -1; return i >= 0 && (isNumber(i) || digits(cells[i]) > 2); });   // words above a number: "Revenu imposable"
    if (!sure || (sure + (sure > 1 ? like.length : 0)) * 2 < at.length || rest.some((c) => digits(cells[row[c]]) > 2 || isNumber(row[c]))) return false;
    if (sure < at.length * 0.75 && own.some((c) => under[c]?.strong && ["SECRET", "PER"].includes(under[c].kind))) return false;
    if (rest.some((c) => { const u = under[c]; return u?.strong && u.kind.length > 1 && fits(u.kind, cells[row[c]]); })) return false;   // "CNSS ; RIB ; tournesol" below "Service ; Compte ; Mot de passe"
    const labelled = (n) => full[n]?.length && T(rows[n][own[0]]), beside = (c) => { const next = at[at.indexOf(c) + 1]; return next !== undefined && !list[next]; };
    if (twice.length && sure < at.length * 0.75 && (labelled(r - 1) || labelled(r + 1))) return false;
    if (own.every(beside) || (own.filter(beside).length * 2 >= own.length && (labelled(r - 1) || labelled(r + 1)))) return false;   // "Nom ; Trabelsi ; Prénom ; Mehdi": labels beside their values
    return sure > 1 || own.some((c) => row.lastIndexOf(row[c]) > c);
  }
  /** The columns whose titles stand in this row: all of them, or those of a table that begins here beside another one. */
  function topsOf(r, list) {
    const parts = [];
    const above = (c) => (rows[r - 1]?.[c] ?? -1) >= 0;
    for (const c of full[r]) { if (parts.length && parts.at(-1).at(-1) === c - 1 && above(c) === above(c - 1)) parts.at(-1).push(c); else parts.push([c]); }
    const own = parts.length > 1 ? parts.filter((p) => p.length > 1 && isTop(r, list, p) && (p.every((c) => list[c]) || !p.some((c) => above(c) && under[c]?.strong))).flat() : [];
    if (own.length && full[r].some((c, n) => { const next = full[r][n + 1]; return !own.includes(c) && list[c] && next !== undefined && !own.includes(next) && !list[next]; })) return own;   // beside a table with its titles on the left
    return isTop(r, list, full[r]) ? Array.from({ length: width }, (_, c) => c) : own;
  }
  /** "Nom": of a person, when the other titles are about people or the detector sees names below it. */
  function person(r, c) {
    let n = 0, names = 0;
    for (let k = r + 1; k < rows.length && n < 40; k++) { const i = rows[k][c]; if (i >= 0) { n++; if (isName(i)) names++; } }
    return names * 3 >= n && names > 0;
  }

  let gap = false, top = -9, before = null;   // before: the values hidden in the row above, by column
  for (let r = 0; r < rows.length; r++) {
    const row = rows[r];
    if (!full[r].length) { gap = true; before = null; under.forEach((u, c) => { if (u && !u.strong) under[c] = null; }); continue; }
    const [list, two] = titlesIn(r);
    const tops = topsOf(r, list), at = full[r].filter((c) => !tops.includes(c));
    if (tops.length) {
      const told = tops.some((c) => list[c]?.kind === "SECRET");
      if (told) heading = false;
      titles.push(row); if (two) titles.push(rows[r + 1]);
      const second = top === r - 1, people = tops.some((c) => list[c]?.kind.length > 1);
      for (const c of tops) {
        const i = row[c] ?? -1, t = list[c], up = under[c], wide = i >= 0 && (row.indexOf(i) !== row.lastIndexOf(i) || [row[c - 1], row[c + 1]].some((x) => x >= 0 && cells[x] === cells[i]));
        if (i < 0 && !t) { if (!second && c && row[c - 1] >= 0 && under[c - 1]?.kind.length > 1) under[c] = under[c - 1] = { ...under[c - 1], wide: true }; continue; }   // a title written over two columns without joining them
        if (second && up?.kind === "SECRET" && up.wide && !(t && (told || BESIDE.test(cells[i])))) continue;   // "Mots de passe" over "CNSS", "Impôts"
        under[c] = heading && !t && i >= 0 ? { kind: "SECRET", strong: true } : t ? { kind: t.kind === "?" ? (people || person(r, c) ? "PER" : "") : t.kind, strong: true, wide, job: JOB.test(cells[i] ?? "") } : second && up ? up : { kind: "", strong: true };
      }
      if (!at.length || tops.length === width) {
        if (two) r++;
        top = r; gap = false; before = null;
        continue;
      }
    }
    const strong = at.filter((c) => under[c]?.strong).length;
    const aside = gap && strong < Math.min(2, under.filter((u) => u?.strong).length);   // one cell after an empty row: a heading, or the end
    if (!aside) gap = false;
    if (at.length === 1 && full[r].length === 1 && (isHeading(cells[row[at[0]]]) || gap)) heading = isHeading(cells[row[at[0]]]);
    const kinds = new Map(), wrapped = before && at[0] > before.first;
    let label = null, count = 0;
    at.forEach((c, n) => {
      const i = row[c], value = cells[i], t = under[c]?.job && WHOM.test(value) ? null : T(i), next = at[n + 1], follows = next !== undefined && !T(row[next]);
      const says = (v) => (v?.strong && v.kind.length > 1 && (!aside || NUMBERED.has(v.kind)) ? v.kind : null);
      let u = under[c];
      for (let k = c + 1; row[k] === i && !(says(u) && fits(says(u), value, isNumber(i))); k++) if (says(under[k])) u = under[k];   // a cell over two columns
      const kind = says(u);
      if (t && (!kind || (t.sure && t.kind.length > 1 && follows && fits(t.kind, cells[row[next]], isNumber(row[next]))))) {
        const own = t.kind === "?" ? (personal || (follows && isName(row[next])) ? "PER" : "") : t.kind;
        label = own ? { kind: own, many: [r - 1, r + 1].some((k) => rows[k] && T(rows[k][c])) } : null; count = 0;
        if (!u?.strong) under[c] = own ? { kind: own, strong: false, used: follows, row: r } : null;
        return;
      }
      let got = null;
      if (kind && fits(kind, value, isNumber(i))) got = kind;
      else if (label && fits(label.kind, value, isNumber(i)) && (!count || label.many || (label.kind === "SECRET" ? /[\p{Nd}!@#$%&*?]/u.test(value) : NUMBERED.has(label.kind)))) got = label.kind;
      else if (u && !u.strong && below(u, value, i, r)) got = u.kind;
      else if (before?.kinds.has(c) && (wrapped || (kind && !isNumber(i) && /^[\p{Nd}\s.\-/]+$/u.test(value))) && goesOn(before.kinds.get(c), value)) got = before.kinds.get(c);
      else if (heading && n && /^\S{4,}$/.test(value.trim()) && !isNumber(i) && !DAY.test(value)) got = "SECRET";
      count++;
      if (got) { kinds.set(c, got); out.set(i, got); }
    });
    before = { first: wrapped ? before.first : at[0], kinds: wrapped ? new Map([...before.kinds, ...kinds]) : kinds };
  }
  /** Below a label that stands alone, or beside its value: "Mot de passe" on a form. */
  function below(u, value, i, r) {
    if (!fits(u.kind, value, isNumber(i))) return false;
    if (u.kind === "SECRET") return u.used ? /^\S+$/.test(value.trim()) : value.trim().split(/\s+/).length < 5;
    if (u.kind === "PER" || u.kind === "LOC" || u.kind === "EMAIL") return !u.used && r === u.row + 1;
    return !/\p{L}{4}/u.test(value.replace(/^[^\p{Nd}]{0,3}/u, "")) || DATE.test(value);   // a sentence with a number in it is not the number
  }
  return { found: out, titles };
}
const DATE = /^(?=.{6,40}$)\s*(?:\p{Nd}{1,2}[/.\-]\p{Nd}{1,2}[/.\-]\p{Nd}{2,4}|\p{Nd}{4}[/.\-]\p{Nd}{1,2}[/.\-]\p{Nd}{1,2})(?!\p{Nd})/u;

/** All cells as one text, for the detector: { text, at: where each cell starts }. Cells are kept apart so that two amounts never read as one phone number. */
function flatten(doc) {
  let text = "";
  const at = new Int32Array(doc.cells.length).fill(-1), numbers = new Set(doc.numbers);
  for (const rows of doc.groups) {
    for (const row of rows) {
      let last = -1;
      for (const i of row) if (i >= 0) {
        const kind = last >= 0 && !title(doc.cells[i]) ? title(doc.cells[last])?.kind : null;
        if (last >= 0) text += kind && fits(kind, doc.cells[i], numbers.has(i)) ? " : " : " ; ";   // "Nom | Trabelsi" on a form reads "Nom : Trabelsi"; "CNSS | 169.9" doesn't
        at[i] = text.length; text += doc.cells[i]; last = i;
      }
      text += row.length > 1 || /\p{Nd}\s*$/u.test(doc.cells[last] ?? "") ? " ;\n" : "\n";   // two amounts below each other are no phone number either
    }
    text += "\n";
  }
  return { text, at };
}

const inOrder = (at) => [...at.keys()].filter((i) => at[i] >= 0).sort((a, b) => at[a] - at[b]);

/** The name of a field in a PDF form: "nom_salarie", "txtMotDePasse". */
const fieldName = (s) => s.replace(/(?<=\p{Ll})(?=\p{Lu})|[_.\-[\]]+/gu, " ").replace(/^(?:txt|text|champ|field|topmostSubform|Page\p{Nd}*)\s+/giu, "").replace(/\s*\p{Nd}+$/u, "").trim();
/** What stands under the title of a column or beside a label: titled. found: what the detector saw. */
function* inGroups(doc, at, found) {
  const numbers = new Set(doc.numbers), order = inOrder(at), names = new Set();
  let n = 0;
  for (const e of found.filter((x) => x.type === "PER").sort((a, b) => a.start - b.start)) { while (n + 1 < order.length && at[order[n + 1]] <= e.start) n++; if (order.length) names.add(order[n]); }
  const whole = (type, i) => ({ type, start: at[i], end: at[i] + doc.cells[i].length, value: doc.cells[i], sure: true, titled: true });
  for (const [label, i] of doc.labels ?? []) { const t = title(fieldName(label)); if (t?.kind.length > 1 && at[i] >= 0 && fits(t.kind, doc.cells[i])) yield whole(t.kind, i); }
  for (const [i, cell] of doc.cells.entries()) if (at[i] >= 0 && cell.length < 2000 && /[:=]/.test(cell)) {   // "Réponse secrète : Médor"
    for (const m of cell.matchAll(/^[^\S\n]*([^:=\n]{2,60}?)[^\S\n]*[:=][^\S\n]*(?!\/\/)([^\s:][^\n]{0,120})$/gmu)) {
      const kind = title(m[1])?.kind, value = m[2].trimEnd(), start = at[i] + m.index + m[0].length - m[2].length;
      if (kind?.length > 1 && !/\s\S{2,}\s*[:=]/.test(value) && fits(kind, value)) yield { type: kind, start, end: start + value.length, value, sure: true, titled: true };
    }
  }
  let last = null, heading = false;   // last: the table before this one, and its titles
  for (const [g, given] of doc.groups.entries()) {
    const group = [...(doc.heads?.[g] ?? []), ...(doc.views?.[g] ?? given)];
    if (group.some((r) => r.length > 1)) {
      const isNumber = (i) => numbers.has(i), isName = (i) => names.has(i), width = widest(group);
      let rows = group, read = titled(doc.cells, rows, isNumber, isName, heading);
      if (read.titles.length) last = { width, titles: read.titles };
      else if (last?.width === width && !doc.heads?.[g]) read = titled(doc.cells, rows = [...last.titles, ...group], isNumber, isName, heading);   // Word: a table that was cut in two, with its titles on the first part
      read = read.found; heading = false;
      // In a PDF or a sheet that was not turned round, the label of an Arabic value may stand on its other side.
      if (ARABIC.test(group.flat().map((i) => (i < 0 ? "" : doc.cells[i])).join(" ").slice(0, 5000))) for (const [i, type] of titled(doc.cells, rows.map((r) => [...r].reverse()), isNumber, isName).found) if (!read.has(i)) read.set(i, type);
      for (const [i, type] of read) if (at[i] >= 0) yield whole(type, i);
    } else {   // paragraphs: a list below its title, or a table typed with commas
      const list = given.map(([i]) => i).filter((i) => i >= 0);
      if (!list.length) continue;
      heading = isHeading(doc.cells[list.at(-1)]);
      const start = at[list[0]], text = list.map((i) => doc.cells[i]).join("\n");
      const starts = []; let p = 0;
      for (const i of list) { starts.push(p); p += doc.cells[i].length + 1; }
      for (const e of DM.reading.inTables(text, found.filter((x) => x.type === "PER" && x.start >= start && x.start < at[list.at(-1)] + doc.cells[list.at(-1)].length).map((x) => { let k = starts.length - 1; while (k > 0 && at[list[k]] > x.start) k--; return { ...x, start: starts[k] + x.start - at[list[k]], end: starts[k] + x.start - at[list[k]] + 1 }; }))) {
        for (let k = 0; k < list.length; k++) {
          const cell = doc.cells[list[k]], a = Math.max(0, e.start - starts[k]), b = Math.min(cell.length, e.end - starts[k]);
          if (a < b && fits(e.type, cell.slice(a, b))) yield { ...e, titled: true, start: at[list[k]] + a, end: at[list[k]] + b, value: cell.slice(a, b) };
        }
      }
    }
  }
}

/** "TRABELSI Mehdi" on one sheet and "Mehdi Trabelsi" on the next are one person, also in the middle of a line. */
function* sameNames(doc, at, found) {
  const plain = memo((w) => w.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase()), key = (words) => words.map(plain).sort().join(" "), NAME = /\p{L}[\p{L}\p{M}'’]*/gu;
  const names = new Set(), sizes = new Set(), alone = new Set();   // alone: "TRABELSI", when it is all that a cell or the tab of a sheet holds
  for (const e of found) if (e.type === "PER") {
    const words = e.value.replace(/^\s*(?:(?:m|mr|mme|mlle|dr|me)\.?\s+|السيدة?\s+)/iu, "").match(NAME) ?? [];
    if (words.length > 1 && words.length < 5 && words.every((w) => w.length > 1)) { names.add(key(words)); sizes.add(words.length); for (const w of words) if (w.length > 3) alone.add(plain(w)); }
  }
  if (names.size) for (const [i, cell] of doc.cells.entries()) if (at[i] >= 0) {
    const words = [...cell.matchAll(NAME)];
    if (words.length === 1 && words[0][0] === cell.trim() && alone.has(plain(words[0][0])) && !title(cell)) yield { type: "PER", start: at[i], end: at[i] + cell.length, value: cell, sure: true };
    for (const n of sizes) for (let a = 0; a + n <= words.length; a++) {
      const part = words.slice(a, a + n), start = part[0].index, end = part[n - 1].index + part[n - 1][0].length, value = cell.slice(start, end);
      if (value.length < 80 && names.has(key(part.map((w) => w[0]))) && !/[^\p{L}\p{M}'’\s\-,.]/u.test(value)) yield { type: "PER", start: at[i] + start, end: at[i] + end, value, sure: true };
    }
  }
}

const LIMIT = 30_000;
const DECIMAL = /^\s*-?(?:\p{Nd}{1,3}(?:[ \u00a0\u202f,]?\p{Nd}{3})*[.,]\p{Nd}{1,3}|\p{Nd}{3,}[.,]\p{Nd}+)\s*$/u;
/** What the detector takes for something else because it doesn't know that it reads a cell. */
function mistaken(e, cell, number, amount) {
  if (e.titled) return false;
  if (amount && NUMBERED.has(e.type)) return true;
  number = (number && cell.includes(".")) || DECIMAL.test(cell);
  if (e.type === "SECRET" && isTitle(cell) && /\S\s+\S/.test(cell)) return true;       // "N° assuré social" below "Mot de passe" on a form; one word alone might be the password
  if (e.type === "PER") return isTitle(cell);                                     // "الاسم واللقب" at the top of a column is the title for names
  if (e.type === "PHONE") return DAY.test(e.value) || number;     // 31/12/2026
  return number && (NUMBERED.has(e.type) || e.type === "SECRET");   // 1520.2496321 is a result, not a card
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

DM.document = { scan, flatten, title, fits };
})();
