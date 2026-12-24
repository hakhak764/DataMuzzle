"""Tables (CSV, TSV, Markdown): the label of a value stands at the top of its column, not next to it.

The detector needs a label to recognise a password, a passport or a Moroccan CIN, and reads it beside the value. In
"user,password" it sees none, so this module masks whole columns whose title says what they hold.

Those with tabs or semicolons, and Markdown and psql tables, are found anywhere. Titles separated by commas or bare "|"
count in the first five lines only, because further down they are more often prose or code; with commas, a line such as
"login,password" (no space after the comma) counts anywhere.

Rule for every doubt here: when a title says "password", "CIN" or "passport", mask. The checks that keep ordinary text
readable apply to the other titles, and to lines that look like code or a sentence.
"""
import re
import unicodedata
from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import zip_longest
from typing import NamedTuple

Span = tuple[str, int, int]
FIRST_LINES = 5

# Arabic letters that people type in more than one way, and marks that change nothing.
_FOLD = str.maketrans("أإآٱىة", "اااايه", "ـ" + "".join(map(chr, range(0x064B, 0x0653))))

_TITLES = {   # the first match wins; titles go through _plain() first
    "SECRET": r"[a-z]{0,12}pass ?words?(?: ?hash)?|passwd|pwd|^pw$|^passe$|m d p|^pass$|"
              r"(?:user|ssh|db|sql|smtp|ftp|wi ?fi|admin|root|mail|api|login|app) ?pass|credentials?|recovery (?:codes?|keys?)|"
              r"psw|p w|(?:root|user|admin|login|db) ?pw|(?:access|alarm|door|gate|activation) codes?|code (?:d )?(?:alarme?|acc[èe]s|activation|porte)|"
              r"licen[sc]e keys?|"
              r"pass ?(?:code|phrase)s?|mots?(?: de)? ?passe|mot ?de ?passe|"
              r"mdps?|secrets?(?: ?key)?|(?:api|access|private|security) ?keys?|(?:access|auth|api) ?tokens?|token|totp|otp(?: ?auth)?|"
              r"pin(?: code)?|code (?:pin|secret|confidentiel|wi ?fi)|cl[ée]s? (?:api|secr[èe]tes?|d acc[èe]s|wi ?fi|wpa ?\d?)|r[ée]ponse secr[èe]te|"
              r"security (?:code|answer)|كلم(?:ة|ات) (?:ال)?(?:مرور|سر|عبور)|(?:ال)?(?:رقم|رمز) (?:السري|المرور|الدخول|العبور)|(?:ال)?باس ?وورد|"
              r"(?:ال)?باسورد|contrase[ñn]a|senha|passwort|kennwort|[şs]ifre|wachtwoord|пароль|密码|密碼|パスワード",
    "CARD": r"(?:card|cc) ?(?:number|no|n)|credit ?card|(?:num[ée]ro|n) (?:de |de la )?(?:carte|cb)|carte (?:bancaire|de cr[ée]dit|bleue)|^cb$|cvv2?|cvc|"
            r"رقم البطاقة البنكية",
    "ACCOUNT": r"iban|r ?i ?b|c ?c ?p|acc(?:oun)?t ?(?:number|no|n)|bank ?account|(?:num[ée]ro|n) (?:de |du )?compte|compte (?:bancaire|postal|ccp)|coordonn[ée]es bancaires|"
               r"رقم (?:ال)?حساب|(?:ال)?حساب (?:ال)?(?:بنكي|بريدي|جاري)|(?:ال)?آيبان",
    "SOCIALID": r"(?:n |num |matricule |numero )?(?:cnss|cnrps|cnas|casnos|cnops|cimr|urssaf|nssf|gosi)(?: n| number| no)?|n ?s ?s|n s s|social (?:security|insurance)(?: (?:number|no|n))?|insurance (?:number|no)|"
                r"s[ée]curit[ée] sociale|n s[ée]cu|(?:n|num[ée]ro) (?:d )?(?:affili[ée]?|affiliation|assur[ée](?: social)?|immatriculation)|"
                r"رقم (?:ال)?ضمان|(?:رقم )?(?:ال)?ضمان (?:ال)?اجتماعي|(?:رقم|عدد) (?:ال)?(?:تأمين|تأمينات|انخراط|اشتراك|مشترك|منخرط|مؤمن|تقاعد)(?: (?:ال)?اجتماعي(?:ة)?)?|الرقم التأميني|"
                r"رقم (?:الصندوق|cnss)",
    "LONGID": r"^(?:n )?(?:ice|nis)$",   # a company number of 15 digits in Morocco and Algeria; also frozen water and a currency
    "COMPANYID": r"siren|siret|r ?c ?s|^r ?c$|n r ?c|rne|article d imposition|identifiant unique|registre (?:de |du )?commerce|commercial regist(?:er|ry|ration)(?: (?:number|no|n))?|"
                 r"(?:trade|business|commercial) licen[cs]e(?: (?:number|no|n))?|company (?:number|no|registration)|(?:رقم )?(?:ال)?سجل (?:ال)?تجاري|السجل الوطني للمؤسسات|"
                 r"الرقم (?:الموحد|الإحصائي)|رقم (?:ال)?(?:منشأة|رخصة|شركة)|(?:ال)?رخصة (?:ال)?تجارية",
    "PASSPORT": r"pass ?ports?(?: ?(?:number|no|num))?|(?:num ?)?passeports?|pasaporte|(?:رقم )?(?:ال)?جواز(?: السفر| سفر)?",
    "NATID": r"(?:n|num)?c ?i ?ns?|c ?n ?i|cnie|ب ?ت ?و|nin|nir|ssn|qid|cpr|iqama|civil id|emirates id|national ?(?:id|number)|"
             r"id ?(?:card )?(?:number|no)|dni|curp|cpf|identity (?:number|card)|"
             r"carte (?:nationale|d identit[ée]|de s[ée]jour)|(?:pi[èe]ces?|num[ée]ro) d identit[ée]|(?:num[ée]ro|n) (?:de )?pi[èe]ce|"
             r"(?:رقم )?(?:ال)?هوية(?: الوطنية)?|الرقم (?:الوطني|القومي|المدني|الشخصي)|(?:رقم )?بطاقة (?:ال)?تعريف(?: الوطنية)?|"
             r"رقم (?:البطاقة|الإقامة)|(?:n|num[ée]ro) (?:de |du )?permis|(?:driving|driver s) licen[sc]e|licen[sc]e (?:number|no)",
    "TAXID": r"matricule fiscale?|identifiant fiscal|tax (?:id|number|no|card)|(?:n|num[ée]ro) (?:de )?tva|tva intra\w*|vat (?:number|no|id)|"
             r"^(?:n )?(?:mf|i ?f)$|n ?i ?f|trn|^tin$|رقم (?:ال)?تسجيل (?:ال)?ضريبي|(?:ال)?(?:معرف|رقم|تعريف) (?:ال)?(?:جبائي|ضريبي)|(?:رقم )?(?:ال)?بطاقة (?:ال)?ضريبية|رقم (?:الضريبة|(?:حساب )?القيمة المضافة)",
    "STAFFID": r"matricules?(?: interne)?|^mle$|^matr?$|(?:employee|staff|personnel|payroll|badge|student) ?(?:id|number|no|n|code)|"
               r"(?:n|num[ée]ro|code) (?:de |du |d )?(?:salari[ée]|employ[ée]|agent|badge|[ée]tudiant|inscription)|identifiant (?:interne|salari[ée]|agent)|"
               r"الرقم (?:الوظيفي|الجامعي|الدراسي|الامتحاني|الإداري|الذاتي|الآلي)|رقم (?:ال)?(?:موظف|أجير|عامل|عون|طالب|طالبة|تلميذ|قيد|تسجيل|جلوس)|المعرف (?:الداخلي|الوحيد)",
    "EMAIL": r"e ?mails?|courriels?|(?:ال)?بريد(?: الإلكتروني| الالكتروني)?",
    "PHONE": r"(?:tele)?phones?|t[ée]l(?:[ée]phones?)?|mobiles?|^portable$|gsm|^cell$|cell (?:number|no)|whats ?app|fax|contact (?:number|no)|"
             r"(?:رقم )?(?:ال)?(?:هاتف|جوال|محمول)|موبايل",
    "DOB": r"birth ?da(?:y|te)|date of birth|dob|date (?:et lieu )?(?:de )?naissance|^naissance$|n[ée] ?e? le|تاريخ (?:(?:و ?)?(?:ال)?مكان )?(?:الميلاد|الولادة|الازدياد)|المولودة? في",
    "PER": r"(?:full|first|last|family|middle|customer|client|patient|employee|student|contact|user) ?name|surname|pr[ée]noms?|"
           r"nom (?:complet|de famille|de naissance|de jeune fille|d usage|marital|et pr[ée]nom|(?:du |de la |de l )?(?:client|patient|employ|contact)\w*)|"
           r"الاسم(?: الكامل| و ?اللقب)?|اللقب|اسم (?:العميل|الحريف|المريض|الموظف|الزبون|الطالب|التلميذ|المستفيد)",
    "LOC": r"(?<!ip )(?<!mac )(?<!web )address|adresse(?! ip| mac| web)|(?:ال)?عنوان",
}
_TITLES = {kind: re.compile(rf"(?<!\w)(?:{rx.translate(_FOLD)})(?!\w)") for kind, rx in _TITLES.items()}
# Persons in one table, products in another: these count only next to another personal column, or when the detector
# recognises names in the column.
_MAYBE_NAME = re.compile((r"(?<!\w)(?:names?|noms?|clients?|customers?|patients?|employees?|employ[ée]e?s?|contacts?|agents?|holders?|"
                          r"titulaires?|beneficiar(?:y|ies)|b[ée]n[ée]ficiaires?|recipients?|destinataires?|salari[ée]e?s?|"
                          r"اسم|العميل|الحريف|المريض|الموظف|الزبون|الطالب|التلميذ|المستفيد)(?!\w)").translate(_FOLD))
