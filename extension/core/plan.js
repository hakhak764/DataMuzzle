// SPDX-License-Identifier: MIT
// From the text in a message box to the list of changes that make it safe. Pure functions: no page, no browser API.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const { KIND, findTags } = DM.placeholder;

const DEFAULTS = Object.freeze({   // a bare city or country name is left alone: "restaurants in Tunis" must stay a useful question
  name: true, phone: true, email: true, id: true, bank: true, secret: true, birth: true, address: true, place: false, number: true, word: true,
});
const STREET = /\d|(?:rue|avenue|av\.|boulevard|bd|street|st\.|road|villa|apt|apartment|building|tower|r[ée]sidence|cit[ée]|bloc|quartier|lotissement|immeuble|impasse|nahj)(?![a-z])|حي |شارع|نهج|عمارة|برج|طريق|فيلا|ڤيلا/i;
// "Mr" stays: it says nothing about who the person is, the answer reads better with it, and "Mr Karim Haddad" and "Karim Haddad"
// become the same tag.
const TITLE = /^(?:(?:Mrs|Ms|Mr|Miss|Mme|Mlle|Dr|Prof|Eng|Monsieur|Madame|Mademoiselle|Sheikh)\.?|M\.|السيدة|السيد|الآنسة|الأستاذة|الأستاذ|الدكتورة|الدكتور|المهندسة|المهندس|الشيخة|الشيخ|الحاجة|الحاج)\s+(?=\S{2})/;
const untitled = (e) => { const n = e.type === "PER" ? e.value.match(TITLE)?.[0].length ?? 0 : 0; return n ? { ...e, start: e.start + n, value: e.value.slice(n) } : e; };
const YEARS = /^(?:19|20)\d\d\s*[-–/]\s*(?:19|20)\d\d$/;

function categoryOf(e) {
  if (e.type === "LOC") return e.sure || STREET.test(e.read ?? e.value) ? "address" : "place";
  return KIND[e.type]?.[1] ?? null;
}

