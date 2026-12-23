"""Tables (CSV, TSV, Markdown): the label of a value stands at the top of its column, not next to it.

The detector needs a label to recognise a password, a passport or a Moroccan CIN, and reads it beside the value. In
"user,password" it sees none, so this module masks whole columns whose title says what they hold.
"""
import re

Span = tuple[str, int, int]

_TITLES = {   # the first match wins; titles are compared in lower case, with punctuation read as spaces
    "EMAIL": r"e ?mails?|courriel|البريد(?: الإلكتروني| الالكتروني)?",
    "SECRET": r"pass ?words?|passwd|pwd|passcode|mot de passe|mdp|secret(?: key)?|api ?key|(?:access |auth )?token|pin(?: code)?|"
              r"كلمة (?:ال)?(?:مرور|سر)|الرقم السري",
    "CARD": r"card (?:number|no|n)|credit card|num[ée]ro de carte|carte bancaire|رقم البطاقة البنكية",
    "ACCOUNT": r"iban|rib|account (?:number|no|n)|bank account|(?:num[ée]ro|n) de compte|compte bancaire|رقم الحساب|(?:ال)?[آا]يبان",
    "PASSPORT": r"passport|passeport|pasaporte|(?:رقم )?جواز(?: السفر| سفر)?|رقم الجواز",
    "NATID": r"cin|cnie|nin|nir|ssn|qid|cpr|iqama|civil id|emirates id|national (?:id|number)|id (?:card )?(?:number|no)|"
             r"identity (?:number|card)|carte (?:nationale|d identit[ée])|num[ée]ro d identit[ée]|(?:رقم )?(?:ال)?هوية(?: الوطنية)?|"
             r"الرقم (?:الوطني|القومي|المدني|الشخصي)|(?:رقم )?بطاقة التعريف(?: الوطنية)?|رقم (?:البطاقة|الإقامة|الاقامة)",
    "TAXID": r"matricule fiscale?|tax (?:id|number)|المعرف الجبائي",
    "PHONE": r"(?:tele)?phones?|t[ée]l(?:[ée]phone)?|mobile|gsm|cell|whats ?app|fax|(?:رقم )?(?:ال)?(?:هاتف|جوال|محمول)|موبايل",
    "DOB": r"birth ?da(?:y|te)|date of birth|dob|date (?:de )?naissance|n[ée]e? le|تاريخ (?:الميلاد|الولادة|الازدياد)",
    "PER": r"(?:full|first|last|family|middle|customer|client|patient|employee|student|contact|user) ?name|surname|pr[ée]noms?|"
           r"nom (?:complet|de famille|et pr[ée]nom|(?:du |de la |de l )?(?:client|patient|employ|contact)\w*)|"
           r"الاسم(?: الكامل| و ?اللقب)?|الإسم|اللقب|اسم (?:العميل|الحريف|المريض|الموظف|الزبون|الطالب)",
    "LOC": r"(?<!ip )(?<!mac )(?<!web )address|adresse(?! ip| mac| web)|(?:ال)?عنوان",
}
_TITLES = {kind: re.compile(rf"(?<!\w)(?:{rx})(?!\w)") for kind, rx in _TITLES.items()}
# Persons in one table, products in another: these count only next to another personal column, or when the detector
# recognises names in the column.
_MAYBE_NAME = re.compile(r"(?<!\w)(?:names?|noms?|clients?|customers?|patients?|employees?|contacts?|agents?|اسم|العميل|الحريف|المريض|الموظف)(?!\w)")
_NO_VALUE = {"n a", "na", "null", "none", "nan", "true", "false", "yes", "no", "oui", "non", "نعم", "لا"}


def _plain(title: str) -> str:
    return re.sub(r"[\W_]+", " ", title).strip().lower()


def _rows(text: str, start: int, delimiter: str) -> list[list[tuple[int, int]]]:
    """Where each cell's content starts and ends. Quoted cells may hold the delimiter and line ends, as in a CSV."""
    d = re.escape(delimiter)
    cell = re.compile(rf' *"((?:[^"]|""){{0,2000}}+)" *(?=[{d}\r\n]|\Z)|([^{d}\r\n]*)')
    rows, row, i = [], [], start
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
        rows.append(row)
        row = []
        line_end = re.compile(r"(?:\r\n|\r|\n)+").match(text, i)
        if not line_end or line_end.end() >= len(text):
            return rows
        i = line_end.end()


def _titles(line: str) -> tuple[str, list[str]] | None:
    delimiter = max("\t;|,", key=line.count)
    if not line.count(delimiter):
        return None
    titles = [_plain(t) for t in line.split(delimiter)]
    return (delimiter, titles) if all(len(t) <= 40 for t in titles) else None


def table_spans(text: str, profile: str, found: list[Span]) -> list[Span]:
    """The cells of every column whose title names personal data or a secret. found: what the detector recognised."""
    start = int(text.startswith("\ufeff"))
    for _ in range(5):   # the titles may follow a line or two of introduction
        line = re.compile(r"[^\r\n]*").match(text, start)
        head = _titles(line.group())
        if head:
            spans = _columns(text, start, *head, profile, found)
            if spans:
                return spans
        line_end = re.compile(r"[\r\n]+").match(text, line.end())
        if not line_end:
            break
        start = line_end.end()
    return []


def _columns(text: str, start: int, delimiter: str, titles: list[str], profile: str, found: list[Span]) -> list[Span]:
    kinds = {i: next((k for k, rx in _TITLES.items() if rx.search(t)), None) for i, t in enumerate(titles)}
    maybe = {i for i, t in enumerate(titles) if not kinds[i] and _MAYBE_NAME.search(t)}
    kinds = {i: k for i, k in kinds.items() if k}
    if not kinds and not maybe:
        return []
    rows = _rows(text, start, delimiter)[1:]
    sample = rows[:20]
    if not sample or sum(len(r) == len(titles) for r in sample) < .8 * len(sample):
        return []   # prose with commas, not a table
    if kinds:
        kinds |= {i: "PER" for i in maybe}
    elif maybe:
        names = {s for k, s, _ in found if k == "PER"}
        for i in maybe:
            cells = [r[i] for r in rows if len(r) > i and r[i][0] < r[i][1]]
            if sum(a in names for a, _ in cells) >= max(1, .3 * len(cells)):
                kinds[i] = "PER"
    if profile == "dev":
        kinds = {i: k for i, k in kinds.items() if k != "LOC"}
    return [(kinds[i], a, b) for r in rows for i, (a, b) in enumerate(r)
            if i in kinds and any(c.isalnum() for c in text[a:b]) and _plain(text[a:b]) not in _NO_VALUE]
