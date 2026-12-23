// SPDX-License-Identifier: MIT
// Values whose name stands beside them: "Password: tournesol", DB_PASS=..., {"cin": "..."}, <password>...</password>, --password ...
// There are endless ways to write that down, so this file doesn't list them. It splits the question in three:
//   1. where does a name meet a value?        joins()
//   2. what does the name say the value is?   kindOf(), with the same words as the titles of table columns
//   3. is that a value, or code or a sentence?  secret() for passwords and keys, FITS for the rest
// In doubt about a password or a key, it is hidden: a word too many costs little, a password shown can't be taken back.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const digits = (v) => (v.match(/\p{Nd}/gu) ?? []).length;
const memo = (fn) => { const seen = new Map(); return (s) => { let v = seen.get(s); if (v === undefined) { if (seen.size > 5000) seen.clear(); seen.set(s, v = fn(s)); } return v; }; };

// ---------------------------------------------------------------- 2. the name
// Names that stand beside a value and are rarely the title of a column. The rest are in table-rules.js.
const MORE = [
  ["SECRET", /(?:^| )(?:pass|authorization|(?:php|j|asp)?sess(?:ion)?(?: ?id)?|connect sid|(?:csrf|xsrf)(?: ?token)?|psk|jwt|bearer|webhook secret|signing key|encryption key|master key|app key|code (?:de )?(?:confirmation|verification|vérification)|(?:confirmation|verification|one time|backup) code|رمز (?:ال)?(?:تحقق|تاكيد|امان))$/u],
  ["DOB", /(?:^| )(?:birth ?date|birthday|b ?day|born(?: on)?|n[ée] ?e? le|ne e le|مواليد)$/u],
  ["PHONE", /(?:^| )(?:ال)?موبايل$/u],
  ["LOC", /(?:^| )(?:street(?: address)?|address line(?: \p{Nd})?|rue|adresse postale)$/u],
  ["TAXID", /(?:^| )(?:n|num[eé]ro|identifiant|code) fiscal$|(?:^| )(?:siret|siren)$/u],
  ["NATID", /(?:^| )(?:(?:n |num[eé]ro (?:de )?)?permis(?: de conduire)?|insurance (?:id|n(?:o|umber)?)|member id|policy n(?:o|umber)|mrn|n (?:d )?assur[eé]e?)$/u],
];
const HUMAN = /pass|pwd|\bpw\b|mdp|\bm d p\b|\bmots?\b|contrase|senha|wort|wachtw|şifre|sifre|парол|密|パス|كلم|باس|\bpin\b|رقم|رمز|cvv|cvc|\bcodes?\b|wi ?fi/iu;   // chosen by a person; a token or a key is made by a machine
const ABOUT = /(?:manager|policy|strength|rules?|tips?|generator|fields?|length|security|protection|requirements?|hash(?:ing)?|type|format|gestionnaire|politique|longueur|count|usage|limits?|reset|forg[eo]t\w*|oubli\p{L}*|lost|change|expir\w*|invalid|wrong|نسيت|سياسة)(?: |$)/iu;
const plainly = (s) => s.replace(/\((?:s|e|es|x)\)/gi, "").replace(/([\p{Ll}\p{Nd}])(?=\p{Lu})/gu, "$1 ").replace(/(\p{Lu})(?=\p{Lu}\p{Ll})/gu, "$1 ").replace(/[^\p{L}\p{N}]+/gu, " ").trim().toLowerCase().replace(/[أإآ]/g, "ا").replace(/ة/g, "ه");
/** { kind, human, clear, coded } for the name of a value, or null. clear: nothing says that the text is only about passwords. */
const kindOf = memo((name) => {
  const own = name.split(/[.](?=[\p{L}_])/u).at(-1), plain = plainly(own);
  if (plain.length < 2) return null;
  const kind = MORE.find(([, rx]) => rx.test(plain))?.[0] ?? DM.titleKind(own.replace(/\((?:s|e|es|x)\)/gi, ""));
  const maybe = kind === "?" && /^(?:nom|الاسم|اسم)$/.test(plain);   // "Nom : DUPONT"; "Name: Build" can be anything
  if (!kind || (kind === "?" && !maybe)) return null;
  return { kind: maybe ? "PER" : kind, maybe, human: HUMAN.test(plain), clear: !ABOUT.test(plain), coded: /[_$]|\p{Ll}\p{Lu}|\w-\w/u.test(own), user: /user ?name/.test(plain), owner: own !== name && /^[\w$.]+$/.test(name) };
});

