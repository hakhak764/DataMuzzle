// SPDX-License-Identifier: MIT
// The vault: which placeholder stands for which real value. It lives in memory. The only copy goes to the extension's own
// worker (chrome.storage.session: memory too, never on disk, gone when the browser closes), so that a page reload can still
// show the real values of an answer.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const { KIND, newCode, findTags } = DM.placeholder;

class Vault {
  constructor(code = newCode()) {
    this.code = code;
    this.byTag = new Map();     // "[PHONE_KQT1]" -> { value, type }
    this.byValue = new Map();   // "PHONE\n98123456" -> tag
    this.counters = new Map();  // "PHONE" -> 1
    this.onAdd = null;
  }

  /** The placeholder for this value: the one it already has, or a new one. fresh: a map of its own to go by, for a text that mustn't show which values are known; no later text gets a tag from it. */
  tagFor(type, value, fresh = null, written = value) {
    const name = KIND[type]?.[0] ?? "PRIVATE";
    const key = `${name}\n${value}`;
    let tag = fresh ? fresh.get(`${name}\n${written}`) : this.byValue.get(key);
    if (!tag) {
      let n = this.counters.get(name) ?? 0;
      do tag = `[${name}_${this.code}${++n}]`; while (this.byTag.has(tag));   // the same random code can come up again after a reload
      this.counters.set(name, n);
      this.put(tag, value, type, !!fresh);
      fresh?.set(`${name}\n${written}`, tag);
      this.onAdd?.(tag, value, type, !!fresh);
    }
    return tag;
  }

  put(tag, value, type, apart = false) {
    this.byTag.set(tag, { value, type, apart });
    if (apart) return;
    this.index?.add(type, value);
    const key = `${KIND[type]?.[0] ?? "PRIVATE"}\n${value}`;
    if (!this.byValue.has(key)) this.byValue.set(key, tag);
  }

  /** Values kept by the worker from before a reload. Placeholders made on this page win. */
  merge(entries) {
    for (const [tag, value, type, apart] of entries) if (!this.byTag.has(tag) && typeof value === "string" && KIND[type]) this.put(tag, value, type, apart === "apart");
  }

  /** The known placeholders in `text`, in order. */
  known(text, exact = false) { return this.byTag.size ? findTags(text, exact).filter((t) => this.byTag.has(t.tag)) : []; }

  /**
   * `text` with real values back: pieces [{ text, tag? }], so a caller can show which parts were hidden.
   * keepInLinks: a tag inside a web address stays a tag, marked kept. An answer can be written to steal: with the real value
   * in it, a link to other.example/?id=[ID_KQT1] would hand that value to other.example the moment the user opens or shares it.
   */
  restore(text, exact = false, keepInLinks = false) {
    const parts = [];
    let at = 0;
    const inLink = keepInLinks ? DM.reading.linksIn(text) : () => false;
    for (const t of this.known(text, exact)) {
      if (t.start > at) parts.push({ text: text.slice(at, t.start) });
      parts.push(inLink(t.start, t.end) ? { text: t.tag, tag: t.tag, kept: true } : { text: this.byTag.get(t.tag).value, tag: t.tag });
      at = t.end;
    }
    if (at < text.length) parts.push({ text: text.slice(at) });
    return parts;
  }

  /** An index of the values, to find one that comes back without the words that gave it away. */
  repeats() {
    if (!this.index) { this.index = new DM.reading.Again(); for (const { value, type, apart } of this.byTag.values()) if (!apart) this.index.add(type, value); }
    return this.index;
  }

  clear() { this.byTag.clear(); this.byValue.clear(); this.index = null; }   // counters stay: a forgotten placeholder is never given to another value
}

DM.Vault = Vault;
})();
