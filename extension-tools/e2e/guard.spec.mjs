import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test, expect, SITES, site, overlay, waitPill, waitAlert, openPanel, armed, press, panel, editor, boxText, sent, type, paste, plain, pillState } from "./helpers.mjs";

const RAW = ["Karim Haddad", "+974 5512 3456", "QA85 QNBA 0000 0000 1234 5678 9012 3", "k.haddad@example.qa"];
const MESSAGE = `Write to Mr Karim Haddad about the late refund.\nPhone: +974 5512 3456, account QA85 QNBA 0000 0000 1234 5678 9012 3.\nMail k.haddad@example.qa today`;
const MASKED = `Write to Mr [NAME_1] about the late refund.\nPhone: [PHONE_1], account [IBAN_1].\nMail [EMAIL_1] today`;
const ARABIC = "اكتب إلى السيد خالد بن عمر، هاتفه 98123456 وحسابه TN59 1000 6035 1835 9847 8831 اليوم";
const ARABIC_MASKED = "اكتب إلى السيد [NAME_1]، هاتفه [PHONE_1] وحسابه [IBAN_1] اليوم";
const clean = (text) => { for (const v of [...RAW, "98123456", "TN59"]) expect(text).not.toContain(v); };

for (const s of SITES) {
  test.describe(s.name, () => {
    test("Enter: private values are swapped for tags, the rest of the message is untouched", async ({ open }) => {
      const page = await open(s);
      await waitPill(page, "on");
      await type(page, MESSAGE);
      await waitPill(page, "busy");
      await expect.poll(async () => (await overlay(page)).pill.text).toBe("4 to hide");
      await page.keyboard.press("Enter");
      await expect.poll(() => sent(page)).toHaveLength(1);
      expect(plain((await sent(page))[0])).toBe(MASKED);
      await page.waitForTimeout(2200);
      expect(await sent(page), "sent once, not twice").toHaveLength(1);
      expect((await overlay(page)).alert.hidden, (await overlay(page)).alert.text).toBe(true);
      expect(page.problems).toEqual([]);
    });
    test("Send button", async ({ open }) => {
      const page = await open(s);
      await waitPill(page, "on");
      await type(page, MESSAGE);
      await page.click("#send");
      await expect.poll(() => sent(page)).toHaveLength(1);
      expect(plain((await sent(page))[0])).toBe(MASKED);
      await page.waitForTimeout(400);
      expect(await sent(page)).toHaveLength(1);
    });
    test("Paste: the page never sees the real values, in any event or in the box", async ({ open }) => {
      const page = await open(s);
      await waitPill(page, "on");
      await paste(page, MESSAGE);
      await expect.poll(async () => plain(await boxText(page))).toBe(MASKED);
      await waitPill(page, "done");
      clean((await page.evaluate(() => window.__seen)).filter((x) => !x.startsWith("clipboard")).join("\n"));
      await page.keyboard.press("Enter");
      await expect.poll(() => sent(page)).toHaveLength(1);
      expect(plain((await sent(page))[0])).toBe(MASKED);
    });
    test("Arabic, right to left", async ({ open }) => {
      const page = await open(s, "?dir=rtl");
      await waitPill(page, "on");
      await type(page, ARABIC);
      await page.keyboard.press("Enter");
      await expect.poll(() => sent(page)).toHaveLength(1);
      expect(plain((await sent(page))[0])).toBe(ARABIC_MASKED);
    });
  });
}

const TABLE = "Site\tLogin\tMot de passe\nGmail\tk.haddad@example.qa\ttournesol\nFacebook\tkarim77\tSoleil2024";
const noPasswords = (text) => { clean(text); for (const v of ["tournesol", "Soleil2024"]) expect(text).not.toContain(v); };
const EACH_EDITOR = ["ChatGPT", "Gemini", "Perplexity", "Copilot"].map(site);   // ProseMirror, Quill, Lexical, React textarea

