"""Tables (CSV, TSV, Markdown): the label of a value stands at the top of its column, not next to it.

The detector needs a label to recognise a password, a passport or a Moroccan CIN, and reads it beside the value. In
"user,password" it sees none, so this module masks whole columns whose title says what they hold.

A table has at least two columns. Titles separated by commas or bare "|" count in the first five lines only: further down
they are more often prose or code. Markdown tables and those with tabs or semicolons are found anywhere.
"""
import re
import unicodedata
from bisect import bisect_left
from collections import Counter
from functools import lru_cache

Span = tuple[str, int, int]
Row = list[tuple[int, int]]   # where the content of each cell starts and ends
FIRST_LINES = 5

# Arabic letters that people type in more than one way, and marks that change nothing.
_FOLD = str.maketrans("أإآٱىة", "اااايه", "ـ" + "".join(map(chr, range(0x064B, 0x0653))))

_TITLES = {   # the first match wins; titles go through _plain() first
    "EMAIL": r"e ?mails?|courriels?|(?:ال)?بريد(?: الإلكتروني| الالكتروني)?",
    "SECRET": r"pass ?words?|passwd|pwd|passcode|mots? de passe|mdp|secrets?(?: key)?|api ?keys?|(?:access|auth|api) tokens?|token|pin(?: code)?|"
              r"كلم(?:ة|ات) (?:ال)?(?:مرور|سر)|الرقم السري",
    "CARD": r"card (?:number|no|n)|credit card|num[ée]ro de carte|carte bancaire|رقم البطاقة البنكية",
    "ACCOUNT": r"iban|rib|account (?:number|no|n)|bank account|(?:num[ée]ro|n) de compte|compte bancaire|رقم الحساب|(?:ال)?آيبان",
    "PASSPORT": r"passports?|passeports?|pasaporte|(?:رقم )?(?:ال)?جواز(?: السفر| سفر)?",
    "NATID": r"cin|cnie|nin|nir|ssn|qid|cpr|iqama|civil id|emirates id|national (?:id|number)|id (?:card )?(?:number|no)|"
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
_FIGURES = re.compile(r"(?:number of|nombre de|nb|total|count of) .*|.* (?:counts?|rates?|totals?|sessions?|limits?|length|usage|cost|price)")
_NO_VALUE = {"n a", "na", "null", "none", "nan", "true", "false", "yes", "no", "oui", "non", "نعم", "لا"}
# A log line, JSON, code or a sentence, not a line of titles: a time, a date, a long number (a year is fine), "key: value",
# = { } [, a comment, a call, or an opened bracket that is not closed in the same cell.
_NOT_TITLES = re.compile(r"\d{4}-\d\d-\d\d|(?<!\d)(?!(?:19|20)\d\d(?!\d))\d{3}|:[ ]*\w|[\"']\s*:|[={}\[]|//|/\*|\*/|"
                         r"\w\([)\"']|\([^)]*\Z")
_SEPARATOR = re.compile(r"[ \t]*\|?[ \t]*:?-+:?[ \t]*\|[ \t:|\-]*(?=[\r\n]|\Z)")   # the second line of a Markdown table
_LINE = re.compile(r"([^\r\n]*)((?:\r\n|\r|\n)*)")


def _plain(title: str) -> str:
    """ "N° CIN", "phoneNumber" and "الهاتـف" as plain lower-case words."""
    title = unicodedata.normalize("NFKC", title).translate(_FOLD)
    title = re.sub(r"(?<=[^\W\d_A-Z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[^\W\d_])(?=\d)", " ", title)
    return re.sub(r"[\W_]+", " ", title).strip().lower()


def _kind(title: str) -> str | None:
    """The type of the values under a title. "?": perhaps names."""
    if _FIGURES.fullmatch(title):
        return None
    kind = next((k for k, rx in _TITLES.items() if rx.search(title)), None)
    return kind or ("?" if _MAYBE_NAME.search(title) and not _NOT_A_PERSON.search(title) else None)


def _rows(text: str, start: int, delimiter: str):
    """Yield (cells, after a blank line?, end) for each row. Quoted cells may hold the delimiter and line ends, as in a CSV."""
    d = re.escape(delimiter)
    cell = re.compile(rf' *"((?:[^"]|"")*+)" *(?=[{d}\r\n]|\Z)|([^{d}\r\n]*)')
    line_ends = re.compile(r"(?:\r\n|\r|\n)*")
    row, after_blank, i = [], False, start
    while True:
        m = cell.match(text, i)
        a, b = m.span(1) if m.group(1) is not None else m.span(2)
        while a < b and text[a].isspace():
            a += 1
        while a < b and text[b - 1].isspace():
            b -= 1
        row.append((a, b))
        i = m.end()
        if i < len(text) and text[i] == delimiter:
            i += 1
            continue
        gap = line_ends.match(text, i)
        yield row, after_blank, gap.end()
        if gap.end() >= len(text):
            return
        row, after_blank, i = [], gap.group() not in ("\n", "\r", "\r\n"), gap.end()


def _kinds(text: str, row: Row) -> list[str | None]:
    """The kind of each column if this row is a line of titles."""
    return [_kind(_plain(text[a:b])) for a, b in row]


def _score(kinds: list[str | None]) -> int:
    return sum(2 - (k == "?") for k in kinds if k)


def _words_only(text: str, row: Row) -> bool:
    return all(a < b for a, b in row) and not any(c.isdigit() for a, b in row for c in text[a:b])


def _body(text: str, start: int, delimiter: str, width: int, most: int = 0) -> tuple[list[Row], int]:
    """The rows under a line of titles (the first `most`), and where the table ends.

    A blank line does not end it when one of the next rows has the right number of cells and is not a new line of titles.
    """
    body, end, missed = [], start, 0
    for row, after_blank, stop in _rows(text, start, delimiter):
        if after_blank or missed:
            if _words_only(text, row) and any(_kinds(text, row)):
                break
            missed = 0 if len(row) == width else missed + 1
            if missed > 5:
                break
        if not missed:
            end = stop
            if len(row) > 1:
                body.append(row)
                if len(body) == most:
                    break
    return body, end


def _titles(text: str, start: int, delimiter: str, under_titles: bool) -> tuple[list[str | None], int] | None:
    """The kind of each column and where the rows start, or None when this is not the title line of a table to mask."""
    rows = _rows(text, start, delimiter)
    head, _, first = next(rows)
    titles = [text[a:b] for a, b in head]
    if sum(map(bool, titles)) < 2 or max(map(len, titles)) > 40 or any(map(_NOT_TITLES.search, titles)):
        return None
    kinds = _kinds(text, head)
    # "1,email" under "id,channel" is a row of that table. When in doubt about a password, mask.
    if not any(kinds) or (under_titles and "SECRET" not in kinds and not all(k for k, title in zip(kinds, titles) if title)):
        return None
    below = next(rows, None)
    if below and len(below[0]) == len(head) and _words_only(text, below[0]) and _score(_kinds(text, below[0])) > _score(kinds):
        return None   # an introduction: the titles are on the next line
    sample = [len(row) == len(head) for row in _body(text, first, delimiter, len(head), 20)[0]]
    # Sentences with commas have lines of every width. A table has few, such as a last line with a total.
    return (kinds, first) if any(sample) and sample.count(False) <= max(1, .2 * len(sample)) else None


def table_spans(text: str, profile: str, found: list[Span]) -> list[Span]:
    """The cells of every column whose title names personal data or a secret. found: what the detector recognised."""
    names = sorted(s for kind, s, _ in found if kind == "PER")
    spans, at, n, under = [], int(text.startswith("\ufeff")), 0, set()
    while at < len(text):
        line = _LINE.match(text, at)
        content, n = line.group(1), n + 1
        tables = []
        for delimiter in "\t;|,":
            if delimiter not in content or not (n <= FIRST_LINES or delimiter in "\t;" or
                                                (delimiter == "|" and _SEPARATOR.match(text, line.end()))):
                continue
            width = (delimiter, content.count(delimiter))
            if found_titles := _titles(text, at, delimiter, width in under):
                tables.append((-_score(found_titles[0]), delimiter, *found_titles))
            if not re.search(r"\d", content) and all(map(str.strip, content.split(delimiter))):
                under.add(width)
        at = line.end()
        if tables:
            _, delimiter, kinds, first = min(tables, key=lambda x: x[0])
            rows, at = _body(text, first, delimiter, len(kinds))
            spans += _columns(text, rows, kinds, profile, names)
        if tables or line.group(2) not in ("\n", "\r", "\r\n"):
            under = set()
    return spans


def _columns(text: str, rows: list[Row], kinds: list[str | None], profile: str, names: list[int]) -> list[Span]:
    if any(k not in (None, "?") for k in kinds):
        kinds = ["PER" if k == "?" else k for k in kinds]
    else:
        filled, hits = Counter(), Counter()
        for row in rows:
            for i, (a, b) in enumerate(row[:len(kinds)]):
                if kinds[i] and a < b:
                    filled[i] += 1
                    n = bisect_left(names, a)
                    hits[i] += n < len(names) and names[n] < b
        kinds = ["PER" if k and hits[i] >= max(1, .3 * filled[i]) else None for i, k in enumerate(kinds)]
    if profile == "dev":
        kinds = [None if k == "LOC" else k for k in kinds]

    @lru_cache(None)
    def kind(i: int, extra: int) -> str | None:
        """In a row with a cell too many or too few, nobody knows where it went wrong: both columns it could be count."""
        near = kinds[max(0, min(i, i - extra)):max(i, i - extra) + 1]
        return next(filter(None, near), None)

    return [(k, a, b) for row in rows for i, (a, b) in enumerate(row) if (k := kind(i, len(row) - len(kinds)))
            and any(c.isalnum() for c in text[a:b]) and re.sub(r"[\W_]+", " ", text[a:min(b, a + 9)]).strip().lower() not in _NO_VALUE]
