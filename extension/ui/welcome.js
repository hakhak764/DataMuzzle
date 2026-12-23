// SPDX-License-Identifier: MIT
// The first page: a box to try the real detector in, before trusting it with a real message. All examples are invented.
"use strict";
(async () => {
const DM = globalThis.DataMuzzle;
const { t } = DM.strings;
const $ = (id) => document.getElementById(id);
const make = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
const EXAMPLES = {
  en: "Write a polite reply to Karim Haddad. His card 4111 1111 1111 1111 was charged twice, refund goes to QA85 QNBA 0000 0000 1234 5678 9012 3. He is on +974 5512 3456 or k.haddad@example.qa.",
  fr: "Rédige une relance pour Mme Nadia Benjelloun, CIN BE123456. Loyer impayé, RIB MA64 0115 1900 0001 2050 0053 4921. Téléphone : 06 12 34 56 78, mail : nadia.b@example.ma.",
  ar: "اكتب رسالة إلى السيد خالد بن عمر بخصوص استرداد مبلغ 3,500 دينار إلى حسابه TN59 1000 6035 1835 9847 8831. رقم هاتفه 98123456 وبريده khaled.benomar@example.tn.",
};
const vault = new DM.Vault();
const settings = await DM.settings.load();
let choice = settings.language, touched = false;

function redraw() {
  const p = DM.plan.plan($("you").value, vault, new Set(), settings);
  const parts = [];
  let at = 0;
  for (const i of p.items) { parts.push($("you").value.slice(at, i.start), make("span", { className: "tag", textContent: i.tag, title: t(`cat.${i.category}`) })); at = i.end; }
  $("ai").replaceChildren(...parts, $("you").value.slice(at));
}
function draw() {
  DM.strings.setLanguage(choice);
  document.documentElement.lang = DM.strings.lang;
  document.documentElement.dir = DM.strings.dir;
  for (const n of document.querySelectorAll("[data-t]")) n.textContent = t(n.dataset.t);
  if (!touched) $("you").value = EXAMPLES[DM.strings.lang];
  $("langs").replaceChildren(...[["en", "English"], ["fr", "Français"], ["ar", "العربية"]].map(([code, name]) => {
    const b = make("button", { type: "button", textContent: name, lang: code });
    b.setAttribute("aria-pressed", String(code === DM.strings.lang));
    b.addEventListener("click", async () => { choice = code; await DM.settings.save({ ...await DM.settings.load(), language: code }); draw(); });   // read again first: they may have changed since
    return b;
  }));
  redraw();
}
$("fox").append(DM.fox(64));
document.documentElement.classList.toggle("dark", matchMedia("(prefers-color-scheme: dark)").matches);
$("sites").append(...DM.sites.SITES.map((s) => {
  const b = make("button", { type: "button", textContent: s.name });
  b.addEventListener("click", () => chrome.tabs.create({ url: `https://${s.hosts[0]}${s.path ?? "/"}` }));
  return b;
}));
$("you").addEventListener("input", () => { touched = true; redraw(); });
draw();
})();
