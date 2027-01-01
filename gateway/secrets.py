"""Secrets and client-specific terms: treated like PII in routing (local only; redacted if ever shown to an external model).

Why: a prompt with source code, a contract or a config file can contain no personal name at all and still be
confidential (API keys, passwords, project and customer code names). This module adds:
  * find_secrets(text)  — API keys / tokens / private keys / credentials in URLs / "password: value" assignments / high-entropy strings
  * load_terms(client)  — a per-client term list from TERMS_DIR (_all.txt + <client>.txt, one term per line, '#' comments)
  * find_terms(text, terms)
Pattern-based: it finds known key formats and labelled secrets, NOT every secret. Measured in bench/secrets_terms_v1.txt.
All spans are computed on normalised text (see pii.detect).
"""
import math
import os
import re
from pathlib import Path

_PEM = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)", re.S)
_TOKENS = [re.compile(p) for p in (
    r"\bsk-ant-[A-Za-z0-9_\-]{20,}",
    r"\bsk-(?:ant-)?[A-Za-z0-9_\-]{4,200}(?:[ \t]+(?=[A-Za-z0-9_\-]*\d)[A-Za-z0-9_\-]{6,}){1,3}",   # key split by spaces
    r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{20,}",
    r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",
    r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    r"\bgithub_pat_[A-Za-z0-9_]{30,}",
    r"\bxox[abprs]-[A-Za-z0-9\-]{10,}",
    r"\bAIza[0-9A-Za-z_\-]{35}\b",
    r"\b[sr]k_(?:live|test)_[A-Za-z0-9]{16,}",
    r"\beyJ[A-Za-z0-9_\-]{8,}\.eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}",   # JWT
    r"(?i)\bbearer\s+[A-Za-z0-9._~+/=\-]{20,}",
    r"\bnpm_[A-Za-z0-9]{30,}",
    r"\bhf_[A-Za-z0-9]{30,}",                                                     # Hugging Face
    r"\bwhsec_[A-Za-z0-9+/=]{24,}",                                               # Stripe webhook
    r"\bSG\.[A-Za-z0-9_\-]{16,64}\.[A-Za-z0-9_\-]{20,}",                            # SendGrid
    r"\bGOCSPX-[A-Za-z0-9_\-]{20,}",                                              # Google OAuth client
    r"\bdop_v1_[a-f0-9]{40,}",                                                    # DigitalOcean
    r"\bshp(?:at|ca|pa|ss)_[A-Fa-f0-9]{32}\b",                                    # Shopify
    r"\bhooks\.slack\.com/services/[A-Za-z0-9_]{6,20}/[A-Za-z0-9_]{6,20}/[A-Za-z0-9_]{16,64}",
    r"\bglpat-[A-Za-z0-9_\-]{20,}",                                              # GitLab personal access token
    r"(?i)\bauthorization[\"']?\s*[:=]\s*[\"']?basic\s+(?=[A-Za-z0-9+/]*[0-9=+/])[A-Za-z0-9+/=]{8,}",   # HTTP Basic header: real base64 (has a digit, = + or /), not the word "authentication"
)]
_URL_CRED = re.compile(r"\b[a-z][a-z0-9+.\-]{0,30}://[^\s:/@]+:([^\s@/]+)@")          # scheme://user:PASSWORD@host
_LABEL = re.compile(
    r"(?i)(?:pass(?:word|wd)?|pwd|secret(?:[_\- ]?key)?|api[_\- ]?key|apikey|access[_\- ]?key|auth[_\- ]?token|token|"
    r"mot de passe|mdp|clé api|senha|contrase[ñn]a|passwort|الرمز السري|"
    r"كلمة (?:ال)?(?:مرور|سر|عبور)|(?:ال)?قن السري|(?:ال)?موت? د[وي] باس|الرقم السري|مفتاح|(?:ال)?باسورد|(?:ال)?بسورد)[\"'`]?\s*(?:is|est|هي|هو|:|=|=>|->|：)\s*[\"'`]?([^\s\"'`,;]{4,})")
_LABEL_FILLER = re.compile(   # "mot de passe du serveur est X", "the db password for prod is X": value must look like a secret (digit or symbol)
    r"(?i)(?:mot de passe|password|passwd|mdp|كلمة (?:ال)?(?:مرور|سر)|(?:ال)?باسورد)(?:\s+[\w'’\-]+){1,3}?(?:\s+(?:is|est|هو|هي)|\s*[:=])\s*[\"'`]?(?![a-z][a-z0-9+.\-]*://|/)"
    r"((?=[^\s\"'`,;]*(?:\d|[^\w\s]))[^\s\"'`,;]{6,})")
