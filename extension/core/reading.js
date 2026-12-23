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

/** Two lines, or two cells of a row, are two values, and the tab between them has to stay. */
function apart(e) {
  if (MULTILINE.has(e.type) || !/[\t\r\n|]/.test(e.value)) return [e];
  return [...e.value.matchAll(/[^\s|](?:[^\t\r\n|]*[^\s|])/g)].map((m) => ({ ...e, start: e.start + m.index, end: e.start + m.index + m[0].length, value: m[0] }));
}

// ---------------------------------------------------------------- other spellings
const ESCAPE = /(?<!\\)(?:\\(?:\\\\)*(?<mark>["/])|\\+(?:u(?<high>[dD][89abAB][0-9a-fA-F]{2})\\+u(?<low>[dD][c-fC-F][0-9a-fA-F]{2})|u(?<one>[0-9a-fA-F]{4})|(?<control>[bfnrt])))/g;
const LINK = /(?:[a-z][a-z0-9+.\-]{1,30}:\/\/|\b(?:mailto|tel|sms|smsto|callto|viber|whatsapp|skype):|\bwww\.|(?<![\w.@\-])(?:[a-z0-9\-]+\.)+[a-z]{2,24}[/?])[^\s<>"'`]*/gi;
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
  if (!swaps.length) return null;
  swaps.sort((a, b) => a[0] - b[0]);
  let out = "", at = 0;
  const starts = [], ends = [];
  const copy = (to) => { for (let i = at; i < to; i++) { starts.push(i); ends.push(i + 1); } out += text.slice(at, to); };
  for (const [s, e, c] of swaps) {
    if (s < at) continue;
    copy(s);
    out += c; starts.push(s); ends.push(e); at = e;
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
    for (const m of link[0].matchAll(/([?&#;])([^=&#;?\s]{1,80})=([^&#\s]+)/g)) {
      const start = link.index + m.index + 1 + m[2].length + 1, value = read(m[3]), type = DM.titleKind(read(m[2]));
      if (type && type !== "?" && (HOLDS[type] ?? ((v) => digits(v) >= 4))(value)) yield { type, start, end: start + m[3].length, value: m[3] };
    }
    for (const m of link[0].matchAll(CALL)) { const start = link.index + m.index + m[0].length - m[1].length; yield { type: "PHONE", start, end: start + m[1].length, value: m[1] }; }
  }
}

const ADDRESS = /[a-z][a-z0-9+.\-]*:(?:\/|\\\/)|(?:^|[^\w.])\/\/|\bwww\.|\b(?:mailto|sms|smsto|callto|viber|whatsapp|skype|javascript|data):|(?:[\p{L}\p{N}\-]+\.)+[\p{L}\p{N}\-]{2,}(?::\d+)?[/?#]/iu;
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
  return ADDRESS.test(before) || /^(?:\.[\p{L}\p{N}\-]+)*(?:\.[\p{L}\p{N}\-]{2,}[/?#:]|(?:\.[\p{L}\p{N}\-]+){2})/u.test(after);   // [NAME_KQT1].other.example
}

// ---------------------------------------------------------------- the same value again
/** Worth hiding wherever it stands? "Mehdi Trabelsi" and "98452117" are; "admin" is not. */
function distinctive(type, v) {
  if (v.length < 6 || v.length > 200 || /[\r\n\t]/.test(v)) return false;
  if (type === "PER") return v.trim().includes(" ");
  if (type === "SECRET") return v.length >= 8 && /[\d]|[^\p{L}\p{N}_\s.,:;/()\-]/u.test(v);
  return /\p{Nd}/u.test(v) || type === "EMAIL" || type === "TERM";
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

/** Everything found in `text`: [{ type, start, end, value }], in no order; spans may overlap. terms: the user's own words. */
function findings(text, terms = []) {
  const out = DM.detect(text, terms).filter((e) => e.end > e.start).flatMap((e) => apart({ type: e.type, start: e.start, end: e.end, value: e.value }));
  const other = unfold(text);
  if (other) for (const e of DM.detect(other.text, terms)) {
    if (e.end <= e.start) continue;
    for (const { type, start, end } of apart({ type: e.type, start: e.start, end: e.end, value: e.value })) {
      const s = other.starts[start], t = other.ends[end - 1];
      if (t - s !== end - start) out.push({ type, start: s, end: t, value: text.slice(s, t), read: other.text.slice(start, end) });   // only what the codes had hidden
    }
  }
  for (const e of inLinks(text)) out.push(e);
  return out;
}
/** The cells of a table under a title such as "password". found: what findings() saw in the same text. */
const inTables = (text, found) => DM.tableSpans(text, found.map((e) => [e.type, e.start, e.end])).map(([type, start, end]) => ({ type, start, end, value: text.slice(start, end) }));

DM.reading = { findings, inTables, inLinks, Again, unfold, inLink };
})();
