// Tables: what core/document.js hides in cells. Run: node --test extension-tools/unit/*.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const EXT = join(dirname(fileURLToPath(import.meta.url)), "../../extension");
for (const f of ["detector/runtime.js", "detector/detector.js", "detector/table-rules.js", "detector/tables.js", "core/placeholder.js", "core/vault.js", "core/named.js", "core/reading.js", "core/plan.js", "core/document.js"]) await import(join(EXT, f));
const { Vault, document: { scan, blocks, fits } } = globalThis.DataMuzzle;

/** "a|b\nc|" -> a document of one table. "\\n" in a cell is a line end. Bare numbers are number cells, as Excel stores them. */
function table(text) {
  const cells = [], numbers = [], lines = text.split("\n").map((l) => l.split("|")), width = Math.max(...lines.map((l) => l.length));
  const rows = lines.map((l) => Array.from({ length: width }, (_, c) => {
    if (!l[c]) return -1;
    if (/^-?(?:0|[1-9]\d{0,13})(?:\.\d+)?$/.test(l[c])) numbers.push(cells.length);
    return cells.push(l[c].replaceAll("\\n", "\n")) - 1;
  }));
  return { cells, numbers, groups: [rows] };
}
async function hide(doc, vault = new Vault("KQT")) {
  const found = await scan(doc, vault, new Set(), {}, async () => {}), out = [...doc.cells];
  for (const [i, s] of found.cells()) out[i] = s;
  return doc.groups.map((g) => g.map((r) => r.map((i) => (i < 0 ? "" : out[i])).join("|")).join("\n")).join("\n\n");
}

