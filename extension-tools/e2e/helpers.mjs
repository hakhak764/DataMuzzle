// Runs the real, unpacked extension in Chromium against the stand-in pages in fixtures/. Every address is answered from this
// folder: no test ever reaches a live site.
import { chromium, test as base, expect } from "@playwright/test";
import { readFileSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

export { expect };
const here = dirname(fileURLToPath(import.meta.url));
export const EXT = join(here, "../../extension");
export const OUT = join(here, "../out");
const read = (f) => readFileSync(join(here, "../fixtures", f), "utf8");
const HTML = read("page.html"), JS = read("app.bundle.js"), CSS = read("page.css");
await import("../../extension/content/sites.js");
export const SITES = globalThis.DataMuzzle.sites.SITES;
export const urlOf = (s, q = "") => `https://${s.hosts[0]}${s.path ?? ""}/${q}`;
export const site = (name) => SITES.find((s) => s.name === name);

// As strict as the real sites or stricter: no inline script or style, no frames, no connections.
const CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; frame-src 'none'; connect-src 'none'; base-uri 'none'";

export const test = base.extend({
  options: [{}, { option: true }],
  ctx: async ({ options }, use) => {
    const dir = mkdtempSync(join(tmpdir(), "dm-"));
    const context = await chromium.launchPersistentContext(dir, {
      channel: "chromium", viewport: { width: 1280, height: 800 }, acceptDownloads: false,
      args: [`--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`, `--lang=${options.lang ?? "en-US"}`, ...(options.args ?? [])],
      ...options.context,
    });
    context.canned = options.canned ?? "";
    context.requests = [];
    context.on("request", (r) => context.requests.push({ url: r.url(), from: r.serviceWorker() ? "worker" : "page" }));
    await context.route(/^https?:/, (route) => {
      const url = new URL(route.request().url());
      const known = SITES.some((s) => s.hosts.includes(url.hostname)) || url.hostname === "other.example";
      if (!known) return route.abort();
      if (url.pathname === "/fixture.js") return route.fulfill({ contentType: "text/javascript", body: JS });
      if (url.pathname === "/fixture.css") return route.fulfill({ contentType: "text/css", body: CSS });
      if (route.request().resourceType() !== "document") return route.fulfill({ status: 404, body: "" });
      return route.fulfill({ contentType: "text/html; charset=utf-8", headers: { "content-security-policy": url.searchParams.has("frames") ? CSP.replace("frame-src 'none'", "frame-src 'self' chrome-extension:") : CSP },
        body: HTML.replace("<!--CANNED-->", context.canned ? `<template id="canned"></template><div hidden id="canned">${context.canned}</div>`.replace('<template id="canned"></template>', "") : "") });
    });
    const worker = context.serviceWorkers()[0] ?? await context.waitForEvent("serviceworker");
    context.worker = worker;
    context.extId = new URL(worker.url()).host;
    // On install the extension opens its welcome page in a tab of its own. Left there, it can end up in front of the page under
    // test, and Chromium draws a page behind another tab about once a second: clicks then land on what was there before.
    const hello = () => context.pages().find((p) => p.url() === `chrome-extension://${context.extId}/ui/welcome.html`);
    await expect.poll(() => !!hello(), { message: "the welcome page opens on install", timeout: 10_000 }).toBe(true);
    await hello().close();
    await use(context);
    await context.close();
    rmSync(dir, { recursive: true, force: true });
  },
  open: async ({ ctx }, use) => {
    await use(async (s, q = "") => {
      const page = await ctx.newPage();
      page.problems = [];
      page.on("pageerror", (e) => page.problems.push(String(e)));
      page.on("console", (m) => { if (m.type() === "error" && !/Failed to load resource|net::ERR/.test(m.text())) page.problems.push(m.text()); });
      await page.goto(typeof s === "string" ? s : urlOf(s, q));
      return page;
    });
  },
});

// ---------------------------------------------------------------- the overlay sits in a closed shadow root: reached with the debugger, as a page could not
export async function overlay(page) {
  const cdp = page.cdp ??= await page.context().newCDPSession(page);
  const { root } = await cdp.send("DOM.getDocument", { depth: -1, pierce: true });
  let host = null;
  (function walk(n) { if (n.nodeName === "DATAMUZZLE-OVERLAY") host = n; else for (const c of [...(n.children ?? []), ...(n.shadowRoots ?? [])]) if (!host) walk(c); })(root);
  if (!host) return null;
  const all = [];
  (function walk(n) { all.push(n); for (const c of [...(n.children ?? []), ...(n.shadowRoots ?? [])]) walk(c); })(host);
  const attr = (n, k) => { const i = (n.attributes ?? []).findIndex((x, j) => j % 2 === 0 && x === k); return i < 0 ? null : n.attributes[i + 1]; };
  const text = (n) => (n.nodeType === 3 ? n.nodeValue : (n.children ?? []).map(text).join(""));
  const wrap = (n) => n && ({
    hidden: attr(n, "hidden") !== null, text: text(n).trim(), state: attr(n, "data-state"),
    async box() { const { model } = await cdp.send("DOM.getBoxModel", { nodeId: n.nodeId }); const q = model.border; return { x: q[0], y: q[1], width: q[2] - q[0], height: q[5] - q[1] }; },
    async click() { const b = await this.box(); await page.mouse.click(b.x + b.width / 2, b.y + b.height / 2); },
  });
  const cls = (c) => wrap(all.find((n) => (attr(n, "class") ?? "").split(" ").includes(c)));
  return {
    pill: cls("pill"), alert: cls("alert"), read: cls("read"),
    select: wrap(all.find((n) => attr(n, "class") === "hidesel")),
    frame: wrap(all.find((n) => n.nodeName === "IFRAME")),
    button: (label) => wrap(all.find((n) => n.nodeName === "BUTTON" && text(n).trim() === label)),
    everything: all.map(text).join(" "),
  };
}
export const pillState = async (page) => (await overlay(page))?.pill?.state ?? null;
export async function waitPill(page, state) { await expect.poll(() => pillState(page), { timeout: 8000, message: `pill ${state}` }).toBe(state); }
export async function waitAlert(page, part) { await expect.poll(async () => { const a = (await overlay(page))?.alert; return a && !a.hidden ? a.text : ""; }, { timeout: 8000 }).toContain(part); }

export async function panel(page) {
  let f;
  await expect.poll(async () => { f = page.frames().find((x) => x.url().includes("/ui/panel.html")); return f ? await f.locator("#title").textContent().catch(() => "") : ""; }, { timeout: 8000 }).not.toBe("");
  return f;
}
/** The panel's buttons work once it has been in plain view for a moment. */
export async function armed(f) { const t = Date.now(); await f.locator("body.armed").waitFor({ timeout: 4000 }); test.info().annotations.push({ type: "panel ready after ms", description: String(Date.now() - t) }); return f; }
/** Press a button in the panel with the real pointer. (A locator's own click never returns when the panel closes under it.) */
export async function press(page, button) { const b = await button.boundingBox(); await page.mouse.click(b.x + b.width / 2, b.y + b.height / 2); }
export async function openPanel(page) { await (await overlay(page)).pill.click(); return armed(await panel(page)); }

export const editor = (page) => page.locator("#foot textarea, #foot [contenteditable=true]").first();
export const boxText = (page) => page.evaluate(() => window.__editor.read());
export const sent = (page) => page.evaluate(() => window.__sent);
export async function type(page, text) {   // real key presses; a new line is Shift+Enter, as people do
  await editor(page).click();
  const lines = text.split("\n");
  for (const [i, line] of lines.entries()) { if (i) await page.keyboard.press("Shift+Enter"); await page.keyboard.insertText(line.slice(0, -3)); await page.keyboard.type(line.slice(-3)); }
}
export async function paste(page, text) {
  await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
  await editor(page).click();
  await page.evaluate((t) => navigator.clipboard.writeText(t), text);
  await page.keyboard.press("ControlOrMeta+V");
}
export const TAG = /\[([A-Z]+)_([A-Z]{3})(\d+)\]/g;
/** "[PHONE_KQT1]" -> "[PHONE_1]": the code is random, so tests compare without it. */
export const plain = (s) => s.replace(TAG, "[$1_$3]");
