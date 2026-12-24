// Excel, Word and PDF files, from bytes to masked copy. The files in fixtures/files were written by openpyxl, python-docx, reportlab and
// LibreOffice (see fixtures/make_files.py). DOMParser comes from a package here; the browser tests use the browser's own.
// Run: npm ci --ignore-scripts && npm run files
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { deflateRawSync } from "node:zlib";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { createContext, runInContext } from "node:vm";
import { DOMParser } from "@xmldom/xmldom";

const here = dirname(fileURLToPath(import.meta.url)), EXT = join(here, "../../extension"), FILES = join(here, "../fixtures/files");
globalThis.DOMParser = class { parseFromString(s, t) { return new DOMParser({ onError() { throw new Error("not XML"); } }).parseFromString(s, t); } };
const lib = await import(join(EXT, "vendor/pdfjs/pdf.min.mjs"));
lib.GlobalWorkerOptions.workerSrc = join(EXT, "vendor/pdfjs/pdf.worker.min.mjs");
globalThis.DataMuzzle = { pdfjs: lib };
for (const f of ["detector/runtime.js", "detector/detector.js", "detector/table-rules.js", "detector/tables.js", "core/placeholder.js", "core/strings.js", "core/vault.js", "core/named.js", "core/people.js", "core/reading.js", "core/plan.js", "core/titles.js", "core/document.js",
  "reader/zip.js", "reader/sheet.js", "reader/word.js", "reader/pdf.js", "reader/reader.js", "content/documents.js", "content/files.js"]) await import(join(EXT, f));
const { Vault, document: { scan }, reader: { read, write }, office: { pack, Zip }, sheet, strings, documents: { looksLikeOne, isDocument } } = globalThis.DataMuzzle;

const load = (name) => new Uint8Array(readFileSync(join(FILES, name)));
const text = (doc) => doc.groups.map((g) => g.map((r) => r.map((i) => (i < 0 ? "" : doc.cells[i])).join("|")).join("\n")).join("\n\n");
const notes = (doc) => [...doc.notes.keys()].sort();
/** Read, mask, write. For Excel and Word the copy is read again, and has to say the same. */
async function mask(bytes) {
  const doc = await read(bytes), found = await scan(doc, new Vault("KQT"), new Set(), {}, async () => {}), made = await write(doc, found.cells());
  const raw = made.ext === "txt" ? new TextDecoder().decode(made.bytes) : (await Promise.all(new Zip(made.bytes).names(/./).map(async (n) => new TextDecoder().decode(await new Zip(made.bytes).unpack(n))))).join("\n");
  return { doc, made, raw, items: found.items, again: made.ext === "txt" ? null : await read(made.bytes) };
}
const refuses = (bytes, reason) => assert.rejects(async () => { await read(bytes); }, (e) => { assert.equal(e.reason, reason, e.stack); return true; });

// ---------------------------------------------------------------- the sample files
const PEOPLE = ["Trabelsi", "Mehdi", "Nejla", "Ben Salah", "Hatem", "Jlassi", "8452196", "7123455", "5998877", "1234567-01", "08006012345678901217", "14043123456789012345", "tournesol", "marguerite", "1985", "1990", "1979"];
for (const name of ["paie-fr.xlsx", "paie-fr-lo.xlsx"]) test(`${name}: visible cells are masked, hidden places are left out and named`, async () => {
  const { doc, raw, again } = await mask(load(name));
  for (const s of [...PEOPLE.filter((p) => p !== "Hatem"), "girafe77", "55667788", "Gharbi", "6111222", "Dupont", "Camille", "Martin", "98 452 117", "Karim", "Confidentiel", "31121"]) assert.ok(!raw.includes(s), `${s} is in the copy`);
  for (const s of ["État de paie", "Salaire brut", "1850.5", "1520.25", "980.4", "compta", "Mot de\npasse", "123456789012"]) assert.ok(raw.includes(s), `${s} is missing`);
  assert.deepEqual(notes(doc), ["author", "comments", "formulas", "headers", "hiddenCells", "hiddenSheets"]);
  assert.deepEqual(doc.notes.get("hiddenSheets").names, ["Prêts Dupont", "Archives"]);
  assert.deepEqual(doc.notes.get("author").names, ["Olfa Jlassi"]);
  assert.equal(doc.notes.get("hiddenCells").n, 3);   // a column, a row, and a cell with the format ;;;
  assert.deepEqual(notes(again), []);
  assert.deepEqual(again.groups.map((g) => g.length), doc.groups.map((g) => g.length));
});
test("Arabic payroll: right to left, titles stay", async () => {
  const { raw, again, made } = await mask(load("ajour-ar.xlsx"));
  for (const s of ["محمد", "نجلاء", "08452196", "98452117", "08006012345678901217"]) assert.ok(!raw.includes(s), s);
  for (const s of ["الاسم واللقب", "رقم بطاقة التعريف", "الأجر الصافي", "1520.25", 'rightToLeft="1"']) assert.ok(raw.includes(s), s);
  assert.equal(made.ext, "xlsx");
  assert.match(text(again), /1\|\[NAME_KQT\d\]\|\[ID_KQT\d\]\|\[PHONE_KQT\d\]\|محاسب\|1520\.25\|\[BANK_KQT\d\]/);
});
test("a sheet with nothing private: nothing found, nothing to warn about", async () => {
  const { doc, items } = await mask(load("tva.xlsx"));
  assert.deepEqual([items, notes(doc)], [[], []]);
});
for (const name of ["contrat-fr.docx", "contrat-fr-lo.docx"]) test(`${name}: words cut into runs, tables, boxes, changes and hidden text`, async () => {
  const { doc, raw, again } = await mask(load(name));
  for (const s of ["Trabelsi", "Mehdi", "Nejla", "Ben Salah", "07123455", "1990", "98 452 117", "Zouari", "55 667 788", "tournesol", "marguerite", "Khaldoun", "Marseille", "girafe77", "22345678", "Karim", "Jlassi", "secret.lien"]) assert.ok(!raw.includes(s), `${s} is in the copy`);
  for (const s of ["Contrat de travail", "Mot de passe", "compta", "1 850,500 DT", "Écrire à la paie"]) assert.ok(raw.includes(s), `${s} is missing`);
  for (const k of ["author", "comments", "deleted", "headers", "hiddenText"]) assert.ok(doc.notes.has(k), k);
  assert.deepEqual(notes(again), []);
  assert.equal(text(again).replaceAll("• ", ""), text(doc).replace(/\n\n$/, ""));
});
test("Arabic Word file", async () => {
  const { raw } = await mask(load("attestation-ar.docx"));
  for (const s of ["محمد", "الطرابلسي", "نجلاء", "08452196", "98452117", "قمر"]) assert.ok(!raw.includes(s), s);
  for (const s of ["شهادة عمل", "محاسبًا", "كلمة السر"]) assert.ok(raw.includes(s), s);
});
test("a payslip as PDF: lines and columns, a form field, invisible text, a page that is a picture", async () => {
  const { doc, raw, made } = await mask(load("bulletin-fr.pdf"));
  assert.equal(made.ext, "txt");
  for (const s of ["Trabelsi", "Mehdi", "08452196", "1234567-01", "0123456789012", "Khaldoun", "tournesol", "marguerite", "Nejla", "22 345 678", "Karim", "55 667 788", "Jlassi"]) assert.ok(!raw.includes(s), `${s} is in the copy`);
  assert.ok(raw.includes("Retenue CNSS\t1 850,500\t9,18 %\t169,876\nImpôt\t\t\t160,374\nNet à payer\t\t\t1 520,250"), raw);
  assert.deepEqual(notes(doc), ["author", "pages", "pictures"]);
  assert.deepEqual(doc.notes.get("pages").names, ["2"]);
});
for (const name of ["ajour-ar.pdf", "attestation-ar.pdf"]) test(`${name}: Arabic comes out in reading order, lam-alef included`, async () => {
  const doc = await read(load(name)), before = text(doc);
  assert.ok(before.includes("نجلاء بن صالح"), before);
  assert.ok(before.includes("الاسم") && !before.includes("االسم"), before);
  const { raw } = await mask(load(name));
  for (const s of ["نجلاء", "محمد", "الطرابلسي", "08452196", "98452117", "قمر"]) assert.ok(!raw.includes(s), `${s} in ${raw}`);
});
test("narrow columns printed over each other in a PDF: numbers are still told apart", async () => {
  const { raw } = await mask(load("serre-ar.pdf"));
  for (const s of ["نجلاء", "محمد", "08452196", "08006012345678901217", "14043123456789012345", "98452117"]) assert.ok(!raw.includes(s), `${s} in ${raw}`);
});
test("a contract as PDF", async () => {
  const { raw } = await mask(load("contrat-fr.pdf"));
  for (const s of ["Trabelsi", "Nejla", "07123455", "98 452 117", "tournesol", "marguerite", "Khaldoun"]) assert.ok(!raw.includes(s), `${s} in ${raw}`);
  assert.ok(raw.includes("Salaire : 1 850,500 DT par mois."), raw);
});