test("a payroll sheet: identities go, amounts and titles stay", async () => {
  assert.equal(await hide(table(["SOCIÉTÉ EXEMPLE SARL", "État de paie - Décembre 2026", "",
    "Matricule|Nom et prénom|CIN|N° CNSS|Fonction|Salaire brut|Net à payer|RIB",
    "1001|Trabelsi Mehdi|08452196|1234567-01|Comptable|1850.5|1520.25|08006012345678901217",
    "1002|Ben Salah Nejla|7123455|2234568-02|Caissière|1100|980.4|14043123456789012345", "Total|||||2950.5|2500.65"].join("\n"))),
  ["SOCIÉTÉ EXEMPLE SARL|||||||", "État de paie - Décembre 2026|||||||", "|||||||", "Matricule|Nom et prénom|CIN|N° CNSS|Fonction|Salaire brut|Net à payer|RIB",
    "1001|[NAME_KQT1]|[ID_KQT1]|[ID_KQT2]|Comptable|1850.5|1520.25|[BANK_KQT1]", "1002|[NAME_KQT2]|[ID_KQT3]|[ID_KQT4]|Caissière|1100|980.4|[BANK_KQT2]", "Total|||||2950.5|2500.65|"].join("\n"));
});
test("the same in Arabic", async () => {
  assert.equal(await hide(table("الرقم|الاسم واللقب|رقم بطاقة التعريف|الوظيفة|الأجر الصافي|رقم الحساب البنكي\n1|محمد الطرابلسي|08452196|محاسب|1520.25|08006012345678901217")),
    "الرقم|الاسم واللقب|رقم بطاقة التعريف|الوظيفة|الأجر الصافي|رقم الحساب البنكي\n1|[NAME_KQT1]|[ID_KQT1]|محاسب|1520.25|[BANK_KQT1]");
});
test("a payslip: labels beside their values, and CNSS both as a number and as a deduction", async () => {
  assert.equal(await hide(table("BULLETIN DE PAIE\nNom|Trabelsi|Prénom|Mehdi\nCIN|08452196|N° CNSS|1234567-01\nSalaire de base|1850.5\nRetenue CNSS|169.9\nCNSS|1 850,500 DT\nNet à payer|1520.25\nBanque|BIAT|RIB|08006012345678901217\nMot de passe du bulletin|tournesol")),
    "BULLETIN DE PAIE|||\nNom|[NAME_KQT1]|Prénom|[NAME_KQT2]\nCIN|[ID_KQT1]|N° CNSS|[ID_KQT2]\nSalaire de base|1850.5||\nRetenue CNSS|169.9||\nCNSS|1 850,500 DT||\nNet à payer|1520.25||\nBanque|BIAT|RIB|[BANK_KQT1]\nMot de passe du bulletin|[SECRET_KQT1]||");
});
test("two amounts side by side are no phone number", async () => {
  const t = "Compte|Intitulé|Débit|Crédit|Solde\n411002|Loyer|350.5|350.5|0\n411003|Eau|90|0|90\n411004|Taxes|2025|2026|1700";
  assert.equal(await hide(table(t)), t);
});
test("two tables on one sheet, wherever the second one stands", async () => {
  const second = ["Service|Login|Mot de\\npasse", "CNSS|compta|tournesol", "Impôts|direction|marguerite"], first = ["Client|Ville|Total", "Café du Port|Nabeul|120", "Hôtel Yasmin|Hammamet|90", "Pharmacie|Sfax|75", "Librairie|Sousse|12"];
  const beside = (gap, down) => Array.from({ length: Math.max(first.length, second.length + down) }, (_, r) => `${first[r] ?? "||"}${"|".repeat(gap)}${second[r - down] ?? "||"}`).join("\n");
  for (const [name, sheet] of [["right below", [...first, ...second].join("\n")], ["below", [...first, "", "", ...second].join("\n")], ["beside", beside(2, 0)], ["beside, lower", beside(2, 2)], ["touching, lower", beside(1, 2)]]) {
    const got = await hide(table(sheet));
    for (const s of ["tournesol", "marguerite"]) assert.ok(!got.includes(s), `${name}: ${s} in\n${got}`);
    for (const s of ["120", "Hammamet", "Mot de"]) assert.ok(got.includes(s), `${name}: ${s} not in\n${got}`);
  }
});
test("people across, details down; and Arabic labels on either side", async () => {
  const got = await hide(table("Salarié|Trabelsi Mehdi|Ben Salah Nejla\nDate de naissance|15/03/1985|02/11/1990\nCIN|08452196|07123455\nMot de passe|tournesol|marguerite\nSalaire|1850.5|1100"));
  assert.equal(got.replace(/\[(\w+)_KQT\d+\]/g, "[$1]"), "Salarié|[NAME]|[NAME]\nDate de naissance|[BIRTHDATE]|[BIRTHDATE]\nCIN|[ID]|[ID]\nMot de passe|[SECRET]|[SECRET]\n[SECRET]|1850.5|1100");   // the label below "Mot de passe" goes too: it might be a password
  for (const t of ["كلمة السر|قمر\nرقم الهاتف|98452117", "قمر|كلمة السر\n98452117|رقم الهاتف"]) { const s = await hide(table(t)); assert.ok(!/قمر|98452117/.test(s), s); }
});
test("a name in one table is hidden in the next one and in the text below", async () => {
  const doc = table("Nom complet|CIN\nZdravko Ilic|08452196");
  doc.groups.push([[doc.cells.push("Rappeler zdravko, puis Zdravko Ilic (08452196).") - 1]]);
  assert.equal((await hide(doc)).split("\n\n")[1], "Rappeler zdravko, puis [NAME_KQT1] ([ID_KQT1]).");
});
test("titles and layouts of real offices", async () => {
  const kinds = (s) => s.replace(/\[(\w+)_KQT\d+\]/g, "[$1]");
  // a comma in an amount is no new column
  assert.equal(await hide(table("Rubrique|Base|Montant\nCNSS|1 980,000|181,764\nNet à payer||1 373,636")), "Rubrique|Base|Montant\nCNSS|1 980,000|181,764\nNet à payer||1 373,636");
  assert.equal(kinds(await hide(table("Nom|Date et lieu de naissance|Embauche\nZdravko Ilic|22/11/1990 à Sousse|31/12/2020\nMilan Kovac|03/01/1981 à Sfax|28/02/2021"))), "Nom|Date et lieu de naissance|Embauche\n[NAME]|[BIRTHDATE]|31/12/2020\n[NAME]|[BIRTHDATE]|28/02/2021");
  assert.equal(kinds(await hide(table("SIRET|832 456 789 00012\nCode accès impots|lilas\nN° assuré social|12345678"))), "SIRET|[TAXID]\nCode accès impots|[SECRET]\nN° assuré social|[ID]");
  assert.equal(kinds(await hide(table("Nom et prénom|Fonction|Sexe|CIN|Salaire Oct.|Salaire Nov.\nZdravko Ilic|Agent|M|08452196|1100|1100"))), "Nom et prénom|Fonction|Sexe|CIN|Salaire Oct.|Salaire Nov.\n[NAME]|Agent|M|[ID]|1100|1100");
  // the same person, written another way on another sheet
  const doc = table("Nom complet|CIN\nZdravko Ilic|08452196");
  doc.groups.push([[doc.cells.push("ILIC Zdravko") - 1]]);
  assert.match((await hide(doc)).split("\n\n")[1], /^\[NAME_KQT\d\]$/);
});
test("blocks: an empty row or column separates", () => {
  assert.deepEqual(blocks([[1, -1, 2], [3, -1, 4]]), [[[1], [3]], [[2], [4]]]);
  assert.deepEqual(blocks([[1, 2], [-1, -1], [3, -1]]), [[[1, 2]], [[3]]]);
  assert.deepEqual(blocks([[-1, -1]]), []);
});
test("fits: what can stand under a title such as CIN", () => {
  for (const [type, value, number, want] of [["NATID", "08452196", false, true], ["NATID", "8452196", true, true], ["NATID", "169.9", true, false], ["NATID", "1700", true, false], ["NATID", "en cours", false, false], ["NATID", "BK445566", false, true],
    ["NATID", "1 850,500 DT", false, false], ["CARD", "123", false, true], ["PHONE", "98 452 117", false, true], ["PHONE", "71.234.567", false, true], ["PER", "12", false, false], ["PER", "Prénom", false, false], ["SECRET", "abc", false, true], ["TAXID", "1234567A/A/M/000", false, true]])
    assert.equal(fits(type, value, number), want, `${type} ${value}`);
});