// ---------------------------------------------------------------- 1. where a name meets a value
const NAME = /(?:[\p{L}_$@](?:[\p{L}\p{N}_$.'’°\-\/ ]|\((?:s|e|es|x)\)){0,60}|-{1,2}[\p{L}][\w-]{1,40})$/u;
const SIGN = /:=|=>|->|(?<![:?])[:：](?![:=]|\/\/)|(?<![:=!<>+*\/|&%~^-])=(?![=>~])|(?<=[\p{L}\p{N}"')\]] )(?:is now|is|was|est|c['’]est|هي|هو|es|ist)(?= \S)|(?<=[\p{L})] )[-–—](?= \S)|<\/(?:td|th|dt|label|b|strong|span)>\s{0,20}<(?:td|dd|span|code|b)\b[^<>]{0,100}>/gu;
const MARKS = /["'`*_)\]\\ \t]/;
/** The name that ends at `at`: marks and one remark in brackets may stand between it and the sign: **Password** (guest): */
function nameBefore(text, at) {
  let b = at, quote = "";
  for (let n = 0; b > 0 && n < 8 && MARKS.test(text[b - 1]); n++) {
    const c = text[b - 1];
    if (c === ")" || c === "]") {
      const a = text.lastIndexOf(c === ")" ? "(" : "[", b - 1);
      if (a < 0 || b - a > 62) return null;
      const inside = text.slice(a + 1, b - 1);
      if (/\n/.test(inside)) return null;
      const key = /^\s*(["'])([^"'\n]{2,60})\1\s*$/.exec(inside);
      if (key) return { name: key[2] };                          // config["password"] =
      if (/^(?:s|e|es|x)$/i.test(inside)) break;                 // Mot(s) de passe
      if (c === "]" && /[\w$\])]/.test(text[a - 1] ?? "")) return null;   // list[0] =
      b = a;
    } else { b--; if (c === '"' || c === "'" || c === "`") { quote = c; break; } }
  }
  if (quote) {
    const a = text.lastIndexOf(quote, b - 1);
    if (a >= 0 && b - a <= 62 && !text.slice(a, b).includes("\n")) { const inside = text.slice(a + 1, b).replace(/\\+$/, ""); if (inside.trim()) return { name: inside, key: true }; }
    return null;
  }
  const line = text.slice(Math.max(0, b - 62), b);
  const name = NAME.exec(line.slice(line.lastIndexOf("\n") + 1))?.[0];
  return name ? { name } : null;
}
const QUOTES = { '"': '"', "'": "'", "`": "`", "“": "”", "«": "»", "‘": "’", "”": "”" };
/** The value that begins at `at`: { start, end, quoted }; without quotes it is all the rest of the line. */
function valueAfter(text, at) {
  const lead = /^[ \t\u00a0]{0,40}(?:\*{1,3}|_{2})?(?:[ \t\u00a0]{0,3}<\/?[a-z][a-z0-9]{0,9}>){0,3}[ \t\u00a0]{0,3}(?:[fbru@$]{1,2}(?=["']))?/i.exec(text.slice(at, at + 60))[0], start = at + lead.length;
  const eol = text.slice(start, start + 400).search(/[\r\n]|<\/[a-z]|<br\b/i), to = eol < 0 ? Math.min(text.length, start + 400) : start + eol, line = text.slice(start, to), close = QUOTES[line[0]];
  if (close) {
    for (let i = 1; i < line.length; i++) { if (line[i] === "\\") { i++; continue; } if (line[i] === close) return i > 1 ? { start: start + 1, end: start + i, quoted: true } : null; }
    if (close !== "'" ) return null;
  }
  return line.trim() ? { start, end: to, quoted: false } : null;
}
const FILLS = /(?:define|set\w*|put\w*|append|add\w*|with\w*|header|param|fill|type|send_keys|environ\w*)$/i;
const CALLED = /(["'])([^"'\n]{2,60})\1\s*,\s*(["'])((?:(?!\3)[^\n\\]|\\.){1,400})\3/dg;                                     // define('DB_PASSWORD', '...')
const TAGGED = /<([\w:.\-]{2,60})(?:\s[^<>\n]{0,200})?>([^<>\n]{1,400})<\//dg;                                                // <password>...</password>
const FIELD = /\b(?:name|key|id|type)\s*=\s*(["'])([^"'\n]{2,60})\1[^<>\n]{0,200}?\bvalue\s*=\s*(["'])([^"'\n]{1,400})\3/dg;   // <add key="DbPassword" value="..."/>
const INSIDE = /<\w[^<>\n]{0,100}?\b(?:name|key|id)\s*=\s*(["'])([^"'\n]{2,60})\1[^<>\n]{0,200}>([^<>\n]{1,400})<\//dg;                     // <property name="db.password">...</property>
const FLAG = /(?<![^\s"'(])--?([a-z][\w\-]{2,40}) +(["']?)(?!-)([^\s"']{3,200})/dgi;                                          // --password ...
const WORDS = String.raw`(?:pass ?(?:word|code|phrase)|passwd|pwd|mdp|mot de passe|contrase[ñn]a|senha|passwort|kennwort|identified by|(?:كلمة|كلمه) (?:السر|المرور)|باسو?رد)`;
const BESIDE = new RegExp(String.raw`(?<![\p{L}\p{N}_])` + WORDS + String.raw`[ \t]{1,3}(["']?)([^\s"']{4,200})`, "dgiu");        // mdp Xk29!fqLm, IDENTIFIED BY '...'
const SHORT = /(?<!\S)(?:mdp|pwd|(?:mdp|pass|password|code|cl[eé]|mot de passe) wi-?fi|wi-?fi (?:password|pass|code|key|mdp)|كلم[ةه] سر (?:الواي فاي|الويفي))[ \t]+(\S{3,200})[ \t]*$/dgimu;   // a note to oneself: "mdp chaton"
const CHAT = /^\u200e?\[?[\p{Nd}\/.\-]{6,12}[,،]? [\p{Nd}:]{4,8}(?:[ \u202f]?(?:[ap]\.?m\.?|ص|م))?\]?(?: -)? ~?[ \u202f]?(\p{L}[^:\n\p{Nd}]{1,40}): /dgimu;   // [12/11/2024, 10:14] Nadia Trabelsi: ...
const INSERT = /\binsert\s+(?:ignore\s+)?into\s+[\w.`"\[\]]+\s*\(([^()]{3,2000})\)\s*values\s*/gi, CELL = /\s*(?:'((?:[^'\\]|\\.|'')*)'|"((?:[^"\\]|\\.)*)"|((?:[^,()'"]|\([^()]*\))+))\s*([,)])/dy;
const COMMAND = /\bWIFI:[^\n]{0,200}?;P:([^;\n]{1,100});|\blogin +\S+ +password +(\S+)|\bsshpass +-p *["']?([^\s"']+)|\bmysql\w*\b[^\n|;]{0,200}? -p([^\s"']+)|\b(?:curl|wget|http)\b[^\n]{0,300}?\s(?:-u|--user)[ =]?["']?[^\s:"']+:([^\s"']+)|\b[a-z][a-z0-9+.\-]{1,30}:\/\/[^\s\/:@"'<>]{0,100}:([^\s\/@"'<>]{1,200})@/dgi;

function* joins(text) {
  for (const m of text.matchAll(SIGN)) {
    const sign = m[0], at = m.index, before = nameBefore(text, at);
    if (!before) continue;
    const { name } = before, what = kindOf(name);
    if (!what || (/\p{Nd}$/u.test(name) && sign === ":" && /\p{Nd}/u.test(text[at + 1] ?? ""))) continue;
    const v = valueAfter(text, at + sign.length);
    if (v) yield { ...what, ...before, sign, tight: !/\s/.test(text[at - 1] ?? "") && !/\s/.test(text[at + sign.length] ?? ""), ...v };
  }
  const fixed = function* (rule, n, v, more = {}) { for (const m of text.matchAll(rule)) { const what = kindOf(m[n]); if (what && (!more.when || more.when(m))) yield { ...what, name: m[n], sign: "", quoted: true, start: m.indices[v][0], end: m.indices[v][1], ...more }; } };
  if (text.includes("(")) yield* fixed(CALLED, 2, 4, { when: (m) => { const open = /([\w$.]+)\(\s*$/.exec(text.slice(Math.max(0, m.index - 60), m.index)); return open && FILLS.test(open[1]); } });
  if (text.includes("</")) { yield* fixed(TAGGED, 1, 2); yield* fixed(INSIDE, 2, 3); }
  if (/value\s*=/.test(text)) yield* fixed(FIELD, 2, 4);
  if (text.includes("-")) yield* fixed(FLAG, 1, 3, { quoted: false });
}

// ---------------------------------------------------------------- 3. a value, or something else?
const STRUCTURE = /^[{\[(]\s*(?:["'{\[()\]}]|[\w$]+\s*[:,)=.(\[\]}]|$)/;   // { "login": ..., [a, b], (user) ...
const PATH = /^(?:(?:~|\.{1,2})?\/[\w.\-]+\/[^\s]*|[A-Z]:\\.*|[\w.\-\/]+\.(?:json|pem|key|crt|cer|p12|pfx|txt|ya?ml|env|py|js|ts))$/;
const COLOR = /^#[0-9a-f]{3,8}$/i;
const HOLE = /^(?:\$\{.*|\$\(.*|\{\{.*|<%.*|<[\p{L}_][\p{L}\p{Nd}_ .'’|\-]*>.*|%[sdv]|%\(\w+\)[sd]|%\w+%|\*+|[xX]{3,}|\.{2,}|…|-+|_+|#+|your[_ \-].*|example|placeholder|redacted)$/iu;   // left open to be filled in
const TYPE = /^(?:string|str|text|int|integer|number|bool\w*|char|varchar.*|any|object|null|nil|none|undefined|true|false|yes|no|on|off|void|bytes|optional.*|required.*|nullable|self|this|new)[,;)]*$/i;
const LIKE = "required|optional|missing|forgotten|lost|correct|incorrect|wrong|invalid|valid|expired|safe|weak|strong|long|short|good|bad|empty|blank|hidden|stored|saved|sent|encrypted|hashed|reset|changed|updated|created|needed|unknown|set|unset|used|enabled|disabled|present|given|provided|mandatory|checked|found|passed|returned|perdue?|obligatoire|requise?|manquante?|incorrecte?|expirée?|invalide|faible|forte?|قوية|ضعيفة|طويلة|قصيرة|خاطئة|صحيحة|منسية|مطلوبة";   // "Password: required"
const OPENS = "must|should|will|can|may|has|have|had|was|were|been|being|also|now|still|just|very|really|only|forgot|too|not|never|always|same|where|how|what|why|who|when|which|click|please|enter|type|choose|create|check|see|use|the|a|an|to|in|on|at|for|from|of|if|and|or|it|its|this|that|there|i|you|we|they|oubli\\p{L}*|trop|bien|toujours|pas|cliquez|voir|entrez|saisir|saisissez|tapez|quel\\p{L}*|comment|où|pourquoi|le|la|les|un|une|des|mon|ma|ton|votre|notre|ce|cette|il|elle|je|vous|nous|doit|non|oui|si|et|ou|en|dans|pour|sur|au|aux|نفس|غير|ليست?|كيف|أين|ماذا|هل|ما|لماذا|متى|اضغط|أدخل|يرجى|يجب|لا|لم|في|من|على|إلى|هذه|هذا|التي";   // the first word of a sentence
const STATE = new RegExp(`^(?:${LIKE}|${OPENS})$`, "iu"), SENTENCE = new RegExp(`^(?:${OPENS})(?!\\p{L})`, "iu");
const MEMBER = /^[\w$]+(?:\??\.[\w$]+){2,}$|^(?:req|request|res|this|self|process|config|conf|cfg|env|params|props|state|data|user|body|form|input|opts|options|settings|args|os|ctx|event|e|values|creds|credentials|row|item|obj|account)\??\.[\w$]/i;
const NAMED = /^(?=.*(?:[Pp][Aa][Ss][Ss]|[Pp][Ww][Dd]|[Mm][Dd][Pp]|[Ss][Ee][Cc][Rr][Ee][Tt]|[Cc][Rr][Yy][Pp][Tt]|[Hh][Aa][Ss][Hh]|(?:^|_)(?:token|key|input|value|cred\w*|code|pin)(?:_|$|[A-Z])|[a-z](?:Token|Key|Input|Value|Cred\w*|Code|Pin)(?![a-z])))[\w$]+$/;   // a variable called after what it holds
const DECLARED = /^\s*(?:(?:export|public|private|protected|static|readonly|final|local|override|async)\s+)*(?:(?:const|let|var|val|static|final|private|public|protected|readonly|local)\s+[\w$<>\[\]?]+(?:\s+[\w$]+)?\s*(?::[^=\n]{1,60})?=|(?:def|fn|func|function|return|if|elif|while|switch|import|class)\b[^\n]*[({:;])/;
const KNOWN = /^(?:sha|md|aes|wpa|wep|iso|utf|rsa|v|http|oauth|bcrypt|argon|base|win|mp|h|ipv)\p{Nd}+\w{0,3}$/iu;
const strong = (v) => ((v = v.replace(/[?؟!،؛]+$/u, "")), v.length >= 5 && !KNOWN.test(v) && ((/\p{L}/u.test(v) && /\p{Nd}/u.test(v)) || /[^\p{L}\p{N}\s.,:;_\-()\[\]{}'"/\\<>*=|]/u.test(v) || (v.length >= 16 && /^[\w\-+/=.]+$/.test(v) && /[a-z]/.test(v) && /[A-Z]/.test(v))));

/** A long run of letters and several figures: made by a machine, whatever is said about it. No variable is called that. */
const random = (v) => v.length >= 16 && digits(v) >= 3 && /^[\w\-+/=.~]+$/.test(v);
/** One word without what doesn't belong to it: the end of a sentence, a bracket opened before it, the marks of bold text. */
function trimmed(v, before) {
  v = v.replace(/[,;.:؟،]+$/u, "");
  for (const mark of ["**", "__", "`", "*", '"', "'"]) if (v.endsWith(mark) && !v.startsWith(mark) && before.includes(mark)) v = v.slice(0, -mark.length);
  for (const pair of ["()", "[]", "{}", "<>"]) while (v.endsWith(pair[1]) && !v.includes(pair[0])) v = v.slice(0, -1);
  return v.replace(/[,;.:؟،]+$/u, "");
}
const TAG = /^\S*\[[A-Z]+_[A-Z]{3}\d+\]/;
const SCHEME = /^(?:bearer|basic|token|digest|apikey) +(?=\S{4})/i;   // Authorization: Bearer ...
/** The part of the value that is the password or key; "" when it is code, a sentence or a hole to fill in. */
function secret(text, j) {
  const line0 = text.lastIndexOf("\n", j.start - 1) + 1, from = text.lastIndexOf(j.name, j.start), before = text.slice(Math.max(line0, j.start - 300), Math.max(line0, from));   // the line up to the name
  let v = text.slice(j.start, j.end);
  if (TAG.test(v)) return j.quoted ? v : /^\S+/.exec(v)[0];   // half of it was hidden in another page load; plan.js leaves the tag alone and hides the rest
  if (plainly(v.slice(0, 80)) === plainly(j.name) || (!j.clear && !j.human)) return "";   // CLIENT_SECRET = "CLIENT_SECRET", token_type = ...
  if (j.quoted) {
    if ((COLOR.test(v) && !j.human) || PATH.test(v) || HOLE.test(v) || TYPE.test(v) || v.length < 3 || /^https?:\/\/\S*$/.test(v)) return "";
    if (/\s/.test(v.trim())) return !strong(v) && (/[?؟:|]|\.$/.test(v) || SENTENCE.test(v.trim()) || v.trim().split(/\s+/).length > 7 || (kindOf(v) && !/\p{Nd}/u.test(v))) ? "" : v;
    if (strong(v)) return v;
    if (/^\p{Nd}+$/u.test(v)) return j.human ? v : "";
    return j.clear && !STATE.test(v) && (j.human || j.coded || v.length >= 12) ? v : "";
  }
  const all = v.trimEnd(), called = /^[\w$.!&*]+[(\[]/.test(v);
  v = /^\S+/.exec(v)?.[0] ?? "";
  if (/[?&]$/.test(before) || /^[^\s&]*&[\w.%\[\]-]+=/.test(v)) v = v.split("&")[0];   // a=1&b=2
  if (/^[^;]*;\s*[\w .]+=/.test(all) && j.sign === "=") v = v.split(";")[0];                                  // Uid=ada;Pwd=chocolat;Encrypt=True
  const bare = v.replace(/[\s,;.:!?؟،)\]}>*_`"']+$/u, ""), after = v.slice(bare.length) + all.slice(v.length);
  if (!bare || (COLOR.test(bare) && !j.human) || STRUCTURE.test(all) || PATH.test(bare) || HOLE.test(bare) || HOLE.test(all) || TYPE.test(bare) || (/^\$[a-z_]\w*$/i.test(bare) && j.sign !== ":")) return "";
  if (called && (!/^[:：]$/.test(j.sign) || /[(\[].*[)\]]/.test(all))) return "";
  if (MEMBER.test(bare) || (/^[\w$]+(?:\??\.[\w$]+)+$/.test(bare) && (j.key || (/=/.test(j.sign) && !j.tight)))) return "";     // password = settings.password
  const code = j.owner || DECLARED.test(text.slice(Math.max(line0, j.start - 300), j.start)) || /(?:\w\(|\{)\s*(?:[\w$]+\s*[:=,]\s*[^\n]*)?$/.test(before) || (/;$/.test(all) && j.sign === "=" && !j.tight) || (j.sign === "=" && /\)\s*[;:]?$/.test(all));
  const variable = /^[\p{L}_$][\w$\-]*$/u.test(bare) && ((j.key && after.trim()) || NAMED.test(bare) && (code || /^\s*(?:[})]|,\s*(?:$|[\w"'$]+\s*[:=]|\.\.\.))/.test(after) || (j.sign === "=" && !j.tight && /^[\p{Ll}_]/u.test(j.name))) || (code && !/\p{Nd}{2}/u.test(bare)));
  if (variable && !random(bare)) return "";
  const whole = trimmed(v, text.slice(line0, j.start));
  if (strong(bare) || strong(whole)) return whole;
  if (/^\p{Nd}+$/u.test(bare)) return bare.length >= (j.human ? 3 : 8) && !/^[.,]\p{Nd}/u.test(after) ? bare : "";
  if (!j.clear || /^[\p{L}\p{N}]*[(<]/u.test(after) && !/\s/.test(after[0])) return "";
  const words = all.replace(/[.!\s]+$/, "").split(/\s+/);
  if (words.length > 1 && words.length <= 8 && /^[:：]$/.test(j.sign) && j.human && words.every((w) => /^[\p{L}\p{N}'’\-]+$/u.test(w)) && (!SENTENCE.test(words[0]) || /phrase/i.test(j.name))) return all.replace(/[.!\s]+$/, "");   // correct horse battery staple
  if (STATE.test(bare)) return "";
  if (/^\p{L}/u.test(j.sign)) return j.human && /^(?:[.,;!]|\s*$|\s+(?:and|et|و|but|mais|pour|for)(?!\p{L}))/u.test(after) ? whole : "";   // "the password is stored in ..."
  if (/^[-–—]$/.test(j.sign)) return j.human && !after.trim() && bare.length >= 4 && /^\s*(?:[-*•]\s+)?$/.test(before) ? whole : "";
  if (j.human) return bare.length >= 3 ? whole : "";
  return j.coded && bare.length >= 5 && !after.replace(/[\s,;"'}]+/g, "") ? bare : "";
}

const DATE = /^(?:\p{Nd}{1,4} ?[\/.\-] ?\p{Nd}{1,2} ?[\/.\-] ?\p{Nd}{1,4}|\p{Nd}{8}|\p{Nd}{1,2}(?:er|st|nd|rd|th)?(?: of| de)? \p{L}{3,12}\.?,? \p{Nd}{2,4}|\p{L}{3,10}\.? \p{Nd}{1,2}(?:st|nd|rd|th)?,? \p{Nd}{4}|\p{Nd}{4})(?!\p{Nd})/u;
const NUMBER = /^[\p{L}\p{N}](?:[\p{L}\p{N}\/.\-]|[ ](?=\p{Nd}|[A-Z]{1,3}\p{Nd}))*/u;
const number = (least) => (v) => { const m = NUMBER.exec(v)?.[0].replace(/[.\-\/]+$/, "") ?? ""; return digits(m) >= least && !/\p{Ll}{3}|\p{Lo}{3}/u.test(m) && m.length <= 50 ? m : ""; };
const FITS = {
  DOB: (v) => DATE.exec(v)?.[0] ?? "",
  PHONE: (v) => { const m = /^[+(]?[\p{Nd}][\p{Nd}().\-\/ ]*/u.exec(v)?.[0].replace(/[^\p{Nd}]+$/u, "") ?? ""; return digits(m) >= 6 && digits(m) <= 16 ? m : ""; },
  EMAIL: () => "",   // the detector knows it by its looks
  LOC: (v, j) => { const m = (j.quoted ? v : v.slice(0, 120)).trim(); return /\p{Nd}/u.test(m) && /\p{L}{3}/u.test(m) && m.split(/\s+/).length > 2 && !/:\/\/|\d\.\d+\.\d|[={}<>;]/.test(m) ? m : ""; },
  CARD: number(3), NATID: number(4), PASSPORT: number(4), TAXID: number(6), ACCOUNT: number(6),
  PER: (v, j) => { if (j.maybe && (j.quoted || !/^[:：]$/.test(j.sign))) return ""; const m = (j.quoted ? v : /^[^,;|\t(<]*/.exec(v)[0]).trim(), w = m.split(/\s+/); return !j.user && /^[:：]$|^=?$|^=>$/.test(j.sign) && w.length <= 5 && w.every((x) => /^\p{Lu}[\p{L}'’.\-]*$|^\p{Lo}[\p{L}\p{M}'’.\-]*$|^(?:de|du|la|le|el|al|ben|bin|ibn|bint|van|von|der|da|dos|di)$/u.test(x)) && /\p{L}{2}/u.test(m) && !STATE.test(w[0]) && !TYPE.test(m) && !DM.titleKind(m) ? m : ""; },
};
const BORN = /(?<!\p{L})(?:n[ée](?:e|\(e\))? le|born(?: on)?|d\.?o\.?b\.?|date of birth|date de naissance|(?:مولودة?|ولدت?|تاريخ الميلاد)(?: في| يوم)?)[ \t:]{1,4}([^\n]{4,30})/dgiu;

/** INSERT INTO users (name, password) VALUES ('...', '...'): the names of the values stand in the first brackets. */
function* inserted(text) {
  for (const m of text.matchAll(INSERT)) {
    const names = m[1].split(",").map((n) => n.replace(/[`"'\[\]\s]+/g, " ").trim()), kinds = names.map(kindOf);
    if (!kinds.some(Boolean)) continue;
    for (let at = m.index + m[0].length, i = 0; text[at] === "(" || i; ) {
      CELL.lastIndex = i ? at : at + 1;
      const c = CELL.exec(text);
      if (!c) break;
      const g = c[1] !== undefined ? 1 : c[2] !== undefined ? 2 : 3;
      if (kinds[i] && c[g].trim()) yield { ...kinds[i], name: names[i], sign: "=", quoted: g < 3, start: c.indices[g][0], end: c.indices[g][1] };
      at = CELL.lastIndex; i++;
      if (c[4] === ")") { i = 0; at += /^\s*,?\s*/.exec(text.slice(at, at + 50))[0].length; }
    }
  }
}

/**
 * What a name beside it gives away: { found: [{ type, start, end, value, sure }], code: Set }.
 * code: where a value begins that is part of a program, a sentence or a form, so that the detector's own guess doesn't count.
 */
function named(text) {
  const out = [], code = new Set(), push = (type, start, value) => value && out.push({ type, start, end: start + value.length, value, sure: true });
  const take = (j) => {
    if (j.kind === "SECRET") { j.start += SCHEME.exec(text.slice(j.start, j.end))?.[0].length ?? 0; const v = secret(text, j); v ? push("SECRET", j.start, v) : code.add(j.start); }
    else push(j.kind, j.start, FITS[j.kind]?.(text.slice(j.start, j.end), j));
  };
  for (const j of joins(text)) take(j);
  if (/insert/i.test(text)) for (const j of inserted(text)) take(j);
  for (const m of text.matchAll(SHORT)) take({ kind: "SECRET", name: "mdp", human: true, clear: true, sign: ":", start: m.indices[1][0], end: m.indices[1][1] });
  for (const m of text.matchAll(CHAT)) push("PER", m.indices[1][0], m[1].trimEnd());
  for (const m of text.matchAll(BESIDE)) if (m[1] || (strong(m[2]) && !/^[\w$]+[(\[]/.test(m[2]) && !HOLE.test(m[2]))) { const v = trimmed(m[2], ""); if (v.length >= 4 && !TYPE.test(v) && !HOLE.test(v)) push("SECRET", m.indices[2][0], v); }
  for (const m of text.matchAll(COMMAND)) { const n = [1, 2, 3, 4, 5, 6].find((i) => m[i]), v = m[n]; if (!HOLE.test(v) && !/^(?:pass(?:word|wd)?|pwd|secret|\$.*|\w*:.*)$/i.test(v)) push("SECRET", m.indices[n][0], v); }
  for (const m of text.matchAll(BORN)) push("DOB", m.indices[1][0], DATE.exec(m[1])?.[0]);
  return { found: out, code };
}

DM.named = { named, kindOf };
})();