_WORD = (r"(?:mots? de passe|mot2passe|mdp|password|passwd|pwd|passcode|(?:wi-?fi )?pw|kelmet (?:e[ls]?[ -])?s[eiou]*rr?|"
         r"كلمة (?:ال)?(?:مرور|سر|عبور)|(?:ال)?قن السري|(?:ال)?باسوو?رد|(?:ال)?بسوو?رد|(?:ال)?موت? د[وي] باس)")
_NOT_A_KEY = (r"(?!(?:sha|md|base|iphone|ipad|windows|win|wpa|utf|oauth|galaxy|office|android|http|web|x|v|cve|pbkdf)-?[0-9]|[0-9]+(?:st|nd|rd|th|[eè]me|px|mm|cm|kg|mb|gb|chars?|characters?|days?|jours?|fois|times)(?![0-9a-zà-ÿء-ي_])|"
              r"\$\{|\$\w*_|[\w\-]+\.(?:pdf|docx?|xlsx?|csv|zip|txt|png|jpe?g|json|ya?ml|py|[jt]s|sh|html?|md|env|exe)(?![0-9a-zà-ÿء-ي_]))")
# Letters with a digit, or with a sign inside: what a password looks like when nothing but a space stands before it. An address is none.
_STRONG = _NOT_A_KEY + r"""(?![\w.+\-]+@[\w\-]+\.\w)((?=[^\s"'`,;،]{0,64}(?:[0-9]|[!@#$%&*+][0-9a-zà-ÿء-ي]))(?=[^\s"'`,;،]{0,64}[a-zà-ÿء-ي])[^\s"'`,;،()<>=/]{6,64}(?:[/=][^\s"'`,;،()<>]{1,64})?)"""
_VERB = r"(?:,?[ \t]+(?:maintenant|now|d[ée]sormais))?[ \t]+(?:c['’]est|is|est|هو|هي)(?:[ \t]+(?:still|now|currently|maintenant|toujours|encore))?"
_WHOSE = (r"(?:[ \t]+(?:متاع|بتاع\w{0,2}|ديال|حقت?|تبع|الخاصة? ب|لل?|du|de la|de l['’]|pour|for|of|to|mta3|ta3|dyal|bta3)[ \t]*[a-zà-ÿء-ي]{0,14}(?:[ \t]+[a-zà-ÿء-ي]{1,14}){0,2}|(?:[ \t]+[ء-ي]{1,14}){1,4}|"
          rf"(?:[ \t]+[a-zà-ÿء-ي]{{1,14}}){{1,3}}?(?={_VERB}))?")
_SAID = re.compile(rf"(?i)(?:(?<![0-9a-zà-ÿء-ي])(?:(?:{_WORD}(?:['’]s)?(?: (?:temporaire|provisoire|initial|actuel|par d[ée]faut))?{_WHOSE}(?:{_VERB})?|(?:login|user|identifiant|compte)[ \t:=]+\S{{2,40}}[ \t,/]+pass)[ \t]+|(?:(?<!se )passe|الباس)[ \t]*[:=][ \t]*)|"
                   r"(?<![0-9a-zà-ÿء-ي_/.\-])(?:admin|root)[ \t]*/[ \t]*(?=\S{0,64}[!@#$%&*+])|"                                                        # admin / P@ssw0rd!
                   r"(?<![0-9a-zà-ÿء-ي_])(?:reset|changed|set) it to[ \t]+(?=[^\s,;]{0,64}[!@#$%&*+])|"                                                   # I reset it to CU16!amal
                   r"(?<![0-9a-zà-ÿء-ي_])(?:pour (?:ouvrir|d[ée]verrouiller|se connecter|acc[ée]der)|to (?:open|unlock|log ?in|sign in))(?![0-9a-zà-ÿء-ي_])[^\n.]{0,40}?(?<![0-9a-zà-ÿء-ي_])(?:tapez|saisissez|entrez|type|enter)[ \t]+|"
                   r"افتح [^\n.]{2,30}? بـ? ?)" + _STRONG)
# A PIN, a card's three digits, the code of a door, a code sent by text message: hardly more than digits, so the word for it stands right beside
# them, or "is" does.
_IS = r"(?:[ \t]*[,،])?(?:[ \t]*(?:c['’]est|is|was|est(?: le)?|هو|هي|[:=])){0,2}[ \t]*"
# a code that everybody may know
_PUBLIC = r"(?!(?:postale?|post|zip|area|country|pays|product|produit|item|article|order|commande|error|erreur|source|client|customer|fournisseur|promo|discount|coupon|tax|naf|ape|swift|bic|branch|banque|agence|guichet)(?![0-9a-zà-ÿء-ي]))"
_LONGER = rf"(?:(?:[ \t]+{_PUBLIC}[a-zà-ÿء-ي]{{1,14}}){{1,5}}?(?=,?[ \t]+(?:c['’]est|is|est|هو|هي)[ \t]))?"
_THING = (r"(?:(?:carte(?: bleue| bancaire| visa)?|cb|card|sim|t[ée]l[ée]phone|phone|porte|portail|immeuble|r[ée]sidence|coffre(?:-fort)?|alarme?|safe|door|gate|garage|cadenas|digicode|locker|building)|"
          r"(?:ال)?(?:بطاق[ةه]|بطاقت\w{1,2}|(?:لا)?كار[طت][ةه]?|فيز[اةه]|صراف[ةه]?|هاتف|جوال|تلفون|باب|بواب[ةه]|مبنى|عمار[ةه]|بناي[ةه]|خزن[ةه]|خزين[ةه]|إنذار|انذار|شريح[ةه]|قفل)(?: ال[a-zà-ÿء-ي]{3,12})?)")