// ---------------------------------------------------------------- files that are refused
test("what can't be read is refused, with the reason", async () => {
  for (const [name, reason] of [["scan.pdf", "scan"], ["verrouille.pdf", "password"], ["ancien.xls", "format"], ["tva.ods", "format"]]) await refuses(load(name), reason);
  const box = new Uint8Array(4096); box.set([0xd0, 0xcf, 0x11, 0xe0, 0xa1, 0xb1, 0x1a, 0xe1]); box.set([..."EncryptedPackage"].flatMap((c) => [c.charCodeAt(0), 0]), 1024);
  await refuses(box, "password");
  await refuses(new TextEncoder().encode("{\\rtf1 hello}"), "format");
  await refuses(new TextEncoder().encode("Nom;CIN\nTrabelsi;08452196"), "format");
  await refuses(new Uint8Array(0), "format");
  await refuses(new TextEncoder().encode("%PDF-1.7\nnothing"), "damaged");
  await refuses(await pack([["readme.txt", "a plain zip"]]), "format");
  assert.deepEqual(["why.format", "why.password", "why.damaged", "why.large", "why.slow", "why.scan", "why.garbled", "why.empty", "why.copy"].filter((k) => strings.STRINGS[k]?.length !== 3), []);
});
test("documents are known by name, by type and by their first bytes", () => {
  for (const n of ["a.xlsx", "a.XLS", "a.xlsm", "a.docx", "a.doc", "a.docm", "a.pdf", "a.rtf", "a.odt", "a.pptx", "a.ppt"]) assert.ok(isDocument({ name: n, type: "" }), n);
  for (const n of ["a.csv", "a.txt", "a.png", "a.docs.md", "a"]) assert.ok(!isDocument({ name: n, type: "" }), n);
  assert.ok(isDocument({ name: "blob", type: "application/pdf" }));
  for (const f of ["paie-fr.xlsx", "scan.pdf", "ancien.xls", "contrat-fr.docx"]) assert.ok(looksLikeOne(load(f)), f);
  assert.ok(!looksLikeOne(new TextEncoder().encode("Nom;CIN\n")));
});

// ---------------------------------------------------------------- hostile files
const W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"', S = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"';
const rels = (...list) => `<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${list.map(([id, type, target, mode]) => `<Relationship Id="${id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/${type}" Target="${target}"${mode ? ` TargetMode="${mode}"` : ""}/>`).join("")}</Relationships>`;
const book = (rows, { around = "", strings: si, styles, more = [], links = [] } = {}) => pack([["_rels/.rels", rels(["r1", "officeDocument", "xl/workbook.xml"])],
  ["xl/workbook.xml", `<workbook ${S}><sheets><sheet name="F" sheetId="1" r:id="r1"/></sheets></workbook>`],
  ["xl/_rels/workbook.xml.rels", rels(["r1", "worksheet", "worksheets/s.xml"], ...(si ? [["r2", "sharedStrings", "ss.xml"]] : []), ...(styles ? [["r3", "styles", "st.xml"]] : []), ...links)],
  ["xl/worksheets/s.xml", `<worksheet ${S}><sheetData>${rows}</sheetData>${around}</worksheet>`], ...(si ? [["xl/ss.xml", `<sst ${S}>${si}</sst>`]] : []), ...(styles ? [["xl/st.xml", `<styleSheet ${S}>${styles}</styleSheet>`]] : []), ...more]);
const word = (body) => pack([["_rels/.rels", rels(["r1", "officeDocument", "word/document.xml"])], ["word/document.xml", `<w:document ${W}><w:body>${body}</w:body></w:document>`]]);
const str = (ref, s) => `<c r="${ref}" t="inlineStr"><is><t>${s}</t></is></c>`;