_NOT_A_PERSON = re.compile(r"(?<!\w)(?:product|item|article|file|folder|host|server|domain|device|app|service|project|table|column|field|"
                           r"event|class|package|function|model|city|country|region|produit|fichier|dossier|serveur|projet|ville|pays)s? "
                           r"names?(?!\w)|(?<!\w)noms? (?:du |de la |de l |de |d )?(?:produit|article|fichier|dossier|serveur|domaine|projet|"
                           r"service|ville|pays|table)s?(?!\w)")
# "Token count" and "email open rate" are figures about a column, not the column itself.
_FIGURES = re.compile(r"(?:number of|nombre de|nb|count of) .*s|total .*|.* (?:counts?|rates?|length|cost|price)|"
                      r"(?!.*(?:pass|pin|cin|secret|key|cl[ée])).* (?:sessions?|limits?|usage|totals?)")
_NO_VALUE = {"n a", "na", "null", "none", "nan", "true", "false", "yes", "no", "oui", "non", "نعم", "لا"}
# A log line, JSON, code or a sentence, not a line of titles: a time, a date, a long number (a year is fine), "key: value",
# = { } [, a comment, a call, or an opened bracket that is not closed in the same cell.
_NOT_TITLES = re.compile(r"\d{4}-\d\d-\d\d|(?<!\d)(?!(?:19|20)\d\d(?!\d))\d{3}|:[ ]*\w|[\"']\s*:|[={}\[]|//|/\*|\*/|"
                         r"\w\([)\"']|\([^)]*\Z")
