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
// words as passwords, so after a label such as "password" a plain word is hidden too, unless it is clearly code or a sentence.
const PASSWORD = /(?:pass ?(?:word|wd|code|phrase)|passwd|\bpwd\b|\bmdp\b|mots? (?:de )?passe|\bpin\b|client secret|contrase[ñn]a|senha|passwort|kennwort|كلم(?:ة|ه)|باسو?رد|رمز|الرقم السري)([^\n]{0,60})$/iu;
const ABOUT = /^\s*(?:manager|policy|strength|hash\w*|rules?|tips?|generator|fields?|length|security|protection|recovery|gestionnaire|politique|oubli\p{L}*)(?!\p{L})/iu;   // "password policy: strong"
const PROSE = /^(?:must|about|should|will|can|may|has|have|was|were|been|being|also|now|still|just|very|really|only|required|forgotten|forgot|lost|correct|safe|long|short|good|where|how|what|why|who|when|click|please|enter|type|choose|create|check|oubli[ée]e?|perdue?|obligatoire|trop|bien|toujours|pas|incorrecte?|expirée?|cliquez|voir|entrez|saisir|saisissez|tapez|quel\p{L}*|comment|نفس|غير|ليست?|قوية|ضعيفة|طويلة|قصيرة|كيف|أين|ماذا|هل|اضغط|أدخل)$/iu;
const MEMBER = /^[\w$]+(?:\.[\w$]+){2,}$|^(?:req|request|res|this|self|process|config|conf|cfg|env|params|props|state|data|user|body|form|input|opts|options|settings|args|os|ctx|event|e|values|creds|credentials)\.[\w$]/i;
// a variable called after what it holds: hashedPassword, user_password, password. "mypassword" may be the password itself.
const NAMED = /^(?=.*(?:pass|pwd|mdp|secret|token|hash|input|value|crypt))[\w$]*(?:[a-z][A-Z]|\w_\w)[\w$]*$|^(?:password|passwd|pwd|pass|secret|token|hash|input|value|string|undefined|text|varchar|bool\w*|req\w+|none|null|bearer)$/;
const ASKED = /^(?:where|how|what|why|who|when|which|click|please|quel\p{L}*|comment|où|pourquoi|cliquez|كيف|أين|ماذا|ما|لماذا|هل|متى|اضغط)\s+\p{L}[^\d]*$/iu;   // "Password: where is it?"
const DECLARED = /^\s*(?:(?:const|let|var|final|private|public|protected|static|export|readonly)\s)|;\s*$|=>|\w\(/;
/** The label right before a value, on the same line: [all, what stands between the word "password" and the value]. */
const labelOf = (text, e) => PASSWORD.exec(text.slice(Math.max(text.lastIndexOf("\n", e.start - 1) + 1, e.start - 200), e.start));
function onlyCode(text, e) {
  if (!DM.codeLikeSecret(text, { ...e, value: e.value.slice(0, 200) })) return false;
  const from = text.lastIndexOf("\n", e.start - 1) + 1, next = text.indexOf("\n", e.end), to = next < 0 ? text.length : next;
  const label = labelOf(text, e), word = e.value.replace(/[^\p{L}\p{N}]+$/u, "");
  if (!label) return true;
  if (/["'`]/.test(text[e.start - 1] ?? "")) return false;             // a written-out string is the password itself
  if (PROSE.test(word) || (word.length < 4 && /\S/.test(text.slice(e.end, to)))) return true;   // "password: is there a link?"
  if (/[([]/.test(e.value) || /^[([]/.test(text.slice(e.end)) || MEMBER.test(word) || NAMED.test(word)) return true;
  return /=\s*$/.test(label[1]) && DECLARED.test(text.slice(from, to));   // "const password = other;", not "Password: tournesol;"
}

/** What the user wants hidden among the findings. */
function wanted(text, e, settings) {
  const cat = categoryOf(e);
  if (!cat || !(settings.categories?.[cat] ?? DEFAULTS[cat])) return false;
  if (e.type === "SECRET" && ABOUT.test(labelOf(text, e)?.[1] ?? "") && DM.codeLikeSecret(text, { ...e, value: e.value.slice(0, 200) })) return false;   // "password policy: strong"
  if (e.type === "SECRET" && ASKED.test(e.value) && labelOf(text, e)) return false;
  if (e.type === "EMAIL" && /^(?:git|hg|svn)@/.test(e.value)) return false;   // git clone git@host:path
  if (e.type === "PHONE" && YEARS.test(e.value)) return false;           // "2019-2024"
  if (e.type === "SECRET" && !e.sure && !findTags(e.value, true).length && onlyCode(text, e)) return false;
  return true;
}

/** The first place in a sorted list whose `end` is after `at`. */
function firstAfter(list, at) { let a = 0, b = list.length; while (a < b) { const m = (a + b) >> 1; if (list[m].end <= at) a = m + 1; else b = m; } return a; }

/** A finding without the tags in it, which are never hidden again. What stands next to one still counts: "password: [SECRET_ZZZ1]hunter2X9". */
function around(tags, e) {
  let i = firstAfter(tags, e.start), from = e.start;
  if (!(tags[i]?.start < e.end)) return [e];
  const out = [];
  for (; ; i++) {
    const t = tags[i]?.start < e.end ? tags[i] : null, part = e.value.slice(from - e.start, (t ? Math.max(t.start, from) : e.end) - e.start);
    const word = part.match(/[\p{L}\p{N}](?:.*[\p{L}\p{N}])?/su);
    if (word && word[0].length >= (e.sure ? 2 : 4)) out.push({ ...e, start: from + word.index, end: from + word.index + word[0].length, value: word[0] });
    if (!t) return out;
    from = Math.max(from, t.end);
    if (from >= e.end) return out;
  }
}
/** In order, and joined where they overlap; the longest names the type. parts: what was joined. */
function join(list, text) {
  const out = [];
  for (const e of [...list].sort((a, b) => a.start - b.start || b.end - a.end)) {
    const last = out.at(-1);
    if (!last || e.start >= last.end) { out.push({ ...e, size: e.end - e.start }); continue; }
    if (e.value !== last.value) (last.parts ??= [{ type: last.type, value: last.value }]).push({ type: e.type, value: e.value });
    if (e.end - e.start > last.size) { last.type = e.type; last.size = e.end - e.start; }
    if (e.end > last.end) { last.end = e.end; last.value = text.slice(last.start, last.end); }
  }
  return out;
}

/**
 * What the user wants hidden, in order and without overlaps. tags: the placeholders to leave alone. allowed: values the user let
 * through. known: an index of values hidden before. ready: findings made earlier, when the text was read in slices (see scanLong).
 */
function pieces(text, { settings = {}, tags = [], allowed = new Set(), known = null, tables = true, ready = null } = {}) {
  const shown = [...allowed], again = new DM.reading.Again();
  const keep = (list) => list.filter((e) => wanted(text, e, settings)).map(untitled).flatMap((e) => around(tags, e)).filter((e) => !shown.some((v) => v.includes(e.value)));
  const found = ready ?? DM.reading.findings(text, settings.terms);
  const out = ready ? [...ready] : keep(found);
  if (tables) out.push(...keep(DM.reading.inTables(text, found)));   // the title says what it is: no second thoughts about code
  for (const e of out) again.add(e.type, e.value);
  for (const index of [again, known]) if (index) out.push(...keep([...index.in(text)].map((e) => ({ ...e, sure: true }))));
  return join(out, text);
}
const detect = (text, settings = {}) => pieces(text, { settings });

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
  const mine = spans.filter((s) => s.tag).map((s) => ({ ...s, start: s.r0, end: s.r1, span: s }));
  // findings, widened to whole placeholders of ours, joined where they now overlap
  const found = join(pieces(real, { settings, tags: findTags(real), allowed, known: settings.repeats === false ? null : vault.repeats?.(), tables: settings.tables !== false }).map((e) => {
    let { start, end } = e;
    for (let i = firstAfter(mine, e.start); mine[i]?.start < e.end; i++) { start = Math.min(start, mine[i].start); end = Math.max(end, mine[i].end); }
    return { ...e, start, end };
  }), real);

  const placed = spans.map((s) => ({ ...s, start: s.r0, end: s.r1 }));
  const toBox = (r, isEnd) => { const s = placed[firstAfter(placed, isEnd ? r - 1 : r)]; return s.tag ? (isEnd ? s.b1 : s.b0) : s.b0 + (r - s.r0); };
  const items = [], edits = [], covered = new Set();
  for (const f of found) {
    let whole = null;
    for (let i = firstAfter(mine, f.start); mine[i]?.start < f.end; i++) { covered.add(mine[i].span); if (mine[i].start === f.start && mine[i].end === f.end) whole = mine[i]; }
    if (whole) { items.push({ tag: whole.tag, type: whole.v.type, value: whole.v.value, hidden: true, start: whole.b0, end: whole.b1 }); continue; }
    const value = real.slice(f.start, f.end), start = toBox(f.start, false), end = toBox(f.end, true);
    const tag = commit ? vault.tagFor(f.type, value) : null;
    if (commit) for (const p of f.parts ?? []) vault.repeats().add(p.type, p.value);   // "BK445566" inside a longer find comes back alone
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
  const hidden = items.filter((i) => i.hidden), rest = pieces(text, { settings, tags: findTags(text), allowed, known: vault.repeats(), ready: items.filter((i) => !i.hidden) });
  await pause();
  items.splice(0, items.length, ...[...hidden, ...rest.map((e) => ({ ...e, hidden: false, category: categoryOf(e) }))].sort((a, b) => a.start - b.start));
  return { items, mask: () => apply(text, items.filter((i) => !i.hidden).map((i) => ({ ...i, to: vault.tagFor(i.type, i.value) }))) };
}

DM.plan = { DEFAULTS, plan, apply, detect, categoryOf, untitled, scanLong };
})();