// Random sheets with one to three tables. Everything under or beside a title such as "Mot de passe" or "CIN" has to go.
test("300 random sheets: nothing under a title is left, and nearly all amounts stay", async () => {
  let seed = 7;
  const rnd = () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const pick = (a) => a[Math.floor(rnd() * a.length)], int = (a, b) => a + Math.floor(rnd() * (b - a + 1)), many = (n) => Array.from({ length: n }, () => int(0, 9)).join("");
  const HIDE = {
    secret: [["Mot de passe", "MDP", "Password", "كلمة السر"], () => pick(["tournesol", "marguerite", "coquelicot", "girafe", "papillon"]) + pick(["", "é"])], cin: [["CIN", "N° CIN", "رقم بطاقة التعريف"], () => `0${int(1, 9)}${many(6)}`],
    number: [["CIN"], () => String(int(1000000, 14999999))], rib: [["RIB", "رقم الحساب البنكي"], () => many(20)], phone: [["Tél", "رقم الهاتف", "GSM"], () => pick(["2", "5", "9"]) + many(7)], born: [["Date de naissance", "تاريخ الولادة"], () => `${int(10, 28)}/${int(10, 12)}/${int(1955, 2004)}`],
    name: [["Nom et prénom", "الاسم واللقب"], () => `${pick(["Trabelsi", "Zouari", "Dupont", "Haddad"])} ${pick(["Mehdi", "Nejla", "Camille", "Olfa"])}`] };
  const SHOW = { place: [["Ville", "المدينة"], () => pick(["Nabeul", "Sfax", "Tunis"])], amount: [["Montant", "Débit", "Net à payer"], () => String(int(100, 900000) / pick([1, 10, 1000]))], job: [["Fonction"], () => pick(["Comptable", "Agent"])], note: [["Remarque"], () => pick(["", "ok", "à revoir"])] };
  let amounts = 0, lost = 0;
  for (let n = 0; n < 300; n++) {
    const secrets = [], plain = [], grid = [];
    const put = (r0, c0) => {
      const kinds = [...new Set([...Array(int(1, 3))].map(() => pick(Object.keys(HIDE)))), ...new Set([...Array(int(1, 3))].map(() => pick(Object.keys(SHOW))))].sort(() => rnd() - 0.5);
      const rows = [kinds.map((k) => pick((HIDE[k] ?? SHOW[k])[0])), ...Array.from({ length: int(1, 7) }, () => kinds.map((k) => { const v = rnd() < 0.06 ? "" : (HIDE[k] ?? SHOW[k])[1](); if (v && HIDE[k]) secrets.push(v); if (k === "amount") plain.push(v); return v; }))];
      rows.forEach((row, r) => row.forEach((v, c) => { (grid[r0 + r] ??= [])[c0 + c] = v; }));
      return [rows.length, kinds.length];
    };
    if (rnd() < 0.4) grid[0] = ["SOCIÉTÉ EXEMPLE SARL"];
    const [h, w] = put(grid.length * 2, 0), way = pick(["one", "below", "gap", "side", "lower"]);
    if (way === "below" || way === "gap") put(grid.length + (way === "gap" ? int(1, 3) : 0), 0);
    if (way === "side" || way === "lower") put(way === "side" ? 0 : int(1, h), w + 1);
    const got = await hide(table(Array.from(grid, (r) => Array.from(r ?? [], (v) => v ?? "").join("|")).join("\n"))), cells = got.split(/[|\n]/);
    for (const s of secrets) assert.ok(!cells.some((c) => c.includes(s)), `sheet ${n}, ${way}: ${s} in\n${got}`);
    for (const a of plain) if (a) { amounts++; if (!cells.includes(a)) lost++; }
  }
  assert.ok(lost < amounts * 0.08, `${lost} of ${amounts} amounts were hidden`);
});
