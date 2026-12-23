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
from itertools import zip_longest
from typing import NamedTuple

Span = tuple[str, int, int]
FIRST_LINES = 5

# Arabic letters that people type in more than one way, and marks that change nothing.
_FOLD = str.maketrans("أإآٱىة", "اااايه", "ـ" + "".join(map(chr, range(0x064B, 0x0653))))

_TITLES = {   # the first match wins; titles go through _plain() first
    "EMAIL": r"e ?mails?|courriels?|(?:ال)?بريد(?: الإلكتروني| الالكتروني)?",
    "SECRET": r"pass ?words?|passwd|pwd|user ?pass|^pass$|pass ?(?:code|phrase)s?|mots?(?: de)? ?passe|mot ?de ?passe|mdp|secrets?(?: ?key)?|"
              r"(?:api|access|private) ?keys?|(?:access|auth|api) ?tokens?|token|pin(?: code)?|code (?:pin|secret)|cl[ée]s? (?:api|secr[èe]tes?)|"
              r"كلم(?:ة|ات) (?:ال)?(?:مرور|سر)|الرقم السري|(?:ال)?باس ?وورد|(?:ال)?باسورد|contrase[ñn]a|senha|passwort|kennwort|[şs]ifre|"
              r"wachtwoord|пароль|密码|密碼|パスワード",
    "CARD": r"card ?(?:number|no|n)|credit card|(?:num[ée]ro|n) (?:de |de la )?carte|carte bancaire|cvv2?|cvc|رقم البطاقة البنكية",
    "ACCOUNT": r"iban|rib|account ?(?:number|no|n)|bank account|(?:num[ée]ro|n) (?:de |du )?compte|compte bancaire|رقم الحساب|(?:ال)?آيبان",
    "PASSPORT": r"pass ?ports?(?: ?(?:number|no|num))?|passeports?|pasaporte|(?:رقم )?(?:ال)?جواز(?: السفر| سفر)?",
    "NATID": r"c ?i ?n|c ?n ?i|cnie|ب ?ت ?و|nin|nir|ssn|qid|cpr|iqama|civil id|emirates id|national ?(?:id|number)|id (?:card )?(?:number|no)|"
             r"social security(?: number)?|s[ée]curit[ée] sociale|dni|curp|cpf|identity (?:number|card)|carte (?:nationale|d identit[ée]|de s[ée]jour)|"
             r"pi[èe]ces? d identit[ée]|num[ée]ro d identit[ée]|(?:رقم )?(?:ال)?هوية(?: الوطنية)?|"
             r"الرقم (?:الوطني|القومي|المدني|الشخصي)|(?:رقم )?بطاقة (?:ال)?تعريف(?: الوطنية)?|رقم (?:البطاقة|الإقامة)",
    "TAXID": r"matricule fiscale?|tax (?:id|number)|المعرف الجبائي",
    "PHONE": r"(?:tele)?phones?|t[ée]l(?:[ée]phones?)?|mobiles?|^portable$|gsm|^cell$|cell (?:number|no)|whats ?app|fax|contact (?:number|no)|"
             r"(?:رقم )?(?:ال)?(?:هاتف|جوال|محمول)|موبايل",
    "DOB": r"birth ?da(?:y|te)|date of birth|dob|date (?:de )?naissance|n[ée] ?e? le|تاريخ (?:الميلاد|الولادة|الازدياد)",
    "PER": r"(?:full|first|last|family|middle|customer|client|patient|employee|student|contact|user) ?name|surname|pr[ée]noms?|"
           r"nom (?:complet|de famille|et pr[ée]nom|(?:du |de la |de l )?(?:client|patient|employ|contact)\w*)|"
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
_FIGURES = re.compile(r"(?:number of|nombre de|nb|count of) .*s|total .*|.* (?:counts?|rates?|totals?|sessions?|limits?|length|usage|cost|price)")
_NO_VALUE = {"n a", "na", "null", "none", "nan", "true", "false", "yes", "no", "oui", "non", "نعم", "لا"}
# A log line, JSON, code or a sentence, not a line of titles: a time, a date, a long number (a year is fine), "key: value",
# = { } [, a comment, a call, or an opened bracket that is not closed in the same cell.
_NOT_TITLES = re.compile(r"\d{4}-\d\d-\d\d|(?<!\d)(?!(?:19|20)\d\d(?!\d))\d{3}|:[ ]*\w|[\"']\s*:|[={}\[]|//|/\*|\*/|"
                         r"\w\([)\"']|\([^)]*\Z")
_CODE = re.compile(r"[ \t]*(?:#[ \t]*(?:define|undef|include)\b|//|/\*|from[ \t]+[\w.]+[ \t]+import\b|"
                   r"\[?\d{4}-\d\d-\d\d[ T]\d\d:\d\d)|.*(?:[{}]|=.*=|;[ \t]*(?://.*|/\*.*)\Z)", re.S)
_ENDS_LIKE_CODE = re.compile(r";[ \t]*\Z")
_STATEMENT = re.compile(r"[ \t]*(?:case\b[^\t;,]*:|return\b|\*[ \t/])|.*(?:\w\(\w*[^)]*\Z|\w{2,}\(\)|\w{2,}\.\w{2,}\()", re.S)
# Titles that leave no doubt: these kinds, with or without words such as "number" or "client" beside them.
_SURE_KINDS = ("SECRET", "PASSPORT", "NATID", "CARD", "ACCOUNT", "TAXID")
_SURE = "|".join(_TITLES[kind].pattern for kind in _SURE_KINDS)
_SMALL = (r"(?:n|no|nr|num|num[ée]ro|number|رقم|user|login|client|customer|the|le|la|les|l|de|du|des|d|of|your|votre|ou|or|et|and|/|hash|value|"
          r"new|old|nouveau|ancien|\d+)")
_CERTAIN = re.compile(rf"(?:{_SMALL} ){{0,4}}(?:{_SURE})(?: (?:{_SMALL}|{_SURE})){{0,5}}")
_EVENT = re.compile(r"oubli|perdu|vol[ée]|forg[eo]t|lost|stolen|reset|r[ée]init|chang|expir|bloqu|locked|probl|demande|request|renouvel|renew|"
                    r"نسي|ضياع|ضاع|تجديد|تغيير")
# "password | string", "login | admin": what stands beside a label and is no value.
_NOT_BESIDE = re.compile(r"(?i)(?:string|str|text|varchar|char|int|integer|number|bool|boolean|object|uuid|date|undefined|null|none|required|optional|"
                         r"description|value|valeur|type|name|nom|notes?|login|user|username|utilisateur|url|site|web ?site|statut|status|role|plan|"
                         r"service|application|ville|city|folder|title|comments?|remarques?)")
_ANY = re.compile("|".join(re.sub(r"\(\?<?!(?!\\w)[^)]*\)|[$^]", "", rx.pattern) for rx in (*_TITLES.values(), _MAYBE_NAME)))
# The line under the titles in Markdown, org-mode, psql and MySQL.
_SEPARATOR = re.compile(r"[ \t>]*[|+]?(?:[ \t]*:?[\-=]+:?[ \t]*[|+])+(?:[ \t]*:?[\-=]+:?)?[ \t]*")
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
    ruled: bool                    # Markdown and the like: it ends at an empty line
    sure: int                      # see _titles
    rows: list[Row] = field(default_factory=list)


def _plain(title: str) -> str:
    """ "N° CIN", "phoneNumber" and "الهاتـف" as plain lower-case words."""
    title = unicodedata.normalize("NFKC", title).translate(_FOLD)
    title = re.sub(r"(?<=[^\W\d_A-Z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[^\W\d_])(?=\d)", " ", title)
    return re.sub(r"[\W_]+", " ", title).strip().lower()


def _bare(title: str) -> str:
    """Without what stands in brackets: "Password (change it at the first login)", "Tél [bureau". "[password]" stays."""
    title = title.strip("*_`~ ")
    return re.sub(r"\([^)]*\)?|\[[^\]]*\]?", " ", title) if title[:1] not in "([" else title.strip("()[]")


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
    spans = _one_column(text, start, lines)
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
    return spans


def _one_column(text: str, start: int, lines: int) -> list[Span]:
    """A list with a title: "password" on the first line, then one word on every line."""
    title = _LINE.search(text, start)
    plain = _plain(_bare(title.group()[:200]))
    if lines < 2 or not _CERTAIN.fullmatch(plain) or not re.fullmatch(r"(?:[ \t]*[^\s,;|]*[ \t]*[\r\n]*)*+", text[title.end():]):
        return []
    return [(_kind(plain), m.start(), m.end()) for m in re.compile(r"\S+").finditer(text, title.end())]


def _tables(text: str, rows: list[Row], delimiter: str, first: set[int], marked: set[int]) -> tuple[list[Table], list[Span]]:
    tables: list[Table] = []
    pairs: list[Span] = []
    table, missed, work, under = None, 0, 0, set()   # under: widths of the lines that look like titles since the last empty line
    for n, row in enumerate(rows):
        width = len(row.cells)
        if delimiter == "|" and _SEPARATOR.fullmatch(text, row.start, row.end):
            continue
        # "a,b" is a line of a CSV; "a, b" can be a sentence, and "| a | 4,5 |" or "a<tab>4,5" is a row of another table
        loose = other = False
        if delimiter == "," and width > 1:
            line = text[row.start:row.end]
            other = line.lstrip(" >")[:1] in ("|", "│") or max(line.count("\t"), line.count(";")) >= width - 1
            loose = other or any(a < b and text[a - 1] == " " for a, b in row.cells[1:])
        if row.start in marked and width > 1 and not loose:
            pairs += _pair(text, row)
        if table and table.ruled:
            if not row.after_blank and width > 1:
                table.rows.append(row)
                continue
            table = None
        under = set() if row.after_blank else under
        after = rows[n + 1] if n + 1 < len(rows) else None
        ruled = delimiter == "|" and width > 1 and after is not None and _SEPARATOR.fullmatch(text, after.start, after.end) is not None
        kinds, sure = None, 0
        if width > 1 and (delimiter in "\t;│" or ruled or (row.start in first and not other) or (
                delimiter == "," and not loose)) and (
                row.start in marked or _LINE.match(text, row.start).end() < row.end):
            kinds, sure = _titles(text, rows, n, delimiter, width in under, ruled, row.start in first)
            if delimiter == "," and not sure and row.start not in first:
                kinds = None
        words = all(a < b for a, b in row.cells) and not any(c.isdigit() for a, b in row.cells for c in text[a:min(b, a + 200)])
        if words:
            under.add(width)

        if ruled:   # certainly a new table, sensitive or not
            table, missed = Table(kinds or [None] * width, {width}, True, sure), 0
            tables.append(table)
            continue
        if table and (row.after_blank or missed):
            # An empty line does not end a table: some files have one after every row. Many rows that do not fit do.
            missed = 0 if any(abs(width - w) <= 1 for w in table.widths) and width > 1 else missed + 1
            table = None if missed > (3 if delimiter == "," else 10) else table
        if table and kinds and not (
                row.after_blank and (words or sure) or row.start in first and (sure or _score(kinds) > _score(table.kinds)) or
                sure > table.sure or (words and sure == 2)):
            kinds = None   # "email" or "passport" in a cell of an ordinary row
        if table and not (kinds and sure and row.after_blank and all(kinds)):
            # Some programs leave out the empty cells at the end of a row, so one cell can be a row too.
            a, b = row.cells[0]
            if width > 1 or (table.kinds[0] in _SURE_KINDS and b - a <= 60 and (
                    not re.search(r"\s", text[a:b]) or (table.sure == 2 and not missed and delimiter in "\t;"))):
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
            table = Table(both, {width} | (table.widths if table else set()), False, max(sure, table.sure if table else 0))
            tables.append(table)
    return tables, pairs


def _pair(text: str, row: Row) -> list[Span]:
    """ "Mot de passe | tournesol": a label with its value beside it, as in a table on its side."""
    filled = [(a, b) for a, b in row.cells if a < b]
    if len(filled) != 2 or filled[0][1] - filled[0][0] > 60:
        return []
    (a, b), (c, d) = filled
    label = _plain(_bare(text[a:b]))
    if not _CERTAIN.fullmatch(label) or re.search(r"[;<>()=]", text[a:b]) or re.search(r"\s", text[c:d]) or _NOT_BESIDE.fullmatch(
            text[c:d].strip("*_`~ ,;")) or not any(x.isalnum() for x in text[c:d]) or _kind(_plain(_bare(text[c:min(d, c + 200)]))):
        return []
    return [(_kind(label), c, d)]


def _titles(text: str, rows: list[Row], n: int, delimiter: str, under_titles: bool, ruled: bool,
            first: bool) -> tuple[list[str | None] | None, int]:
    """The kind of each column (None: this is not the title line of a table to mask).

    And how sure a title is: 2 when it says "password" or "CIN" and nothing else, 1 when it says so among other words, else 0.
    """
    row = rows[n]
    line = text[row.start:row.end]
    if _CODE.match(line) or n + 1 == len(rows):
        return None, 0
    raw = [text[a:b] for a, b in row.cells]
    titles = [_bare(title[:300]).strip() for title in raw]
    plain = [_plain(title) for title in titles]
    kinds = [_kind(p) or _kind(_plain(title[:300])) for p, title in zip(plain, raw)]
    if "pass" in plain and any(p.startswith(("fail", "skip")) for p in plain):   # test results
        kinds[plain.index("pass")] = None
    if not any(kinds):
        return None, 0
    sentence = delimiter == "," and {text[a - 1] for a, b in row.cells[1:] if a < b} == {" "} and (
        max(len(p.split()) for p in plain) > 4 or re.search(r"[.:;!?,](?: |\Z)", line.replace(", ", " ")))
    if sentence and re.search(r"\w{5}[.:;!?]\Z", line):
        return None, 0
    sure = 0
    for k, p, title in zip(kinds, plain, titles):
        among_words = len(p.split()) <= 12 and not (delimiter == "," and re.search(r"[.!?:] \w", title))
        if under_titles and (not first or _EVENT.search(p)):   # a row such as "Ada;Sfax;mot de passe oublié"
            among_words = False
        if k in _SURE_KINDS and not sentence and not re.search(r"[;<>()\[\]=]", title):
            sure = max(sure, 2 if _CERTAIN.fullmatch(p) else int(among_words))
    if sure == 1 and (_STATEMENT.match(line) or any(map(_STATEMENT.match, titles)) or (delimiter != ";" and _ENDS_LIKE_CODE.search(line))):
        sure = 0
    filled = [i for i, title in enumerate(raw) if title]
    if len(filled) < 2 and not (sure and (ruled or row.cells[0] == (row.start, row.start) or any(
            a < b for below in rows[n + 1:n + 4] for i, (a, b) in enumerate(below.cells) if i not in filled))):
        return None, 0   # one title only: fine when the column beside it, numbers perhaps, just has no name
    if sure == 2 and (ruled or first or delimiter != ","):
        return kinds, sure

    widths = []
    for below in rows[n + 1:n + 21]:
        if len(below.cells) > 1:
            if below.after_blank and len(below.cells) != len(titles) and not sure:
                break
            widths.append(len(below.cells))
    if sure:   # at least a quarter of the lines look like rows of this table
        next_rows = rows[n + 1:n + 21]
        alone = kinds[0] in _SURE_KINDS and len(next_rows[0].cells) == 1 and len(text[slice(*next_rows[0].cells[0])].split()) == 1
        fits = sum(abs(w - len(titles)) <= 1 for w in widths) + alone
        return (kinds, sure) if fits and 4 * fits >= len(next_rows) else (None, 0)
    kinds = [k if len(title) <= 40 else None for k, title in zip(kinds, titles)]
    # "1,email" under "id,channel" is a row of that table.
    if not widths or not any(kinds) or max(map(len, titles)) > 40 or any(map(_NOT_TITLES.search, titles)) or any(
            map(_STATEMENT.match, [line, *raw])) or _ENDS_LIKE_CODE.search(line) or (under_titles and not all(k for k, title in zip(kinds, titles) if title)):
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
    return any(c.isalnum() for c in cell) or (kind == "SECRET" and any(c not in " -–—_." for c in cell))   # "!!??" is a password
