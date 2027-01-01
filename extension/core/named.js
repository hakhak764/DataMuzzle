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
const BOX = /^(?:digicode|coffre(?: fort)?|wi ?fi|cadenas|alarme?|(?:gym )?locker|casier|portail|safe|بوابه|(?:ال)?خزنه)(?: \p{L}{2,20})?$/u;   // a note to oneself: "coffre bureau 7319", "wifi maison : ..."
const memo = (fn) => { const seen = new Map(); return (s) => { let v = seen.get(s); if (v === undefined) { if (seen.size > 5000) seen.clear(); seen.set(s, v = fn(s)); } return v; }; };

// ---------------------------------------------------------------- 2. the name
// Names that stand beside a value and are rarely the title of a column. The rest are in table-rules.js.
const PLACE = "portes?|portail|immeuble|entr[eé]e|alarme?|coffre(?: fort)?|garage|carte(?: \\p{L}+)?|sim|parking|wi ?fi|doors?|front door|gate|safe|building|locker|lobby|barri[eè]re|vestiaire|casier";   // what a code opens
const MORE = [
  ["SECRET", new RegExp(`(?:^| )(?:codes?|digicode|cl[eé]|pin)(?: (?:du|de|la|l|d|des|the|of|for|to|sur))* (?:${PLACE})$|(?:^| )(?:${PLACE}|entry|vault) (?:codes?|pin)$`, "u")],
  ["SECRET", /(?:^| )(?:pass|authorization|(?:php|j|asp)?sess(?:ion)?(?: ?id)?|connect sid|(?:csrf|xsrf)(?: ?token)?|psk|jwt|bearer|cl[eé]|(?:redis|basic|proxy|smtp|imap|http|db) auth|webhook secret|signing key|encryption key|master key|app key|code (?:de )?(?:confirmation|verification|vérification)|(?:confirmation|verification|validation|one time|backup|recovery|security) codes?|(?:auth|nonce|cookie|logged in|hash) (?:key|salt)|code (?:de )?validation|digicode|cryptogramme(?: visuel)?|combinai?son|combination|pw|(?:recovery|bitlocker|product|licen[cs]e|activation) key|(?:office|windows|product|licen[cs]e) serial(?: number)?|cl[eé] (?:de )?(?:licence|produit|r[eé]cup[eé]ration)|(?:seed|recovery|mnemonic|wallet) (?:phrase|words)|memorable (?:word|information)|(?:mother s )?maiden name|nom de jeune fille(?: de (?:la |ma |votre )?m[eè]re)?|wi ?fi(?: key)?|alarme?(?: panel)?|coffre(?: fort)?|cadenas(?: \p{L}+)?|padlock|lockbox|box internet|رمز (?:ال)?(?:تحقق|تاكيد|امان|بوابه|باب|خزنه)(?: الخاص بك)?|واي ?فاي(?: .{1,20})?|(?:password|pass|pwd) hint answer)$/u],
  ["ACCOUNT", /(?:^| )(?:routing|aba|sort code|transit) ?(?:n(?:o|umber)?)?$|(?:^| )(?:account|acct)$/u],
  ["DOB", /(?:^| )(?:birth ?date|birthday|b ?day|born(?: on)?|n[ée] ?e? le|ne e le|geburtsdatum|geboren(?: am)?|fecha de nacimiento|nacid[oa] el|data di nascita|(?:ال)?مواليد|(?:ال)?مولوده?(?: في)?|(?:date|jour) et lieu de naissance|date nais\p{L}*|(?<!(?:nom|lieu|pays|ville) de )naiss(?:ance)?|ddn|date and place of birth|تاريخ (?:ال)?ميلاد(?:ه|ها|ي|ك)?|تاريخ (?:ومكان )?(?:ال)?(?:ولاده|ميلاد)|(?:ال)?مزداده?(?: (?:بتاريخ|في|يوم))?)$/u],
  ["PHONE", /(?:^| )(?:(?:ال)?موبايل|tel[eé]fono(?: m[oó]vil)?|telefon(?:nummer)?|handy|m[oó]vil|cell phone)$/u],
  ["CARD", /(?:^| )(?:card|carte|cc|pan)$/u],
  ["WHO", /(?:^| )(?:bill(?:ed)? to|ship(?:ped)? to|deliver(?:ed)? to|sold to|livr[eé]e? [aà]|policy ?holder|account holder|card ?holder|pt|host|guest|attn|attention|contact|from|to|cc|signed(?: by)?|sign[eé]e?(?: par)?|signataire|exp[eé]diteur|destinataire|client|customer|employee|employ[eé]e?|patiente?|candidat|author|auteur|manager|owner|lessor|lessee|witness|doctor|teacher|student|parent)$/u],
  ["PER", /(?:^| )(?:noms? (?:de naissance|d usage|marital|patronymique|de famille|d epouse?)|(?:birth|married|maiden) name|applicant|claimant|passenger(?: \p{Nd})?|payee|tenant|landlord|next of kin|emergency contact|salari[eé]e?|assur[eé]e?|titulaire|allocataire|locataire|bailleur|demandeur|b[eé]n[eé]ficiaire|avocate?|notaire|lawyer|attorney|(?:ال)?محامي|(?:و?وكيله )?المحامي|سائق|(?:ال)?مستفيد|(?:ال)?موظف|(?:ال)?عميل|(?:ال)?مريض)$/u],
  ["LOC", /(?:^| )(?:street(?: address)?|address line(?: \p{Nd})?|rue|adresse postale)$/u],
  ["TAXID", /(?:^| )(?:n|num|num[eé]ro|identifiant|code) fiscal$|(?:^| )(?:siret|siren|ein|vat|tva|utr|tax (?:n(?:o|umber)|ref(?:erence)?))$/u],
  ["PLATE", /(?:^| )(?:(?:vehicle |car )?reg(?:istration)?(?: (?:n(?:o|umber)|plate|mark))?|licen[cs]e plate|number plate|plate(?: n(?:o|umber))?|immatricul[eé]e?|immatriculation|plaque(?: d immatriculation)?|رقم اللوحه|لوحه السياره|(?:ال|ذات ال)?لوحه)$/u],
  ["NATID", /(?:^| )(?:id card|identit(?:y|é) card|matricule|matr|(?:titre|carte) de s[eé]jour|(?:employee|staff|worker|payroll|personnel) (?:id|n(?:o|umber)?|code)|emp ?(?:id|no)|badge(?: n(?:o|umber)?)?|n (?:de )?salari[eé]e?|(?:ال)?رقم(?:ي)? (?:ال)?(?:وطني|قومي|وظيفي|موظف|مدني|ملف)|رقم ملف|(?:ال)?ضمان (?:ال)?اجتماعي(?: عدد)?|(?:ال)?رقم الاجتماعي|identifiant|amende(?: forfaitaire)?|(?:n |num[eé]ro (?:de )?)?permis(?: de conduire)?|insurance (?:id|n(?:o|umber)?)|member id|policy n(?:o|umber)|mrn|driver licen[cs]e|a number|alien (?:registration )?number|(?:national insurance|ni|nino)(?: n(?:o|umber))?|claim (?:id|ref(?:erence)?|n(?:o|umber)?)|(?:ال)?هويه|(?:ال)?بطاقه (?:ال)?(?:تعريف|هويه|تامين)(?: (?:ال)?وطنيه)?|(?:ال)?انخراط|(?:n )?allocataire|num[eé]ro de dossier|(?:n )?dossier(?: m[eé]dical)?|n (?:d )?assur[eé]e?)$/u],
];
const HUMAN = /pass|\bpsk\b|cadenas|padlock|lockbox|\bbox\b|pwd|\bpw\b|mdp|\bm d p\b|\bmots?\b|contrase|senha|wort|wachtw|şifre|sifre|парол|密|パス|كلم|باس|\bpin\b|رقم|رمز|cvv|cvc|crypto|\bcodes?\b|wi ?fi|واي|alarm|coffre|combin|phrase|\bwords?\b|maiden|jeune fille|serial|produ[ck]t? key|licen|recovery|bitlocker/iu;   // chosen by a person; a token or a key is made by a machine
const ABOUT = /(?:manager|policy|strength|rules?|tips?|generator|fields?|length|security|protection|requirements?|hash(?:ing)?|type|format|gestionnaire|politique|longueur|count|usage|limits?|reset|forg[eo]t\w*|oubli\p{L}*|lost|change|expir\w*|invalid|wrong|نسيت|سياسة)(?: |$)/iu;
// API_KEY_HEADER, TOKEN_URL, password_encryption: the last word of a name in code says what it is
const LOOSELY = /^(?:cl[eé]|(?:redis|basic|proxy|smtp|imap|http|db) auth)$/;   // often something else: only what looks like a password
const BESIDES = /(?:pass|pwd|secret|token|key|cred).* (?:region|name|url|uri|expir\w*|ttl|header|namespace|methods?|endpoint|encryption|algorithm|alg|issuer|audience|scopes?|prefix|suffix|file|path|dir|min|max|age|rotation|store|provider|service|version|column|label|placeholder|hint|prompt|enabled|required|attempts|lifetime|duration|interval|timeout|size|limit|index|arn|ref|reference)$/;
const plainly = (s) => s.replace(/\((?:s|e|es|x)\)/gi, "").replace(/([\p{Ll}\p{Nd}])(?=\p{Lu})/gu, "$1 ").replace(/(\p{Lu})(?=\p{Lu}\p{Ll})/gu, "$1 ").replace(/[^\p{L}\p{N}]+/gu, " ").trim().toLowerCase().replace(/[أإآ]/g, "ا").replace(/ة/g, "ه").replace(/(?<!\S)و(?=(?:كلم|رقم|رمز|باس|هاتف|بريد|تاريخ|ال))/g, "");
/** { kind, human, clear, coded } for the name of a value, or null. clear: nothing says that the text is only about passwords. */
const kindOf = memo((name) => {
  const own = name.split(/[.](?=[\p{L}_])/u).at(-1), plain = plainly(own);
  if (plain.length < 2) return null;
  const ends = MORE.find(([, rx]) => rx.test(plain))?.[0], kind = ends ?? DM.titleKind(own.replace(/\((?:s|e|es|x)\)/gi, "").replace(/^و(?=كلم|باس)/, ""));
  if (!kind && BOX.test(plain)) return { kind: "SECRET", maybe: false, ends: true, human: true, clear: false, coded: false, user: false, owner: false };
  const maybe = kind === "?" && /^(?:nom|الاسم|اسم)$/.test(plain);   // "Nom : DUPONT"; "Name: Build" can be anything, "Name: Zachary Finch" is a person
  if (!kind) return null;
  const coded = /[_$]|\p{Ll}\p{Lu}|\w-\w/u.test(own);
  if (kind === "SECRET" && coded && BESIDES.test(plain)) return null;
  return { kind: kind === "?" || kind === "WHO" ? "PER" : kind, maybe: (kind === "?" && !maybe) || kind === "WHO",  ends: !!ends, human: HUMAN.test(plain) || LOOSELY.test(plain), clear: !ABOUT.test(plain) && !LOOSELY.test(plain), coded, user: /user ?name/.test(plain), owner: own !== name && /^[\w$.]+$/.test(name) };
});

