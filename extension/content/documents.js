// SPDX-License-Identifier: MIT
// Excel, Word and PDF files. The file is taken apart in a hidden frame that belongs to the extension (reader/), so nothing in it runs
// among the page's own scripts. What comes back is plain text in cells. The site never gets the original with holes in it: it gets a
// new file, written from the cells that were checked.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const MAX = 25_000_000, READ_MS = 40_000, WRITE_MS = 20_000;
const NAME = /\.(?:xl[a-z]{1,2}|do[ct][xm]?|pdf|rtf|od[tsp]|pp[ts][xm]?|pages|numbers|keynote)$/i, TYPE = /^application\/(?:pdf|rtf|msword|vnd\.(?:ms-(?:excel|word|powerpoint)|openxmlformats|oasis\.opendocument))/;

const isDocument = (f) => NAME.test(f.name) || (TYPE.test(f.type) && !/\.(?:csv|tsv|txt|xml|html?)$/i.test(f.name));   // where Excel is installed, a .csv file can call itself application/vnd.ms-excel
/** By its first bytes, whatever its name says. */
function looksLikeOne(b) {
  let head = "";
  for (let i = 0; i < Math.min(b.length, 1024); i++) head += String.fromCharCode(b[i]);   // not subarray(): Firefox refuses it on bytes that came from the page
  return head.includes("%PDF-") || head.startsWith("PK\x03\x04") || head.startsWith("\xd0\xcf\x11\xe0") || /^(?:\xef\xbb\xbf)?\s*\{\\rtf/.test(head);
}

/** One frame per file. ask() resolves to the reader's answer, or to { refused } when it says no, breaks or takes too long. */
class Reader {
  constructor(home) {
    this.frame = document.createElement("iframe");
    this.frame.hidden = true;
    this.frame.src = chrome.runtime.getURL("reader/reader.html");
    this.loaded = new Promise((r) => this.frame.addEventListener("load", r, { once: true }));
    home.append(this.frame);
    const { port1, port2 } = new MessageChannel();
    this.port = port1; this.theirs = port2;
  }
  ask(message, ms) {
    return new Promise((resolve) => {
      const timer = setTimeout(() => { this.close(); resolve({ refused: "slow" }); }, ms);
      this.port.onmessage = ({ data }) => { clearTimeout(timer); resolve(data ?? { refused: "damaged" }); };
      if (!this.theirs) return this.port.postMessage(message);
      this.loaded.then(() => {   // only a page of this extension can take delivery: the address is checked by the browser
        this.frame.contentWindow?.postMessage(message, chrome.runtime.getURL("").replace(/\/$/, ""), [this.theirs]);
        this.theirs = null;
      });
    });
  }
  close() { this.port.close(); this.frame.remove(); }
}

/** { items, notes, kind, copy() } or { refused: reason }. check(doc) finds what to hide, as document.scan does. copy() makes the new File and gives out the tags. */
async function open(file, { home, check }) {
  if (file.size > MAX) return { refused: "large" };
  const reader = new Reader(home);
  let doc;
  try { doc = await reader.ask({ type: "read", bytes: await file.arrayBuffer() }, READ_MS); if (!doc.refused) doc = JSON.parse(doc.json); } catch { doc = { refused: "damaged" }; }
  if (doc.refused) { reader.close(); return { refused: doc.refused }; }
  // The name of the file goes to the site too. It is checked with the rest, so that a name in both gets the same tag.
  const [, stem] = /^(.*?)(?:\.[^.]*)?$/s.exec(file.name), title = doc.cells.push(stem.replace(/[_\-.+]/g, " ")) - 1;
  doc.groups.push([[title]]);
  let found;
  try { found = await check(doc); } catch (e) { reader.close(); return { refused: e?.reason ?? "damaged" }; }
  return {
    kind: doc.kind, notes: doc.notes, items: found.items, close: () => reader.close(),
    async copy() {
      const changes = found.cells(), named = changes.find(([i]) => i === title);
      const made = await reader.ask({ type: "write", changes: changes.filter(([i]) => i !== title) }, WRITE_MS);
      reader.close();
      if (!made.bytes) return null;
      return new File([made.bytes], `${named ? named[1] : stem}.${made.ext}`, { type: made.type, lastModified: Date.now() });
    },
  };
}

DM.documents = { isDocument, looksLikeOne, open };
})();
