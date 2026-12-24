// Excel, Word and PDF files in the real extension, on the stand-in pages: what the site receives, and when. The files themselves
// are in fixtures/files; what is read in them is tested without a browser in files/reader.test.mjs.
import { readFileSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { test, expect, site, waitPill, waitAlert, armed, press, panel } from "./helpers.mjs";
await import("../../extension/reader/zip.js");
const { Zip } = globalThis.DataMuzzle.office;

const FILES = join(dirname(fileURLToPath(import.meta.url)), "../fixtures/files");
const load = (name) => readFileSync(join(FILES, name));
const files = (page) => page.evaluate(() => window.__files);
/** A page with the extension at work. Files are chosen through the debugger, so that the browser fires the events itself. */
async function ready(open, name = "ChatGPT", q = "") {
  const page = await open(site(name), q);
  await waitPill(page, "on");
  return page;
}
async function upload(page, ...list) {
  const dir = mkdtempSync(join(tmpdir(), "up-"));
  const paths = list.map(([name, body]) => { writeFileSync(join(dir, name), body); return join(dir, name); });
  const cdp = await page.context().newCDPSession(page);
  const { result } = await cdp.send("Runtime.evaluate", { expression: "document.getElementById('file')" });
  await cdp.send("DOM.setFileInputFiles", { files: paths, objectId: result.objectId });
}
/** The question the user gets about the file. Until it is answered, the site has nothing. */
async function question(page) {
  await page.waitForTimeout(500);
  expect(await files(page), "the site has nothing yet").toEqual([]);
  const p = await panel(page);
  expect(await page.evaluate(() => ({ held: document.getElementById("file").files.length, early: window.__early.length, got: window.__files.length }))).toEqual({ held: 0, early: 0, got: 0 });
  return armed(p);
}
const choose = (page, p, name) => press(page, p.getByRole("button", { name, exact: true }));
async function received(page, n = 1) { await expect.poll(async () => (await files(page)).length).toBe(n); return files(page); }
/** All the text in a file the site received; of a zip, every part of it. */
async function inside(f) {
  if (f.text !== null) return f.text;
  const zip = new Zip(new Uint8Array(Buffer.from(f.bytes, "base64")));
  return (await Promise.all(zip.names(/./).map(async (n) => `${n}\n${new TextDecoder().decode(await zip.unpack(n))}`))).join("\n");
}

const PAYROLL = ["Trabelsi", "Nejla", "8452196", "08006012345678901217", "tournesol", "girafe77", "Dupont", "Confidentiel", "Jlassi"];
const CASES = [
  ["ChatGPT", "paie-fr.xlsx", "paie-fr.xlsx", PAYROLL, ["Salaire brut", "1850.5", "Mot de"]],
  ["Claude", "paie-fr-lo.xlsx", "paie-fr-lo.xlsx", PAYROLL, ["Salaire brut", "1850.5"]],
  ["Gemini", "ajour-ar.xlsx", "ajour-ar.xlsx", ["محمد", "الطرابلسي", "نجلاء", "08452196"], ["الاسم"]],
  ["ChatGPT", "contrat-fr.docx", "contrat-fr.docx", ["Trabelsi", "Nejla", "07123455", "98 452 117", "tournesol", "Khaldoun"], ["Salaire"]],
  ["Copilot", "attestation-ar.docx", "attestation-ar.docx", ["محمد", "الطرابلسي", "نجلاء", "08452196", "98452117", "قمر"], ["شهادة عمل"]],
  ["ChatGPT", "bulletin-fr.pdf", "bulletin-fr.txt", ["Trabelsi", "Mehdi", "08452196", "1234567-01", "tournesol", "Karim", "55 667 788"], ["Salaire de base\t1 850,500"]],
  ["Perplexity", "ajour-ar.pdf", "ajour-ar.txt", ["محمد", "الطرابلسي", "نجلاء", "08452196"], ["الاسم"]],
];
for (const [where, name, copy, secrets, kept] of CASES) test(`${name} on ${where}: the site waits, then gets a new file without the private values`, async ({ open }) => {
  const page = await ready(open, where);
  await upload(page, [name, load(name)]);
  const p = await question(page);
  await expect(p.locator("#title")).toHaveText(new RegExp(`^${name.replaceAll(".", "\\.")} holds \\d+ private values$`));
  await choose(page, p, "Upload a masked copy");
  const [f] = await received(page), text = await inside(f);
  expect(f.name).toBe(copy);
  for (const s of secrets) expect(text).not.toContain(s);
  for (const s of kept) expect(text).toContain(s);
  await expect.poll(() => page.frames().length, { message: "no frame of ours is left on the page" }).toBe(1);
  expect(page.problems).toEqual([]);
});

test("the question says what the copy leaves out, by name", async ({ open }) => {
  const page = await ready(open);
  await upload(page, ["paie-fr.xlsx", load("paie-fr.xlsx")]);
  const left = (await question(page)).locator(".left");
  for (const s of ["Hidden sheets: Prêts Dupont, Archives", "Comments and notes", "Headers and footers", "Author, title and other properties: Olfa Jlassi", "Formulas; their results stay"]) await expect(left).toContainText(s);
});
for (const [name, reason] of [["scan.pdf", "Its pages are pictures"], ["verrouille.pdf", "locked with a password"], ["ancien.xls", "Save it as .xlsx, .docx or PDF"], ["tva.ods", "Save it as .xlsx, .docx or PDF"], ["casse.xlsx", "It is damaged"]]) test(`${name} can't be checked: it stays here until the user says so`, async ({ open }) => {
  const page = await ready(open);
  await upload(page, [name, name === "casse.xlsx" ? load("paie-fr.xlsx").subarray(0, 5000) : load(name)]);
  const p = await question(page);
  await expect(p.locator("#title")).toHaveText(`${name} could not be checked`);
  await expect(p.locator("body")).toContainText(reason);
  await choose(page, p, "Don't upload");
  await page.waitForTimeout(400);
  expect(await files(page)).toEqual([]);
});
test("unchecked, on the user's word: the file itself", async ({ open }) => {
  const page = await ready(open);
  await upload(page, ["scan.pdf", load("scan.pdf")]);
  await choose(page, await question(page), "Upload unchecked");
  const [f] = await received(page);
  expect(Buffer.from(f.bytes, "base64").equals(load("scan.pdf"))).toBe(true);
});
test("a workbook in which nothing private was found: still a question, because it holds more than its cells", async ({ open }) => {
  const page = await ready(open);
  await upload(page, ["tva.xlsx", load("tva.xlsx")]);
  const p = await question(page);
  await expect(p.locator("#title")).toHaveText("No private value found in tva.xlsx");
  await expect(p.locator("body")).toContainText("As it is, the file can also hold things that are not listed here");
  await choose(page, p, "Upload the checked text only");
  const [f] = await received(page), text = await inside(f);
  expect(f.name).toBe("tva.xlsx");
  for (const s of ["Montant", "1862.095"]) expect(text).toContain(s);
});
test("a private value in the name of the file is hidden as well", async ({ open }) => {
  const page = await ready(open);
  await upload(page, ["TVA_M._Mehdi_Trabelsi.xlsx", load("tva.xlsx")]);
  await choose(page, await question(page), "Upload a masked copy");
  const [f] = await received(page);
  expect(f.name).not.toMatch(/Mehdi|Trabelsi/);
  expect(f.name).toMatch(/\[NAME_[A-Z]{3}1\].*\.xlsx$/);
});
test("a Word file that calls itself .txt is read as what it is", async ({ open }) => {
  const page = await ready(open);
  await upload(page, ["notes.txt", load("contrat-fr.docx")]);
  await choose(page, await question(page), "Upload a masked copy");
  const [f] = await received(page);
  expect(f.name).toBe("notes.docx");
  expect(await inside(f)).not.toContain("Trabelsi");
});
test("several files: each is checked, and every one that wasn't is named", async ({ open }) => {
  const page = await ready(open);
  await upload(page, ["paie-fr.xlsx", load("paie-fr.xlsx")], ["a.png", "x"], ["scan.pdf", load("scan.pdf")], ["b.mp3", "x"]);
  await choose(page, await question(page), "Upload a masked copy");
  await expect.poll(async () => (await panel(page)).locator("#title").textContent().catch(() => "")).toBe("scan.pdf could not be checked");
  const second = await panel(page);
  expect(await files(page)).toEqual([]);
  await choose(page, await armed(second), "Don't upload");
  expect((await received(page, 3)).map((f) => f.name)).toEqual(["paie-fr.xlsx", "a.png", "b.mp3"]);
  await waitAlert(page, "a.png, b.mp3");
  expect(await inside((await files(page))[0])).not.toContain("Trabelsi");
});
test("a file dropped on the page", async ({ open }) => {
  const page = await ready(open), dir = mkdtempSync(join(tmpdir(), "up-")), path = join(dir, "paie-fr.xlsx");
  writeFileSync(path, load("paie-fr.xlsx"));
  const b = await page.locator(".composer").boundingBox(), at = { x: b.x + b.width / 2, y: b.y + 20 };
  const cdp = await page.context().newCDPSession(page), data = { items: [], files: [path], dragOperationsMask: 1 };
  for (const type of ["dragEnter", "dragOver", "drop"]) await cdp.send("Input.dispatchDragEvent", { type, ...at, data });
  await choose(page, await question(page), "Upload a masked copy");
  const [f] = await received(page);
  expect(await inside(f)).not.toContain("Trabelsi");
});

test("a file whose name says nothing is held, and read as what it is", async ({ open }) => {
  const page = await ready(open);
  await upload(page, ["contrat.docx (1)", load("contrat-fr.docx")], ["base.accdb", "\0\0"]);
  await choose(page, await question(page), "Upload a masked copy");
  await expect.poll(async () => (await panel(page)).locator("#title").textContent().catch(() => "")).toBe("base.accdb could not be checked");
  await choose(page, await armed(await panel(page)), "Don't upload");
  const [f] = await received(page);
  expect(f.name).toBe("contrat.docx");
  expect(await inside(f)).not.toContain("Trabelsi");
});
test("a second file chosen while the first question is open waits for its own question", async ({ open }) => {
  const page = await ready(open);
  await upload(page, ["paie-fr.xlsx", load("paie-fr.xlsx")]);
  const first = await question(page);
  await upload(page, ["base.accdb", "\0\0"]);
  await page.waitForTimeout(600);
  await expect(first.locator("#title")).toContainText("paie-fr.xlsx");
  await choose(page, first, "Upload a masked copy");
  await expect.poll(async () => (await panel(page)).locator("#title").textContent().catch(() => "")).toBe("base.accdb could not be checked");
  await choose(page, await armed(await panel(page)), "Don't upload");
  const [f] = await received(page);
  expect(f.name).toBe("paie-fr.xlsx");
});
test("a folder dropped on the page: its files don't reach the site unread", async ({ open }) => {
  const page = await ready(open), dir = mkdtempSync(join(tmpdir(), "up-"));
  writeFileSync(join(dir, "paie-fr.xlsx"), load("paie-fr.xlsx"));
  const b = await page.locator(".composer").boundingBox(), at = { x: b.x + b.width / 2, y: b.y + 20 };
  const cdp = await page.context().newCDPSession(page), data = { items: [], files: [dir], dragOperationsMask: 1 };
  for (const type of ["dragEnter", "dragOver", "drop"]) await cdp.send("Input.dispatchDragEvent", { type, ...at, data });
  await waitAlert(page, "Folders can't be checked");
  expect(await files(page)).toEqual([]);
});
// ---------------------------------------------------------------- a page that tries to get at the file while it is read
test("the page can't see the frame a file is read in, and hears nothing of it", async ({ open }) => {
  const page = await ready(open, "ChatGPT", "?frames=1");
  await page.evaluate(() => {
    window.__heard = []; window.__most = 0;
    addEventListener("message", (e) => window.__heard.push([e.origin, JSON.stringify(e.data)]));
    const tick = () => {
      window.__most = Math.max(window.__most, window.length, document.querySelectorAll("iframe").length);
      for (let i = 0; i < window.length; i++) { const { port1, port2 } = new MessageChannel(); port1.onmessage = (e) => window.__heard.push(["port", JSON.stringify(e.data)]); window[i].postMessage({ type: "read", bytes: new ArrayBuffer(4) }, "*", [port2]); }
    };
    new MutationObserver(tick).observe(document, { childList: true, subtree: true });
    setInterval(tick, 0);
  });
  await upload(page, ["paie-fr.xlsx", load("paie-fr.xlsx")]);
  await choose(page, await question(page), "Upload a masked copy");
  await received(page);
  expect(await page.evaluate(() => ({ heard: window.__heard, most: window.__most }))).toEqual({ heard: [], most: 0 });
});
test("a page that tears out the frame while the file is read: the file stays here", async ({ open }) => {
  test.setTimeout(100_000);
  const page = await ready(open);
  await page.evaluate(() => { const end = performance.now() + 3000; const tick = () => { document.querySelector("datamuzzle-overlay")?.remove(); if (performance.now() < end) setTimeout(tick, 20); }; tick(); });
  await upload(page, ["paie-fr.xlsx", load("paie-fr.xlsx")]);
  await page.waitForTimeout(46_000);   // longer than a file may take to read
  expect(await files(page)).toEqual([]);
});