// ---------------------------------------------------------------- 1. where a name meets a value
const NAME = /(?:[\p{L}_$@](?:[\p{L}\p{N}_$.'’°\-\/ ]|\((?:s|e|es|x)\)){0,60}|-{1,2}[\p{L}][\w-]{1,40})$/u;
const SIGN = /:=|=>|->|(?<=\S) ?\.{4,} ?(?=\S)|(?<=[\p{L}\p{N}] )as(?= \S)|(?<=[\p{Script=Arabic}] )(?:وهي|وهو)(?= \S)|(?<![:?])[:：](?![:=]|\/\/)|(?<![:=!<>+*\/|&%~^-])=(?![=>~])|(?<=[\p{L}\p{N}"')\]] )(?:is(?: now| still| currently)?|was|est(?: toujours| maintenant| d[eé]sormais)?|c['’]est|هي|هو|es|ist)(?= \S)|(?<=[\p{L})] )[-–—](?= \S)|<\/(?:td|th|dt|label|b|strong|span)>\s{0,20}<(?:td|dd|span|code|b)\b[^<>]{0,100}>/gu;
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
  const block = /^[|>][+-]?[ \t]*\n[ \t]+(?=\S)/.exec(text.slice(start, start + 80));   // YAML: the value stands in the next line
  if (block) return valueAfter(text, start + block[0].length);
  const typed = /^[A-Za-z][\w<>?|\[\]. ]{0,40}= ?(?=["'`])/.exec(text.slice(start, start + 60));   // password: String = "..."
  if (typed) return valueAfter(text, start + typed[0].length);
  const eol = text.slice(start, start + 400).search(/[\r\n]|<\/[a-z]|<br\b/i), to = eol < 0 ? Math.min(text.length, start + 400) : start + eol, line = text.slice(start, to), close = QUOTES[line[0]];
  if (close) {
    for (let i = 1; i < line.length; i++) { if (line[i] === "\\") { i++; continue; } if (line[i] === close) return i > 1 ? { start: start + 1, end: start + i, quoted: true } : null; }
    if (close !== "'" ) return null;
  }
  return line.trim() && !/^<[a-z]\w*[\s\/>]/i.test(line) ? { start, end: to, quoted: false } : null;
}
const FILLS = /(?:define|set\w*|put\w*|append|add\w*|with\w*|header|param|fill|type|send_keys|environ\w*)$/i;
const CALLED = /(["'])([^"'\n]{2,60})\1\s*,\s*(["'])((?:(?!\3)[^\n\\]|\\.){1,400})\3/dg;                                     // define('DB_PASSWORD', '...')
const TAGGED = /<([\w:.\-]{2,60})(?:\s[^<>\n]{0,200})?>([^<>\n]{1,400})<\//dg;                                                // <password>...</password>
const FIELD = /\b(?:name|key|id|type(?=\s*=\s*["']password))\s*=\s*(["'])([^"'\n]{2,60})\1[^<>\n]{0,200}?\bvalue\s*=\s*(["'])([^"'\n]{1,400})\3/dg;   // <add key="DbPassword" value="..."/>
const LISTED = /(?<![\w.])["']?(?:name|key)["']?\s{0,5}[:=]\s{0,5}["']?([\w.\-]{2,60})["']?\s{0,5},?\s{0,20}["']?value["']?\s{0,5}[:=]\s{0,5}(["']?)([^"'\n]{1,400})\2/dg;   // { "key": "password", "value": "..." }
const INSIDE = /<\w[^<>\n]{0,100}?\b(?:name|key|id)\s*=\s*(["'])([^"'\n]{2,60})\1[^<>\n]{0,200}>([^<>\n]{1,400})<\//dg;                     // <property name="db.password">...</property>
const FLAG = /(?<![^\s"'(])--?([a-z][\w\-]{2,40}) +(["']?)(?!-)([^\s"']{3,200})/dgi;                                          // --password ...
const WORDS = String.raw`(?:pass ?(?:word|code|phrase)|passwd|pwd|mdp|mot de passe|contrase[ñn]a|senha|passwort|kennwort|identified by|(?:كلمة|كلمه) (?:السر|المرور)|باسو?رد)`;
const BESIDE = new RegExp(String.raw`(?<![\p{L}\p{N}_])` + WORDS + String.raw`[ \t]{1,3}(["']?)([^\s"']{4,200})`, "dgiu");        // mdp Xk29!fqLm, IDENTIFIED BY '...'
const SHORT = /(?<!\S)(?:mdp|pwd|(?:mdp|pass|password|code|cl[eé]|mot de passe) wi-?fi|wi-?fi (?:password|pass|code|key|mdp)|كلم[ةه] سر (?:الواي فاي|الويفي))[ \t]+(\S{3,200})[ \t]*$/dgimu;   // a note to oneself: "mdp chaton"
const ABROAD = /(?<![\p{L}\p{N}+])\+\p{Nd}{1,3}(?:[ .\-]\(?\p{Nd}{1,5}\)?){2,6}(?!\p{Nd})/gu;                                                                  // any country's number, written in groups
const CODE_IS = /(?<!\p{L})(?<!(?:error|status|exit|zip|area|country|dial|promo|product|item|source|return|response|discount|erreur|retour|le) )(?:code|otp) (?:is|est|:|هو) {0,3}(\p{Nd}{4,8})(?![\p{L}\p{N}])/dgiu;   // Your Uber code is 7731
const INSERT = /\binsert\s+(?:ignore\s+)?into\s+[\w.`"\[\]]+\s*\(([^()]{3,2000})\)\s*values\s*/gi, CELL = /\s*(?:'((?:[^'\\]|\\.|'')*)'|"((?:[^"\\]|\\.)*)"|((?:[^,()'"]|\([^()]*\))+))\s*([,)])/dy;
// Programs that take the password as a plain word at a fixed place
const TOLD = /\b(?:docker|podman|helm registry|oras) login\b[^\n]{0,200}? -p[ =]?(\S+)|\bredis-cli\b[^\n]{0,200}? -a (\S+)|\bopenssl\b[^\n]{0,200}? (?:-k |-pass(?:in|out)? pass:)(\S+)|\bmosquitto_\w+\b[^\n]{0,200}? -P (\S+)|\bnet user \S+ (\S+)|\bnet use\b[^\n]{0,200}?\/user:\S+ (\S+)|\s\/pass(?:word)?:(\S+)|\b(?:secret|password) \d (\S+)|\bsnmp-server community (\S+)|\b(?:isakmp|pre-shared-)key (\S+)|\bhooks\.slack\.com\/services\/(\S+)|\/api\/webhooks\/(\d+\/[\w-]+)|\bConvertTo-SecureString (?:-String )?["']([^"'\n]+)["']|\bPASSWORD\(["']([^"'\n]+)["']\)|\b(?:\w*auth|\w*[Ll]ogin|sign_?in|PSCredential)\s*(?:=\s*)?\(\s*["'][^"'\n]*["'],\s*(?:Some\()?["']([^"'\n]+)["']|\btwilio\w*['"]?\)?\(\s*["'][^"'\n]*["'],\s*["']([^"'\n]+)["']|\b(?:mysqli|mysqli_connect|mysql_connect)\(\s*["'][^"'\n]*["'],\s*["'][^"'\n]*["'],\s*["']([^"'\n]+)["']/dg;
const CHANGED = /\b(?:pass ?(?:word|code)|pin|mdp|mot de passe)(?:(?: \p{L}+){0,3} (?:set|changed|reset|updated|switched|mis|chang[eé]|modifi[eé]|remplac[eé]))? (?:(?:from|de) ["'«“]?([^\s"'»”]{4,100})["'»”]? )?(?:to|[aà]|en|par) ["'«“]?([^\s"'»”]{3,100})/dgiu;   // I changed my password from ... to ...
// Login: ada / Kestrel_19
const PAIR = /(?<![\p{L}\p{N}])(?:wi-?fi|log-?in|credentials|creds|identifiants?|connexion|acc[eè]s|واي ?فاي|بيانات الدخول)(?!\p{L})[^\n:=\/]{0,40}?(?:[:=]|(?<=\s)(?:are|is|sont|est)(?=\s)) {0,5}([^\s\/:]{2,60}) {0,3}\/ {0,3}(?:(?:cl[eé]|key|pw|pass\w*|mdp|code) {1,2})?([^\s\/]{3,100})(?=\s|$)/dgiu;
const AFTER_MAIL = /[\w.+\-]{1,64}@[\w.\-]{3,100}(?: {1,2}\/ {1,2}| {0,2}[|:;,] {0,2})([^\s,;|\/`]{5,100})(?![\/`])|(?<![\w\/.])[\w.\-]{2,40} \/ (?=[^\s\/]*\p{Ll})(?=[^\s\/]*\p{Lu})(?=[^\s\/]*\p{Nd})([^\s\/]{8,60})(?=[\s),.;]|$)/dgu;   // ada@example.com / Kestrel_19
const LANDLINE = /(?<![\p{L}\p{N}.,+\-\/])0\p{Nd}{2,4}[ .\-]\p{Nd}{3}[ .\-]\p{Nd}{3,4}(?![\p{N}\-]|[.,]\p{Nd})/gu;
const STREET = /(?<![\p{L}\p{N}.\/\-])(?:(?:Flat|Apt\.?|Apartment|Unit|Suite) \w{1,5},? )?\p{Nd}{1,5}[A-Za-z]?,? (?:\p{Lu}[\p{L}'’.\-]{0,20} ){1,4}(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Close|Terrace|Drive|Dr|Crescent|Cres|Court|Ct|Place|Square|Sq|Boulevard|Blvd|Way|Hill|Gardens|Mews|Row|Walk|Grove|Parade|Highway|Hwy|Bend|Wynd|Trail|Loop|Circle|Parkway|Pkwy|Alley|Rise|Quay|Wharf|Vale|Croft)(?!\p{L})\.?/gu;
const RUE = /(?<![\p{L}\p{N}.,\/\-])\p{Nd}{1,5}(?: ?(?:bis|ter|quater|[A-D])(?!\p{L}))?,? (?:rue|avenue|av\.?|boulevard|bd|bld|chemin|ch\.|place|pl\.|square|quai|cours|sentier|traverse|all[eé]es?|impasse|imp\.|route|rte|passage|ruelle|venelle|esplanade|promenade|faubourg|fbg|hameau|clos|mont[eé]e|voie|sente|parvis|r[eé]sidence|lotissement|cit[eé]|lieu-dit) (?:(?:de la|des|du|de|la|le|les|aux?) |(?:de )?l['’]|d['’])?(?:\p{Lu}|\p{Nd}{1,2} \p{L})[\p{L}\p{N}'’.\-]*(?: (?:(?:de|du|des|la|le|les|et|d['’]|l['’]) ?){0,2}\p{Lu}[\p{L}'’\-]*){0,4}(?:(?:,| -|\r?\n)? ?\p{Nd}{5} \p{Lu}[\p{L}'’\-]+(?:[ \-]\p{Lu}[\p{L}'’\-]+){0,3})?/giu;
const NAHJ = /(?:(?:ب?رقم|عدد) )?(?<!\p{Nd})\p{Nd}{1,4}،? ?(?:شارع|نهج|زنقة|زقاق|درب|ممر) \p{Lo}{2,20}(?: \p{Lo}{2,20}){0,2}(?=[ ]*(?:[،.,؛\n(\-]|$))/gu;
const FIXED = /(?<![\p{L}\p{N}.,+\-\/_=])0[1-9](?:\p{Nd}{8}|([ .\-\u00a0\u202f])\p{Nd}{2}\1\p{Nd}{2}\1\p{Nd}{2}\1\p{Nd}{2})(?![\p{L}\p{N}_\-]|[.,]\p{Nd})/gu;   // 0320557814, 02 98 44 17 63
const CAR = /(?<![\p{L}\p{N}\-])[A-Z]{2}-\p{Nd}{3}-[A-Z]{2}(?![\p{L}\p{N}\-])/gu;                                                                        // GH-418-ZT, a French number plate
const HEX = /\b(?:keys?|tokens?|secrets?|cl[eé]s?|sid)\b[^\p{L}\n]{0,5}(?<![\p{L}\p{N}])([0-9a-f]{32}|[0-9a-f]{40}|[0-9a-f]{64})(?![\p{L}\p{N}])|(?<![\p{L}\p{N}])(?:AC|SK)[0-9a-f]{32}(?![\p{L}\p{N}])/dgiu;
const SAID = new RegExp(String.raw`(?<![\p{L}\p{N}_])(?:pw|` + WORDS + String.raw`)(?:[ \t]+[\p{Ll}\p{Pd}]{1,20}){1,4}[ \t]+[("']?(?=[^\s]*[!?@#$%&*+])(?=[^\s]*\p{L})(?=[^\s]*\p{Nd})([^\s"'()/:=<>]{7,60})(?=[\s)"']|$)`, "dgu");   // mdp net-entreprises toujours Compta2026!
const NINO = /(?<![\p{L}\p{N}])[A-Z]{2} ?\p{Nd}{2} ?\p{Nd}{2} ?\p{Nd}{2} ?[A-D](?![\p{L}\p{N}])/gu;                                                         // QQ 12 34 56 C, the British insurance number
const DSN = /(?<!\p{N})S\d{2}\.G00\.(?:30\.(?:00[1-4678]|01[08])|40\.009|70\.00[23])[ \t]*[,;:][ \t]*'([^'\n]{2,80})'/dgu;   // the French payroll file: who the person is
const PHRASE = /(?:seed|mnemonic|recovery|secret|backup|r[eé]cup[eé]ration|الاسترداد)(?: phrase| words)?(?!\p{L})[^\n]{0,40}[:\n]\s{0,5}((?:(?:\p{Nd}{1,2}[.)]? ?)?[a-z]{3,8}[ ,\n]{1,3}){11,23}[a-z]{3,8})(?!\p{L})/dgiu;   // twelve to twenty-four words open a wallet
const COMMAND = /\b[\w$]{2,30}\/([^\s\/@"']{3,60})@(?:\/\/[\w.\-]|[\w.\-]{2,60}:\d{2,5}\/)|\bWIFI:[^\n]{0,200}?;P:([^;\n]{1,100});|\blogin +[^\s|]+ +password +([^\s|]+)|\bsshpass +-p *["']?([^\s"']+)|\bmysql\w*\b[^\n|;]{0,200}? -p([^\s"']+)|\b(?:curl|wget|http)\b[^\n]{0,300}?\s(?:-u|--user)[ =]?["']?[^\s:"']+:([^\s"']+)|\b[a-z][a-z0-9+.\-]{1,30}:\/\/[^\s\/:@"'<>]{0,100}:([^\s\/@"'<>]{1,200})@/dgi;

const FOLLOW = new RegExp(`^(?:provisoire|temporaire|temporary|actuel|admin|root|${PLACE})$`, "iu"), ARABIC = /^(?!(?:منذ|قبل|بعد|خلال|سنة|عام|في|من)$)\p{Script=Arabic}+$/u, FIGURES = /(?<=\S[ \t])(?![\-`])[^\s"']{0,60}?\p{Nd}/gu;
/** "door code 4471#", "permis n° 971234100567": a value with a figure in it, right after its name. */
function* loose(text) {
  for (const m of text.matchAll(FIGURES)) {
    const at = m.index, line = text.slice(Math.max(0, at - 62), at), whole = line.slice(line.lastIndexOf("\n") + 1), name = /(?:employee|staff|worker|badge|member|id|matr)[ \t]*(?:no|nr)?\.?[ \t]*$/i.test(whole) && /^(?:NATID|STAFFID|SOCIALID)$/.test(kindOf(whole.replace(/[.\s]+$/, "").split(/[^\p{L} ]/u).at(-1).trim())?.kind ?? "") ? NAME.exec(whole.replace(/[.\s]+$/, ""))?.[0] : NAME.exec(whole.replace(/[ \t]*(?:(?<!\p{L})(?:n[°ºo]\.?|nr\.?|num[eé]ro|number|رقم)|#)?[ \t]*$/iu, "").replace(/[ \t]*\([\p{Lu}]{2,6}\)$/u, ""))?.[0];
    if (!name) continue;
    const words = name.split(/\s+/), tail = ARABIC.test(words.at(-1)) && /^(?!(?:19|20)\p{Nd}{2}(?!\p{Nd}))\p{Nd}{4,8}(?!\p{Nd})/u.test(text.slice(at, at + 9));   // "رمز التحقق الذي وصلني 663091": Arabic says the rest of the name after it
    for (let n = 1; n <= Math.min(5, words.length); n++) {
      let what = kindOf(words.slice(-n).join(" ")) ?? (tail && n > 1 ? kindOf(words.slice(-n, -1).join(" ")) ?? (n > 2 ? kindOf(words.slice(-n, -2).join(" ")) : null) : null);
      if (!what) continue;
      if (what.kind === "PER" || (what.kind === "DOB" && !DATE.exec(text.slice(at, at + 30))?.[0].match(/\p{Nd}[^\p{Nd}]+\p{Nd}/u)) || what.kind === "LOC" || (n > 1 && !what.ends && kindOf(words.slice(-n, -1).join(" "))?.kind === what.kind && !FOLLOW.test(words.at(-1)) && !(what.human && tail))) break;
      const more = n < words.length && kindOf(words.slice(-n - 1).join(" "));
      if (more?.ends) { what = more; n++; }   // "ID card", not "card"
      const end = text.slice(at, at + 200).search(/[\r\n]/);
      yield { ...what, name: words.slice(-n).join(" "), sign: "", loose: true, start: at, end: end < 0 ? Math.min(text.length, at + 200) : at + end, quoted: false };
      break;
    }
  }
}
function* joins(text) {
  for (const m of text.matchAll(SIGN)) {
    const sign = m[0], at = m.index, before = nameBefore(text, at);
    if (!before) continue;
    const { name } = before, what = kindOf(name);
    if (!what || (sign === "as" && what.kind === "SECRET") || (/\p{Nd}$/u.test(name) && sign === ":" && /\p{Nd}/u.test(text[at + 1] ?? ""))) continue;
    const v = valueAfter(text, at + sign.length);
    if (!v && sign === ":" && what.kind === "SECRET" && what.human) {   // Recovery codes: and a list of them below
      const list = /^[ \t]*\r?\n((?:[ \t]*(?:[-*•]|\p{Nd}{1,2}[.)])?[ \t]*[^\s:=]{4,60}[ \t]*(?:\r?\n|$)){1,30})/u.exec(text.slice(at + 1, at + 2000));
      if (list) for (const w of list[1].matchAll(/[^\s:=]{4,60}(?=[ \t]*(?:\r?\n|$))/g)) if ((strong(w[0]) && digits(w[0])) || digits(w[0]) >= 6) { const start = at + 1 + list[0].length - list[1].length + w.index; yield { ...what, ...before, sign, quoted: false, start, end: start + w[0].length }; } else break;
    }
    const next = !v && /^[ \t]*(?:\r?\n)+[ \t]*(?=[\w.]+=)/.exec(text.slice(at + sign.length, at + 200));   // API_KEY= and the next setting below it
    if (next) yield { empty: at + sign.length + next[0].length };
    if (v) yield { ...what, ...before, sign, tight: !/\s/.test(text[at - 1] ?? "") && !/\s/.test(text[at + sign.length] ?? ""), ...v };
  }
  const fixed = function* (rule, n, v, more = {}) { for (const m of text.matchAll(rule)) { const what = kindOf(m[n]); if (what && (!more.when || more.when(m))) yield { ...what, name: m[n], sign: "", quoted: true, start: m.indices[v][0], end: m.indices[v][1], ...more }; } };
  if (text.includes("(")) yield* fixed(CALLED, 2, 4, { when: (m) => { const open = /([\w$.]+)\(\s*$/.exec(text.slice(Math.max(0, m.index - 60), m.index)); return open && FILLS.test(open[1]); } });
  if (text.includes("</")) { yield* fixed(TAGGED, 1, 2); yield* fixed(INSIDE, 2, 3); }
  if (/value\s*=/.test(text)) yield* fixed(FIELD, 2, 4);
  if (/value/.test(text)) yield* fixed(LISTED, 1, 3);
  if (text.includes("-")) yield* fixed(FLAG, 1, 3, { quoted: false, when: (m) => !/^[A-Z_]+$/.test(m[3]) });
  yield* loose(text);
}

// ---------------------------------------------------------------- 3. a value, or something else?
const STRUCTURE = /^[{\[(]\s*(?:["'{\[()\]}]|[\w$]+\s*[:,)=.(\[\]}]|$)/;   // { "login": ..., [a, b], (user) ...
const PATH = /^(?:(?:~|\.{1,2})?\/[\w.\-]+\/[^\s]*|[A-Z]:\\.*|[\w.\-\/]+\.(?:json|pem|key|crt|cer|p12|pfx|txt|ya?ml|env|py|js|ts))$/;
const COLOR = /^#[0-9a-f]{3,8}$/i;
const HOLE = /^(?:\$\{.*|\$\(.*|\{\{.*|<%.*|<[\p{L}_][\p{L}\p{Nd}_ .'’|\-]*>.*|%[sdv]|%\(\w+\)[sd]|%\w+%|\*+|[xX]{3,}|\.{2,}|…|-+|_+|#+|your[_ \-].*|example|placeholder|redacted)$/iu;   // left open to be filled in
const TYPE = /^(?:string|str|text|u?int(?:\p{Nd}{1,3})?|float\p{Nd}{0,2}|double|byte|integer|number|bool\w*|char|varchar.*|any|object|null|nil|none|undefined|true|false|yes|no|on|off|void|bytes|optional.*|required.*|nullable|self|this|new)[,;)]*$/iu;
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
const SCHEME = /^(?:bearer|basic|token|digest|apikey) +(?=\S{4})/i;   // Authorization: Bearer ...
/** Where the line of `at` begins. Values are asked about from left to right, so only what is new is read: one line can be 100 KB long. */
const line = { text: "", at: 0, start: 0 };
function lineStart(text, at) {
  if (line.text !== text || at < line.at) Object.assign(line, { text, at: 0, start: 0 });
  const n = text.slice(line.at, at).lastIndexOf("\n");
  if (n >= 0) line.start = line.at + n + 1;
  line.at = at;
  return line.start;
}
/** The part of the value that is the password or key; "" when it is code, a sentence or a hole to fill in. */
function secret(text, j) {
  const line0 = lineStart(text, j.start), from = text.lastIndexOf(j.name, j.start), before = text.slice(Math.max(line0, j.start - 300), Math.max(line0, from));   // the line up to the name
  let v = text.slice(j.start, j.end);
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
  if ((MEMBER.test(bare) && !/(?:^|\.)\p{Nd}/u.test(bare) && !(j.human && !j.coded && !j.key && /\p{Nd}/u.test(bare))) || (/^[\w$]+(?:\??\.[\w$]+)+$/.test(bare) && (j.key || (/=/.test(j.sign) && !j.tight)))) return "";     // password = settings.password
  const setting = j.owner && j.tight && !/[;,)}]\s*$/.test(all) && /^\s*(?:export )?$/.test(before);   // spring.mail.password=kestrel, in a .properties file
  const code = (j.owner && !setting) || /^\s*[@$]\w/.test(j.name) || DECLARED.test(text.slice(Math.max(line0, j.start - 300), j.start)) || /(?:\w\(|\{)\s*(?:[\w$]+\s*[:=,]\s*[^\n]*)?$/.test(before) || (/;$/.test(all) && j.sign === "=" && !j.tight) || (j.sign === "=" && /\)\s*[;:]?$/.test(all));
  const variable = /^[\p{L}_$][\w$\-]*$/u.test(bare) && ((j.key && after.trim()) || NAMED.test(bare) && (code || /^\s*(?:[})]|,\s*(?:$|[\w"'$]+\s*[:=]|\.\.\.))/.test(after) || (j.sign === "=" && !j.tight && /^[\p{Ll}_]/u.test(j.name))) || (code && !/\p{Nd}{2}/u.test(bare)));
  if (variable && !random(bare)) return "";
  const whole = trimmed(v, text.slice(line0, j.start));
  if (strong(bare) || strong(whole)) return whole;
  if (/^\p{Nd}+$/u.test(bare)) return bare.length >= (j.human ? 3 : 8) && !/^[.,]\p{Nd}/u.test(after) ? bare : "";
  if (!j.clear || j.loose || /^[\p{L}\p{N}]*[(<]/u.test(after) && !/\s/.test(after[0])) return "";
  const words = all.replace(/[.!\s]+$/, "").split(/\s+/);
  if (words.length > 1 && words.length <= 8 && (/^[:：]$/.test(j.sign) || (j.sign === "=" && !code && /^\s*(?:[-*•]\s*)?$/.test(before) && words.length > 2 && !/(?<!\S)(?:if|else|unless|or|and|not|in|for|await|new|return|lambda)(?!\S)/.test(all))) && j.human && words.every((w) => /^[\p{L}\p{N}'’\-]+$/u.test(w)) && (!SENTENCE.test(words[0]) || /phrase/i.test(j.name))) return all.replace(/[.!\s]+$/, "");   // correct horse battery staple
  if (STATE.test(bare)) return "";
  if (/^\p{L}/u.test(j.sign)) return j.human && /^(?:[.,;!]|\s*$|\s+(?:and|et|و|but|mais|pour|for)(?!\p{L}))/u.test(after) ? whole : "";   // "the password is stored in ..."
  if (/^[-–—]$/.test(j.sign)) return j.human && !after.trim() && bare.length >= 4 && /^\s*(?:[-*•]\s+)?$/.test(before) ? whole : "";
  if (j.human) return bare.length >= 3 ? whole : "";
  return j.coded && bare.length >= 5 && !after.replace(/[\s,;"'}]+/g, "") ? bare : "";
}

const DATE = /^(?:\p{Nd}{1,4} ?[\/.\-] ?\p{Nd}{1,2} ?[\/.\-] ?\p{Nd}{1,4}|\p{Nd}{8}|\p{Nd}{1,2}(?:er|st|nd|rd|th)?(?: of| de)? \p{L}{3,12}\.?,? \p{Nd}{2,4}|\p{L}{3,10}\.? \p{Nd}{1,2}(?:st|nd|rd|th)?,? \p{Nd}{4}|\p{Nd}{4})(?!\p{Nd})/u;
const NUMBER = /^[\p{L}\p{N}](?:[\p{L}\p{N}\/.\-]|[ ](?=\p{Nd}|[A-Z]{1,3}\p{Nd}))*/u;
const number = (least) => (v) => { const m = NUMBER.exec(v)?.[0].replace(/[.\-\/]+$/, "") ?? ""; return digits(m) >= least && !/^[\p{Nd} ]*,\p{Nd}{2,3}(?!\p{Nd})/u.test(v) && !/\p{Ll}{3}|\p{Lo}{3}/u.test(m) && m.length <= 50 ? m : ""; };
const THING = /\b(?:install|build|run|set ?up|check|test|deploy|upload|download|create|add|update|remove|delete|get|start|stop|configure|publish|release|lint|cache|project|report|service|server|system|company|group|team|department|inc|ltd|llc|corp|sarl|gmbh|bank|hotel|school|university|street|city|product|model|version|file|table|page|untitled|new|default|my|the|and|of)\b/i;
const FITS = {
  DOB: (v) => DATE.exec(v)?.[0] ?? "",
  PHONE: (v) => { const m = /^[+(]?[\p{Nd}][\p{Nd}().\-\/ ]*/u.exec(v)?.[0].replace(/[^\p{Nd}]+$/u, "") ?? ""; return digits(m) >= 6 && digits(m) <= 16 ? m : ""; },
  EMAIL: () => "",   // the detector knows it by its looks
  LOC: (v, j) => { const m = (j.quoted ? v : v.slice(0, 120)).trim(); return /\p{Nd}/u.test(m) && /\p{L}{3}/u.test(m) && m.split(/\s+/).length > (j.quoted && /street|rue/i.test(j.name) ? 1 : 2) && !/:\/\/|\d\.\d+\.\d|[={}<>;]/.test(m) ? m : ""; },
  CARD: (v, j) => number(/^\W*(?:card|carte|cc|pan)\W*$/i.test(j.name) ? 12 : 3)(v), NATID: (v, j) => (j.coded && /=/.test(j.sign) && /(?:cust(?:omer)?|client)_?(?:id|no|num(?:ber)?|code)$/i.test(j.name) ? "" : number(j.coded ? 4 : 3)(v)),   // customer_id = 12345: a line of a program, as in rules/bank.py
  PLATE: (v) => { const m = /^[\p{L}\p{N}]{1,4}(?:[ \-][\p{L}\p{N}]{1,4}){1,3}(?![\p{L}\p{N}])|^(?=\p{L}*\p{Nd})[\p{L}\p{N}]{5,8}(?![\p{L}\p{N}])/u.exec(v)?.[0] ?? ""; return digits(m) >= 2 && (/\p{Lu}|\p{Lo}/u.test(m) || digits(m) > 4) ? m : ""; },
  PASSPORT: number(4), TAXID: number(6), COMPANYID: number(6), ACCOUNT: number(6), SOCIALID: number(4), STAFFID: number(3),
  PER: (v, j) => { const m = (j.quoted ? v : /^(?:(?! {2})[^,،;؛|\t(<])*/.exec(v)[0]).trim(), w = m.split(/\s+/); return !j.user && (!j.maybe || (w.length > 1 && !THING.test(m) && (j.quoted || /^\s*(?:$|[,،;؛|\t(<\r\n])|^ {2}/.test(v.slice(m.length))))) && /^[:：]$|^=?$|^=>$|\.{4}/.test(j.sign) && w.length <= 5 && w.every((x) => /^\p{Lu}[\p{L}'’.\-]*$|^\p{Lo}[\p{L}\p{M}'’.\-]*$|^(?:de|du|la|le|el|al|ben|bin|ibn|bint|van|von|der|da|dos|di)$/u.test(x)) && /\p{L}{2}/u.test(m) && !STATE.test(w[0]) && !TYPE.test(m) && !DM.titleKind(m) ? m : ""; },
};
const BORN = /(?<!\p{L})(?:n[ée](?:e|\(e\))?(?: [àa] [^\n,;:\p{Nd}]{2,40}?,?)? le|date et lieu de naissance|تاريخ ومكان (?:ال)?(?:ولادة|ميلاد)|born(?: on)?|d\.?o\.?b\.?|date of birth|date de naissance|(?:(?:ال)?مولودة?|ولدت?|تاريخ الميلاد)(?: في| يوم)?)[ \t:]{1,4}(?=([^\n]{4,30}))/dgiu;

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
    if (j.empty) return code.add(j.empty);
    if (j.kind === "SECRET") { j.start += SCHEME.exec(text.slice(j.start, j.end))?.[0].length ?? 0; const v = secret(text, j); v ? push("SECRET", j.start, v) : code.add(j.start); }
    else push(j.kind, j.start, FITS[j.kind]?.(text.slice(j.start, j.end), j));
  };
  for (const j of joins(text)) take(j);
  if (/insert/i.test(text)) for (const j of inserted(text)) take(j);
  for (const m of text.matchAll(SHORT)) take({ kind: "SECRET", name: "mdp", human: true, clear: true, sign: ":", start: m.indices[1][0], end: m.indices[1][1] });
  for (const m of text.matchAll(ABROAD)) if (digits(m[0]) >= 8 && digits(m[0]) <= 15) push("PHONE", m.index, m[0]);
  for (const m of text.matchAll(CODE_IS)) push("SECRET", m.indices[1][0], m[1]);
  for (const m of text.matchAll(LANDLINE)) push("PHONE", m.index, m[0]);
  for (const m of text.matchAll(FIXED)) push("PHONE", m.index, m[0]);
  for (const rule of [STREET, RUE, NAHJ]) for (const m of text.matchAll(rule)) push("LOC", m.index, m[0]);
  for (const m of text.matchAll(CAR)) push("PLATE", m.index, m[0]);
  for (const m of text.matchAll(NINO)) push("NATID", m.index, m[0]);
  for (const m of text.matchAll(HEX)) push("SECRET", m.indices[m[1] ? 1 : 0][0], m[m[1] ? 1 : 0]);
  for (const m of text.matchAll(SAID)) push("SECRET", m.indices[1][0], trimmed(m[1], ""));
  if (text.includes(".G00.")) for (const m of text.matchAll(DSN)) push(/30\.00[234]/.test(m[0]) ? "PER" : /30\.006/.test(m[0]) ? "DOB" : /30\.00[78]|30\.010/.test(m[0]) ? "LOC" : /018/.test(m[0]) ? "EMAIL" : "NATID", m.indices[1][0], m[1]);
  for (const m of text.matchAll(AFTER_MAIL)) { const n = m[1] ? 1 : 2, v = trimmed(m[n], text.slice(Math.max(0, m.index - 1), m.index)); if (strong(v) && (n === 2 || /\p{L}/u.test(v)) && !/^(?:https?:|www\.|\+?[\p{Nd}() .\-]+$)|@/u.test(v)) push("SECRET", m.indices[n][0], v); }
  for (const m of text.matchAll(PHRASE)) push("SECRET", m.indices[1][0], m[1]);
  for (const m of text.matchAll(CHANGED)) for (const n of [1, 2]) { const v = m[n] ? trimmed(m[n], "") : ""; if (strong(v) || (n === 2 && /^\p{Nd}{3,12}$/u.test(v))) push("SECRET", m.indices[n][0], v); }
  for (const m of text.matchAll(PAIR)) { const v = trimmed(m[2], ""); if (v.length >= 3 && !HOLE.test(v) && (strong(v) || /^\p{L}+(?:-\p{L}+){2,}$/u.test(v) || (!STATE.test(v) && /^(?:[.,;)]|\s*$)/m.test(text.slice(m.indices[2][0] + v.length, m.indices[2][1] + 20))))) push("SECRET", m.indices[2][0], v); }
  for (const m of text.matchAll(BESIDE)) if (m[1] || (strong(m[2]) && !/^[\w$]+[(\[]/.test(m[2]) && !HOLE.test(m[2]))) { const v = trimmed(m[2], ""); if (v.length >= 4 && !TYPE.test(v) && !HOLE.test(v)) push("SECRET", m.indices[2][0], v); }
  for (const rule of [COMMAND, TOLD]) for (const m of text.matchAll(rule)) { const n = m.findIndex((g, i) => i && g), v = m[n]; if (!HOLE.test(v) && !/^(?:pass(?:word|wd)?|pwd|secret|\$.*|\w*:.*)$/i.test(v)) push("SECRET", m.indices[n][0], v); }
  for (const m of text.matchAll(BORN)) push("DOB", m.indices[1][0], DATE.exec(m[1])?.[0]);
  return { found: out, code };
}

DM.named = { named, kindOf };
})();