_OBJECT = (rf"(?:[ \t]+(?:(?:de|du|of|to|for|pour|متاع|بتاع\w{{0,2}}|ديال|مال|حق|تبع|mta3|ta3|dyal|إلى|الى|ل|الخاص ب)[ \t]*)?(?:(?:la|le|l['’]|ma|mon|sa|the|my|el)[ \t]*)?ل?ل?{_THING})")
_OF = rf"{_OBJECT}?(?:[ \t]+(?:number|(?:ال)?خاص(?:ة)? بك|ال?خاص بي|بتاعي|ديالي|متاعي|حقي|أم?ي))?"
_NO_AMOUNT = (r"(?![\w%]|[.,][0-9]|[/\-][0-9][0-9]?[/\-]| ?(?:DT|TND|MAD|DZD|EUR|USD|dinars?|euros?|€|\$|%|دينار|درهم|ريال|جنيه|lines?|lignes?|times|fois|bytes|characters?|caract[èe]res?|digits|chiffres|days|jours)(?![0-9a-zà-ÿء-ي]))")
_SENT = r"(?:s[ée]curit[ée]|confirmation|v[ée]rification|activation|d[ée]blocage|acc[èe]s)"
_PIN_WORD = (rf"(?:pin(?: code| number)?|puk|بين كود|code (?:pin|puk|secret|confidentiel|(?:de |d['’])?{_SENT})|passcode|digicode|otp|(?:verification|confirmation|security|secret|unlock|activation|access|whatsapp) code|"
             r"(?:ال)?(?:رقم|رمز|كود|قن) (?:ال)?(?:سري|تحقق|تأكيد|تاكيد|تفعيل|أمان|امان|دخول|مرور|فتح))")
# 4471, 604 118, 44-10-27, 2-7-0-4, 27A45, A1974; no 24V and no 12h30
_KEYS = r"([0-9]{3,4}(?: [0-9]{3,4}){1,2}|[0-9]{4,10}|[0-9][0-9]?(?:-[0-9][0-9]?){2,5}|(?![0-9]+[VW](?![0-9a-zà-ÿء-ي_])|[0-9][0-9]H[0-9][0-9])(?=\w{4})(?:[0-9]{2,5}[A-Z][0-9]{0,3}|[A-Z][0-9]{3,6}))"
_PIN = re.compile(rf"(?i)(?<![0-9a-zà-ÿء-ي])(?:{_PIN_WORD}{_OF}|(?:code|combination|(?:ال)?(?:رمز|كود|شفرة)){_OBJECT}|{_THING} (?:code|combination)|"
                  rf"(?:your|votre|ton|my|mon) (?:{_PUBLIC}[a-zà-ÿء-ي]+ )?code(?! {_PUBLIC.replace('(?!', '(?:', 1)})|(?:وصلني|وصلك|جاني|أرسلوا لي) (?:ال)?(?:رمز|كود)(?: من [ء-ي]{{1,14}})?|"   # Votre code est : 552817
                  rf"{_WORD}[^\n]{{1,60}}?[,،;/\-][ \t]*(?:الرمز|الكود|code|pin)){_LONGER}{_IS}{_KEYS}{_NO_AMOUNT}")                                    # mot de passe tournesol, code 4471
