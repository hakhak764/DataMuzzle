// SPDX-License-Identifier: MIT
// Files. A text file is read here, on the device, before the site gets it; if it holds private values the user chooses between
// a masked copy, the file as it is, and no upload. A picture, PDF or Office file can't be read: the user is told it was not checked.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const TEXT_NAME = /\.(?:txt|csv|tsv|json|jsonl|xml|ya?ml|md|log|ini|cfg|conf|toml|env|sql|html?|css|jsx?|tsx?|mjs|py|rb|php|java|kt|c|h|cpp|cs|go|rs|sh|ps1|bat|vcf|ics|eml|srt|properties)$|(?:^|\/)\.env[\w.]*$/i;
const EXCEL = /\.(?:csv|tsv|txt)$/i;   // masked copies are UTF-8; Excel needs a mark at the start to read it as such
const MAX = 1_000_000;
const readable = (f) => f.size <= MAX && (/^text\/|json|xml|yaml|javascript/.test(f.type) || TEXT_NAME.test(f.name));

// Text only by name: RTF, and mails or old address cards whose letters are written in codes. Looking for names in that finds nothing.
const CODED = /^\s*\{\\rtf|^content-transfer-encoding:\s*(?:base64|quoted-printable)|=\?[\w-]+\?[bq]\?|;(?:encoding=)?quoted-printable[;:]/im;
/** The text of a file, in the encodings Excel and older programs write, or null when it is not text that can be read. */
function decode(buffer) {
  const b = new Uint8Array(buffer), bom = b[0] === 0xff && b[1] === 0xfe ? "utf-16le" : b[0] === 0xfe && b[1] === 0xff ? "utf-16be" : null;
  let text;
  try { text = new TextDecoder(bom ?? "utf-8", { fatal: true }).decode(b); }
  catch { if (bom) return null; text = new TextDecoder("windows-1256").decode(b); }   // Arabic; its French letters are those of windows-1252
  return text.includes("\0") || CODED.test(text) ? null : text;
}

class Files {
  /** check(text) -> { items, mask() } (async); ask(file, items) -> "masked" | "asIs" | "cancel"; unread(file) shows a note. */
  constructor({ check, ask, unread }) { Object.assign(this, { check, ask, unread }); this.passing = new WeakSet(); this.held = new WeakSet(); this.told = new WeakSet(); }

  /** Handle an upload event in the capture phase. Returns true when the event is held back. */
  handle(event) {
    if (this.passing.has(event) || !event.isTrusted) return false;
    const target = event.composedPath()[0], input = (event.type === "input" || event.type === "change") && target instanceof HTMLInputElement && target.type === "file" ? target : null;
    if (!input && (event.type === "input" || event.type === "change")) return false;
    // the browser fires "input", then "change": the first is dealt with, the second goes the same way
    if (input && event.type === "change") {
      if (this.held.delete(input)) { this.stop(event); return true; }
      if (this.told.delete(input)) return false;
    }
    const list = [...((input ? input.files : event.dataTransfer?.files ?? event.clipboardData?.files) ?? [])];
    if (!list.length) return false;
    const other = list.find((f) => !readable(f));
    if (!list.some(readable)) { this.unread(other); if (event.type === "input") this.told.add(input); return false; }
    this.stop(event);
    if (input) {
      input.value = "";   // the site could take the original out of the field while the user decides
      if (event.type === "input") this.held.add(input);
    }
    this.decide(event, target, input, list, other);
    return true;
  }
  stop(event) { event.preventDefault(); event.stopImmediatePropagation(); }

  async decide(event, from, input, list, other) {
    const target = from ?? event.target, point = { clientX: event.clientX, clientY: event.clientY }, type = event.type;
    const out = [];
    for (const f of list) {
      if (!readable(f)) { out.push(f); continue; }
      let found = null, text = null;
      try { text = decode(await f.arrayBuffer()); if (text !== null) found = await this.check(text); } catch { found = null; }
      if (!found) { this.unread(f); out.push(f); continue; }
      const choice = found.items.length ? await this.ask(f, found.items) : "asIs";
      if (choice === "masked") out.push(new File([EXCEL.test(f.name) && /[^\x00-\x7f]/.test(text) ? "\ufeff" : "", found.mask()], f.name, { type: f.type, lastModified: Date.now() }));
      else if (choice === "asIs") out.push(f);
    }
    if (other) this.unread(other);
    this.release(type, target, input, out, point);
  }

  /** Give the chosen files to the site, as the same kind of event. */
  release(type, target, input, files, point) {
    const data = new DataTransfer();
    for (const f of files) data.items.add(f);
    let events;
    if (input) {
      input.files = data.files;
      if (!files.length) return;
      events = [new Event("input", { bubbles: true, composed: true }), new Event("change", { bubbles: true })];
    } else {
      const init = { bubbles: true, cancelable: true, composed: true };
      if (!files.length) {   // let the site put its "drop here" layer away
        if (type === "drop") target.dispatchEvent(new DragEvent("dragleave", { ...init, ...point }));
        return;
      }
      events = [type === "drop" ? new DragEvent("drop", { ...init, ...point, dataTransfer: data }) : new ClipboardEvent("paste", { ...init, clipboardData: data })];
    }
    for (const e of events) { this.passing.add(e); (input ?? target).dispatchEvent(e); }
  }
}

DM.Files = Files;
DM.decodeText = decode;
})();
