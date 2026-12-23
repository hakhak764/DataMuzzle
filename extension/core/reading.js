// SPDX-License-Identifier: MIT
// Everything private in a text. The detector reads a text as it stands; pasted text also holds values it can't see that way:
//   - under the title of a column, in a table                                  (detector/tables.js)
//   - spelled another way: %2B216... or ada%40mail.tn in a link, \u0646 in JSON  (unfold)
//   - named by the link itself: ?cin=08452196, wa.me/21698452117               (inLinks)
//   - a second time, further on, without the words that gave them away         (repeats)
// Pure functions: no page, no browser API.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const MULTILINE = new Set(["SECRET", "TERM", "ENCODED"]);

// The detector takes some labels with the value: "CIN : BK445566". The label says nothing, and without it the same number gets the same tag everywhere.
const VALUE = { DOB: /\p{Nd}/u, TAXID: /\p{Nd}/u, NATID: /(?<![\p{L}\p{N}])(?:[A-Z]{1,2}\s?)?\p{Nd}/u };
const LABEL = /(?<![\p{L}\p{N}])(?:cin|cnie|dob|m\.?f\.?)(?![\p{L}\p{N}])|carte|identit|fiscal|n[ée]e? le|naissance|birth|born|بطاق|تعريف|الجبائي|ميلاد|ولاد|مواليد|المولود/iu;
function unlabelled(e) {
  const m = VALUE[e.type]?.exec(e.value);
  return m && m.index && e.value.length - m.index >= 6 && LABEL.test(e.value.slice(0, m.index)) ? { ...e, start: e.start + m.index, value: e.value.slice(m.index) } : e;
}
/** Two lines, or two cells of a row, are two values, and the tab between them has to stay. */
function apart(e) {
  if (MULTILINE.has(e.type) || !/[\t\r\n|]/.test(e.value)) return [e];
  return [...e.value.matchAll(/[^\s|](?:[^\t\r\n|]*[^\s|])/g)].map((m) => ({ ...e, start: e.start + m.index, end: e.start + m.index + m[0].length, value: m[0] }));
}