/** A zip whose one part unpacks to `size` zeros, while its header says 10. */
function bomb(size) {
  const packed = deflateRawSync(Buffer.alloc(size)), name = Buffer.from("_rels/.rels"), local = Buffer.alloc(30), central = Buffer.alloc(46), end = Buffer.alloc(22);
  local.writeUInt32LE(0x04034b50, 0); local.writeUInt16LE(8, 8); local.writeUInt32LE(packed.length, 18); local.writeUInt32LE(10, 22); local.writeUInt16LE(name.length, 26);
  central.writeUInt32LE(0x02014b50, 0); central.writeUInt16LE(8, 10); central.writeUInt32LE(packed.length, 20); central.writeUInt32LE(10, 24); central.writeUInt16LE(name.length, 28);
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(1, 8); end.writeUInt16LE(1, 10); end.writeUInt32LE(46 + name.length, 12); end.writeUInt32LE(30 + name.length + packed.length, 16);
  return new Uint8Array(Buffer.concat([local, name, packed, central, name, end]));
}
test("a zip bomb stops at the limit", async () => {
  const file = bomb(300_000_000), t = performance.now();
  assert.ok(file.length < 400_000);
  await refuses(file, "large");
  assert.ok(performance.now() - t < 5000);
});
test("XML that defines its own entities is refused", async () => {
  await refuses(await pack([["_rels/.rels", '<!DOCTYPE x [<!ENTITY a "aaaaaaaaaa">]><Relationships/>']]), "damaged");
});
test("a file cut short anywhere, or with bytes changed, is read or refused, never half read without a word", async () => {
  let seed = 3;
  const rnd = (n) => { seed = (Math.imul(seed, 48271) >>> 0) % 0x7fffffff; return seed % n; };
  for (const name of ["paie-fr.xlsx", "contrat-fr.docx", "bulletin-fr.pdf"]) {
    const whole = load(name);
    for (let n = 0; n < 12; n++) {
      const b = n % 2 ? whole.slice(0, rnd(whole.length)) : whole.slice();
      if (!(n % 2)) for (let k = 0; k < 20; k++) b[rnd(b.length)] = rnd(256);
      const got = await read(b).then((d) => d.cells.length > 0, (e) => e.message);
      assert.ok(got === true || typeof got === "string", `${name} ${n}`);
    }
  }
});
test("cells that contradict each other are refused", async () => {
  for (const rows of [`<row r="1">${str("A1", "a")}${str("A1", "b")}</row>`, `<row r="1">${str("B7", "a")}</row>`, `<row r="2">${str("A2", "a")}</row><row r="1">${str("A1", "b")}</row>`, '<row r="1"><c r="A1" t="s"><v>length</v></c></row>', '<row r="1"><c r="A1" t="s"><v>9</v></c></row>'])
    await refuses(await book(rows, { strings: "<si><t>x</t></si>" }), "damaged");
});
test("a value under a merged cell is hidden from the eye: left out", async () => {
  const doc = await read(await book(`<row r="1">${str("A1", "Titre")}${str("B1", "girafe77")}</row><row r="2">${str("A2", "vu")}</row>`, { around: '<mergeCells count="1"><mergeCell ref="A1:C1"/></mergeCells>' }));
  assert.equal(text(doc), "F\n\nTitre\nvu");
  assert.deepEqual(notes(doc), ["hiddenCells"]);
});
test("a sheet too wide and too long for a table is refused, not unrolled", async () => {
  const col = (n) => { let s = ""; for (; n > 0; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + ((n - 1) % 26)) + s; return s; };
  await refuses(await book(Array.from({ length: 1600 }, (_, i) => `<row r="${i * 2 + 1}">${str(`${col(i * 2 + 1)}${i * 2 + 1}`, "x")}</row>`).join("")), "large");
});
test("numbers as Excel shows them", () => {
  const { plainNumber, formatOf, inPattern, shownDate, sheetName } = sheet;
  for (const [v, want] of [["8452196", "8452196"], ["1.20045678901235E+19", "12004567890123500000"], ["1.23456789012E11", "123456789012"], ["1E-3", "0.001"], ["-2.5E3", "-2500"], ["0.30000000000000004", "0.30000000000000004"], ["1850.5", "1850.5"], ["abc", "abc"]]) assert.equal(plainNumber(v), want, v);
  for (const [n, code, want] of [["8452196", "00000000", "08452196"], ["612345678", '0#" "##" "##" "##" "##', "06 12 34 56 78"], ["98452117", '00\\ 000\\ 000', "98 452 117"], ["2850578006084", '0" "00" "00" "00" "000" "000', "2 85 05 78 006 084"], ["12", "0000-0000", "0000-0012"], ["1234567890", "00000000", "1234567890"]])
    assert.equal(inPattern(n, formatOf(170, code).pattern), want, code);
  for (const code of ["General", "0", "0.00", "#,##0.00", "#,##0.000\\ [$DT-40C]", "0%", "0.00E+00", '#,##0.00" DT"', "@"]) { const f = formatOf(170, code); assert.ok(!f.date && !f.time && !f.pattern && !f.hidden, code); }
  for (const code of ["dd/mm/yyyy", "[$-40C]d mmmm yyyy;@", "yyyy\\-mm\\-dd", "mmm-yy", "d/m/yyyy h:mm"]) assert.ok(formatOf(170, code).date, code);
  for (const code of ["h:mm", "[h]:mm:ss", "mm:ss.0"]) { const f = formatOf(170, code); assert.ok(f.time && !f.date, code); }
  assert.ok(formatOf(170, ";;;").hidden);
  assert.deepEqual([shownDate(31121.5, 1900, false), shownDate(0, 1900, false)], ["15/03/1985", "00/01/1900"]);
  assert.deepEqual([shownDate(31121, 1900), shownDate(31121.5, 1900), shownDate(29659, 1904), shownDate(1, 1900), shownDate(0.25, 1900)], ["15/03/1985", "15/03/1985 12:00", "15/03/1985", "01/01/1900", "06:00"]);
  const used = new Set();
  assert.deepEqual(["[NAME_KQT1]", "[NAME_KQT1]", "a/b:c", "", "x".repeat(40)].map((n) => sheetName(n, used)), ["NAME_KQT1", "NAME_KQT1 (2)", "a b c", "Sheet", "x".repeat(31)]);
});
test("a number with its zeros in the format is found, and stays readable when it is no secret", async () => {
  const file = await book('<row r="1"><c r="A1" t="inlineStr"><is><t>CIN</t></is></c><c r="B1" t="inlineStr"><is><t>Code</t></is></c></row><row r="2"><c r="A2" s="1"><v>452196</v></c><c r="B2" s="2"><v>42</v></c></row>',
    { styles: '<numFmts count="2"><numFmt numFmtId="170" formatCode="00000000"/><numFmt numFmtId="171" formatCode="0000"/></numFmts><cellXfs count="3"><xf numFmtId="0"/><xf numFmtId="170"/><xf numFmtId="171"/></cellXfs>' });
  const { raw } = await mask(file);
  assert.ok(!raw.includes("452196"), raw);
  assert.ok(raw.includes("0042"), raw);
});
test("formulas go, their results stay, and names inside formulas are not copied", async () => {
  const { doc, raw } = await mask(await book('<row r="1"><c r="A1" t="str"><f>IF(B1="Mehdi Trabelsi","oui","non")</f><v>oui</v></c><c r="B1"><f>SUM([1]Paie!A1:A9)</f><v>12.5</v></c></row>'));
  assert.ok(raw.includes("oui") && raw.includes("12.5") && !raw.includes("Trabelsi") && !raw.includes("Paie"), raw);
  assert.deepEqual(notes(doc), ["formulas"]);
});
test("macros, pivot data, pictures and files inside are named", async () => {
  const doc = await read(await book(`<row r="1">${str("A1", "vu")}</row>`, { links: [["r8", "vbaProject", "vbaProject.bin"]], more: [["xl/vbaProject.bin", "x"], ["xl/pivotCache/pivotCacheRecords1.xml", "<x/>"],
    ["xl/worksheets/_rels/s.xml.rels", rels(["a", "drawing", "../d.xml"], ["b", "oleObject", "../o.bin"], ["c", "comments", "../c.xml"], ["d", "hyperlink", "https://other.example/secret", "External"])]] }));
  assert.deepEqual(notes(doc), ["comments", "files", "macros", "pictures", "pivot"]);
});
test("Word: names that JavaScript knows, deep nesting, and text in unknown wrappers", async () => {
  assert.equal(text(await read(await word("<w:p><w:constructor/><w:toString/><w:r><w:t>vu</w:t></w:r><w:nouveau><w:r><w:t> aussi</w:t></w:r></w:nouveau></w:p>"))), "vu aussi");
  await refuses(await word(`<w:p>${"<w:sdt><w:sdtContent>".repeat(300)}<w:r><w:t>x</w:t></w:r>${"</w:sdtContent></w:sdt>".repeat(300)}</w:p>`), "damaged");
});
test("Word: a table inside a cell is a table of its own; merged cells keep the columns in step", async () => {
  const cell = (s, props = "") => `<w:tc><w:tcPr>${props}</w:tcPr>${s.startsWith("<") ? s : `<w:p><w:r><w:t>${s}</w:t></w:r></w:p>`}</w:tc>`, row = (...c) => `<w:tr>${c.join("")}</w:tr>`;
  const inner = `<w:tbl>${row(cell("Login"), cell("Mot de passe"))}${row(cell("compta"), cell("tournesol"))}</w:tbl><w:p/>`;
  const file = await word(`<w:tbl>${row(cell("Accès", '<w:gridSpan w:val="2"/>'), cell("Note"))}${row(cell("a"), cell(inner), cell("b"))}</w:tbl>`);
  assert.equal(text(await read(file)), "Accès||Note\na||b\n\nLogin|Mot de passe\ncompta|tournesol");
  assert.ok(!(await mask(file)).raw.includes("tournesol"));
});
test("text that looks like markup or a formula stays text", async () => {
  const { raw, again } = await mask(await book(`<row r="1">${str("A1", "&lt;b&gt;&amp;amp; \"x\"")}${str("B1", "=HYPERLINK(1)")}</row>`));
  assert.equal(again.cells[1], '<b>&amp; "x"');
  assert.ok(!raw.includes("<f>"));
});
test("PDF.js is the published package, byte for byte", () => {
  for (const [ours, theirs] of [["pdf.min.mjs", "legacy/build/pdf.min.mjs"], ["pdf.worker.min.mjs", "legacy/build/pdf.worker.min.mjs"], ["LICENSE", "LICENSE"]])
    assert.ok(readFileSync(join(EXT, "vendor/pdfjs", ours)).equals(readFileSync(join(here, "../node_modules/pdfjs-dist", theirs))), ours);
  assert.deepEqual(readdirSync(join(EXT, "vendor")), ["pdfjs"]);
});

