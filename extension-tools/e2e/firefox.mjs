// A short run of the real extension in Firefox: the four kinds of editor, Enter and paste, and Excel, Word and PDF files. The chat hosts are
// pointed at a local server (network.dns.localDomains), so no live site is contacted.
// Run: npm run firefox   (needs firefox, geckodriver and openssl)
import { createServer } from "node:https";
import { readFileSync, writeFileSync, mkdtempSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";
import { Builder, By, Key, until } from "selenium-webdriver";
import firefox from "selenium-webdriver/firefox.js";
await import("../../extension/reader/zip.js");
const { Zip } = globalThis.DataMuzzle.office;

const here = dirname(fileURLToPath(import.meta.url)), root = join(here, "../..");
const HOSTS = ["chatgpt.com", "gemini.google.com", "www.perplexity.ai", "copilot.microsoft.com"];
execFileSync("python3", [join(root, "extension-tools/build.py"), "--pack"], { stdio: "inherit" });
const addon = join(root, "dist", execFileSync("ls", [join(root, "dist")]).toString().split("\n").find((f) => f.startsWith("datamuzzle-firefox")));

const dir = mkdtempSync(join(tmpdir(), "dm-"));
execFileSync("openssl", ["req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=localhost", "-addext", `subjectAltName=${HOSTS.map((h) => `DNS:${h}`).join(",")}`,
  "-keyout", join(dir, "k.pem"), "-out", join(dir, "c.pem")], { stdio: "ignore" });
const f = (n) => readFileSync(join(here, "../fixtures", n));
const CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; frame-src 'none'; connect-src 'none'; base-uri 'none'";
const server = createServer({ key: readFileSync(join(dir, "k.pem")), cert: readFileSync(join(dir, "c.pem")) }, (req, res) => {
  const path = req.url.split("?")[0];
  if (path === "/fixture.js") return res.writeHead(200, { "content-type": "text/javascript" }).end(f("app.bundle.js"));
  if (path === "/fixture.css") return res.writeHead(200, { "content-type": "text/css" }).end(f("page.css"));
  res.writeHead(200, { "content-type": "text/html; charset=utf-8", "content-security-policy": CSP }).end(f("page.html"));
}).listen(8443);

const options = new firefox.Options().addArguments("-headless").setAcceptInsecureCerts(true)
  .setPreference("network.dns.localDomains", HOSTS.join(","))
  .setPreference("network.proxy.type", 0)
  .setPreference("dom.events.testing.asyncClipboard", true);
const driver = await new Builder().forBrowser("firefox").setFirefoxOptions(options).build();
const plain = (s) => s.replace(/\[([A-Z]+)_[A-Z]{3}(\d+)\]/g, "[$1_$2]");
const sent = () => driver.executeScript("return window.__sent");
const state = () => driver.executeScript("return { box: window.__editor.read(), html: window.__editor.el.innerHTML.slice(0, 400), sent: window.__sent, seen: window.__seen.slice(-4), errors: window.__errors, hidden: document.hidden, focus: document.hasFocus(), pill: document.querySelectorAll('datamuzzle-overlay').length }");
const eventually = async (fn, want) => { let got; for (let i = 0; i < 30; i++) { got = await fn(); try { assert.deepEqual(got, want); return; } catch { await driver.sleep(150); } } throw new Error(`wanted ${JSON.stringify(want)}\n     state ${JSON.stringify(await state())}`); };
let failed = 0;
const check = async (name, fn) => { try { await fn(); console.log("ok  ", name); } catch (e) { failed++; console.log("FAIL", name, "\n    ", String(e.message ?? e).slice(0, 600)); } };
try {
  await driver.installAddon(addon, true);
  await driver.sleep(1200);
  const [work, ...others] = await driver.getAllWindowHandles();
  console.log("tabs opened on install:", others.length);   // the first page after installing takes the front; come back to ours
  await driver.switchTo().window(work);
  console.log("Firefox", (await driver.getCapabilities()).get("browserVersion"));
  const keys = (text) => driver.actions().sendKeys(text).perform();   // sendKeys on the element loses letters in Lexical, with or without the extension
  for (const host of HOSTS) {
    const open = async () => { await driver.get(`https://${host}:8443/`); await driver.sleep(700); const el = await driver.findElement(By.css("#foot textarea, #foot [contenteditable=true]")); await el.click(); return el; };
    await check(`${host}: Enter`, async () => {
      await open();
      assert.equal(await driver.executeScript("return document.querySelectorAll('datamuzzle-overlay').length"), 1, "overlay present");
      await keys("Call Mr Karim Haddad on +974 5512 3456 today");
      await driver.sleep(300);
      await keys(Key.ENTER);
      await eventually(async () => (await sent()).map(plain), ["Call Mr [NAME_1] on [PHONE_1] today"], "sent");
    });
    await check(`${host}: Send button`, async () => {
      await open();
      await keys("هاتف السيد خالد بن عمر 98123456 الآن");
      await driver.findElement(By.id("send")).click();
      await eventually(async () => (await sent()).map(plain), ["هاتف السيد [NAME_1] [PHONE_1] الآن"], "sent");
    });
    await check(`${host}: paste`, async () => {
      const el = await open();
      await driver.executeScript("const t = document.createElement('textarea'); t.id = 'src'; t.value = 'Call Mr Karim Haddad on +974 5512 3456 today'; document.getElementById('log').append(t); t.focus(); t.select();");
      await driver.actions().keyDown(Key.CONTROL).sendKeys("c").keyUp(Key.CONTROL).perform();
      await driver.executeScript("document.getElementById('src').remove(); window.__seen.length = 0;");
      await el.click();
      await driver.actions().keyDown(Key.CONTROL).sendKeys("v").keyUp(Key.CONTROL).perform();
      await eventually(async () => plain(await driver.executeScript("return window.__editor.read()")), "Call Mr [NAME_1] on [PHONE_1] today", "box");
      assert.ok(!(await driver.executeScript("return window.__seen.join()")).includes("Haddad"), "the page saw the value");
    });
  }
  // Files: the question is asked before the site has anything, and the copy it gets holds none of the values.
  const files = () => driver.executeScript("return window.__files.map((f) => ({ name: f.name, text: f.text, bytes: f.bytes }))");
  const inside = async (f) => { if (!f.bytes) return f.text; const zip = new Zip(new Uint8Array(Buffer.from(f.bytes, "base64"))); return (await Promise.all(zip.names(/./).map(async (n) => new TextDecoder().decode(await zip.unpack(n))))).join("\n"); };
  /** What the panel sees of itself, for a failure. */
  const inPanel = () => driver.executeAsyncScript(`const done = arguments[arguments.length - 1], w = window.wrappedJSObject ?? window, out = { body: document.body.className, title: document.getElementById("title").textContent, buttons: document.querySelectorAll("button").length, size: [innerWidth, innerHeight], hidden: document.hidden, known: "isVisible" in IntersectionObserverEntry.prototype };
    new IntersectionObserver((list) => { out.seen = list.map((e) => [e.target.id, e.isIntersecting, e.isVisible, e.intersectionRatio, e.boundingClientRect.height]); }).observe(document.getElementById("title"));
    try { w.chrome.tabs.getCurrent().then((t) => { out.tab = t && [typeof t.id, t.status]; }, (e) => { out.tab = String(e); }); } catch (e) { out.tab = String(e); }
    setTimeout(() => done(out), 800);`);
  for (const [name, copy, secrets, kept] of [["paie-fr.xlsx", "paie-fr.xlsx", ["Trabelsi", "8452196", "tournesol"], "Salaire brut"], ["contrat-fr.docx", "contrat-fr.docx", ["Trabelsi", "07123455"], "Salaire"],
    ["bulletin-fr.pdf", "bulletin-fr.txt", ["Trabelsi", "08452196", "tournesol"], "Salaire de base\t1 850,500"], ["ajour-ar.pdf", "ajour-ar.txt", ["نجلاء", "08452196"], "الاسم"], ["scan.pdf", null, [], ""], ["ancien.xls", null, [], ""]]) await check(name, async () => {
    await driver.get(`https://chatgpt.com:8443/`); await driver.sleep(700);
    await driver.findElement(By.id("file")).sendKeys(join(root, "extension-tools/fixtures/files", name));
    await driver.sleep(1500);
    assert.deepEqual((await files()).map((f) => f.name), [], "the site has nothing yet");
    assert.equal(await driver.executeScript("return window.length"), 0, "the page can't see the frame of the question");
    await driver.wait(async () => {   // two frames of ours are there: the one the file is read in, and the question
      for (const n of [0, 1]) { await driver.switchTo().defaultContent(); if (await driver.switchTo().frame(n).then(() => true, () => false) && (await driver.findElements(By.id("title"))).length) return true; }
      return false;
    }, 5000, "the question is on the page");
    const button = await driver.wait(until.elementLocated(By.css(".armed .row button")), 5000).catch(async (e) => { throw new Error(`${e.message}\n     panel ${JSON.stringify(await inPanel())}`); });   // the first is the safe one
    const says = await driver.findElement(By.id("title")).getText();
    assert.match(says, copy ? /holds \d+ private values$/ : /could not be checked$/, `${says}: ${await driver.findElement(By.id("main")).getText().catch(() => "")}`);
    await button.click().catch(() => {});   // the frame closes under the click
    await driver.switchTo().defaultContent();
    if (!copy) { await driver.sleep(500); return assert.deepEqual(await files(), []); }
    await driver.wait(async () => (await files()).length === 1, 5000, "the copy arrives");
    const [f] = await files(), text = await inside(f);
    assert.equal(f.name, copy);
    for (const s of secrets) assert.ok(!text.includes(s), `${s} is in the copy`);
    assert.ok(text.includes(kept), text.slice(0, 300));
  });
  await check("the panel opens, and its buttons work: a masked copy of a file", async () => {
    await driver.get("https://chatgpt.com:8443/");
    await driver.sleep(700);
    const csv = join(dir, "clients.csv");
    writeFileSync(csv, "name,phone,password\nKarim Haddad,+974 5512 3456,tournesol\n");
    await driver.findElement(By.id("file")).sendKeys(csv);
    const inPanel = async (fn) => {   // the frame stands in a closed shadow root, but the driver counts it like any other
      for (let i = 0; i < 40; i++) {
        await driver.sleep(150);
        try { await driver.switchTo().frame(0); if (await driver.executeScript("return !!document.getElementById('title')?.textContent")) return await fn(); } catch (e) { if (i > 38) throw e; } finally { await driver.switchTo().defaultContent(); }
      }
      throw new Error("the panel stayed empty");
    };
    await inPanel(async () => {
      assert.equal(await driver.findElement(By.id("title")).getText(), "clients.csv holds 3 private values");
      const button = await driver.wait(until.elementLocated(By.css(".armed .row button.main")), 5000);
      await driver.actions().move({ origin: button }).click().perform();
      await driver.sleep(600);
    });
    await eventually(() => driver.executeScript("return window.__files.map((f) => f.text)").then((l) => l.map((t) => plain(t).trim())), ["name,phone,password\n[NAME_1],[PHONE_1],[SECRET_1]"]);
  });
} finally { await driver.quit(); server.close(); }
if (failed) { console.log(`${failed} failed`); process.exit(1); }
