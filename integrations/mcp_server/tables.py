"""Tables (CSV, TSV, Markdown): the label of a value stands at the top of its column, not next to it.

The detector needs a label to recognise a password, a passport or a Moroccan CIN, and reads it beside the value. In
"user,password" it sees none, so this module masks whole columns whose title says what they hold.

A table has at least two columns. Those with tabs or semicolons, and Markdown and psql tables, are found anywhere. Titles
separated by commas or bare "|" count in the first five lines only, because further down they are more often prose or code;
with commas, a line such as "login,password" (no space after the comma) counts anywhere.

Rule for every doubt here: when a title says exactly "password", "CIN" or "passport", mask. The checks that keep ordinary
text readable apply to the other titles only.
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
    "SECRET": r"pass ?words?|passwd|pwd|^pass$|passcode|mots? de passe|mdp|secrets?(?: key)?|api ?keys?|(?:access|auth|api) tokens?|token|pin(?: code)?|"
              r"كلم(?:ة|ات) (?:ال)?(?:مرور|سر)|الرقم السري",
    "CARD": r"card (?:number|no|n)|credit card|num[ée]ro de carte|carte bancaire|رقم البطاقة البنكية",
    "ACCOUNT": r"iban|rib|account (?:number|no|n)|bank account|(?:num[ée]ro|n) de compte|compte bancaire|رقم الحساب|(?:ال)?آيبان",
    "PASSPORT": r"pass ?ports?|passeports?|pasaporte|(?:رقم )?(?:ال)?جواز(?: السفر| سفر)?",
    "NATID": r"c ?i ?n|c ?n ?i|cnie|ب ?ت ?و|nin|nir|ssn|qid|cpr|iqama|civil id|emirates id|national (?:id|number)|id (?:card )?(?:number|no)|"
             r"identity (?:number|card)|carte (?:nationale|d identit[ée])|num[ée]ro d identit[ée]|(?:رقم )?(?:ال)?هوية(?: الوطنية)?|"
             r"الرقم (?:الوطني|القومي|المدني|الشخصي)|(?:رقم )?بطاقة التعريف(?: الوطنية)?|رقم (?:البطاقة|الإقامة)",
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
_CODE = re.compile(r"[ \t]*(?:#[ \t]*define|//|/?\*|case)\b|[ \t]*(?://|/?\*)|from[ \t]+[\w.]+[ \t]+import\b")
_ENDS_LIKE_CODE = re.compile(r";[ \t]*(?://.*|/\*.*)?\Z")
# Titles that leave no doubt, with or without a word such as "number" or "client" beside them.
_SURE = "|".join(_TITLES[kind].pattern for kind in ("SECRET", "PASSPORT", "NATID", "CARD", "ACCOUNT", "TAXID"))
_SMALL = r"(?:n|no|num|num[ée]ro|number|رقم|user|login|client|customer|the|le|la|ou|or|et|and|hash|value|\d+)"
_CERTAIN = re.compile(rf"(?:{_SMALL} ){{0,2}}(?:{_SURE})(?: (?:{_SMALL}|{_SURE})){{0,3}}")
_ANY = re.compile("|".join(re.sub(r"\(\?<?!(?!\\w)[^)]*\)|[$^]", "", rx.pattern) for rx in (*_TITLES.values(), _MAYBE_NAME)))
# The line under the titles in Markdown, org-mode, psql and MySQL.
_SEPARATOR = re.compile(r"[ \t>]*[|+]?(?:[ \t]*:?[\-=]+:?[ \t]*[|+])+(?:[ \t]*:?[\-=]+:?)?[ \t]*")
_LINE = re.compile(r"[^\r\n]+")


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
    rows: list[Row] = field(default_factory=list)


def _plain(title: str) -> str:
    """ "N° CIN", "phoneNumber" and "الهاتـف" as plain lower-case words."""
    title = unicodedata.normalize("NFKC", title).translate(_FOLD)
    title = re.sub(r"(?<=[^\W\d_A-Z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[^\W\d_])(?=\d)", " ", title)
    return re.sub(r"[\W_]+", " ", title).strip().lower()


def _bare(title: str) -> str:
    """Without what stands in brackets: "Password (change it at the first login)", "Tél [bureau". "[password]" stays."""
    return re.sub(r"\([^)]*\)?|\[[^\]]*\]?", " ", title) if title[:1] not in "([" else title.strip("()[]")


def _kind(title: str) -> str | None:
    """The type of the values under a title. "?": perhaps names."""
    if _FIGURES.fullmatch(title):
        return None
    kind = next((k for k, rx in _TITLES.items() if rx.search(title)), None)
    return kind or ("?" if _MAYBE_NAME.search(title) and not _NOT_A_PERSON.search(title) else None)


def _score(kinds: list[str | None]) -> int:
    return sum(2 - (k == "?") for k in kinds if k)


def _rows(text: str, start: int, delimiter: str):
    """Quoted cells may hold the delimiter and line ends, as in a CSV."""
    d = re.escape(delimiter)
    cell = re.compile(rf' *"((?:[^"]|"")*+)" *(?=[{d}\r\n]|\Z)|([^{d}\r\n]*)')
    line_ends = re.compile(r"(?:\r\n|\r|\n)*")
    begin, cells, after_blank, i = start, [], False, start
    while True:
        m = cell.match(text, i)
        a, b = m.span(1) if m.group(1) is not None else m.span(2)
        while a < b and text[a].isspace():
            a += 1
        while a < b and text[b - 1].isspace():
            b -= 1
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
    start, first, marked = int(text.startswith("\ufeff")), set(), set()
    for line in _LINE.finditer(text, start):
        if len(first) < FIRST_LINES:
            first.add(line.start())
        if _ANY.search(_plain(line.group())):
            marked.add(line.start())
    names = sorted(s for kind, s, _ in found if kind == "PER")
    spans = []
    for delimiter in "\t;│|,":
        if marked and delimiter in text:
            for table in _tables(text, list(_rows(text, start, delimiter)), delimiter, first, marked):
                spans += _columns(text, table, profile, names)
    return spans


def _tables(text: str, rows: list[Row], delimiter: str, first: set[int], marked: set[int]) -> list[Table]:
    tables: list[Table] = []
    table, missed, under = None, 0, set()   # under: widths of the lines that look like titles since the last empty line
    for n, row in enumerate(rows):
        width = len(row.cells)
        if delimiter == "|" and _SEPARATOR.fullmatch(text, row.start, row.end):
            continue
        if table and table.ruled:
            if not row.after_blank and width > 1:
                table.rows.append(row)
                continue
            table = None
        under = set() if row.after_blank else under
        after = rows[n + 1] if n + 1 < len(rows) else None
        ruled = delimiter == "|" and width > 1 and after is not None and _SEPARATOR.fullmatch(text, after.start, after.end) is not None
        kinds, certain = None, False
        if width > 1 and (delimiter in "\t;│" or ruled or row.start in first or
                          delimiter == "," and not re.search(r",\s|[;|\t]", text[row.start:row.end])) and (
                row.start in marked or _LINE.match(text, row.start).end() < row.end):
            kinds, certain = _titles(text, rows, n, delimiter, width in under)
            if delimiter == "," and not certain and row.start not in first:
                kinds = None
        words = all(a < b for a, b in row.cells) and not any(c.isdigit() for a, b in row.cells for c in text[a:min(b, a + 200)])
        if words:
            under.add(width)

        if ruled:   # certainly a new table, sensitive or not
            table, missed = Table(kinds or [None] * width, {width}, True), 0
            tables.append(table)
            continue
        if table and (row.after_blank or missed):
            # An empty line does not end a table: some files have one after every row. Many rows that do not fit do.
            missed = 0 if width in table.widths else missed + 1
            table = None if missed > 10 else table
        if table and kinds and not (words or row.after_blank or row.start in first if certain else
                                    words and row.after_blank or row.start in first and _score(kinds) > _score(table.kinds)):
            kinds = None   # "email" or "passport" in a cell of an ordinary row
        if table and width > 1 and not (kinds and certain and row.after_blank and all(kinds)):
            table.rows.append(row)
        if kinds:   # Is it a new line of titles, or a row that looks like one? Mask for both.
            old = table.kinds if table else []
            both = [b or a if a in (None, "?") else a for a, b in zip_longest(kinds, old)]
            table, missed = Table(both, {width} | (table.widths if table else set()), False), 0
            tables.append(table)
    return tables


def _titles(text: str, rows: list[Row], n: int, delimiter: str, under_titles: bool) -> tuple[list[str | None] | None, bool]:
    """The kind of each column (None: this is not the title line of a table to mask), and whether a title leaves no doubt."""
    row = rows[n]
    titles = [text[a:b] for a, b in row.cells]
    if sum(map(bool, titles)) < 2 or _CODE.match(text, row.start, row.end) or any(map(_CODE.match, titles)):
        return None, False
    titles = [_bare(title[:200]).strip() for title in titles]
    plain = [_plain(title) for title in titles]
    kinds = [_kind(p) if len(title) <= 40 else None for p, title in zip(plain, titles)]
    if "pass" in plain and any(p.startswith(("fail", "skip")) for p in plain):   # test results
        kinds[plain.index("pass")] = None
    if not any(kinds):
        return None, False
    line = text[row.start:row.end]
    certain = not re.search(r"[{}]|=.*=", line) and any(
        k and _CERTAIN.fullmatch(p) and not re.search(r"[;<>()\[\]=]", title) for k, p, title in zip(kinds, plain, titles))
    if delimiter == "," and not re.search(r",(?! )", line) and (
            max(len(p.split()) for p in plain) > 4 or re.search(r"[.:;,!?](?: |\Z)", line.replace(", ", " "))):
        certain = False   # "It finds phones, passwords, names." is a sentence
    widths = []
    for below in rows[n + 1:n + 21]:
        if len(below.cells) > 1:
            if below.after_blank and len(below.cells) != len(titles) and not certain:
                break
            widths.append(len(below.cells))
    if _ENDS_LIKE_CODE.search(line) and not (certain and delimiter == ";"):
        return None, False
    if certain or not widths:
        return (kinds, True) if widths else (None, False)
    # "1,email" under "id,channel" is a row of that table.
    if max(map(len, titles)) > 40 or any(map(_NOT_TITLES.search, titles)) or (
            under_titles and not all(k for k, title in zip(kinds, titles) if title)):
        return None, False
    # Sentences with commas have lines of every width. A table has few, such as a last line with a total.
    usual, count = Counter(widths).most_common(1)[0]
    fits = (usual == len(titles) or (abs(usual - len(titles)) == 1 and count >= 3)) and len(widths) - count <= max(1, .2 * len(widths))
    return (kinds if fits else None), False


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
            shifts = i - len(row.cells) + min(table.widths), i, i - len(row.cells) + max(table.widths)
            k = following[min(len(kinds), max(0, min(shifts)))]
            if k <= max(shifts) and k < len(kinds) and any(c.isalnum() for c in text[a:b]) and not (
                    b - a <= 9 and re.sub(r"[\W_]+", " ", text[a:b]).strip().lower() in _NO_VALUE):
                spans.append((kinds[k], a, b))
    return spans