_LOG_LINE = re.compile(r"[ \t]*+\[?\d{4}-\d\d-\d\d[ T]\d\d:\d\d")
_CODE_LINE = {"\t": re.compile(r"[ \t]*+#[ \t]*+(?:define|undef|include)\b"),
              ",": re.compile(r"[ \t]*+(?:#[ \t]*+(?:define|undef|include)\b|#+ |[-*•+] |\d+[.)] |//|/\*|(?:from|import)[ \t])")}   # "# Passwords, keys" is a heading
_CODE = re.compile(r"[;<>()\[\]={}]|(?:return|case|const|let|var|def|int|char|struct|if|elif|while|for|assert|print)\b.*(?:[:*&]|\.\w)|//|/\*")   # in the title itself
_STATEMENT = re.compile(r";[ \t]*+(?://.*|/\*.*)?\Z|\w\([^)]*+\Z|\w{2,}\(\)|\w{2,}\.\w{2,}\(|=.*=|[{}]|\A[ \t]*+(?:case\b.*:|return\b|\*[ \t/])")
_CALL = re.compile(r"\w\([^)]*+(?:,|\Z)|[={}]|;\Z|^[ \t]*+(?:def|return|if|for|while|class)\b")
# Titles that leave no doubt: these kinds, with or without words such as "number" or "client" beside them.
_SURE_KINDS = ("SECRET", "PASSPORT", "NATID", "CARD", "ACCOUNT", "SOCIALID", "LONGID", "COMPANYID", "TAXID", "STAFFID")
_OFFICE = {"TAXID", "SOCIALID", "COMPANYID", "STAFFID", "ACCOUNT", "RIB", "LONGID"}
_LEAST_DIGITS = {"LONGID": 14, "COMPANYID": 4, "STAFFID": 1}   # their titles have other meanings: "ICE", "RC", "badge"
_SURE = "|".join(_TITLES[kind].pattern for kind in _SURE_KINDS)
_SMALL = (r"(?:lists?|listes?|my|mes|mon|n|no|nr|nums?|num[ée]ros?|numbers?|رقم|user|login|client|customer|the|le|la|les|l|de|du|des|d|of|your|votre|ou|or|et|and|/|hash|value|"
          r"new|old|nouveau|ancien|\d+)")
_CERTAIN = re.compile(rf"(?:{_SMALL} ){{0,4}}(?:{_SURE})(?: (?:{_SMALL}|{_SURE})){{0,5}}")
_EVENT = re.compile(r"oubli|perdu|vol[ée]|forg[eo]t|lost|stolen|reset|r[ée]init|chang|expir|bloqu|locked|probl|demande|request|renouvel|renew|"
                    r"نسي|ضياع|ضاع|تجديد|تغيير")
# What stands beside a label and is no value: "password | string" in the manual of a program, or the other titles of a table.
_TYPES = re.compile(r"(?i)(?:string|str|(?:var)?char(?:\(\d+\))?|character varying(?:\(\d+\))?|int|integer|bool|boolean|object|uuid|undefined)[,;]?")
_NOT_BESIDE = re.compile(r"(?i)(?:null|none|text|number|required|optional|requis|obligatoire|facultatif|descriptions?|valu?es?|valeurs?|types?|names?|noms?|notes?|login|"
                         r"user|username|utilisateurs?|url|sites?|web ?site|statut|status|roles?|plan|services?|applications?|villes?|city|folder|title|"
                         r"comments?|commentaires?|remarques?|observations?|id|ref|r[ée]f[ée]rences?|dates?|heure|time|montant|amount|total|prix|price|"
                         r"quota|classe?|niveau|level|groupe?|section|age|sexe|gender|pays|country|agence|gouvernorat|d[ée]partement|department|"
                         r"المدينة|القسم|التاريخ|ملاحظات|المبلغ|الخدمة|المستخدم)")