// ---------------------------------------------------------------- other spellings
const ESCAPE = /(?<!\\)(?:\\(?:\\\\)*(?<mark>["/])|\\+(?:u(?<high>[dD][89abAB][0-9a-fA-F]{2})\\+u(?<low>[dD][c-fC-F][0-9a-fA-F]{2})|u(?<one>[0-9a-fA-F]{4})|(?<control>[bfnrt])))/g;
// a web address; one of a server without its name (/api/users?email=..., localhost:3000/...); the body of a form (a=1&b=2)
const LINK = /(?:[a-z][a-z0-9+.\-]{1,30}:\/\/|\b(?:mailto|tel|sms|smsto|callto|viber|whatsapp|skype):|\bwww\.|(?<![\w.@\-])(?:(?:[a-z0-9\-]+\.)+[a-z]{2,24}|localhost)(?::\d{1,5})?[/?]|(?<![\w.:/])\/[\w\-./%~]{0,200}\?(?=[^\s=&]{1,80}=)|(?<![\w%.&?=\[\]\-])(?=[\w%.\[\]\-]{1,60}=[^\s&=<>"'`]{0,2000}&[\w%.\[\]\-]{1,60}=))[^\s<>"'`]*/gi;
const CONTROL = { b: "\b", f: "\f", n: "\n", r: "\r", t: "\t" };

/** One character of UTF-8 written as %D9%85, from byte `i`: [character, how many bytes]. */
function utf8(bytes, i) {
  const size = bytes[i] < 0x80 ? 1 : bytes[i] >= 0xf0 ? 4 : bytes[i] >= 0xe0 ? 3 : bytes[i] >= 0xc0 ? 2 : 1;
  try { const c = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(Uint8Array.from(bytes.slice(i, i + size))); return [c.length === 1 ? c : "\ufffd", size]; } catch { return ["\ufffd", 1]; }
}
/** The text with the codes in it read as the characters they stand for, and where each character came from; null when there are none. */
function unfold(text) {
  const swaps = [];
  if (text.includes("\\")) for (const m of text.matchAll(ESCAPE)) {
    const { mark, high, one, control } = m.groups, code = one ? parseInt(one, 16) : 0;
    swaps.push([m.index, m.index + m[0].length, mark ?? (high ? "\ufffd" : one ? (code >= 0xd800 && code < 0xe000 ? "\ufffd" : String.fromCharCode(code)) : CONTROL[control])]);
  }
  if (/%[0-9a-f]{2}|\+/i.test(text)) for (const link of text.matchAll(LINK)) {
    for (const m of link[0].matchAll(/(?:%[0-9a-f]{2})+|(?<=\p{L})\+(?=\p{L})/giu)) {
      const from = link.index + m.index;
      if (m[0] === "+") { swaps.push([from, from + 1, " "]); continue; }
      const bytes = m[0].slice(1).split("%").map((h) => parseInt(h, 16));
      for (let i = 0; i < bytes.length; ) { const [c, size] = utf8(bytes, i); swaps.push([from + 3 * i, from + 3 * (i + size), c]); i += size; }
    }
  }
  if (text.includes("(")) for (const m of text.matchAll(/(?<=\p{L})\((?:s|e|es|x)\)(?=\s*[:=：])/giu)) swaps.push([m.index, m.index + m[0].length, ""]);   // "Mot(s) de passe(s) :"
  if (!swaps.length) return null;
  swaps.sort((a, b) => a[0] - b[0]);
  let out = "", at = 0;
  const starts = [], ends = [];
  const copy = (to) => { for (let i = at; i < to; i++) { starts.push(i); ends.push(i + 1); } out += text.slice(at, to); };
  for (const [s, e, c] of swaps) {
    if (s < at) continue;
    copy(s);
    if (c) { out += c; starts.push(s); ends.push(e); }
    at = e;
  }
  copy(text.length);
  return { text: out, starts, ends };
}

// ---------------------------------------------------------------- links that say what they hold
const digits = (v) => (v.match(/\p{Nd}/gu) ?? []).length;
const EMPTY = /^(?:true|false|null|none|undefined|yes|no|on|off|string|password|token|hidden|required|reset|change|new|\d{1,3}|[{<$[(*].*|x+|\.+)$/i;
const HOLDS = {   // does the value look like what the name of the field says?
  SECRET: (v) => v.length >= 4 && !EMPTY.test(v), EMAIL: (v) => v.includes("@"), PHONE: (v) => digits(v) >= 6, DOB: (v) => digits(v) >= 4,
  PER: (v) => /\p{L}{2}/u.test(v) && !EMPTY.test(v), LOC: (v) => /\p{L}{2}/u.test(v),
};
const read = (raw) => { try { return decodeURIComponent(raw.replaceAll("+", " ")); } catch { return raw; } };
const CALL = /(?:\bwa\.me\/|\bt\.me\/(?=\+|%2B)|(?:tel|sms|smsto|callto):(?:\/\/)?)((?:\+|%2B)?\d[\d().\-]{5,18}\d)/gi;
function* inLinks(text) {
  if (!/[=/:]/.test(text)) return;
  for (const link of text.matchAll(LINK)) {
    for (const m of link[0].matchAll(/(^|[?&#;])([^=&#;?\s]{1,80})=([^&#\s]+)/g)) {
      const start = link.index + m.index + m[1].length + m[2].length + 1, value = read(m[3]), name = read(m[2]), type = DM.titleKind(/\[([^\[\]]+)\]$/.exec(name)?.[1] ?? name);   // user[password]=
      if (type && type !== "?" && (HOLDS[type] ?? ((v) => digits(v) >= 4))(value)) yield { type, start, end: start + m[3].length, value: m[3] };
    }
    for (const m of link[0].matchAll(CALL)) { const start = link.index + m.index + m[0].length - m[1].length; yield { type: "PHONE", start, end: start + m[1].length, value: m[1] }; }
  }
}

// A browser reads \ as /, and opens an address of four numbers.
const ADDRESS = /[a-z][a-z0-9+.\-]*:[/\\]|(?:^|[^\w.])[/\\]{2}|\bwww\.|\b(?:mailto|sms|smsto|callto|javascript):|\b(?:viber|whatsapp|skype):[/\\?]|\bdata:[\w/+;=.\-]*,|(?:(?:[\p{L}\p{N}\-]+\.)+(?=[\p{N}\-]*\p{L})[\p{L}\p{N}\-]{2,}|(?:\d{1,3}\.){3}\d{1,3})(?::\d+)?[/?#\\]/giu;
// The value as the start of an address: 98452117.other.example, 98452117-id.other.example, 98452117.com, or of a mail address there
const HOST = /^(?:[\p{L}\p{N}_\-]*(?:\.[\p{L}\p{N}\-]+){2}|[\p{L}\p{N}_\-]+\.[\p{L}\p{N}\-]{2,}|\.[\p{L}\p{N}\-]{2,}[/?#:\\]|\.(?:com|net|org|io|co|info|xyz|site|online|top|app|dev|link|click|ru|cn|me|tn|fr|de|uk)(?![\p{L}\p{N}])|@[\p{L}\p{N}\-]+\.)/iu;
const ALONE = /(?:^|[("'\[<])(?:tel|mailto|sms|callto):(?:\/\/)?$/i, AFTER_ALONE = /^[)\]"'>.,;:!?؟،]*$/;
const DATABASE = /(?:^|["'=(])(?:postgres(?:ql)?|mysql|mariadb|mongodb|rediss?|amqps?|mssql|sqlserver|smtps?|ldaps?)(?:\+\w+)?:\/\/[^/?#]*$/i;
/** Would the value at start..end, in an answer, be part of an address that takes it somewhere? In doubt, yes. */
function inLink(text, start, end) {
  let a = start, b = end;
  while (a > 0 && start - a < 4000 && !/[\s<>]/.test(text[a - 1])) a--;
  while (b < text.length && b - end < 4000 && !/[\s<>]/.test(text[b])) b++;
  const before = text.slice(a, start), after = text.slice(end, b);
  if (ALONE.test(before) && AFTER_ALONE.test(after)) return false;   // tel:[PHONE_KQT1] holds the number and sends it nowhere
  if (DATABASE.test(before)) return false;                          // a connection string in a settings file; nobody opens it
  if (HOST.test(after)) return true;
  for (const m of before.matchAll(ADDRESS)) {
    const quote = before[m.index - 1];   // "https://..." ends at its closing quote: what follows is the next field
    if (!(quote === '"' || quote === "'") || !before.includes(quote, m.index)) return true;
  }
  return false;
}

// ---------------------------------------------------------------- the same value again
/** Worth hiding wherever it stands? "Mehdi Trabelsi" and "98452117" are; "admin" is not, nor "iPhone 15" from a column called Phone. */
function distinctive(type, v) {
  if (v.length < 6 || v.length > 200 || /[\r\n\t]/.test(v)) return false;
  if (type === "PER") return v.trim().includes(" ") && !/\p{Nd}/u.test(v);
  if (type === "EMAIL") return v.includes("@");
  if (type === "SECRET" || type === "ENCODED") return !/\s/.test(v) && (/\p{L}/u.test(v) && /\p{Nd}/u.test(v) || v.length >= 8 && /\p{Nd}|[^\p{L}\p{N}_.,:;/()\-]/u.test(v));
  if (type === "LOC") return false;
  return digits(v) >= (type === "NATID" || type === "PASSPORT" || type === "PLATE" ? 5 : 6) && !/\p{L}{3}/u.test(v);
}
const WORD_START = /(?<![\p{L}\p{N}])(?=\S)|(?<=[\p{L}\p{N}])(?=[^\p{L}\p{N}\s])/gu, ALNUM = /[\p{L}\p{N}]/u;
/** An index of values that finds any of them in one pass over a text, however many there are. */
class Again {
  constructor() { this.values = new Map(); this.sizes = new Map(); }
  add(type, value) {
    const bare = value.replace(/[.,;:!?؟،)]+$/u, "");   // "hunter2X9." at the end of a sentence comes back as "hunter2X9"
    if (bare !== value) this.add(type, bare);
    if (this.values.has(value) || !distinctive(type, value)) return;
    this.values.set(value, type);
    const head = value.slice(0, 6);
    if (!this.sizes.has(head)) this.sizes.set(head, new Set());
    this.sizes.get(head).add(value.length);
  }
  *in(text) {
    if (!this.values.size) return;
    for (const { index: i } of text.matchAll(WORD_START)) for (const n of this.sizes.get(text.slice(i, i + 6)) ?? []) {
      const value = text.slice(i, i + n), type = value.length === n ? this.values.get(value) : null;
      if (type && !(ALNUM.test(value.at(-1)) && ALNUM.test(text[i + n] ?? " "))) yield { type, start: i, end: i + n, value };
    }
  }
}

// Two kinds of value the detector leaves out: a PIN of a few digits right after its label, and a mail address after a link in the same JSON.
const PIN = /(?:(?<![\p{L}\p{N}])(?:pin|passcode|code (?:pin|secret|confidentiel)|otp|cvv2?|cvc)(?: code)?|الرقم السري|رمز (?:الدخول|التحقق|المرور)|الرمز السري)(?:["']?\s*(?:is|est|هو|هي|[:=：])\s*["']?(?=\p{Nd}{3})| (?=\p{Nd}{4}))(\p{Nd}{3,10})(?!\p{Nd}|[.,]\p{Nd})/dgiu;
// And two ways of writing a password down: with marks or a remark around the label ("**Password:** tournesol", "Password (guest): tournesol"),
// and a line of plain words after it ("Password: correct horse battery staple").
const LABELLED = /(?<![\p{L}\p{N}])(?:pass ?(?:word|code|phrase)|passwd|pwd|mdp|mot de passe|contrase[ñn]a|senha|passwort|kennwort|(?:كلمة|كلمه) (?:السر|المرور)|باسو?رد)(?: ?\([^()\n]{1,30}\))?/iu.source;
const NOTED = new RegExp(LABELLED + String.raw`[ \t]{0,3}[*_\x60]{0,3}[ \t]{0,3}[:=：][ \t]{0,3}[*_\x60]{0,3}[ \t]{0,3}["']?(?![<{\[(]|\$\{)([^\s*\x60"']{4,200})`, "dgiu");
const PHRASE = new RegExp(LABELLED + String.raw`[*_\x60]{0,3} ?[:：][*_\x60]{0,3}[ \t]{1,3}(\p{L}{2,20}(?:[ \-]\p{L}{2,20}){1,7})[ \t]*$`, "dgimu");
const DASHED = new RegExp(String.raw`^[ \t]*` + LABELLED + String.raw`[ \t]+[-–—][ \t]+(\S{4,200})[ \t]*$`, "dgimu");
const SENTENCE = /^(?:the|a|an|my|your|our|his|her|its?|this|that|there|i|you|we|they|to|in|on|at|for|from|of|if|and|or|not?|yes|same|see|use|using|must|should|is|are|be|has|can|will|was|at least|minimum|please|click|enter|type|choose|create|change|check|forgot\w*|required|optional|where|how|what|why|who|when|le|la|les|un|une|des|mon|ma|ton|votre|notre|ce|cette|il|elle|je|vous|nous|doit|pas|non|oui|voir|si|et|ou|en|dans|pour|sur|au|aux|quel\p{L}*|comment|oubli\p{L}*|obligatoire|غير|نفس|يجب|لا|لم|ليست?|في|من|على|إلى|هذه|هذا|هي|هو|التي|كيف|أين|ماذا|هل|ما|لماذا|اضغط|أدخل|يرجى)(?!\p{L})/iu;
const MAIL = /(?<![\p{L}\p{N}._%+\-:/@])[\p{L}\p{N}._%+\-]{1,64}@(?:[\p{L}\p{N}\-]{1,63}\.){1,8}\p{L}{2,24}(?![\p{L}\p{N}]|:\S)/gu;   // not git@host:path
const seen = (text, terms) => DM.detect(text, terms).filter((e) => e.end > e.start).map((e) => unlabelled({ type: e.type, start: e.start, end: e.end, value: e.value })).flatMap(apart);

/** Everything found in `text`: [{ type, start, end, value }], in no order; spans may overlap. terms: the user's own words. */
function findings(text, terms = []) {
  const out = seen(text, terms), other = unfold(text);
  if (other) {
    const had = new Set(out.map((e) => `${e.start}-${e.end}`));
    for (const e of back(text, other, seen(other.text, terms))) if (!had.has(`${e.start}-${e.end}`)) out.push(e);
  }
  for (const e of inLinks(text)) out.push(e);
  for (const m of text.matchAll(PIN)) out.push({ type: "SECRET", start: m.indices[1][0], end: m.indices[1][1], value: m[1], sure: true });
  for (const [rule, prose] of [[NOTED, false], [PHRASE, true], [DASHED, false]]) for (const m of text.matchAll(rule)) {
    const value = m[1].replace(/[,;.!?)\]}>]+$/u, "");
    if (rule === NOTED && !/[*_`(]/.test(m[0].slice(0, m.indices[1][0] - m.index))) continue;   // the detector reads "Password: tournesol" itself
    if (value.length >= 4 && !(prose && SENTENCE.test(value) && !/phrase/i.test(m[0].slice(0, 12)))) out.push({ type: "SECRET", start: m.indices[1][0], end: m.indices[1][0] + value.length, value });
  }
  if (text.includes("@")) for (const m of text.matchAll(MAIL)) out.push({ type: "EMAIL", start: m.index, end: m.index + m[0].length, value: m[0] });
  return out;
}
/** Places in the unfolded text, as places in the text itself. */
const back = (text, other, list) => list.map((e) => { const start = other.starts[e.start], end = other.ends[e.end - 1]; return { ...e, start, end, value: text.slice(start, end), read: other.text.slice(e.start, e.end) }; });
/** The cells of a table under a title such as "password". found: what findings() saw in the same text. */
function inTables(text, found) {
  const cells = (text, found) => DM.tableSpans(text, found.map((e) => [e.type, e.start, e.end]), true).map(([type, start, end]) => ({ type, start, end, value: text.slice(start, end), sure: true }));
  const out = cells(text, found), other = /\\[nrtu"]/.test(text) ? unfold(text) : null;   // a table written inside a string of JSON
  return other ? out.concat(back(text, other, cells(other.text, []))) : out;
}

DM.reading = { findings, unlabelled, inTables, inLinks, Again, unfold, inLink };
})();