_CVV = re.compile(rf"(?i)(?<![0-9a-zà-ÿء-ي])(?:cv[vcn]2?|cryptogramme(?: visuel)?|(?:security|card verification) (?:code|number|value)|رمز (?:ال)?(?:أمان|امان)|رقم (?:ال)?(?:أمان|امان)){_OF}{_LONGER}{_IS}([0-9]{{3,4}}){_NO_AMOUNT}")
# "552817 is your WhatsApp code"
_SMS = re.compile(rf"(?i)(?<![\w.,/\-])(?:[A-Z]-)?([0-9]{{4,8}}|[0-9]{{3}} [0-9]{{3}}) (?:(?:is|est|هو) (?:your|votre|ton|my|mon|(?=رمز|كود))[ \t]?(?:{_PUBLIC}[a-zà-ÿء-ي]+ ){{0,3}}?(?:code|otp|رمز|كود)(?![0-9a-zà-ÿء-ي])(?! {_PUBLIC.replace('(?!', '(?:', 1)})|to (?:log|sign) in(?![0-9a-zà-ÿء-ي_]))")
_FLAG = re.compile(r"(?<=\s)(?:-p(?=[^\s]*(?:\d|[^\w\s]))([^\s]{6,})|--(?:password|passwd|pwd|token|api-key|secret)[= ]\s*[\"']?([^\s\"']{4,}))")  # mysql -pSECRET, --password X
_PLACEHOLDER = re.compile(r"(?i)^(?:<.*>|\[.*\]|\{.*\}|\$\{.*|\*+|x+|\.+|your[_\-].*|example.*|changeme|null|none|true|false|string|password|"
    r"incorrect|wrong|required|invalid|missing|empty|expired|stored|hashed|encrypted|optional|hidden|secure|weak|strong|"
    r"case-sensitive|too|not|the|your|my|a|an|at|least|between|مطلوبة|خاطئة|incorrecte|requis|invalide|expiré)$")
_ENTROPY_CAND = re.compile(r"(?<![A-Za-z0-9+/_\-])[A-Za-z0-9+/_\-]{32,}(?![A-Za-z0-9+/_\-])")


def _entropy(s: str) -> float:
    return -sum(s.count(c) / len(s) * math.log2(s.count(c) / len(s)) for c in set(s))


def find_codes(text: str) -> list[tuple[int, int]]:
    """PINs, the three digits of a card, codes of doors and codes sent by text message."""
    return [m.span(1) for rx in (_PIN, _CVV, _SMS) for m in rx.finditer(text)]


def find_secrets(text: str) -> list[tuple[str, int, int]]:
    spans: list[tuple[int, int]] = []
    for m in _PEM.finditer(text):
        spans.append(m.span())
    for rx in _TOKENS:
        spans += [m.span() for m in rx.finditer(text)]
    spans += [m.span(1) for m in _URL_CRED.finditer(text)]
    for m in _LABEL.finditer(text):
        if not _PLACEHOLDER.match(m.group(1)):
            spans.append(m.span(1))
    for m in _LABEL_FILLER.finditer(text):
        if not _PLACEHOLDER.match(m.group(1)):
            spans.append(m.span(1))
    spans += [m.span(1) for m in _SAID.finditer(text) if not _PLACEHOLDER.match(m.group(1))]
    spans += find_codes(text)
    for m in _FLAG.finditer(text):
        g = 1 if m.group(1) else 2
        spans.append(m.span(g))
    for m in _ENTROPY_CAND.finditer(text):
        v = m.group()
        # mixed letters+digits, high entropy; plain hex hashes/UUIDs and long words are not flagged
        if (re.search(r"[A-Za-z]", v) and re.search(r"\d", v) and not re.fullmatch(r"[0-9a-fA-F\-]+", v)
                and _entropy(v) >= 4.2):
            spans.append(m.span())
    return [("SECRET", s, e) for s, e in sorted(set(spans))]


_CACHE: dict[str, tuple[float, list[str]]] = {}


def _read_terms(path: Path) -> list[str]:
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return []
    hit = _CACHE.get(str(path))
    if hit and hit[0] == mtime:
        return hit[1]
    terms = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.lstrip().startswith("#")]
    _CACHE[str(path)] = (mtime, terms)
    return terms


def load_terms(client: str) -> list[str]:
    """Terms for this client: TERMS_DIR/_all.txt + TERMS_DIR/<client>.txt. Re-read when the file changes."""
    d = os.getenv("TERMS_DIR")
    if not d:
        return []
    safe = re.sub(r"[^A-Za-z0-9_.\-]", "_", client or "")
    return _read_terms(Path(d) / "_all.txt") + (_read_terms(Path(d) / f"{safe}.txt") if safe else [])


def find_terms(text: str, terms: list[str]) -> list[tuple[str, int, int]]:
    """Case-insensitive; Latin terms need word boundaries ('Falcon' is not found inside 'falconry')."""
    out = []
    folded = [c.casefold() for c in text]   # "ß" becomes "ss", as in "GROSSMANN": where each letter comes from is kept
    low, at = "".join(folded), [i for i, f in enumerate(folded) for _ in f]
    for term in terms:
        t = term.casefold()
        if not t:
            continue
        pat = re.escape(t)
        if re.match(r"\w", t[0]) and t[0].isascii():
            pat = r"(?<![A-Za-z0-9_])" + pat
        if t[-1].isascii() and re.match(r"\w", t[-1]):
            pat += r"(?![A-Za-z0-9_])"
        out += [("TERM", at[m.start()], at[m.end() - 1] + 1) for m in re.finditer(pat, low)]
    return out
