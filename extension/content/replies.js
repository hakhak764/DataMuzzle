// SPDX-License-Identifier: MIT
// Placeholders in the site's answers: marked in place with the CSS Highlight API, which colours text without changing the
// page, and offered for reading with the real values, in the extension's own panel. A real value is never written into the page.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const { findTags } = DM.placeholder;
const MARK = "datamuzzle-tag";

class Replies {
  constructor({ vault, site, isBox, onChange }) {
    Object.assign(this, { vault, site, isBox, onChange, latest: null });
    this.observer = new MutationObserver(() => this.soon());
  }
  start() { this.observer.observe(document.documentElement, { childList: true, subtree: true, characterData: true }); this.soon(); }
  soon() { this.timer ??= setTimeout(() => { this.timer = null; this.scan(); }, 350); }   // at most ~3 scans a second while an answer streams

  scan() {
    if (!this.vault.byTag.size || !document.body) return this.found(null, []);
    const ranges = [], walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let last = null;
    for (let n; (n = walker.nextNode()); ) {
      if (!n.data.includes("_") || this.isBox(n)) continue;
      for (const t of findTags(n.data)) {
        if (!this.vault.byTag.has(t.tag)) continue;
        const r = document.createRange();
        r.setStart(n, t.start); r.setEnd(n, t.end);
        ranges.push(r);
        last = this.block(n) ?? last;
      }
    }
    this.found(last, ranges);
  }
  found(reply, ranges) {
    if (globalThis.CSS?.highlights) ranges.length ? CSS.highlights.set(MARK, new Highlight(...ranges)) : CSS.highlights.delete(MARK);
    this.latest = reply;
    this.onChange(reply);
  }

  /** The answer a piece of text belongs to. The user's own messages also hold placeholders; an answer is preferred. */
  block(node) {
    const el = node.parentElement;
    if (!el) return null;
    if (this.site.reply) {
      const hit = el.closest(this.site.reply);
      if (hit) return hit;
      if (document.querySelector(this.site.reply)) return null;   // the site's answers are recognised, and this is not one
    }
    let best = el;   // unknown layout: climb while the parent still looks like one message
    for (let p = el; p && p !== document.body; p = p.parentElement) {
      if (p.matches("article, [role=article], [role=listitem], li, main, section")) return p.matches("main, section") ? best : p;
      if (p.childElementCount > 12 || p.innerText.length > 20000) break;
      best = p;
    }
    return best;
  }

  /** How often any of these values is visible on the page, outside the message boxes. */
  count(values) {
    const long = values.filter((v) => v.length >= 6);
    if (!long.length || !document.body) return 0;
    let n = 0;
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let node; (node = walker.nextNode()); ) if (long.some((v) => node.data.includes(v)) && !this.isBox(node)) n++;
    return n;
  }

  /** The answer as text with the real values, in pieces. */
  read(reply = this.latest) { return reply?.isConnected ? this.vault.restore(reply.innerText.slice(0, 100000), false, true) : []; }
}

DM.Replies = Replies;
})();