_ANY = re.compile("|".join(re.sub(r"\(\?<?!(?!\\w)[^)]*\)|[$^]", "", rx.pattern) for rx in (*_TITLES.values(), _MAYBE_NAME)))
_LABEL = re.compile(r"(?m)^[ \t>*\-•]*+([^\W\d_][^\r\n:=\"|;,{}()\[\]<>]{1,60}?)(?:[ \t]*[:：]|[ \t]++-)[ \t]++([^\r\n]{1,60}?)[ \t]*+\r?$")
_JSON_LABEL = re.compile(r'"([^"\r\n]{2,60})"\s*+:\s*+"([^"\r\n]{1,100})"')
# The line under the titles in Markdown, org-mode, psql and MySQL.
_SEPARATOR = re.compile(r"[ \t>]*+[|+]?+(?:[ \t]*+:?[\-=]++:?[ \t]*+[|+])++(?:[ \t]*+:?[\-=]++:?)?+[ \t]*+")
_LINE = re.compile(r"[^\r\n]+")
_SAME = str.maketrans("┃┆║،؛；，｜", "│││,;;,|")   # read as the separator they stand for
MAX_WORK = 3_000_000   # columns times lines of titles: above this the text is refused, not checked for minutes


class Row(NamedTuple):
    start: int
    cells: list[tuple[int, int]]   # where the content of each cell starts and ends
    after_blank: bool              # there is an empty line before it
    end: int


@dataclass
class Table:
    kinds: list[str | None]
    widths: set[int]               # how many cells its lines of titles have; more than one when there was a doubt
    ruled: bool                    # it has a line under its titles, as in Markdown
    sure: int                      # see _sure
    loose: bool = False            # a space after every comma
    rows: list[Row] = field(default_factory=list)


def _plain(title: str) -> str:
    """ "N° CIN", "phoneNumber" and "الهاتـف" as plain lower-case words."""
    title = unicodedata.normalize("NFKC", title).translate(_FOLD)
    title = re.sub(r"(?<=[^\W\d_A-Z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[^\W\d_])(?=\d)", " ", title)
    return re.sub(r"[\W_]+", " ", title).strip().lower()