// "token = getToken()" in pasted code is no secret, and the detector's test for that says "a plain word". But people do choose plain
// words as passwords, so after a word such as "password" only real code counts: a call, a member, a line that is a statement.
const PASSWORD = /(?:pass ?(?:word|wd|code|phrase)|passwd|\bpwd\b|\bmdp\b|mots? (?:de )?passe|\bpin\b|client secret|contrase[ñn]a|senha|passwort|kennwort|كلم(?:ة|ه)|باسو?رد|رمز|الرقم السري)[^\n]{0,60}$/iu;
const STATEMENT = /^\s*(?:const|let|var|def|return|import|from|class|public|private|static|async|function|func|fn|export|if|elif|else|for|while|case)\b|=>|[;{]\s*$|\w\(/u;
const PROSE = /^(?:must|about|should|will|can|may|has|have|was|were|been|being|also|now|still|just|very|really|only|required|forgotten|forgot|lost|correct|safe|long|short|good|oubli[ée]e?|perdue?|obligatoire|trop|bien|toujours|pas|incorrecte?|expirée?|نفس|غير|ليست?|قوية|ضعيفة|طويلة|قصيرة)$/iu;
function onlyCode(text, e) {
  if (!DM.codeLikeSecret(text, e)) return false;
  const from = text.lastIndexOf("\n", e.start - 1) + 1, to = text.indexOf("\n", e.end), line = text.slice(from, to < 0 ? text.length : to), after = text.slice(e.end, e.end + 2);
  const word = e.value.replace(/[^\p{L}\p{N}]+$/u, "");
  if (!PASSWORD.test(text.slice(from, e.start))) return true;
  if (/["'`]/.test(text[e.start - 1] ?? "")) return false;             // a written-out string is the password itself
  if (PROSE.test(word) || (word.length < 4 && /\S/.test(text.slice(e.end, to < 0 ? text.length : to)))) return true;   // "password: is there a link?"
  return /[([]/.test(e.value) || /^[([]|^\.\w/.test(after) || /^[\w$]+(?:\.[\w$]+)+$/.test(word) || STATEMENT.test(line);
}

/** What the user wants hidden among the findings. */
function wanted(text, e, settings) {
  const cat = categoryOf(e);
  if (!cat || !(settings.categories?.[cat] ?? DEFAULTS[cat])) return false;
  if (e.type === "PHONE" && YEARS.test(e.value)) return false;           // "2019-2024"
  if (e.type === "SECRET" && !e.sure && !findTags(e.value, true).length && onlyCode(text, e)) return false;
  return true;
}

/** The findings the user wants hidden. known: an index of values hidden before. tables = false leaves the tables out (see scanLong). */
function detect(text, settings = {}, known = null, tables = true) {
  const found = DM.reading.findings(text, settings.terms), again = new DM.reading.Again();
  const cells = tables ? DM.reading.inTables(text, found).map((e) => ({ ...e, sure: true })) : [];   // the title says so: no second thoughts about code
  const out = [...found, ...cells].filter((e) => wanted(text, e, settings)).map(untitled);
  for (const e of out) again.add(e.type, e.value);
  for (const index of [again, known]) if (index) for (const e of index.in(text)) if (wanted(text, { ...e, sure: true }, settings)) out.push(e);
  return out.sort((a, b) => a.start - b.start || b.end - a.end);
}

/**
 * Compare the box with what it should hold.
 * The detector always reads the text with the real values put back, because a name is often recognised by what stands next to
 * it; judging half-hidden text would let the other half through.
 *
 * items: everything hidden or about to be, in order: { tag, type, category, value, hidden, start, end } (offsets in `box`)
 * edits: the replacements still to make: { start, end, from, to }
 * commit = false only looks: a value being typed gets no placeholder yet (tag and `to` stay null).
 */
function plan(box, vault, allowed = new Set(), settings = {}, commit = true) {
  const spans = [];   // the box cut in pieces, with their place in the real text
  let real = "", at = 0;
  for (const t of vault.known(box, true)) {
    if (t.start > at) spans.push({ b0: at, b1: t.start, r0: real.length, r1: (real += box.slice(at, t.start)).length });
    const v = vault.byTag.get(t.tag);
    spans.push({ b0: t.start, b1: t.end, r0: real.length, r1: (real += v.value).length, tag: t.tag, v });
    at = t.end;
  }
  if (at < box.length) spans.push({ b0: at, b1: box.length, r0: real.length, r1: (real += box.slice(at)).length });

  // a tag still in the text comes from another page load, or was broken while editing: not ours to fill in, nothing to hide
  const foreign = findTags(real);
  const hit = (list, s, e) => list.some((t) => t.start < e && s < t.end);

  // findings, widened to whole placeholders, joined where they now overlap
  const found = [], shown = [...allowed];   // a value the user let through, or a part of it
  for (const e of detect(real, settings, vault.repeats?.(), settings.tables !== false)) {
    if (shown.some((v) => v.includes(e.value))) continue;
    if (hit(foreign, e.start, e.end)) { beside(e); continue; }
    add(e);
  }
  // what stands next to such a tag still counts: "password: [SECRET_ZZZ1]hunter2X9"
  function beside(e) {
    let from = e.start;
    for (const t of [...foreign.filter((t) => t.start < e.end && e.start < t.end), { start: e.end, end: e.end }]) {
      const part = real.slice(from, t.start), word = part.match(/[\p{L}\p{N}](?:.*[\p{L}\p{N}])?/su);
      if (word && word[0].length >= 4) add({ ...e, start: from + word.index, end: from + word.index + word[0].length });
      from = t.end;
    }
  }
  function add(e) {
    let { start, end } = e;
    for (const s of spans) if (s.tag && s.r0 < end && start < s.r1) { start = Math.min(start, s.r0); end = Math.max(end, s.r1); }
    const last = found.at(-1);
    if (last && start < last.end) { last.start = Math.min(last.start, start); last.end = Math.max(last.end, end); }
    else found.push({ type: e.type, start, end });
  }

  const toBox = (r, isEnd) => {
    const s = spans.find((x) => (isEnd ? x.r0 < r && r <= x.r1 : x.r0 <= r && r < x.r1));
    return s.tag ? (isEnd ? s.b1 : s.b0) : s.b0 + (r - s.r0);
  };
  const items = [], edits = [], covered = new Set();
  for (const f of found) {
    const whole = spans.find((s) => s.tag && s.r0 === f.start && s.r1 === f.end);
    for (const s of spans) if (s.tag && s.r0 < f.end && f.start < s.r1) covered.add(s);
    if (whole) { items.push({ tag: whole.tag, type: whole.v.type, value: whole.v.value, hidden: true, start: whole.b0, end: whole.b1 }); continue; }
    const value = real.slice(f.start, f.end), start = toBox(f.start, false), end = toBox(f.end, true);
    const tag = commit ? vault.tagFor(f.type, value) : null;
    items.push({ tag, type: f.type, value, hidden: false, start, end });
    edits.push({ start, end, from: box.slice(start, end), to: tag });
  }
  // hidden by hand, or hidden earlier in a sentence that has changed since: stays hidden
  for (const s of spans) if (s.tag && !covered.has(s)) items.push({ tag: s.tag, type: s.v.type, value: s.v.value, hidden: true, start: s.b0, end: s.b1 });
  items.sort((a, b) => a.start - b.start);
  for (const i of items) i.category = categoryOf(i);
  /** The place in the box that stands for a place in the real text, and back: to keep the caret where it was. */
  const boxAt = (r) => { const s = spans.find((x) => r <= x.r1); return !s ? box.length : s.tag ? (r === s.r0 ? s.b0 : s.b1) : s.b0 + (r - s.r0); };
  const realAt = (b) => { const s = spans.find((x) => b <= x.b1); return !s ? real.length : s.tag ? (b === s.b0 ? s.r0 : s.r1) : s.r0 + (b - s.b0); };
  return { items, edits, real, boxAt, realAt };
}

function apply(box, edits) {
  let out = "", at = 0;
  for (const e of edits) { out += box.slice(at, e.start) + e.to; at = e.end; }
  return out + box.slice(at);
}

/**
 * A long text, such as a file, in slices, so that the page never freezes. Each slice is read with some text on both sides, and
 * never cut inside a value. pause() is awaited between slices. Tags are only given out when mask() is called.
 * What needs the whole text comes last: the titles of a table's columns, and values that come back further on.
 */
async function scanLong(text, vault, allowed, settings, pause = async () => {}, slice = 12000, margin = 600) {
  const items = [];
  for (let at = 0; at < text.length; ) {
    const from = Math.max(0, at - margin), to = Math.min(text.length, at + slice + margin);
    const found = plan(text.slice(from, to), vault, allowed, { ...settings, tables: false }, false).items.map((i) => ({ ...i, start: i.start + from, end: i.end + from }));
    let cut = Math.min(text.length, at + slice);
    const across = cut < text.length && found.find((i) => i.start < cut && cut < i.end);
    if (across) cut = across.start > at ? across.start : across.end;
    for (const i of found) {
      const start = Math.max(i.start, at), end = Math.min(i.end, cut);
      if (start < end) items.push({ ...i, value: i.hidden ? i.value : text.slice(start, end), start, end });
    }
    at = cut;
    await pause();
  }
  const cells = DM.reading.inTables(text, items).map((e) => untitled({ ...e, sure: true })), again = new DM.reading.Again();
  for (const e of [...items, ...cells]) if (!e.hidden) again.add(e.type, e.value);
  await pause();
  const more = [...cells, ...again.in(text)].filter((e) => wanted(text, { ...e, sure: true }, settings) && ![...allowed].some((v) => v.includes(e.value))), all = [];
  for (const i of [...items, ...more].sort((a, b) => a.start - b.start || b.end - a.end)) {
    const last = all.at(-1);
    if (!last || i.start >= last.end) all.push({ ...i, hidden: !!i.hidden, category: categoryOf(i) });
    else if (!last.hidden && !i.hidden && i.end > last.end) { last.end = i.end; last.value = text.slice(last.start, last.end); }
    else if (last.hidden && i.end > last.end) all.push({ ...i, start: last.end, value: text.slice(last.end, i.end), hidden: false, category: categoryOf(i) });
  }
  items.splice(0, items.length, ...all);
  return { items, mask: () => apply(text, items.filter((i) => !i.hidden).map((i) => ({ ...i, to: vault.tagFor(i.type, i.value) }))) };
}

DM.plan = { DEFAULTS, plan, apply, detect, categoryOf, untitled, scanLong };
})();