test.describe("behaviour", () => {
  for (const s of EACH_EDITOR) {
    test(`a clean message goes straight through (${s.name})`, async ({ open }) => {
      const page = await open(s);
      await waitPill(page, "on");
      await type(page, "Explain photosynthesis in two lines");
      await page.keyboard.press("Enter");
      await expect.poll(() => sent(page)).toEqual(["Explain photosynthesis in two lines"]);
    });
    test(`fast typist: Enter in the same moment as the last key, twice (${s.name})`, async ({ open }) => {
      const page = await open(s);
      await waitPill(page, "on");
      await editor(page).click();
      await page.keyboard.insertText("Call +974 5512 3456 no");
      await page.keyboard.type("w");
      await Promise.all([page.keyboard.press("Enter"), page.keyboard.press("Enter")]);
      await expect.poll(() => sent(page)).toHaveLength(1);
      await page.waitForTimeout(500);
      expect((await sent(page)).map(plain)).toEqual(["Call [PHONE_1] now"]);
    });
    test(`the user lets the site see one value (${s.name})`, async ({ open }) => {
      const page = await open(s);
      await waitPill(page, "on");
      await paste(page, "Call Mr Karim Haddad on +974 5512 3456");
      await waitPill(page, "done");
      const p = await openPanel(page);
      await expect(p.locator("li")).toHaveCount(2);
      await p.locator("li", { hasText: "Karim Haddad" }).getByRole("button").click();
      await expect.poll(async () => plain(await boxText(page))).toBe("Call Mr Karim Haddad on [PHONE_1]");
      await editor(page).press("Enter");
      await expect.poll(() => sent(page)).toHaveLength(1);
      expect(plain((await sent(page))[0])).toBe("Call Mr Karim Haddad on [PHONE_1]");
    });
    test(`hide a word the rules missed (${s.name})`, async ({ open }) => {
      const page = await open(s);
      await waitPill(page, "on");
      await type(page, "The launch of Falconer is in May");
      await editor(page).evaluate((el) => {
        if (el instanceof HTMLTextAreaElement) { const i = el.value.indexOf("Falconer"); el.setSelectionRange(i, i + 8); document.dispatchEvent(new Event("selectionchange")); return; }
        const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); const n = w.nextNode(); const i = n.data.indexOf("Falconer");
        getSelection().setBaseAndExtent(n, i, n, i + 8);
      });
      await expect.poll(async () => (await overlay(page)).select.hidden).toBe(false);
      await (await overlay(page)).select.click();
      await expect.poll(async () => plain(await boxText(page))).toBe("The launch of [PRIVATE_1] is in May");
    });
    test(`undo with the keyboard, then Enter: hidden again (${s.name})`, async ({ open }) => {
      const page = await open(s);
      await waitPill(page, "on");
      await type(page, "Call +974 5512 3456 now");
      await page.waitForTimeout(1200);   // Quill joins changes made within a second into one undo step: undo would empty the box
      const p = await openPanel(page);
      await p.getByRole("button", { name: "Hide now" }).click();
      await expect.poll(async () => plain(await boxText(page))).toBe("Call [PHONE_1] now");
      await editor(page).click();
      await page.keyboard.press("ControlOrMeta+Z");
      await page.keyboard.press("End");
      await page.keyboard.press("Enter");
      await expect.poll(() => sent(page)).toHaveLength(1);
      clean((await sent(page))[0]);
    });
  }

  test("a long list scrolls inside the panel, and the message box stays in view", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await paste(page, "Call " + Array.from({ length: 24 }, (_, i) => `+974 5512 34${10 + i}`).join(", "));
    await waitPill(page, "done");
    const p = await openPanel(page);
    await expect(p.locator("#main li")).toHaveCount(24);
    await armed(p);
    const f = await (await overlay(page)).frame.box(), b = await editor(page).boundingBox();
    expect(f.y).toBeGreaterThanOrEqual(0);
    expect(f.y + f.height).toBeLessThanOrEqual(b.y);
  });

  test("a layout it can't see into: a loud warning, not silence", async ({ open }) => {
    const page = await open(site("ChatGPT"), "?mode=hidden");
    await waitPill(page, "none");
    await page.mouse.click(400, 740);
    await page.keyboard.type("my phone is");
    await waitAlert(page, "You are not protected here");
    await waitPill(page, "blind");
  });
  test("a message box inside a frame of the site: a loud warning too", async ({ open }) => {
    const page = await open(site("Copilot"), "?mode=frame&frames=1");
    await waitPill(page, "none");
    await page.frameLocator("#inner").locator("#foot textarea").click();
    await waitAlert(page, "You are not protected here");
    await waitPill(page, "blind");
  });
  for (const label of ["Enviar", "发送", "送信", "Gönder"]) test(`Send in a language it does not know: ${label}`, async ({ open }) => {
    const page = await open(site("Meta AI"), `?label=${encodeURIComponent(label)}`);
    await waitPill(page, "on");
    await type(page, "Call +974 5512 3456 now");
    await page.click("#send");
    await expect.poll(() => sent(page)).toHaveLength(1);
    expect(plain((await sent(page))[0])).toBe("Call [PHONE_1] now");
  });
  for (const on of ["pointerdown", "mousedown", "keyup"]) test(`a site that sends on ${on}, not on click`, async ({ open }) => {
    const page = await open(site("Copilot"), `?on=${on}`);
    await waitPill(page, "on");
    await type(page, "Call +974 5512 3456 now");
    if (on === "keyup") await page.keyboard.press("Enter", { delay: 90 }); else await page.click("#send", { delay: 90 });
    await expect.poll(() => sent(page)).not.toHaveLength(0);
    await page.waitForTimeout(500);
    expect((await sent(page)).map(plain)).toEqual(["Call [PHONE_1] now"]);
  });
  for (const s of ["Copilot", "Perplexity", "ChatGPT"]) for (const combo of ["Alt+Enter", "ControlOrMeta+Enter", "ControlOrMeta+Shift+Enter"]) test(`${combo} on ${s} never sends raw text`, async ({ open }) => {
    const page = await open(site(s));
    await waitPill(page, "on");
    await type(page, "Call +974 5512 3456 now");
    await page.keyboard.press(combo);
    await page.waitForTimeout(900);
    for (const m of await sent(page)) clean(m);
    clean(await boxText(page));
  });
  test("the Send icon is a drawing inside the button", async ({ open }) => {
    const page = await open(site("Meta AI"), "?icon=1&label=Go");
    await waitPill(page, "on");
    await type(page, "Call +974 5512 3456 now");
    await page.click("#send svg");
    await expect.poll(async () => (await sent(page)).map(plain)).toEqual(["Call [PHONE_1] now"]);
  });
  test("the box is replaced while its text is being hidden", async ({ open }) => {
    const page = await open(site("Copilot"), "?mode=remount");
    await waitPill(page, "on");
    await type(page, "Call +974 5512 3456 now");
    await page.click("#send");
    await page.waitForTimeout(1500);
    for (const m of await sent(page)) clean(m);
  });
  test("a paste made beside the box is masked too, and goes into the box", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
    await page.evaluate(() => navigator.clipboard.writeText("Call +974 5512 3456 now"));
    await page.mouse.click(300, 300);
    await page.keyboard.press("ControlOrMeta+V");
    await expect.poll(async () => plain(await boxText(page))).toBe("Call [PHONE_1] now");
    clean(await page.evaluate(() => window.__seen.join()));
  });
  test("a paste whose link hides an address: only the words go in", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
    await editor(page).click();
    await page.evaluate(() => navigator.clipboard.write([new ClipboardItem({ "text/plain": new Blob(["write to the office"], { type: "text/plain" }), "text/html": new Blob(['<a href="mailto:k.haddad@example.qa">write to the office</a>'], { type: "text/html" }) })]));
    await page.evaluate(() => { window.__html = []; window.addEventListener("paste", (e) => window.__html.push(e.clipboardData.getData("text/html")), true); });
    await page.keyboard.press("ControlOrMeta+V");
    await expect.poll(() => boxText(page)).toBe("write to the office");
    clean(await page.evaluate(() => window.__html.join()));
  });
  for (const s of EACH_EDITOR) test(`a pasted table: the column titled "Mot de passe" is hidden (${s.name})`, async ({ open }) => {
    const page = await open(s);
    await waitPill(page, "on");
    await paste(page, TABLE);
    await expect.poll(async () => (plain(await boxText(page)).match(/\[SECRET_\d\]/g) ?? []).length).toBe(2);
    noPasswords((await page.evaluate(() => window.__seen)).filter((x) => !x.startsWith("clipboard")).join("\n"));
    await page.keyboard.press("Enter");
    await expect.poll(() => sent(page)).toHaveLength(1);
    const text = (await sent(page))[0];
    noPasswords(text);
    expect(plain(text)).toMatch(/Gmail\s\[EMAIL_1\]\s\[SECRET_1\]\s+Facebook\skarim77\s\[SECRET_2\]/);
  });
  test("a table copied from a web page keeps its columns, and its passwords are hidden", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
    await editor(page).click();
    await page.evaluate((t) => navigator.clipboard.write([new ClipboardItem({ "text/html": new Blob([`<table>${t.split("\n").map((r) => `<tr>${r.split("\t").map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</table>`], { type: "text/html" }) })]), TABLE);
    await page.keyboard.press("ControlOrMeta+V");
    await expect.poll(async () => (plain(await boxText(page)).match(/\[SECRET_\d\]/g) ?? []).length).toBe(2);
    noPasswords(await page.evaluate(() => window.__seen.join()));
  });
  for (const s of EACH_EDITOR) test(`a plain word as a password, and the same word again further on (${s.name})`, async ({ open }) => {
    const page = await open(s);
    await waitPill(page, "on");
    await type(page, "My wifi password is tournesol, and Password: Soleil2024. Is Soleil2024 a good one?");
    await page.keyboard.press("Enter");
    await expect.poll(() => sent(page)).toHaveLength(1);
    noPasswords((await sent(page))[0]);
  });
  for (const s of EACH_EDITOR) test(`values beside a tag from another day are hidden without doubling the text (${s.name})`, async ({ open }) => {
    const page = await open(s);
    await waitPill(page, "on");
    await type(page, "Password: [SECRET_ZZZ1]tournesol2024 then tournesol2024 again. CIN : BK445566, later BK445566.");
    await page.keyboard.press("Enter");
    await expect.poll(() => sent(page)).toHaveLength(1);
    expect((await sent(page))[0].replace(/_(?!ZZZ)[A-Z]{3}(\d)\]/g, "_$1]").trim()).toBe("Password: [SECRET_ZZZ1][SECRET_1] then [SECRET_1] again. CIN : [ID_1], later [ID_1].");
  });
  test("a password on its own line: the greeting below it is no password, and no alarm follows", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await paste(page, "Mot de passe : tournesol\nBonjour");
    await waitPill(page, "done");
    expect(plain(await boxText(page))).toMatch(/^Mot de passe : \[SECRET_1\]\s+Bonjour$/);
    await page.waitForTimeout(500);
    expect((await pillState(page)) ?? "done").toBe("done");
    await page.keyboard.press("Enter");
    await expect.poll(() => sent(page)).toHaveLength(1);
    await page.waitForTimeout(1500);
    expect((await overlay(page)).alert.hidden, (await overlay(page)).alert.text).toBe(true);
  });
  test("a paste that carries only formatted text is masked", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
    await editor(page).click();
    await page.evaluate(() => navigator.clipboard.write([new ClipboardItem({ "text/html": new Blob(["<p>Call <b>+974 5512 3456</b> now</p>"], { type: "text/html" }) })]));
    await page.keyboard.press("ControlOrMeta+V");
    await expect.poll(async () => plain(await boxText(page))).toBe("Call [PHONE_1] now");
    clean(await page.evaluate(() => window.__seen.join()));
  });
  test("a copied picture still arrives, with a note that it was not checked", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
    await editor(page).click();
    await page.evaluate(async () => {
      window.__pics = 0; document.getElementById("foot").addEventListener("paste", (e) => { window.__pics += e.clipboardData.files.length; }, true);
      const c = document.createElement("canvas"); c.width = c.height = 8;
      const png = await new Promise((r) => c.toBlob(r, "image/png"));
      await navigator.clipboard.write([new ClipboardItem({ "image/png": png, "text/html": new Blob(['<img alt="Photo of Mr Karim Haddad">'], { type: "text/html" }) })]);
    });
    await page.keyboard.press("ControlOrMeta+V");
    await expect.poll(() => page.evaluate(() => window.__pics)).toBe(1);
    await waitAlert(page, "was not checked");
  });
  test("a file pasted while a search field has the focus is looked at too", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
    await page.evaluate(async () => {
      const field = document.createElement("input"), c = document.createElement("canvas"); field.id = "search"; document.body.prepend(field); c.width = c.height = 8;
      await navigator.clipboard.write([new ClipboardItem({ "image/png": await new Promise((r) => c.toBlob(r, "image/png")) })]);
    });
    await page.click("#search");
    await page.keyboard.press("ControlOrMeta+V");
    await waitAlert(page, "was not checked");
  });
  test("a paste whose formatted text says more than the plain one: only the plain text goes in", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
    await editor(page).click();
    await page.evaluate(() => { window.__html = []; window.addEventListener("paste", (e) => window.__html.push(e.clipboardData.getData("text/html")), true);
      return navigator.clipboard.write([new ClipboardItem({ "text/plain": new Blob(["see the office"], { type: "text/plain" }), "text/html": new Blob(["<p>see the office</p><p>k.haddad@example.qa</p>"], { type: "text/html" }) })]); });
    await page.keyboard.press("ControlOrMeta+V");
    await expect.poll(() => boxText(page)).toBe("see the office");
    clean(await page.evaluate(() => window.__html.join()));
  });
  for (const s of ["ChatGPT", "Gemini", "Perplexity", "Copilot"]) test(`the caret stays where it was (${s})`, async ({ open, ctx }) => {
    await ctx.worker.evaluate(() => chrome.storage.local.set({ settings: { send: "review" } }));
    const page = await open(site(s));
    await waitPill(page, "on");
    await type(page, "Mail k.haddad@example.qa or call +974 5512 3456 now");
    for (let i = 0; i < 3; i++) await page.keyboard.press("ArrowLeft");
    await page.keyboard.press("Enter");
    await waitAlert(page, "Hidden. Check it");
    await page.keyboard.type("right ");
    await expect.poll(async () => plain(await boxText(page))).toBe("Mail [EMAIL_1] or call [PHONE_1] right now");
  });
  test("Send as it is: the user's choice raises no second alarm", async ({ open }) => {
    const page = await open(site("Copilot"), "?mode=stubborn");
    await waitPill(page, "on");
    await type(page, "Call +974 5512 3456 now");
    await page.keyboard.press("Enter");
    await waitAlert(page, "Message stopped");
    await (await overlay(page)).button("Send as it is").click();
    await expect.poll(() => sent(page)).toEqual(["Call +974 5512 3456 now"]);
    await page.waitForTimeout(1500);
    expect((await overlay(page)).alert.hidden).toBe(true);
  });
  test("no message box on the page: the pill says so", async ({ open }) => {
    const page = await open(site("Claude"), "?mode=none");
    await waitPill(page, "none");
    expect((await overlay(page)).pill.text).toBe("No message box here");
  });
  test("the box arrives late, or is replaced", async ({ open }) => {
    const page = await open(site("ChatGPT"), "?mode=late");
    await waitPill(page, "none");
    await waitPill(page, "on");
  });
  test("an editor that refuses the change: the message is stopped", async ({ open }) => {
    const page = await open(site("Copilot"), "?mode=stubborn");
    await waitPill(page, "on");
    await type(page, "Call +974 5512 3456 now");
    await page.keyboard.press("Enter");
    await waitAlert(page, "Message stopped");
    expect(await sent(page)).toEqual([]);
    await page.keyboard.press("Enter");
    await page.waitForTimeout(800);
    expect(await sent(page)).toEqual([]);
  });
  test("sent by a road the guard does not know: the user is told", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await type(page, "Call +974 5512 3456 now");
    await waitPill(page, "busy");
    await page.evaluate(() => { window.__editor.send(); });   // the site's own script, no key and no click
    await waitAlert(page, "This message went out unmasked");
  });
  test("emptying the box by hand raises no alarm", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await type(page, "Call +974 5512 3456 now");
    await waitPill(page, "busy");
    await page.keyboard.press("ControlOrMeta+A");
    await page.keyboard.press("Delete");
    await page.waitForTimeout(1600);
    expect((await overlay(page)).alert.hidden).toBe(true);
  });
  test("editing an old message in a second box", async ({ open }) => {
    const page = await open(site("ChatGPT"), "?mode=twobox");
    await waitPill(page, "on");
    await page.fill("#edit", "Call +974 5512 3456 now");
    await page.click("#save");
    await expect.poll(() => sent(page)).toHaveLength(1);
    expect(plain((await sent(page))[0])).toBe("Call [PHONE_1] now");
  });
  test("composing Arabic or Asian text: Enter that confirms a word is left alone", async ({ open }) => {
    const page = await open(site("Copilot"));
    await waitPill(page, "on");
    await type(page, "Call +974 5512 3456 now");
    await editor(page).evaluate((el) => el.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", keyCode: 229, isComposing: true, bubbles: true, cancelable: true })));
    await page.waitForTimeout(300);
    expect(await boxText(page)).toContain("+974 5512 3456");
    expect(await sent(page)).toEqual([]);
  });
  test("review mode: hides, waits, then sends on the second press", async ({ open, ctx }) => {
    await ctx.worker.evaluate(() => chrome.storage.local.set({ settings: { send: "review" } }));
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await type(page, "Call +974 5512 3456 now");
    await page.keyboard.press("Enter");
    await waitAlert(page, "Check it, then send");
    expect(await sent(page)).toEqual([]);
    await page.keyboard.press("Enter");
    await expect.poll(() => sent(page)).toHaveLength(1);
    clean((await sent(page))[0]);
  });
  test("switched off for one site", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    const p = await openPanel(page);
    await p.locator("#power").click();
    await waitPill(page, "off");
    await type(page, "Call +974 5512 3456 now");
    await page.keyboard.press("Enter");
    await expect.poll(() => sent(page)).toEqual(["Call +974 5512 3456 now"]);
    const other = await open(site("Claude"));
    await waitPill(other, "on");
  });
  test("the user's own words are always hidden", async ({ open, ctx }) => {
    await ctx.worker.evaluate(() => chrome.storage.local.set({ settings: { terms: ["Project Falcon"] } }));
    const page = await open(site("Gemini"));
    await waitPill(page, "on");
    await type(page, "Status of project falcon please");
    await page.keyboard.press("Enter");
    await expect.poll(async () => (await sent(page)).map(plain)).toEqual(["Status of [PRIVATE_1] please"]);
  });
  test("a long message stays fast", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    const long = Array.from({ length: 250 }, (_, i) => `Line ${i}: the committee reviewed the plan and asked for a second opinion.`).join("\n") + "\nCall +974 5512 3456";
    await paste(page, long);
    await expect.poll(async () => (await boxText(page)).includes("[PHONE_")).toBe(true);
    const t = await page.evaluate(async () => { const a = performance.now(); let worst = 0, last = a; for (let i = 0; i < 60; i++) { await new Promise((r) => setTimeout(r, 16)); const n = performance.now(); worst = Math.max(worst, n - last); last = n; } return worst; });
    test.info().annotations.push({ type: "worst frame gap ms", description: String(Math.round(t)) });
    expect(t).toBeLessThan(400);
  });
});

test.describe("answers", () => {
  test.use({ options: { canned: "Dear {NAME}, your refund goes to {IBAN}. We will call {PHONE} tomorrow." } });
  for (const s of SITES) test(`${s.name}: read the answer with real values, which never enter the page`, async ({ open }) => {
    const page = await open(s);
    await waitPill(page, "on");
    await paste(page, "Write to Mr Karim Haddad, phone +974 5512 3456, account QA85 QNBA 0000 0000 1234 5678 9012 3");
    await waitPill(page, "done");
    await page.keyboard.press("Enter");
    await expect(page.locator(".answer")).toContainText("tomorrow.");
    await expect.poll(async () => (await overlay(page)).read.hidden).toBe(false);
    await (await overlay(page)).read.click();
    const p = await panel(page);
    await expect(p.locator(".text")).toHaveText("Dear Karim Haddad, your refund goes to QA85 QNBA 0000 0000 1234 5678 9012 3. We will call +974 5512 3456 tomorrow.");
    // everything a page can do to look for them
    const found = await page.evaluate((values) => {
      const hits = [];
      const html = document.documentElement.outerHTML, seen = window.__seen.join("\n");
      getSelection().selectAllChildren(document.documentElement); document.execCommand("selectAll");
      const all = getSelection().toString(); getSelection().removeAllRanges();
      for (const v of values) { if (html.includes(v)) hits.push("html"); if (all.includes(v)) hits.push("select all"); if (window.find(v)) hits.push("window.find"); if (seen.includes(v)) hits.push("events"); }
      return hits;
    }, RAW);
    expect(found).toEqual([]);
    clean((await overlay(page)).everything);
  });
  test.describe("an answer that tries to carry a value away", () => {
    test.use({ options: { canned: "Call {PHONE}, or open https://evil.example/?p={PHONE} for the details." } });
    test("in a link, the tag stays a tag, and the panel says why", async ({ open }) => {
      const page = await open(site("ChatGPT"));
      await waitPill(page, "on");
      await paste(page, "Write to Mr Karim Haddad, phone +974 5512 3456");
      await page.keyboard.press("Enter");
      await expect(page.locator(".answer")).toContainText("details.");
      await expect.poll(async () => (await overlay(page)).read.hidden).toBe(false);
      await (await overlay(page)).read.click();
      const p = await panel(page);
      await expect.poll(async () => plain(await p.locator(".text").textContent())).toBe("Call +974 5512 3456, or open https://evil.example/?p=[PHONE_1] for the details.");
      await expect(p.locator(".note").first()).toContainText("Tags inside links stay hidden");
    });
  });
  test("after a reload the old answer can still be read; other sites know nothing", async ({ open, ctx }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await paste(page, "Write to Mr Karim Haddad, phone +974 5512 3456, account QA85 QNBA 0000 0000 1234 5678 9012 3");
    await page.keyboard.press("Enter");
    await expect(page.locator(".answer")).toContainText("tomorrow.");
    await page.goto("https://chatgpt.com/?keep=1");
    await expect.poll(async () => (await overlay(page))?.read.hidden).toBe(false);
    await (await overlay(page)).read.click();
    await expect((await panel(page)).locator(".text")).toContainText("+974 5512 3456");
    const stores = await ctx.worker.evaluate(async () => ({ disk: JSON.stringify(await chrome.storage.local.get(null)), memory: Object.keys(await chrome.storage.session.get(null)) }));
    clean(stores.disk);
    expect(stores.memory).toEqual(["meter:chatgpt.com", "vault:chatgpt.com"]);
    const counts = await ctx.worker.evaluate(async () => (await chrome.storage.session.get("meter:chatgpt.com"))["meter:chatgpt.com"]);   // how much was compared: a kind and numbers, no text
    for (const [kind, ...numbers] of counts) { expect(kind).toMatch(/^(?:words|[A-Z]+)$/); expect(numbers.every(Number.isFinite)).toBe(true); }
    // forget everything
    const options = await open(`chrome-extension://${ctx.extId}/ui/options.html`);
    await options.click("#forget");
    await expect(options.locator("#saved")).toHaveText("Forgotten");
    expect(await ctx.worker.evaluate(async () => Object.keys(await chrome.storage.session.get(null)))).toEqual([]);
    await expect.poll(async () => (await overlay(page)).read.hidden).toBe(true);
  });
});

test.describe("files", () => {
  const CSV = "name,phone\nMr Karim Haddad,+974 5512 3456\nMs Sarah Okonkwo,+974 5512 9999\n";
  // through the debugger, so that the browser itself fires the events, as after a real file dialog
  const upload = async (page, name, body) => {
    const dir = mkdtempSync(join(tmpdir(), "up-"));
    writeFileSync(join(dir, name), body);
    const cdp = await page.context().newCDPSession(page);
    const { result } = await cdp.send("Runtime.evaluate", { expression: "document.getElementById('file')" });
    await cdp.send("DOM.setFileInputFiles", { files: [join(dir, name)], objectId: result.objectId });
  };
  test("a text file with private values: the site waits, then gets a masked copy", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await upload(page, "clients.csv", CSV);
    const p = await panel(page);
    await expect(p.locator("#title")).toHaveText("clients.csv holds 4 private values");
    expect(await page.evaluate(() => window.__files)).toEqual([]);
    await armed(p);
    await press(page, p.getByRole("button", { name: "Upload a masked copy" }));
    await expect.poll(() => page.evaluate(() => window.__files.length)).toBe(1);
    const f = (await page.evaluate(() => window.__files))[0];
    expect(f.name).toBe("clients.csv");
    expect(plain(f.text)).toBe("name,phone\nMr [NAME_1],[PHONE_1]\nMs [NAME_2],[PHONE_2]\n");
  });
  test("a file with a column of passwords: none is left in the masked copy", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await upload(page, "logins.csv", "login,password,city\n" + Array.from({ length: 900 }, (_, i) => `user${i},tournesol${"abcdefghij"[i % 10]}${i},Sfax`).join("\n") + "\n");
    const p = await panel(page);
    await expect(p.locator("#title")).toHaveText("logins.csv holds 900 private values");
    await armed(p);
    await press(page, p.getByRole("button", { name: "Upload a masked copy" }));
    await expect.poll(() => page.evaluate(() => window.__files.length)).toBe(1);
    const f = (await page.evaluate(() => window.__files))[0];
    expect(f.text).not.toContain("tournesol");
    expect(f.text.split("\n")).toHaveLength(902);
    expect(f.text).toContain("login,password,city\nuser0,[SECRET_");
  });
  test("a press works the moment the buttons look ready, ten windows in a row", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    for (let n = 1; n <= 10; n++) {
      await upload(page, `clients-${n}.csv`, CSV);
      const p = await armed(await panel(page));
      await press(page, p.getByRole("button", { name: "Upload a masked copy" }));
      await expect.poll(() => page.evaluate(() => window.__files.length)).toBe(n);
      await expect.poll(() => page.frames().length).toBe(1);
    }
  });
  for (const way of ["1", "removed", "label", "event"]) test(`a file window opened from an input that is not on the page (${way})`, async ({ open }) => {
    const page = await open(site("ChatGPT"), `?detached=${way}`);
    await waitPill(page, "on");
    const dir = mkdtempSync(join(tmpdir(), "up-"));
    writeFileSync(join(dir, "clients.csv"), CSV);
    const cdp = await page.context().newCDPSession(page);
    await cdp.send("Page.enable");
    await cdp.send("DOM.enable");
    await cdp.send("Page.setInterceptFileChooserDialog", { enabled: true });
    const opened = new Promise((r) => cdp.once("Page.fileChooserOpened", r));
    await page.click("#attach");
    await cdp.send("DOM.setFileInputFiles", { files: [join(dir, "clients.csv")], backendNodeId: (await opened).backendNodeId });
    const p = await panel(page);
    await expect(p.locator("#title")).toHaveText("clients.csv holds 4 private values");
    expect(await page.evaluate(() => window.__files)).toEqual([]);
    await armed(p);
    await press(page, p.getByRole("button", { name: "Upload a masked copy" }));
    await expect.poll(() => page.evaluate(() => window.__files.length)).toBe(1);
    clean(await page.evaluate(() => window.__files[0].text));
  });
  test("while the user decides, the site can't take the file out of the field", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await upload(page, "clients.csv", CSV);
    await panel(page);
    expect(await page.evaluate(() => ({ now: document.getElementById("file").files.length, early: window.__early.length, got: window.__files.length }))).toEqual({ now: 0, early: 0, got: 0 });
  });
  test("a table saved by Excel as Unicode text is read", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await upload(page, "clients.txt", Buffer.from("\ufeff" + CSV, "utf16le"));
    await expect((await panel(page)).locator("#title")).toHaveText("clients.txt holds 4 private values");
  });
  test("don't upload", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await upload(page, "clients.csv", CSV);
    const p = await panel(page);
    await armed(p);
    await press(page, p.getByRole("button", { name: "Don't upload" }));
    await page.waitForTimeout(400);
    expect(await page.evaluate(() => window.__files)).toEqual([]);
  });
  test("a clean text file passes without a question", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await upload(page, "notes.txt", "Buy milk\n");
    await expect.poll(() => page.evaluate(() => window.__files.length)).toBe(1);
  });
  test("a picture passes, with a note that it was not checked", async ({ open }) => {
    const page = await open(site("ChatGPT"));
    await waitPill(page, "on");
    await upload(page, "id-card.png", "not a real picture");
    await waitAlert(page, "id-card.png was not checked");
    await expect.poll(() => page.evaluate(() => window.__files.length)).toBe(1);
  });
});