def _bare(title: str) -> str:
    """Without what stands in brackets: "Password (change it at the first login)", "Tél [bureau". "[password]" and "[password](link)" stay."""
    title = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", re.sub(r"<[^<>]*>", " ", title).strip("*_`~ "))
    return re.sub(r"\([^)]*\)?|\[[^\]]*\]?|\{[^}]*\}*", " ", title) if title[:1] not in "([" else title.strip("()[]")


def _kind(title: str) -> str | None:
    """The type of the values under a title. "?": perhaps names."""
    if _FIGURES.fullmatch(title):
        return None
    kind = next((k for k, rx in _TITLES.items() if rx.search(title)), None)
    return kind or ("?" if _MAYBE_NAME.search(title) and not _NOT_A_PERSON.search(title) else None)


def _score(kinds: list[str | None]) -> int:
    return sum(2 - (k == "?") for k in kinds if k)


def _rows(text: str, start: int, delimiter: str, quotes: bool = True):
    """quotes: a quoted cell may hold the delimiter and line ends, as in a CSV."""
    d = re.escape(delimiter)
    plain_cell = re.compile(rf"()([^{d}\r\n]*)")
    cell = re.compile(rf' *"((?:[^"]|"")*+)" *(?=[{d}\r\n]|\Z)|([^{d}\r\n]*)') if quotes else plain_cell
    line_ends = re.compile(r"(?:\r\n|\r|\n)*")
    begin, cells, after_blank, i = start, [], False, start
    while True:
        m = cell.match(text, i)
        a, b = m.span(1) if quotes and m.group(1) is not None else m.span(2)
        while a < b and text[a].isspace():
            a += 1
        while a < b and text[b - 1].isspace():
            b -= 1
        if not quotes and b - a > 1 and text[a] == '"' == text[b - 1]:
            a, b = a + 1, b - 1
        cells.append((a, b))
        i = m.end()
        if i < len(text) and text[i] == delimiter:
            i += 1
            continue
        yield Row(begin, cells, after_blank, i)
        gap = line_ends.match(text, i)
        if gap.end() >= len(text):
            return
        begin, cells, after_blank, i = gap.end(), [], gap.group() not in ("\n", "\r", "\r\n"), gap.end()


def table_spans(text: str, profile: str, found: list[Span]) -> list[Span]:
    """The cells of every column whose title names personal data or a secret. found: what the detector recognised."""
    text = text.translate(_SAME)   # one character for one: the positions stay
    start, first, marked = int(text.startswith("\ufeff")), set(), set()
    lines = 0
    for line in _LINE.finditer(text, start):
        if (lines := lines + 1) <= FIRST_LINES:
            first.add(line.start())
        if _ANY.search(_plain(line.group())):
            marked.add(line.start())
    if not marked:
        return []
    names = sorted(s for kind, s, _ in found if kind == "PER")
    spans = _one_column(text[:start] and " " + text[start:] or text) + (_labels(text) if profile != "dev" else [])
    for delimiter in "\t;│|,":
        if delimiter not in text:
            continue
        rows = list(_rows(text, start, delimiter))
        readings = [rows]
        if any(_LINE.match(text, row.start).end() < row.end for row in rows if row.end > row.start):
            # A quoted cell over several lines, or a stray quotation mark that swallowed some rows? Mask for both.
            readings.append(list(_rows(text, start, delimiter, quotes=False)))
        for rows in readings:
            tables, pairs = _tables(text, rows, delimiter, first, marked)
            spans += pairs
            for table in tables:
                spans += _columns(text, table, profile, names)
    return [("COMPANYID" if kind == "LONGID" else kind, a, b) for kind, a, b in spans]


def _is_short(value: str, words: int) -> bool:
    """A value and not a sentence: a word or two, or a number in groups such as BK 44 55 66."""
    return len(value.split()) <= words or (len(value) <= 40 and 2 * sum(map(str.isdigit, value)) >= len(value) - value.count(" "))


def _labels(text: str) -> list[Span]:
    """ "Mot de passe wifi : tournesol" and "num_cin": "BK445566", when the detector does not know the label."""
    spans = []
    for pattern in (_LABEL, _JSON_LABEL):
        for m in pattern.finditer(text):
            label, value = m.groups()
            if _ANY.search(_plain(label)) and _sure_cell(label) and _is_short(value, 2) and not (
                    _TYPES.fullmatch(value) or _like_a_title(value) or _CODE.search(value)):
                kind = _kind(_plain(_bare(label)))
                # "token: x" is known to the detector, and more often than not a line of code
                if _is_value(kind, value) and (pattern is _JSON_LABEL or " " in label.strip() or kind != "SECRET"):
                    spans.append((kind, *m.span(2)))
    return spans


def _one_column(text: str) -> list[Span]:
    """A list with a title: "password" among the first lines, then one word on every line."""
    spans: list[Span] = []
    kind, rows = None, 0
    for n, line in enumerate(_LINE.finditer(text)):
        a, b = _trim(text, *re.compile(r"[ \t]*+(?:(?:[-*•+]|\d+[.)])[ \t])?+(.*)", re.S).match(text, *line.span()).span(1))
        if a == b:
            continue
        words = text[a:min(b, a + 300)].split()
        if kind is None or not rows:
            plain = _plain(_bare(text[a:min(b, a + 200)]))
            certain = not re.search(r"[,;|│\t]", text[a:b].rstrip(' ;,|│\t"')) and (
                text[a] != "#" or re.match(r"[^\r\n]*[\r\n]+[ \t]*(?:[-*•+]|\d+[.)])[ \t]", text[a:a + 400]) is not None) and _CERTAIN.fullmatch(plain) is not None
            if kind and len(words) == 1 and not certain and not _NOT_BESIDE.fullmatch(text[a:b]) and not _kind(plain):
                rows = 1
            else:
                kind = _kind(plain) if certain and n < FIRST_LINES else None
                if n >= FIRST_LINES:
                    return spans
                continue
        if len(words) > 6:   # a text
            return spans
        if len(words) <= 3 and _is_value(kind, text[a:b]):
            spans.append((kind, a, b))
    return spans


def _trim(text: str, a: int, b: int) -> tuple[int, int]:
    while a < b and text[a].isspace():
        a += 1
    while a < b and text[b - 1].isspace():
        b -= 1
    return a, b


def _tables(text: str, rows: list[Row], delimiter: str, first: set[int], marked: set[int]) -> tuple[list[Table], list[Span]]:
    tables: list[Table] = []
    pairs: list[Span] = []
    table, missed, work = None, 0, 0
    under: set[int] = set()   # widths of the lines that look like titles since the last empty line
    empty, lines_before = False, 0   # an empty row (";;;") counts as an empty line; how many "|---|" are right above
    for n, row in enumerate(rows):
        if delimiter == "|" and text.startswith("||", row.start):   # Jira: ||login||password||
            row = rows[n] = row._replace(cells=[row.cells[0], *(c for c in row.cells[1:-1] if c[0] < c[1]), row.cells[-1]])
        width, filled = len(row.cells), [(a, b) for a, b in row.cells if a < b]
        if delimiter == "|" and _SEPARATOR.fullmatch(text, row.start, row.end):
            lines_before += 1
            continue
        if not filled:
            empty = True
            continue
        above, lines_before = lines_before, 0
        after_blank, empty = row.after_blank or empty, False
        under = set() if after_blank else under
        # "a,b" is a line of a CSV; "a, b" can be a sentence, and "| a | 4,5 |" or "a<tab>4,5" is a row of another table
        loose = other = False
        if delimiter == "," and width > 1:
            line = re.sub(r'"[^"]*"', "", text[row.start:row.end])
            others, commas = max(line.count("\t"), line.count(";")), max(1, line.count(","))
            other = line.lstrip(" >")[:1] in ("|", "│") or others > commas
            loose = other or others == commas or any(a < b and text[a - 1] == " " for a, b in row.cells[1:])
        other = other or (delimiter != "|" and text[row.start:row.start + 20].lstrip(" >")[:1] == "|")
        after = rows[n + 1] if n + 1 < len(rows) else None
        ruled = delimiter == "|" and width > 1 and after is not None and _SEPARATOR.fullmatch(text, after.start, after.end) is not None
        in_first = row.start in first
        kinds, sure = None, 0
        if width > 1 and not other and (row.start in marked or _LINE.match(text, row.start).end() < row.end):
            kinds, sure = _titles(text, rows, n, delimiter, width in under, ruled, in_first)
            framed = ruled or above or in_first or (table is not None and table.ruled)
            if (delimiter == "|" and not framed and sure < 2) or (delimiter == "," and not in_first and (loose or not sure)):
                kinds, sure = None, 0
            if not loose:
                pairs += _pair(text, row, delimiter, header=bool(sure) and width not in under)
        words = not any(c.isdigit() for a, b in filled for c in text[a:min(b, a + 200)])
        under_before = set(under)
        if words and len(filled) > 1:
            under.add(width)

        # Certainly a new table, sensitive or not: a Markdown title line after an empty line, or the top of a new frame
        if ruled and (table is None or above > 1 or (table.ruled and after_blank)):
            table, missed = Table(kinds or [None] * width, {width}, True, sure), 0
            tables.append(table)
            continue
        if table and (after_blank or missed or width == 1 or table.ruled):
            # An empty line does not end a table: some files have one after every row. Many rows that do not fit do.
            fits = width > 1 and any(abs(width - w) <= 1 for w in table.widths) and (not loose or table.loose)
            missed = 0 if fits else missed + 1
            table = None if missed > 10 else table
        if table and kinds and not (
                sure and (after_blank or words or in_first or sure > table.sure) or
                after_blank and words or in_first and _score(kinds) > _score(table.kinds)):
            kinds = None   # "email" or "passport" in a cell of an ordinary row
        if kinds and sure and not ruled:
            in_frame = table is not None and table.ruled and not after_blank
            if _is_data(text, rows, n, delimiter, in_frame or width in under_before, in_frame, in_first):
                kinds = None
        if table and not (kinds and sure and after_blank and all(kinds)):
            # Some programs leave out the empty cells at the end of a row, so one cell can be a row too.
            a, b = row.cells[0]
            if width > 1 or (table.kinds[0] in _SURE_KINDS and b - a <= 60 and (
                    not re.search(r"\s", text[a:b]) or (table.sure == 2 and missed <= 1 and delimiter in "\t;"))):
                table.rows.append(row)
        if kinds:   # Is it a new line of titles, or a row that looks like one? Mask for both.
            old = table.kinds if table else []
            both = [b or a if a in (None, "?") else a for a, b in zip_longest(kinds, old)]
            missed = 0
            work += len(both)
            if work > MAX_WORK:
                raise ValueError("too many lines of titles")
            if table and both == old:
                table.widths.add(width)
                continue
            table = Table(both, {width} | (table.widths if table else set()), bool(table and table.ruled), max(sure, table.sure if table else 0),
                          loose or bool(table and table.loose))
            tables.append(table)
    return tables, pairs


def _numbers(text: str, row: Row) -> list[bool]:
    """Which cells hold a number, a date or a code such as T12. "2025", "Room 101" and "Tél (+216)" can be titles."""
    cells = [_bare(text[a:min(b, a + 200)]).strip() for a, b in row.cells]
    return [any(map(str.isdigit, cell)) and (cell[0].isdigit() or " " not in cell) and not re.fullmatch("(?:19|20)\\d\\d", cell) for cell in cells]


@lru_cache(maxsize=10_000)
def _like_a_title(cell: str) -> bool:
    plain = _plain(_bare(cell[:200]))
    return len(plain.split()) <= 4 and (_kind(plain) is not None or re.fullmatch("(?:19|20)\\d\\d", plain) is not None or _NOT_BESIDE.fullmatch(cell.strip("*_`~ :")) is not None)


