// Excel, Word and PDF files, from bytes to masked copy. The files in fixtures/files were written by openpyxl, python-docx, reportlab and
// LibreOffice (see fixtures/make_files.py). DOMParser comes from a package here; the browser tests use the browser's own.
// Run: npm ci --ignore-scripts && npm run files
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { deflateRawSync } from "node:zlib";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { DOMParser } from "@xmldom/xmldom";

const here = dirname(fileURLToPath(import.meta.url)), EXT = join(here, "../../extension"), FILES = join(here, "../fixtures/files");
globalThis.DOMParser = class { parseFromString(s, t) { return new DOMParser({ onError() { throw new Error("not XML"); } }).parseFromString(s, t); } };
const lib = await import(join(EXT, "vendor/pdfjs/pdf.min.mjs"));
lib.GlobalWorkerOptions.workerSrc = join(EXT, "vendor/pdfjs/pdf.worker.min.mjs");
globalThis.DataMuzzle = { pdfjs: lib };
for (const f of ["detector/runtime.js", "detector/detector.js", "detector/table-rules.js", "detector/tables.js", "core/placeholder.js", "core/strings.js", "core/vault.js", "core/named.js", "core/reading.js", "core/plan.js", "core/document.js",
  "reader/zip.js", "reader/sheet.js", "reader/word.js", "reader/pdf.js", "reader/reader.js", "content/documents.js"]) await import(join(EXT, f));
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
  assert.deepEqual(notes(again), name.includes("-lo") ? [] : []);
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
