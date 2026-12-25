// Pictures of the real extension at work, for the README, the docs and the store page. The chat page is the neutral stand-in
// from fixtures/, not a real site. Every name and number is invented.
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { test, OUT, site, overlay, waitPill, waitAlert, openPanel, armed, panel, editor, type, paste } from "./helpers.mjs";

const DIR = join(OUT, "screens");
mkdirSync(DIR, { recursive: true });
const shot = (page, name) => page.screenshot({ path: join(DIR, `${name}.png`) });
// A real 2x screen, not Playwright's emulated one, which draws the panel's frame at half size.
const context = { viewport: null }, args = ["--window-size=1000,820", "--force-device-scale-factor=2"];
const still = (page) => page.waitForTimeout(700);

const EN = "Write a polite reply to Mr Karim Haddad. His card 4111 1111 1111 1111 was charged twice, and the refund goes to QA85 QNBA 0000 0000 1234 5678 9012 3. He is on +974 5512 3456 today.";
const EN_ANSWER = "Dear {NAME},\n\nThank you for letting us know. We have confirmed that your card {CARD} was charged twice.\n\nThe refund is on its way to {IBAN}. If you have any question, we will call you on {PHONE}.\n\nKind regards,";
const AR = "اكتب رسالة إلى السيد خالد بن عمر بخصوص استرداد مبلغ 3,500 دينار إلى حسابه TN59 1000 6035 1835 9847 8831. رقم هاتفه 98123456 وبريده khaled.benomar@example.tn اليوم";
const AR_ANSWER = "السيد {NAME} المحترم،\n\nنؤكّد لكم تحويل مبلغ 3,500 دينار إلى حسابكم {IBAN}.\n\nسنتّصل بكم على الرقم {PHONE} بعد إتمام التحويل، ونرسل الوصل إلى {EMAIL}.\n\nمع خالص التحيّة،";

test.describe("English", () => {
  test.use({ options: { context, args, canned: EN_ANSWER } });
  test("write, panel, answer", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await type(page, EN);
    await waitPill(page, "busy");
    await still(page);
    await shot(page, "en-1-write");
    await openPanel(page);
    await still(page);
    await shot(page, "en-2-panel");
    await editor(page).click({ position: { x: 20, y: 12 } });
    await page.keyboard.press("ControlOrMeta+End");
    await page.keyboard.press("Enter");
    await page.locator(".answer", { hasText: "Kind regards" }).waitFor();
    await page.waitForTimeout(1200);
    await shot(page, "en-3-answer");
    await (await overlay(page)).read.click();
    await armed(await panel(page));
    await still(page);
    await shot(page, "en-4-real");
  });
  test("file", async ({ open }) => {
    const page = await open(site("Claude"));
    await waitPill(page, "on");
    await page.evaluate(() => {});
    const { writeFileSync } = await import("node:fs");
    const f = join(DIR, "clients.csv");
    writeFileSync(f, "name,phone,iban\nMr Karim Haddad,+974 5512 3456,QA85 QNBA 0000 0000 1234 5678 9012 3\nMs Sarah Okonkwo,+44 7700 900123,GB29 NWBK 6016 1331 9268 19\n");
    const cdp = await page.context().newCDPSession(page);
    const { result } = await cdp.send("Runtime.evaluate", { expression: "document.getElementById('file')" });
    await cdp.send("DOM.setFileInputFiles", { files: [f], objectId: result.objectId });
    await armed(await panel(page));
    await still(page);
    await shot(page, "en-5-file");
  });
  test("warning", async ({ open }) => {
    const page = await open(site("ChatGPT"), "?mode=hidden");
    await waitPill(page, "none");
    { const h = await page.evaluate(() => innerHeight); await page.mouse.click(300, h - 60); }
    await page.keyboard.type("my phone is");
    await waitAlert(page, "You are not protected here");
    await still(page);
    await shot(page, "en-6-warning");
  });
  test("first page and settings", async ({ open, ctx }) => {
    const hi = await open(`chrome-extension://${ctx.extId}/ui/welcome.html`);
    await still(hi);
    await hi.screenshot({ path: join(DIR, "en-7-welcome.png"), fullPage: true });
    const set = await open(`chrome-extension://${ctx.extId}/ui/options.html`);
    await still(set);
    await set.screenshot({ path: join(DIR, "en-8-settings.png"), fullPage: true });
  });
});

test.describe("Arabic", () => {
  test.use({ options: { context, args, canned: AR_ANSWER } });
  test("write, panel, answer", async ({ open, ctx }) => {
    await ctx.worker.evaluate(() => chrome.storage.local.set({ settings: { language: "ar" } }));
    const page = await open(site("Gemini"), "?dir=rtl&theme=dark");
    await waitPill(page, "on");
    await type(page, AR);
    await waitPill(page, "busy");
    await still(page);
    await shot(page, "ar-1-write");
    await openPanel(page);
    await still(page);
    await shot(page, "ar-2-panel");
    await editor(page).click({ position: { x: 20, y: 12 } });
    await page.keyboard.press("ControlOrMeta+End");
    await page.keyboard.press("Enter");
    await page.locator(".answer", { hasText: "خالص" }).waitFor();
    await page.waitForTimeout(1200);
    await shot(page, "ar-3-answer");
    await (await overlay(page)).read.click();
    await armed(await panel(page));
    await still(page);
    await shot(page, "ar-4-real");
    const hi = await open(`chrome-extension://${ctx.extId}/ui/welcome.html`);
    await still(hi);
    await hi.screenshot({ path: join(DIR, "ar-7-welcome.png"), fullPage: true });
  });
});

test.describe("film", () => {
  test.use({ options: { context: { viewport: { width: 860, height: 660 }, deviceScaleFactor: 1 }, canned: EN_ANSWER } });
  test("frames", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    let n = 0;
    const frame = (ms) => page.screenshot({ path: join(DIR, `film-${String(n++).padStart(2, "0")}-${ms}.jpg`), type: "jpeg", quality: 82 });
    await editor(page).evaluate((el) => { el.spellcheck = false; });
    await frame(900);
    await editor(page).click();
    const words = EN.split(" ");
    for (let i = 0; i < words.length; i += 3) { await page.keyboard.type(words.slice(i, i + 3).join(" ") + " "); await page.waitForTimeout(260); await frame(170); }
    await page.waitForTimeout(400); await frame(1500);
    await page.keyboard.press("Enter");
    for (let i = 0; i < 6; i++) { await page.waitForTimeout(90); await frame(130); }
    await page.locator(".answer", { hasText: "Kind regards" }).waitFor();
    await page.waitForTimeout(700); await frame(2200);
    await (await overlay(page)).read.click();
    await armed(await panel(page));
    await page.waitForTimeout(700); await frame(3800);
  });
});