def _is_form(text: str, row: Row) -> bool:
    """ "Login;adm;Mot de passe;tournesol": labels, each with its value beside it."""
    cells = [text[a:b] for a, b in row.cells if a < b]
    return len(cells) > 3 and len(cells) % 2 == 0 and all(map(_like_a_title, cells[::2])) and not any(
        _like_a_title(cell) or _sure_cell(cell) for cell in cells[1::2])


def _is_data(text: str, rows: list[Row], n: int, delimiter: str, titles_above: bool, ruled: bool, first: bool) -> bool:
    """A row that speaks of a password and is no line of titles. titles_above: the lines above already look like titles."""
    row = rows[n]
    cells = [text[a:b].strip("*_`~ ") for a, b in row.cells if a < b]
    label = _sure_cell(cells[0]) and not any(map(_sure_cell, cells[1:]))
    if label and delimiter in "|\t" and any(map(_TYPES.fullmatch, cells[1:])):   # the manual of a program, or a Go struct
        return True
    if _is_form(text, row) and n + 1 < len(rows) and _is_form(text, rows[n + 1]):
        return True
    if not titles_above:
        return False
    others = [cell for cell in cells if not _sure_cell(cell)]
    if not others:   # "password;Mot de passe" in a dictionary
        return len(cells) > 1 and len({_kind(_plain(_bare(cell))) for cell in cells}) == 1
    if any(cell[0].isalpha() for cell in others) and all(_like_a_title(cell) for cell in others if cell[0].isalpha()):
        return False   # "1;Login;Mot de passe" has a line number
    numbers = _numbers(text, row)
    if any(numbers) and any(numbers == _numbers(text, other) for other in (*rows[max(0, n - 1):n], *rows[n + 1:n + 2])):
        return True   # "2;Porte passeport;80", like the row above or below it
    if all(map(_like_a_title, others)):
        return False
    if ruled or not first:
        return True
    below = next((text[a:b] for a, b in rows[n + 1].cells if a < b), "") if n + 1 < len(rows) else ""
    return label and _like_a_title(below)   # "Passeport;Oui" above "Photo;Non": labels one under the other


