// SPDX-License-Identifier: MIT
// Files. A text file is read here, on the device, before the site gets it; if it holds private values the user chooses between
// a masked copy, the file as it is, and no upload. Excel, Word and PDF files go through content/documents.js first; one that can't be
// read is held until the user has decided, and so is a file of any other kind, or without a kind: "releve.pdf (1)", "mail.msg". Only
// pictures, sound and film pass, and the user is told they were not checked.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const TEXT_NAME = /\.(?:txt|csv|tsv|json|jsonl|xml|ya?ml|md|log|ini|cfg|conf|toml|env|sql|html?|css|jsx?|tsx?|mjs|py|rb|php|java|kt|c|h|cpp|cs|go|rs|sh|ps1|bat|vcf|ics|eml|srt|properties)$|(?:^|\/)\.env[\w.]*$/i;
const EXCEL = /\.(?:csv|tsv|txt)$/i;   // masked copies are UTF-8; Excel needs a mark at the start to read it as such
const MAX = 1_000_000;
const isText = (f) => /^text\/|json|xml|yaml|javascript/.test(f.type) || TEXT_NAME.test(f.name);
const MEDIA = /\.(?:png|jpe?g|jfif|gif|webp|avif|hei[cf]|bmp|tiff?|ico|mp3|wav|m4a|ogg|oga|opus|flac|aac|wma|amr|mp4|m4v|mov|webm|avi|mkv|mpe?g|3gp)$/i;
const readable = (f) => isText(f) || DM.documents.isDocument(f) || !(/^(?:image|audio|video)\//.test(f.type) || MEDIA.test(f.name));

// Text only by name: RTF, and mails or old address cards whose letters are written in codes. Looking for names in that finds nothing.
const CODED = /^\s*\{\\rtf|^content-transfer-encoding:\s*(?:base64|quoted-printable)|=\?[\w-]+\?[bq]\?|;(?:encoding=)?quoted-printable[;:]/im;
/** The text of a file, in the encodings Excel and older programs write, or null when it is not text that can be read. sure: does its name say that it is text? */
function decode(buffer, sure = true) {
  const b = new Uint8Array(buffer), bom = b[0] === 0xff && b[1] === 0xfe ? "utf-16le" : b[0] === 0xfe && b[1] === 0xff ? "utf-16be" : null;
  let text;
  try { text = new TextDecoder(bom ?? "utf-8", { fatal: true }).decode(b); }
  catch { if (bom || !sure) return null; text = new TextDecoder("windows-1256").decode(b); }   // Arabic; its French letters are those of windows-1252
  return (sure ? /\0/ : /[\0-\x08\x0e-\x1f]/).test(text) || CODED.test(text) ? null : text;
}

class Files {
  /**
   * check(text) -> { items, mask() } (async); checkName(name) -> { items, mask() }; open(file) -> see documents.open;
   * ask(file, { items, notes, kind, refused }) -> "masked" | "asIs" | "cancel"; unread(files) and folder() show a note.
   */
  constructor({ check, checkName, open, ask, unread, folder }) { Object.assign(this, { check, checkName, open, ask, unread, folder }); this.passing = new WeakSet(); this.held = new WeakSet(); this.told = new WeakSet(); }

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
    if ([...(event.dataTransfer?.items ?? [])].some((i) => i.webkitGetAsEntry?.()?.isDirectory)) { this.stop(event); this.folder(); return true; }   // its files would go to the site unread
    const list = [...((input ? input.files : event.dataTransfer?.files ?? event.clipboardData?.files) ?? [])];
    if (!list.length) return false;
    const other = list.filter((f) => !readable(f));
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
      const got = await this.pass(f).catch(() => this.unsure(f, "damaged")).catch(() => null);
      if (got) out.push(got);
    }
    if (other.length) this.unread(other);
    this.release(type, target, input, out, point);
  }

  /** The file the site gets in the place of this one: a masked copy, the file itself, or null for none. */
  async pass(f) {
    if (DM.documents.isDocument(f) || f.size > MAX || DM.documents.looksLikeOne(new Uint8Array(await f.slice(0, 1024).arrayBuffer()))) return this.passDocument(f);
    let found = null, text = null;
    try { text = decode(await f.arrayBuffer(), isText(f)); if (text !== null) found = await this.check(text); } catch { found = null; }
    if (!found) return this.unsure(f, isText(f) ? "damaged" : "format");
    const name = this.checkName(f.name), items = [...name.items, ...found.items];
    const choice = items.length ? await this.ask(f, { items }) : "asIs";
    if (choice !== "masked") return choice === "asIs" ? f : null;
    const masked = found.mask();
    return new File([EXCEL.test(f.name) && /[^\x00-\x7f]/.test(text) ? "\ufeff" : "", masked], this.checkName(f.name).mask(), { type: f.type, lastModified: Date.now() });   // again: the text may have shown that a word in it is a name
  }
  async passDocument(f) {
    let doc;
    try { doc = isText(f) && f.size > MAX && !DM.documents.isDocument(f) ? { refused: "large" } : await this.open(f); } catch { doc = { refused: "damaged" }; }
    try {
      // Asked even when nothing was found: a file like this always holds more than its text, and only what was read is known.
      const choice = await this.ask(f, doc);
      if (choice !== "masked") return choice === "asIs" ? f : null;
      const copy = await doc.copy();
      if (copy) return copy;
      return this.unsure(f, "copy");
    } finally { doc.close?.(); }
  }
  /** It could not be checked: never on its way without the user's word. */
  async unsure(f, refused) { return (await this.ask(f, { refused })) === "asIs" ? f : null; }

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
