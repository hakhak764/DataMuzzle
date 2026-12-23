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

  /** The placeholder for this value: the one it already has, or a new one. */
  tagFor(type, value) {
    const name = KIND[type]?.[0] ?? "PRIVATE";
    const key = `${name}\n${value}`;
    let tag = this.byValue.get(key);
    if (!tag) {
      let n = this.counters.get(name) ?? 0;
      do tag = `[${name}_${this.code}${++n}]`; while (this.byTag.has(tag));   // the same random code can come up again after a reload
      this.counters.set(name, n);
      this.put(tag, value, type);
      this.onAdd?.(tag, value, type);
    }
    return tag;
  }

  put(tag, value, type) {
    this.byTag.set(tag, { value, type });
    const key = `${KIND[type]?.[0] ?? "PRIVATE"}\n${value}`;
    if (!this.byValue.has(key)) this.byValue.set(key, tag);
  }

  /** Values kept by the worker from before a reload. Placeholders made on this page win. */
  merge(entries) {
    for (const [tag, value, type] of entries) if (!this.byTag.has(tag) && typeof value === "string" && KIND[type]) this.put(tag, value, type);
  }

  /** The known placeholders in `text`, in order. */
  known(text, exact = false) { return this.byTag.size ? findTags(text, exact).filter((t) => this.byTag.has(t.tag)) : []; }

  /** `text` with real values back: pieces [{ text, tag? }], so a caller can show which parts were hidden. */
  restore(text, exact = false) {
    const parts = [];
    let at = 0;
    for (const t of this.known(text, exact)) {
      if (t.start > at) parts.push({ text: text.slice(at, t.start) });
      parts.push({ text: this.byTag.get(t.tag).value, tag: t.tag });
      at = t.end;
    }
    if (at < text.length) parts.push({ text: text.slice(at) });
    return parts;
  }

  clear() { this.byTag.clear(); this.byValue.clear(); }   // counters stay: a forgotten placeholder is never given to another value
}

DM.Vault = Vault;
})();