@lru_cache(maxsize=10_000)
def _sure_cell(cell: str) -> int:
    title = _bare(cell[:300]).strip()
    plain = _plain(title)
    return 0 if len(plain.split()) > 12 or _EVENT.search(plain) else _sure(title, plain, _kind(plain))


def _sure(title: str, plain: str, kind: str | None) -> int:
    """How sure a title is: 2 when it says "password" or "CIN" and nothing else, 1 when it says so among other words, else 0."""
    if kind not in _SURE_KINDS or _CODE.match(title) or _CODE.search(title.rstrip(" ?")) or title[-1:] == "," or (
            " " in title and _TYPES.fullmatch(title.split()[-1])):   # "password VARCHAR(255)"
        return 0
    return 2 if _CERTAIN.fullmatch(plain) else 1


def _pair(text: str, row: Row, delimiter: str, header: bool) -> list[Span]:
    """ "Mot de passe | tournesol": a label with its values beside it, as in a table on its side or in a form."""
    filled = [(a, b, text[a:min(b, a + 200)].strip("*_`~ ,;")) for a, b in row.cells if a < b]
    if len(filled) < 2 or any(_TYPES.fullmatch(cell) for _, _, cell in filled) or (
            delimiter in _CODE_LINE and _CODE_LINE[delimiter].match(text, row.start)):
        return []
    form = _is_form(text, row)
    spans: list[Span] = []
    for i, (a, b, cell) in enumerate(filled[:-1]):
        sure = _sure_cell(cell) if b - a <= 60 and (i == 0 or (form and i % 2 == 0)) else 0
        kind = _kind(_plain(_bare(cell)))
        if not sure or (delimiter == "," and kind in _OFFICE and sum(map(str.isdigit, cell)) > 2):   # "Matricule 4512 net 950,500 DT"
            continue
        values = filled[i + 1:i + 2] if form else filled[i + 1:]
        others = [_like_a_title(value) for _, _, value in values]
        if header and any(others):
            continue
        most = 2 if sure == 2 and delimiter != "," else 1
        spans += [(kind, a, b) for (a, b, value), other in zip(values, others)
                  if not other and _is_short(value, most) and _is_value(kind, value)]
    return spans


