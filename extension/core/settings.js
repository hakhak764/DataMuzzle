// SPDX-License-Identifier: MIT
// Settings, kept in this browser (chrome.storage.local). Until they are read, and if they can't be read, the defaults protect.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const DEFAULTS = Object.freeze({ off: {}, categories: {}, terms: [], send: "auto", language: "auto" });

/** Take only what has the expected shape; anything else falls back to the default. */
function clean(s) {
  const obj = (x) => (x && typeof x === "object" && !Array.isArray(x) ? x : {});
  const bools = (x) => Object.fromEntries(Object.entries(obj(x)).filter(([, v]) => typeof v === "boolean"));
  s = obj(s);
  return {
    off: bools(s.off), categories: bools(s.categories),
    terms: Array.isArray(s.terms) ? s.terms.filter((w) => typeof w === "string" && w.trim().length >= 2).map((w) => w.trim().slice(0, 200)).slice(0, 1000) : [],
    send: s.send === "review" ? "review" : "auto",
    language: ["en", "fr", "ar"].includes(s.language) ? s.language : "auto",
  };
}
const store = globalThis.chrome?.storage?.local;
DM.settings = {
  DEFAULTS, clean,
  async load() { try { return clean((await store.get("settings")).settings); } catch { return clean({}); } },
  async save(s) { await store.set({ settings: clean(s) }); },
  onChange(fn) { globalThis.chrome?.storage?.onChanged?.addListener((c, area) => { if (area === "local" && c.settings) fn(clean(c.settings.newValue)); }); },
};
})();