// ---------------------------------------------------------------- found by reviewers who did not write this
test("a PDF table cut by the end of the page, a sum or a line across it keeps its titles; labels stay with their amounts", async () => {
  const { raw } = await mask(load("releve-fr.pdf"));
  for (const s of ["Zribi", "Nabiha", "Ghozzi", "Hammami", "Zoubeir", "Mzoughi", "Khelifi", "Saidani", "Bejaoui", "tournesol", "caravane", "perroquet", "girafe", "noisette", "cannelle"]) assert.ok(!raw.includes(s), `${s} in ${raw}`);
  for (const s of ["N°\tNom\tPrénom\tMot de passe\tNet", "]\t1 410,000", "2 500,650", "Ventes de marchandises et prestations de services\t125 430,500", "Résultat net de l'exercice après impôt\t31 345,375"]) assert.ok(raw.includes(s), `${s} not in ${raw}`);
});
test("a PDF form reads as the page shows it; a row centred over two lines, a cell under two titles and two cells read as one word", async () => {
  const { raw } = await mask(load("fiche-fr.pdf"));
  for (const s of ["Ghozzi", "Hsouna", "tournesol", "caravane", "Zribi", "Nabiha", "544", "021 17", "123", "456 91", "Mzoughi", "Khelifi", "90 05", "91 11", "08005422058791589062", "143361"]) assert.ok(!raw.includes(s), `${s} in ${raw}`);
  for (const s of [/Nom et prénom\t\[NAME/, /Mot de passe\t\[SECRET/, /Ville\tNabeul/, /☒ ?\t?CDI\t☐ ?\t?CDD/, /N° Sécurité sociale/, /1 785,70/, /1,825\.482\t\[BANK/]) assert.match(raw, s);
});
/** A PDF from what a program would draw, page by page: text in Helvetica of 10 points, where a digit is 5.56 wide. */
function pdf(draw, page = "", means = {}) {   // means: { a: "ش" }, what a letter stands for in the font
  const pages = [draw].flat(), at = [], parts = ["<</Type/Catalog/Pages 2 0 R>>", `<</Type/Pages/Kids[${pages.map((_, n) => `${4 + 2 * n} 0 R`).join(" ")}]/Count ${pages.length}>>`, "<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding" + (Object.keys(means).length ? `/ToUnicode ${4 + 2 * [draw].flat().length} 0 R>>` : ">>"),
    ...pages.flatMap((d, n) => [`<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]${page}/Contents ${5 + 2 * n} 0 R/Resources<</Font<</F 3 0 R/B<</Type/Font/Subtype/Type1/BaseFont/Helvetica-Bold/Encoding/WinAnsiEncoding>>>>>>>>`, `<</Length ${d.length}>>stream\n${d}\nendstream`])];
  const hex = (c, n) => c.charCodeAt(0).toString(16).padStart(n, "0"), map = `1 begincodespacerange <00> <ff> endcodespacerange ${Object.keys(means).length} beginbfchar ${Object.entries(means).map(([c, u]) => `<${hex(c, 2)}> <${hex(u, 4)}>`).join(" ")} endbfchar`;
  if (Object.keys(means).length) parts.push(`<</Length ${map.length}>>stream\n${map}\nendstream`);
  let out = "%PDF-1.4\n";
  parts.forEach((o, n) => { at.push(out.length); out += `${n + 1} 0 obj\n${o}\nendobj\n`; });
  return Uint8Array.from(`${out}xref\n0 ${parts.length + 1}\n0000000000 65535 f \n${at.map((n) => `${String(n).padStart(10, "0")} 00000 n \n`).join("")}trailer<</Size ${parts.length + 1}/Root 1 0 R>>\nstartxref\n${out.length}\n%%EOF`, (c) => c.charCodeAt(0));
}
const HELVETICA = { "ilj": 2.22, " .,;:!/tfI": 2.78, "r-": 3.33, "cksvxyzJ": 5, "FTZ": 6.11, "ABEKPSVXY": 6.67, "wCDHNRU": 7.22, "GOQ": 7.78, "mM": 8.33, "@": 10.15 };
const width = (s) => [...s].reduce((n, c) => n + (Object.entries(HELVETICA).find(([some]) => some.includes(c))?.[1] ?? 5.56), 0);
const put = (x, y, s) => `BT /F 10 Tf 1 0 0 1 ${x} ${y} Tm (${s}) Tj ET\n`;
const TIGHT = [[[50, "Nom"], [120, "CIN"], [190, "Fonction"]], [[50, "Zouaghi"], [147.1, "9412783"], [190, "Coupeur"]], [[50, "Kchaou"], [147.1, "4718825"], [190, "Magasinier"]]];
const lines = (rows, one) => rows.map((r, n) => r.map(([x, s]) => one(x, 800 - 14 * n, s)).join("")).join("");
test("a PDF table with hardly any room between its columns keeps them apart, however the program wrote it", async () => {
  const want = "Nom|CIN|Fonction\nZouaghi|9412783|Coupeur\nKchaou|4718825|Magasinier", title = put(50, 830, "Etat du personnel de la soci\\351t\\351 au mois de novembre");
  assert.ok(text(await read(pdf(lines(TIGHT, put)))).endsWith(want), "a piece of text for each cell");
  assert.ok(text(await read(pdf(title + lines(TIGHT, put)))).endsWith(want), "and words with spaces above");
  const jump = (rows) => rows.map((r, n) => `BT /F 10 Tf 1 0 0 1 50 ${800 - 14 * n} Tm [${r}] TJ ET\n`).join("");
  assert.ok(text(await read(pdf(title + jump(["(Nom) -4889 (CIN) -5278 (Fonction)", "(Zouaghi) -6100 (9412783) -398 (Coupeur)", "(Kchaou) -6322 (4718825) -398 (Magasinier)"])))).endsWith(want), "one piece of text for a row");
  const word = (x, y, s) => put(x, y, s) + put(x + { Nom: 21.11, CIN: 17.22, Fonction: 38.35, Zouaghi: 36.13, Kchaou: 33.91, Coupeur: 37.24, Magasinier: 48.36 }[s] || x + 38.92, y, " ");
  assert.ok(text(await read(pdf(title + lines(TIGHT.map((r) => r.map(([x, s]) => [x === 147.1 ? 142 : x, s])), word)))).endsWith(want), "a space after each cell, as Word writes it");
  const cut = [[[50, "PRENOM"], [92.2, "C.I.N"]], [[50, "Wided"], [92.2, "09412783"]], [[50, "Oumaima K"], [92.2, "12846091"]]];
  assert.equal(text(await read(pdf(put(50, 830, "Etat du personnel") + lines(cut, put)))).split("\n\n").at(-1), "PRENOM|C.I.N\nWided|09412783\nOumaima K|12846091", "names cut off where the next cell starts");
});
test("a PDF whose words are placed one by one stays text, and spaced letters stay a word", async () => {
  const at = { Le: 50, bureau: 63.9, ferme: 97.9, en: 126.2, "ao\\373t.": 140.1 }, words = Object.entries(at).map(([s, x]) => [x, s]);
  assert.equal(text(await read(pdf(lines([words, [[50, "Merci"], [77.8, "de"], [91.7, "votre"], [116.7, "visite."]]], put)))), "Le bureau ferme en août.\nMerci de votre visite.");
  assert.equal(text(await read(pdf("BT /F 10 Tf 1.4 Tc 1 0 0 1 50 800 Tm (Nom : Zetax Lougla) Tj 0 Tc ET\n" + put(50, 780, "Net 12 dinars")))), "Nom : Zetax Lougla\nNet 12 dinars");
  assert.equal(text(await read(pdf(put(50, 800, "Adresse") + put(50.4, 800.2, "Adresse") + put(50, 780, "Net 12 dinars")))), "Adresse\nNet 12 dinars", "drawn twice, to look bold");
});
/** Figures that end at x, as they stand in a cell. */
const right = (x, s) => [+(x - [...s].reduce((n, c) => n + (/\d/.test(c) ? 5.56 : c === "%" ? 8.89 : 2.78), 0)).toFixed(2), s];
const BOOK = [[50, "Mat."], [80, "Nom"], [180, "N\\351 le"], [250, "Brut"], [330, "Net"]], one = (n, name, born, gross, net) => [right(74, n), [80, name], right(244, born), right(324, gross), right(404, net)];
const LEFT = ["Loupanoul", "Bagogir", "Zetaxel", "10/04/2003", "28/10/1964", "09/03/1971"];
test("a PDF payroll book with a line for each department: the titles go on, and figures stay below their titles", async () => {
  const rows = [BOOK, [[50, "Service Production"]], one("12", "Loupanoul L.", "10/04/2003", "1 850,250", "1 500,100"), [[50, "Service Vente"]], one("14", "Bagogir B.", "28/10/1964", "1 210,332", "998,250"),
    [[50, "Total du service"], right(324, "3 060,582"), right(404, "2 498,350")], [[50, "Service Achats"]], one("15", "Zetaxel R.", "09/03/1971", "950,500", "810,750")];
  const { raw } = await mask(pdf(lines(rows, put) + put(120, 676, "Page 1")));
  for (const s of LEFT) assert.ok(!raw.includes(s), `${s} in ${raw}`);
  for (const s of ["Mat.\tNom\tNé le\tBrut\tNet", "\t1 210,332\t998,250", "Total du service\t\t\t3 060,582\t2 498,350", "\t950,500\t810,750", "Page 1"]) assert.ok(raw.includes(s), `${s} not in ${raw}`);
});
test("a PDF payslip: a column that is empty on a page keeps its place, and a page printed on its side is turned", async () => {
  const titles = [[50, "Code"], [90, "Rubrique"], [200, "Base"], [270, "Taux"], [330, "Gain"], [400, "Retenue"]], row = (code, name, base, rate, gain, cut) => [[50, code], [90, name], ...[[240, base], [310, rate], [370, gain], [450, cut]].filter(([, v]) => v).map(([x, v]) => right(x, v))];
  const first = [titles, row("100", "Salaire de base", "1 980,345", "", "4 168,341", ""), row("500", "Retenue CNSS", "4 249,502", "9,18%", "", "363,756")], next = [row("510", "IRPP", "4 561,273", "", "", "357,952"), row("520", "CSS", "4 192,462", "", "", "25,380")];
  const want = ["100|Salaire de base|1 980,345||4 168,341|", "500|Retenue CNSS|4 249,502|9,18%||363,756", "510|IRPP|4 561,273|||357,952", "520|CSS|4 192,462|||25,380"];
  const got = text(await read(pdf([lines(first, put), lines(next, put)])));
  for (const s of want) assert.ok(got.includes(s), `${s} not in\n${got}`);
  const side = (x, y, s) => `BT /F 10 Tf 0 1 -1 0 ${800 - y + 60} ${x} Tm (${s}) Tj ET\n`;
  for (const file of [pdf(lines(first, side)), pdf(lines(first, put), "/Rotate 90"), pdf(lines(first, put), "/Rotate 270")]) { const turned = text(await read(file)); assert.ok(turned.includes("Code|Rubrique|Base|Taux|Gain|Retenue\n" + want[0]), turned); }
});
test("a PDF with a second table whose titles happen to fit into the first, and two sums below each other", async () => {
  const costs = ["Loyer", "Eau", "Gaz", "Poste", "Papier", "Encre", "Timbres", "Taxi", "Divers"].map((s, n) => [[50, `C${n + 1}`], [80, s], right(300, "120,500")]);
  const rows = [[[50, "Code"], [80, "Charge"], [262, "Montant"]], ...costs, [], [[98, "Salari\\351"], [204, "N\\351 le"], [262, "CIN"]], [[52, "Oumaima Gharsallah"], [190, "12/04/1987"], [255, "2846091"]], [[52, "Wided Ouertanou"], [190, "03/11/1979"], [255, "4718825"]]];
  const { raw } = await mask(pdf(lines(rows, put)));
  for (const s of ["Gharsallah", "Ouertanou", "12/04/1987", "03/11/1979", "2846091", "4718825"]) assert.ok(!raw.includes(s), `${s} in ${raw}`);
  assert.ok(raw.includes("Salarié\tNé le\tCIN") && /C9\tDivers\t+120,500/.test(raw), raw);
  const book = [[[50, "Mat."], [90, "Nom"], [170, "Qualification"], [282, "Brut"], [366, "Net"]], ...["11", "12", "13"].map((n) => [[50, n], [90, "Zetaxel"], [170, "Agent"], right(300, "1 850,250"), right(380, "1 500,100")]),
    [[50, "Sous-total Production du mois"], right(300, "5 550,750"), right(380, "4 500,300")], [[50, "Total de la soci\\351t\\351 du mois"], right(300, "9 990,125"), right(380, "8 880,375")]];
  const got = text(await read(pdf(lines(book, put))));
  for (const s of ["Sous-total Production du mois|||5 550,750|4 500,300", "Total de la société du mois|||9 990,125|8 880,375"]) assert.ok(got.includes(s), got);
});
test("a PDF form with its title in the middle, a bold value before a comma, justified lines and tables without room between them", async () => {
  const form = await mask(pdf(put(200, 800, "FICHE DE RENSEIGNEMENTS") + [["Mot de passe", 60], ["Tournesol!6957aB", 60], ["Nom et pr\\351nom", 60], ["Vorlane-Dupertuis Milka", 60]].map(([s, x], n) => put(x, 770 - 20 * n, s)).join("")));
  assert.ok(!/Tournesol|Vorlane|Dupertuis/.test(form.raw) && form.raw.includes("Nom et prénom"), form.raw);
  // LibreOffice starts a new piece of text where bold begins or ends
  const run = (y, ...pieces) => { let x = 50; return pieces.map((s) => { const at = x; x += width(s) + 0.2; return put(at.toFixed(2), y, s); }).join(""); };
  const bold = await mask(pdf(run(800, "Nous certifions que la date du dossier est le ", "12/04/1987", ", et la suite dit que son") + run(786, "mot de passe pour le portail de la CNSS est ") + run(772, "mXq@5550aB", ". Il change bientot.")));
  assert.ok(!bold.raw.includes("mXq@5550aB") && !bold.raw.includes("\t"), bold.raw);
  const far = (y, words) => { let x = 50; return words.map((s) => { const at = x; x += width(s) + 14; return put(at.toFixed(2), y, s); }).join(""); };
  const wide = await mask(pdf(far(800, ["Le", "salaire", "de", "Monsieur"]) + far(786, ["Feltane", "Zorvan", "est", "viré"].map((s) => s.replace("é", "\\351")))));
  assert.ok(!wide.raw.includes("Feltane") && !wide.raw.includes("\t"), wide.raw);
  // the titles of the second table fit into the first, and stand below its sums
  const two = await mask(pdf(lines([[[42, "Site"], [90, "Service"], [186, "Agent"], [280, "Solde"], [348, "CSS"], [425, "Fin"]], ...["17", "18"].map((n) => [[42, n], [90, "Vente"], [186, "Exemple"], [280, "4 470,688"], [348, "454,165"], [425, "16/12/2026"]]),
    [[42, "Total"], [280, "23 450,159"], [348, "7 260,199"]], [[42, "Sous-total"], [280, "38 437,811"], [348, "17 116,694"]],
    [[42, "Assur\\351"], [186, "Adresse mail"], [362, "Date de naissance"]], ...[["Z. Hela", "hela@exemple.tn", "18/10/1990"], ["F. Sonda", "sonda@exemple.tn", "19/10/1991"], ["Zorvan Oumaima", "zorvan.oumaima@exemple.tn", "24/02/1974"], ["Feltane Ahmed", "ahmed@exemple.tn", "25/02/1975"]].map((r) => r.map((v, n) => [[42, 186, 362][n], v]))], put)));
  for (const s of ["Zorvan", "Feltane", "18/10/1990", "19/10/1991", "24/02/1974", "25/02/1975", "@exemple"]) assert.ok(!two.raw.includes(s), `${s} in ${two.raw}`);
  // titles right below another table, with the name of a section between them and their rows
  const banks = ["BIAT", "STB"].map((b) => [[46, b], [123, "2561597605"], [248, "3 966,592"], [316, "713,248"], [384, "1 992,969"]]), staff = [["Zorvan Milka", "18/05/1964", "157"], ["Feltane Ahmed", "07/01/1986", "208"]];
  const three = await mask(pdf(lines([[[46, "Banque"], [123, "Compte"], [248, "D\\351bit"], [316, "Cr\\351dit"], [384, "Solde"]], ...banks, [[46, "Salari\\351"], [161, "RIB"], [298, "Date de naissance"], [390, "Jours"]], [[46, "Service Production"]], ...staff.map(([a, b, c]) => [[46, a], [161, "04 199 9669048645010 46"], [298, b], [404, c]])], put)));
  for (const s of ["Zorvan", "Feltane", "18/05/1964", "07/01/1986"]) assert.ok(!three.raw.includes(s), `${s} in ${three.raw}`);
  assert.ok(three.raw.includes("\n\nSalarié\tRIB\tDate de naissance\tJours\nService Production"), three.raw);
  // below an empty line, a table with a column more, that goes on over the page
  const codes = (a, b) => [[101, a], [181, b], [264, "Vente"], [358, "Exemple"]], four = await mask(pdf([lines([[[171, "Agent"], [286, "Entr\\351e"], [361, "Banque"]], ...["STB", "BNA", "UIB"].map((b) => [[171, "Exemple"], [286, "09/03/2008"], [361, b]]), [], [[101, "MDP"], [181, "Date de naissance"], [264, "Service"], [358, "Agent"]], codes("Tourn#9670Zt", "27/05/1982")], put), lines([codes("Tourn*1625Zt", "14/12/1961"), codes("Tourn!9237x", "11/02/1973")], put)]));
  for (const s of ["Tourn", "27/05/1982", "14/12/1961", "11/02/1973"]) assert.ok(!four.raw.includes(s), `${s} in ${four.raw}`);
  assert.ok(four.raw.startsWith("Agent\tEntrée\tBanque") || four.raw.includes("\nAgent\tEntrée\tBanque"), four.raw);
});
test("an Arabic line in a PDF: a number drawn in two pieces, and the full stop at its end", async () => {
  const letters = [..."رقمالبطةفيتونس"].filter((c, n, all) => all.indexOf(c) === n), means = Object.fromEntries(letters.map((c, n) => ["abcdeghknopqsuvxyz"[n], c])), of = Object.fromEntries(Object.entries(means).map(([k, c]) => [c, k]));
  const drawn = (s) => [...s].reverse().map((c) => of[c] ?? c).join("");                 // the last letter stands at the left
  const line = (y, ...pieces) => { let x = 50; return pieces.map((s) => { const at = x; x += width(s); return put(at.toFixed(2), y, s); }).reverse().join(""); };   // drawn from right to left, as they are read
  const pieces = [drawn("في تونس") + " ", "0133", "2900", " " + drawn("رقم البطاقة")];
  assert.equal(text(await read(pdf(line(800, ...pieces, ".") + line(780, ".", ...pieces), "", means))), "رقم البطاقة 01332900 في تونس.\nرقم البطاقة 01332900 في تونس.");
});
test("a PDF: a word that turns bold halfway, and the last of several tables goes on over the page", async () => {
  const turns = put(50, 800, "affili\\351e \\340 la CN") + put(50 + width("affiliée à la CN") + 0.5, 800, "SS sous le n\\260 162383-94 depuis 2019").replace("/F", "/B");
  const { raw } = await mask(pdf(turns));
  assert.match(raw, /^affiliée à la CNSS sous le n° \[\w+\] depuis 2019\s*$/);
  const staff = (from, n) => Array.from({ length: n }, (_, k) => [[55, ["Zorvan Milka", "Feltane Ahmed", "Kchaou Anouar"][(from + k) % 3]], [155, `1${from + k}/09/1973`]]);
  const wide = [["T\\351l\\351phone", "Matricule CNSS", "Emploi", "Lieu", "Agent"], ...Array(9).fill(["56191477", "29890100-42", "Coupeur", "Sfax", "Exemple"])].map((r) => r.map((v, n) => [55 + 100 * n, v]));
  const two = await mask(pdf([lines([...wide, [], [[55, "Avances du mois"]], [[55, "B\\351n\\351ficiaire"], [155, "N\\351\\(e\\) le"]], ...staff(0, 2)], put), lines(staff(2, 3), put)]));
  assert.ok(!/Zorvan|Feltane|Kchaou|1973/.test(two.raw) && two.raw.includes("Coupeur"), two.raw);
});
test("a PDF: a table right below another, that goes on over two pages, and a bold label against its value", async () => {
  const team = Array.from({ length: 12 }, (_, k) => [[50, "Exemple"], [170, "Vente"], [290, "Coupeur"], right(440, `${k + 1} 850,250`)]), long = Array.from({ length: 12 }, (_, k) => [[50, "Exemple"], [170, "Vente"], [290, "Agent"], right(440, `9${k + 10},500`)]);
  const users = (from, n) => Array.from({ length: n }, (_, k) => [[50, "Exemple"], [170, `tourne${from + k}sol`], [290, `${10 + ((from + k) % 18)}/09/1973`]]), titles = [[50, "Employ\\351"], [170, "Mot de passe"], [290, "N\\351\\(e\\) le"]];
  const { raw } = await mask(pdf([lines([[[50, "Salari\\351"], [170, "Service"], [290, "Emploi"], [400, "Brut"]], ...team], put), lines([...long, titles, ...users(10, 6)], put), lines(users(20, 20), put), lines(users(40, 20), put)]));
  assert.ok(!/tourne\d|1973/.test(raw) && raw.includes("Coupeur") && raw.includes("1 850,250") && raw.includes("911,500"), raw);
  const tight = text(await read(pdf(put(50, 830, "Bulletin de paie du mois de novembre") + ["Brut", "Net"].map((s, n) => put(50, 800 - 14 * n, s).replace("/F", "/B") + put((50 + { Brut: 20.55, Net: 16.11 }[s] + 0.4).toFixed(2), 800 - 14 * n, "1850,250")).join(""))));
  assert.ok(tight.includes("Brut|1850,250") && tight.includes("Net|1850,250"), tight);
});
test("the page that takes files apart loads all that its scripts use, though it has no detector", async () => {
  const folder = join(EXT, "reader"), scripts = [...readFileSync(join(folder, "reader.html"), "utf8").matchAll(/<script src="([^"]+)"/g)].map((m) => m[1]);
  const page = createContext({ TextDecoder, TextEncoder, DOMParser: globalThis.DOMParser, addEventListener() {}, parent: {}, location: { search: "", href: "" }, chrome: {} });
  for (const f of scripts.filter((f) => f !== "reader.js")) runInContext(readFileSync(join(folder, f), "utf8"), page);
  assert.deepEqual(["Mot de passe", "Tournesol", "Date de naissanc"].map((s) => runInContext(`DataMuzzle.titles.words(${JSON.stringify(s)})`, page)), [true, false, true]);
});
test("a PDF payroll book: the same titles above each department", async () => {
  const head = [[50, "MLE"], [80, "NOM"], [140, "DT NAISS"], [200, "N\\260 CIN"], [260, "NET"]], one = (n, name, born, cin) => [[50, n], [80, name], [140, born], [200, cin], [260, "1210.332"]];
  const { raw } = await mask(pdf(put(50, 830, "ATELIER COUPE du mois") + lines([head, one("100", "ZOUAGHI", "12/04/1987", "9412783"), [[50, "TOTAL"], [260, "1210.332"]], [[50, "ATELIER MONTAGE"]], head, one("101", "MZOUGHI", "09/09/1968", "2957314")], put)));
  for (const s of ["ZOUAGHI", "12/04/1987", "9412783", "MZOUGHI", "09/09/1968", "2957314"]) assert.ok(!raw.includes(s), `${s} in ${raw}`);
  assert.equal(raw.match(/MLE\tNOM\tDT NAISS\tN° CIN\tNET/g)?.length, 2, raw);
});
test("Excel: what stands outside the cells is named", async () => {
  const row = `<row r="1">${str("A1", "vu")}</row>`, one = async (o) => notes(await read(await book(row, o)));
  assert.deepEqual(await one({}), []);
  assert.deepEqual(await one({ around: '<hyperlinks><hyperlink ref="A1" tooltip="CIN 08452196" location="F!A1"/></hyperlinks>' }), ["links"]);
  assert.deepEqual(await one({ around: '<dataValidations count="1"><dataValidation type="list" sqref="A1"><formula1>"Mehdi Trabelsi,Nejla Ben Salah"</formula1></dataValidation></dataValidations>' }), ["other"]);
  assert.deepEqual(await one({ around: '<autoFilter ref="A1:A9"><filterColumn colId="0"><filters><filter val="Trabelsi"/></filters></filterColumn></autoFilter>' }), ["other"]);
  assert.deepEqual(await one({ more: [["xl/externalLinks/externalLink1.xml", "<externalLink/>"]] }), ["outside"]);
  assert.deepEqual(await one({ more: [["xl/worksheets/sheet9.xml", "<worksheet/>"]] }), ["other"]);
  assert.deepEqual(await one({ more: [["xl/pivotCache/pivotCacheDefinition1.xml", "<x/>"], ["xl/media/image1.png", "x"], ["customXml/item1.xml", "<x/>"]] }), ["other", "pictures", "pivot"]);
  assert.deepEqual(await one({ more: [["xl/theme/theme1.xml", "<x/>"], ["xl/calcChain.xml", "<x/>"], ["xl/printerSettings/printerSettings1.bin", "x"]] }), []);
  const doc = await read(await book(row, { more: [["xl/persons/person.xml", '<personList xmlns="x"><person displayName="Olfa Jlassi" id="1"/></personList>']] }));
  assert.deepEqual(doc.notes.get("author").names, ["Olfa Jlassi"]);
  assert.deepEqual(notes(await read(await book('<row r="1"><c r="A1" t="s"><v>0</v></c></row>', { strings: "<si><t>vu</t></si><si><t>Mehdi Trabelsi, effacé</t></si>" }))), ["deleted"]);
});
test("Excel: a title typed on two lines on Windows, a title over two columns, and a title in a hidden row", async () => {
  const hides = async (rows, more, ...values) => { const { raw } = await mask(await book(rows, more)); for (const v of values) assert.ok(!raw.includes(v), `${v} in ${raw}`); return raw; };
  await hides(`<row r="1">${str("A1", "Portail")}${str("B1", "Mot de_x000D_\npasse")}</row><row r="2">${str("A2", "CNSS")}${str("B2", "tournesol")}</row>`, {}, "tournesol");
  await hides(`<row r="1">${str("A1", "Nom et prénom")}${str("C1", "Fonction")}</row><row r="2">${str("A2", "Zribi")}${str("B2", "Zoubeir")}${str("C2", "Agent")}</row><row r="3">${str("A3", "Ghozzi")}${str("B3", "Hsouna")}${str("C3", "Agent")}</row>`, { around: '<mergeCells count="1"><mergeCell ref="A1:B1"/></mergeCells>' }, "Zribi", "Zoubeir", "Hsouna");
  const raw = await hides(`<row r="1" hidden="1">${str("A1", "Portail")}${str("B1", "Mot de passe")}</row><row r="2">${str("A2", "CNSS")}${str("B2", "tournesol")}</row>`, {}, "tournesol");
  assert.ok(!raw.includes("Mot de passe") && raw.includes("CNSS"), raw);
  assert.ok((await hides(`<row r="1">${str("A1", "_x005F_x0041_ et mehdi_x0040_exemple.tn")}</row>`, {}, "mehdi")).includes("_x005F_x0041_ et ["));   // written again as Excel writes it
});
test("Excel: hours, percentages and currencies come out as they are shown", async () => {
  const codes = ["[h]:mm", "hh:mm", "mm:ss", "0.00%", '#,##0.000" DT"', "[$€-40C] #,##0.00", "dd/mm/yyyy", '0" jours de Mehdi Trabelsi"'], cells = [["A", 1.9722222, 1], ["B", 46374.33472222, 2], ["C", 0.00052083, 3], ["D", 0.0918, 4], ["E", 1850.5, 5], ["F", 1250, 6], ["G", 98452117, 7], ["H", 12500000, 5], ["I", -0.01041667, 1], ["J", 26, 8]];
  const { doc, raw } = await mask(await book(`<row r="1">${cells.map(([c, v, s]) => `<c r="${c}1" s="${s}"><v>${v}</v></c>`).join("")}</row>`,
    { styles: `<numFmts count="8">${codes.map((c, n) => `<numFmt numFmtId="${170 + n}" formatCode="${c.replaceAll('"', "&quot;")}"/>`).join("")}</numFmts><cellXfs count="9"><xf numFmtId="0"/>${codes.map((_, n) => `<xf numFmtId="${170 + n}"/>`).join("")}</cellXfs>` }));
  assert.equal(text(doc).split("\n").at(-1), "47:20|08:02|00:45|0.0918|1850.5|1250|[PHONE_KQT1]|12500000|-0:15|26");
  for (const s of ['formatCode="0.00%"', 'formatCode="#,##0.000&quot;\u00a0DT&quot;"', 'formatCode="&quot;€\u00a0&quot;#,##0.00"', "<v>12500000</v>"]) assert.ok(raw.includes(s), `${s} not in ${raw}`);
  assert.ok(!raw.includes("98452117") && !raw.includes("Trabelsi"), raw);   // a phone number in a cell made for dates; a name in a number format
  assert.ok(doc.notes.has("other"));
});
test("Excel: dates and unrounded results are no phone numbers, cards or identity numbers", async () => {
  const rows = Array.from({ length: 60 }, (_, n) => `<row r="${n + 2}"><c r="A${n + 2}" s="1"><v>${46357 + n}</v></c><c r="B${n + 2}"><v>${(1234.5678 + n * 97.31) * 1.0918}</v></c></row>`).join("");
  const { items } = await mask(await book(`<row r="1">${str("A1", "Échéance")}${str("B1", "Net")}</row>${rows}`, { styles: '<cellXfs count="2"><xf numFmtId="0"/><xf numFmtId="14"/></cellXfs>' }));
  assert.deepEqual(items.map((i) => i.value), []);
});
test("a byte changed inside a part, or a second list of parts, is refused", async () => {
  const { bytes } = (await mask(load("paie-fr.xlsx"))).made, plain = await pack([["_rels/.rels", "x"]]);
  const bad = bytes.slice(), view = new DataView(bad.buffer); let at = bad.length - 22; at = view.getUint32(at + 16, true);
  view.setUint32(at + 16, view.getUint32(at + 16, true) ^ 1, true);   // the checksum of the first part in the list
  await refuses(bad, "damaged").catch(async () => { await assert.rejects(async () => { const z = new Zip(bad); await z.unpack(z.names(/./)[0]); }); });
  await assert.rejects(async () => { new Zip(Uint8Array.from([...plain, 0])); });
});
test("Word: list numbers, fractions, raised figures, boxes to tick, and what stands outside the text", async () => {
  const numbered = (id, t, level = 0) => `<w:p><w:pPr><w:numPr><w:ilvl w:val="${level}"/><w:numId w:val="${id}"/></w:numPr></w:pPr><w:r><w:t>${t}</w:t></w:r></w:p>`;
  const numbering = `<w:numbering ${W}><w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="Article %1."/></w:lvl><w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="lowerLetter"/><w:lvlText w:val="%1.%2)"/></w:lvl></w:abstractNum><w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:numFmt w:val="bullet"/><w:lvlText w:val=""/></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num></w:numbering>`;
  const body = numbered(1, "Durée") + numbered(1, "essai", 1) + numbered(1, "congés", 1) + numbered(1, "Salaire") + numbered(2, "Prime") +
    '<w:p><w:r><w:t>1 850,500</w:t></w:r><w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t>1</w:t></w:r></w:p>' +
    '<w:p><m:oMath xmlns:m="m"><m:f><m:num><m:r><m:t>1850</m:t></m:r></m:num><m:den><m:r><m:t>26</m:t></m:r></m:den></m:f></m:oMath></w:p>' +
    '<w:p><w:r><w:sym w:font="Wingdings" w:char="F0FE"/><w:t xml:space="preserve"> Marié </w:t><w:sym w:font="Wingdings" w:char="F0A8"/><w:t xml:space="preserve"> Célibataire</w:t></w:r></w:p>' +
    '<w:tbl><w:tr><w:tc><w:moveFrom w:author="Olfa Jlassi"><w:p><w:r><w:t>parti</w:t></w:r></w:p></w:moveFrom><w:p><w:r><w:t>resté</w:t></w:r></w:p></w:tc></w:tr></w:tbl>';
  const doc = await read(await pack([["_rels/.rels", rels(["r1", "officeDocument", "word/document.xml"])], ["word/document.xml", `<w:document ${W}><w:body>${body}</w:body></w:document>`],
    ["word/_rels/document.xml.rels", rels(["r1", "numbering", "numbering.xml"], ["r2", "hyperlink", "mailto:mehdi@exemple.tn", "External"], ["r3", "settings", "settings.xml"])], ["word/numbering.xml", numbering],
    ["word/settings.xml", `<w:settings ${W}><w:docVars><w:docVar w:name="a" w:val="Trabelsi"/></w:docVars></w:settings>`], ["word/media/image1.png", "x"], ["word/glossary/document.xml", "<x/>"]]));
  assert.deepEqual(notes(doc), ["author", "deleted", "links", "other", "pictures"]);
  const again = await read((await write(doc, [])).bytes);
  assert.deepEqual(text(again).split("\n").filter(Boolean), ["Article 1. Durée", "1.a) essai", "1.b) congés", "Article 2. Salaire", "• Prime", "1 850,500 1", "1850/26", "☑ Marié ☐ Célibataire", "resté"]);
});
test("Word: a list number that holds words is checked like the text, and signs of the font Symbol are read", async () => {
  const numbering = `<w:numbering ${W}>${["Dossier Mehdi Trabelsi - %1.", "Mot de passe %1 :", "%1.", "98 412 706 -"].map((v, n) => `<w:abstractNum w:abstractNumId="${n}"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="${v}"/></w:lvl></w:abstractNum>`).join("")}${[0, 1, 2, 3].map((n) => `<w:num w:numId="${n + 1}"><w:abstractNumId w:val="${n}"/></w:num>`).join("")}</w:numbering>`;
  const item = (id, t) => `<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="${id}"/></w:numPr></w:pPr><w:r><w:t>${t}</w:t></w:r></w:p>`, sym = (char, font = "Symbol") => `<w:sym w:font="${font}" w:char="${char}"/>`, t = (s) => `<w:t xml:space="preserve">${s}</w:t>`;
  const body = item(1, "avenant") + item(2, "tournesol") + item(4, "fixe") + item(3, "Durée") + `<w:p><w:r>${t("Solde ")}${sym("F0B3")}${t(" 500 ")}${sym("F0A3")}${t(" 20 ")}${sym("F0A0")}${t(" ")}${sym("F052", "Wingdings 2")}${t(" oui")}${sym("F0A7", "Wingdings")}</w:r><w:r><w:rPr><w:rFonts w:ascii="Symbol"/></w:rPr>${t("\uf0b1")}</w:r></w:p>`;
  const { raw, again } = await mask(await pack([["_rels/.rels", rels(["r1", "officeDocument", "word/document.xml"])], ["word/document.xml", `<w:document ${W}><w:body>${body}</w:body></w:document>`], ["word/_rels/document.xml.rels", rels(["r1", "numbering", "numbering.xml"])], ["word/numbering.xml", numbering]]));
  for (const s of ["Trabelsi", "tournesol", "412 706"]) assert.ok(!raw.includes(s), `${s} in ${raw}`);
  assert.deepEqual(text(again).split("\n").filter(Boolean).slice(-2), ["1. Durée", "Solde ≥ 500 ≤ 20 € ☑ oui•±"]);
});
test("only pictures, sound and film pass at once; a file of any other kind waits for an answer", async () => {
  const asked = [], { Files } = globalThis.DataMuzzle;
  const files = new Files({ check: async (t) => ({ items: t.includes("tournesol") ? [1] : [], mask: () => "x" }), checkName: () => ({ items: [], mask: () => "x" }), open: async () => ({ refused: "format" }), ask: async (f, { refused, items }) => { asked.push([f.name, refused ?? items.length]); return "cancel"; }, unread() {}, folder() {} });
  files.release = () => {};
  const give = (name, type, bytes = "%PDF-1.7 \0") => { const e = { type: "drop", isTrusted: true, composedPath: () => [{}], dataTransfer: { items: [], files: [new File([bytes], name, { type })] }, preventDefault() {}, stopImmediatePropagation() {} }; return files.handle(e); };
  for (const [name, type] of [["a.png", "image/png"], ["b.MP3", ""], ["c", "video/mp4"]]) assert.equal(give(name, type), false, name);
  const held = ["releve", "releve.pdf ", "releve.pdf (1)", "releve.pdf.bak", "mail.msg", "plan.key", "lettre.odg", "page.mht", "base.accdb", "livre.epub", "tout.zip", "x.jpg.exe"];
  for (const name of held) assert.equal(give(name, ""), true, name);
  assert.equal(give("carnet.ipynb", "", "Mot de passe : tournesol"), true);   // text, whatever its name says
  assert.equal(give("programme.bin", "application/octet-stream", new Uint8Array([200, 201, 7, 8])), true);
  await new Promise((r) => setTimeout(r, 50));
  assert.deepEqual(asked.sort(), [...held.map((n) => [n, "format"]), ["carnet.ipynb", 1], ["programme.bin", "format"]].sort());
});
test("a check that fails or takes too long ends the reading, and a .csv file stays a text file", async () => {
  let removed = 0;
  const frame = { addEventListener: (_, f) => setTimeout(f), remove: () => removed++, contentWindow: { postMessage: (m, _, [port]) => port.postMessage({ json: JSON.stringify({ kind: "sheet", cells: ["a"], numbers: [], groups: [[[0]]], notes: [] }) }) } };
  globalThis.document = { createElement: () => frame }; globalThis.chrome = { runtime: { getURL: (p) => `chrome-extension://x/${p}` } };
  const { open } = globalThis.DataMuzzle.documents, file = { name: "a.xlsx", size: 3, arrayBuffer: async () => new ArrayBuffer(3) }, home = { append() {} };
  assert.deepEqual(await open(file, { home, check: async () => { throw new Error("x"); } }), { refused: "damaged" });
  assert.deepEqual(await open(file, { home, check: async () => { throw Object.assign(new Error("x"), { reason: "slow" }); } }), { refused: "slow" });
  assert.equal(removed, 2);
  assert.ok(!isDocument({ name: "clients.csv", type: "application/vnd.ms-excel" }));
});