def _titles(text: str, rows: list[Row], n: int, delimiter: str, under_titles: bool, ruled: bool,
            first: bool) -> tuple[list[str | None] | None, int]:
    """The kind of each column (None: this is not the title line of a table to mask), and how sure the surest title is (see _sure)."""
    row = rows[n]
    line = text[row.start:min(row.end, row.start + 2_000)]
    if n + 1 == len(rows) or _LOG_LINE.match(line) or (delimiter in _CODE_LINE and _CODE_LINE[delimiter].match(line)):
        return None, 0
    spaced = delimiter == "," and {text[a - 1] for a, b in row.cells[1:] if a < b} == {" "}   # a space after every comma
    if (spaced and _CALL.search(line)) or (delimiter == "\t" and line[0] in "\t " and re.search(r"[{;]\Z|\t= ", line)):
        return None, 0
    raw = [text[a:min(b, a + 300)] for a, b in row.cells]
    titles = [_bare(title).strip() for title in raw]
    plain = [_plain(title) for title in titles]
    kinds = [_kind(p) or _kind(_plain(title)) for p, title in zip(plain, raw)]
    if delimiter == ",":   # "Mr Ellis, employee no 4471" has its number: the "1,987.63" of the next line is not a column of numbers
        plain = ["" if k in _OFFICE and sum(map(str.isdigit, title)) > 2 else p for k, p, title in zip(kinds, plain, titles)]
        kinds = [k if p else None for k, p in zip(kinds, plain)]
    if not any(kinds):
        return None, 0
    below = [other for other in rows[n + 1:n + 21] if any(a < b for a, b in other.cells) and not (
        delimiter == "|" and _SEPARATOR.fullmatch(text, other.start, other.end))]
    if not below:
        return None, 0
    if "pass" in plain and any(re.fullmatch("(?:fail|skip)(?:ed|s)?", p) for p in plain):   # test results
        i = plain.index("pass")
        if not any(c.isalpha() for other in below for a, b in other.cells[i:i + 1] for c in text[a:min(b, a + 200)]):
            kinds[i] = None

    sures = [_sure(title, p, _kind(p)) for p, title in zip(plain, titles)]
    if spaced:   # a sentence with commas?
        following = text[below[0].start:below[0].end].rstrip()
        if re.search(r"\w{5}[.:;!?]\Z", line) or re.search(r"[.:;!?,](?: |\Z)", line.replace(", ", " ")) or re.search(
                r", (?:or|and|ou|et|و) ", line) or re.search(r"\w{4}[.!?]\Z", following):
            return None, 0
        if max(len(p.split()) for p in plain) > 4 and not (max(sures) == 2 and len(titles) > 2 and len(below[0].cells) == len(titles)):
            sures = [0] * len(sures)
    for i, (title, p) in enumerate(zip(titles, plain)):   # a row such as "Ada;Sfax;mot de passe oublié"
        if sures[i] == 1 and (_EVENT.search(p) or re.search(r"[.!?:] \w", title) or len(p.split()) > (
                4 if under_titles and not first else 30 if raw[i].rstrip("* ")[-1:] in ("?", "؟", ":") else 12)):
            sures[i] = 0
    sure = max(sures)
    filled = [i for i, title in enumerate(raw) if title]
    if len(filled) < 2:   # one title only: fine when the column beside it, numbers perhaps, just has no name
        beside = [other for other in below[:3] if any(a < b for i, (a, b) in enumerate(other.cells) if i not in filled)]
        if delimiter == ",":   # not the "'--token'," of a program
            beside = beside if first and raw[filled[0]][0].isalnum() else beside[:1] == below[:1] and (
                abs(len(below[0].cells) - len(titles)) <= 1 and (sure == 2 or (raw[filled[0]][0].isalnum() and " " in raw[filled[0]])))
        if not sure or not (ruled or (row.cells[0] == (row.start, row.start) and delimiter != "\t") or beside):
            return None, 0
    widths = [len(other.cells) for other in below if len(other.cells) > 1]
    if sure:
        alone = kinds[0] in _SURE_KINDS and len(below[0].cells) == 1 and len(text[slice(*below[0].cells[0])].split()) == 1
        if not (alone or (sure == 2 and (ruled or first) and delimiter != ",") or any(
                (len(titles) - 1 if delimiter == "," else 2) <= max(2, len(other.cells)) <= len(titles) + 1 and len(other.cells) > 1
                for other in below[:3])):
            return None, 0
        for i in range(1, len(kinds)):   # one title over two columns
            if not raw[i] and kinds[i - 1] in _SURE_KINDS:
                kinds[i] = kinds[i - 1]
        return kinds, sure
    kinds = [k if len(title) <= 40 else None for k, title in zip(kinds, titles)]
    # "1,email" under "id,channel" is a row of that table.
    if not widths or not any(kinds) or max(map(len, titles)) > 40 or any(map(_NOT_TITLES.search, titles)) or any(
            map(_STATEMENT.search, [line, *raw])) or (under_titles and not all(k for k, title in zip(kinds, titles) if title)):
        return None, 0
    # Sentences with commas have lines of every width. A table has few, such as a last line with a total.
    usual, count = Counter(widths).most_common(1)[0]
    fits = (usual == len(titles) or (abs(usual - len(titles)) == 1 and count >= 3)) and len(widths) - count <= max(1, .2 * len(widths))
    return (kinds if fits else None), 0


def _columns(text: str, table: Table, profile: str, names: list[int]) -> list[Span]:
    kinds = table.kinds
    if any(k not in (None, "?") for k in kinds):
        kinds = ["PER" if k == "?" else k for k in kinds]
    else:
        filled, hits = Counter(), Counter()
        for row in table.rows:
            for i, (a, b) in enumerate(row.cells[:len(kinds)]):
                if kinds[i] and a < b:
                    filled[i] += 1
                    n = bisect_left(names, a)
                    hits[i] += n < len(names) and names[n] < b
        kinds = ["PER" if k and hits[i] >= max(1, .3 * filled[i]) else None for i, k in enumerate(kinds)]
    if profile == "dev":
        kinds = [None if k == "LOC" else k for k in kinds]
    following = [len(kinds)] * (len(kinds) + 1)   # the next column to mask, from each column on
    for i in reversed(range(len(kinds))):
        following[i] = i if kinds[i] else following[i + 1]

    spans = []
    for row in table.rows:
        for i, (a, b) in enumerate(row.cells):
            # In a row with a cell too many or too few, nobody knows where it went wrong: every column it could be counts.
            shifts = [i, i - len(row.cells) + min(table.widths), i - len(row.cells) + max(table.widths)] if len(row.cells) > 1 else [i]
            k = following[min(len(kinds), max(0, min(shifts)))]
            if k <= max(shifts) and k < len(kinds) and _is_value(kinds[k], text[a:b]):
                spans.append((kinds[k], a, b))
    return spans


def _is_value(kind: str, cell: str) -> bool:
    if len(cell) <= 9 and re.sub(r"[\W_]+", " ", cell).strip().lower() in _NO_VALUE:
        return False
    if sum(map(str.isdigit, cell)) < _LEAST_DIGITS.get(kind, 0):
        return False
    return any(c.isalnum() for c in cell) or (kind == "SECRET" and any(c not in " -–—_." for c in cell))   # "!!??" is a password
