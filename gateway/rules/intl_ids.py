# SPDX-License-Identifier: MIT
"""International identifiers: checksum-validated or label-gated patterns for IDs outside the Maghreb.

Each entry is (type, regex, check). `check(value) -> bool` rejects look-alikes; it gets the matched text
(or the named group "v" when the pattern has one, so a label like "QID" stays readable in the redacted text).

Rules of thumb used here:
  * a format with a checksum (IBAN mod-97, Spanish DNI/NIE letter, Italian codice fiscale, Aadhaar Verhoeff)
    may match with no label, because a random number passes the check only rarely;
  * a format with no checksum (QID, Kuwaiti civil ID, Libyan or Jordanian national number, passport numbers,
    unformatted SSN) matches only after its label, because a bare 9 to 12 digit run is usually an order or invoice.

Formats come from public descriptions of each document. All test values in this repository are invented.
"""
import re

from .bank import A_BANK, BANK_DATA
from .documents import A_PAPER_OR_A_CAR, DOCUMENTS, PLATES
from .labelled_numbers import LABELLED_NUMBERS, more_numbers
from .phones_dates import WITH_CODE, more_dates

# ---------------------------------------------------------------- IBAN (every registry country, mod-97)
# ISO 13616 lengths per country (SWIFT IBAN registry). A country missing here is not matched by the generic rule.
IBAN_LEN = {
    "AD": 24, "AE": 23, "AL": 28, "AT": 20, "AZ": 28, "BA": 20, "BE": 16, "BG": 22, "BH": 22, "BI": 27, "BR": 29,
    "BY": 28, "CH": 21, "CR": 22, "CY": 28, "CZ": 24, "DE": 22, "DJ": 27, "DK": 18, "DO": 28, "EE": 20, "EG": 29,
    "ES": 24, "FI": 18, "FK": 18, "FO": 18, "FR": 27, "GB": 22, "GE": 22, "GI": 23, "GL": 18, "GR": 27, "GT": 28,
    "HR": 21, "HU": 28, "IE": 22, "IL": 23, "IQ": 23, "IS": 26, "IT": 27, "JO": 30, "KW": 30, "KZ": 20, "LB": 28,
    "LC": 32, "LI": 21, "LT": 20, "LU": 20, "LV": 21, "LY": 25, "MC": 27, "MD": 24, "ME": 22, "MK": 19, "MN": 20,
    "MR": 27, "MT": 31, "MU": 30, "NI": 28, "NL": 18, "NO": 15, "OM": 23, "PK": 24, "PL": 28, "PS": 29, "PT": 25,
    "QA": 29, "RO": 24, "RS": 22, "RU": 33, "SA": 24, "SC": 31, "SD": 18, "SE": 24, "SI": 19, "SK": 24, "SM": 27,
    "SO": 23, "ST": 25, "SV": 28, "TL": 23, "TN": 24, "TR": 26, "UA": 29, "VA": 22, "VG": 24, "XK": 20, "YE": 30,
}


def iban_ok(value: str) -> bool:
    s = re.sub(r"[\s\-]", "", value).upper()
    if len(s) < 15 or IBAN_LEN.get(s[:2]) != len(s) or not s[2:4].isdigit():
        return False
    rearranged = s[4:] + s[:4]
    try:
        return int("".join(str(int(c, 36)) for c in rearranged)) % 97 == 1
    except ValueError:
        return False


# ---------------------------------------------------------------- Spain: DNI / NIE (mod-23 letter)
_DNI_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"


def dni_ok(value: str) -> bool:
    s = re.sub(r"[\s\-.]", "", value).upper()
    if len(s) != 9 or not s[-1].isalpha():
        return False
    body = {"X": "0", "Y": "1", "Z": "2"}.get(s[0], s[0]) + s[1:8]
    return body.isdigit() and _DNI_LETTERS[int(body) % 23] == s[-1]


# ---------------------------------------------------------------- Italy: codice fiscale (check character)
_CF_ODD = dict(zip("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                   [1, 0, 5, 7, 9, 13, 15, 17, 19, 21, 1, 0, 5, 7, 9, 13, 15, 17, 19, 21, 2, 4, 18, 20, 11, 3, 6, 8, 12,
                    14, 16, 10, 22, 25, 24, 23]))
_CF_EVEN = {**{str(i): i for i in range(10)}, **{c: i for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}}


def cf_ok(value: str) -> bool:
    s = value.upper()
    if len(s) != 16:
        return False
    total = sum(_CF_ODD[c] if i % 2 == 0 else _CF_EVEN[c] for i, c in enumerate(s[:15]))
    return chr(65 + total % 26) == s[15]


# ---------------------------------------------------------------- India: Aadhaar (Verhoeff)
_VD = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5], [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
       [3, 4, 0, 1, 2, 8, 9, 5, 6, 7], [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
       [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3], [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
       [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]]
_VP = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4], [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
       [8, 9, 1, 6, 0, 4, 3, 5, 2, 7], [9, 4, 5, 3, 1, 2, 6, 8, 7, 0], [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
       [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]]


def verhoeff_ok(value: str) -> bool:
    d = re.sub(r"\D", "", value)
    if len(d) != 12:
        return False
    c = 0
    for i, ch in enumerate(reversed(d)):
        c = _VD[c][_VP[i % 8][int(ch)]]
    return c == 0


# ---------------------------------------------------------------- US SSN (area / group / serial rules)
def ssn_ok(value: str) -> bool:
    d = re.sub(r"\D", "", value)
    return (len(d) == 9 and d[:3] not in ("000", "666") and d[0] != "9" and d[3:5] != "00" and d[5:] != "0000")


def _any(_value: str) -> bool:
    return True


_SSN_LABEL = r"(?i:\bSSN\b|social security (?:number|no\.?|#)|num[ée]ro de s[ée]curit[ée] sociale|رقم الضمان الاجتماعي)"
_PASS_LABEL = (r"(?i:\bpassport\b(?:\s+(?:number|no\.?|n[o°º]\.?|#|nr\.?))?|\bpasseport\b|\bpasaporte\b|\bpassaporto\b|"
               r"\breisepass(?:-?nr\.?|nummer)?|رقم جواز (?:ال)?سفر|جواز (?:ال)?سفر\w*(?:\s+رقم)?)")
# national numbers with no checksum: a label is required (Gulf, Libya, Levant, Egypt, generic English / French)
_NATNUM_LABEL = (r"(?i:\bQID\b|\bQatar(?:i)? ID\b|\bcivil (?:ID|number)\b|\bCPR\b|\bnational (?:ID|identity|identification|number|no\.?)\b|"
                 r"\b(?:ID|identity) (?:card )?(?:number|no\.?)\b|\biqama\b|\bresident ID\b|num[ée]ro (?:d.identit[ée]|national)|"
                 r"\bAadhaar\b|الرقم الوطني|الرقم الشخصي|الرقم المدني|البطاقة المدنية|رقم الهوية|بطاقة الهوية|رقم الإقامة|رقم الاقامة|"
                 r"الرقم القومي|السجل المدني|رقم السجل)")

OLDER_PATTERNS = [
    *WITH_CODE,   # phones with a country code, birth dates
    # labelled first: the label decides the type even where an unlabelled rule would also fit the digits
    ("NATID", re.compile(_SSN_LABEL + r"[^\d\n]{0,12}?(?P<v>(?<!\d)\d{3}[\s\-]?\d{2}[\s\-]?\d{4})(?!\d)"), ssn_ok),
    ("PASSPORT", re.compile(_PASS_LABEL + r"[^A-Z0-9\n]{0,14}?(?P<v>(?<![A-Z0-9])(?=[A-Z0-9]*\d)(?=[A-Z0-9]*[A-Z])?[A-Z0-9]{6,9})(?![A-Za-z0-9])"), _any),
    ("NATID", re.compile(_NATNUM_LABEL + r"[^\d\n]{0,25}?(?P<v>(?<!\d)\d(?:[\s\-]?\d){7,14})(?!\d)"), _any),   # up to 15 digits: UAE 784-YYYY-NNNNNNN-N
    # unlabelled, checksum-validated
    ("NATID", re.compile(r"(?<!\d)(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?![\d\-])"), ssn_ok),   # US SSN, dashed only
    ("NATID", re.compile(r"(?<![A-Za-z0-9])(?!BG|GB|NK|KN|TN|NT|ZZ)[A-CEGHJ-PR-TW-Z][A-CEGHJ-NPR-TW-Z]\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D](?![A-Za-z0-9])"), _any),   # UK NINO
    ("NATID", re.compile(r"(?<![A-Za-z0-9])[XYZ][\s\-]?\d{7}[\s\-]?[A-Z](?![A-Za-z0-9])"), dni_ok),   # Spain NIE
    ("NATID", re.compile(r"(?<![A-Za-z0-9])\d{8}[\s\-]?[A-Z](?![A-Za-z0-9])"), dni_ok),                # Spain DNI
    ("NATID", re.compile(r"(?<![A-Za-z0-9])[A-Z]{6}[\dLMNP-V]{2}[A-EHLMPRST][\dLMNP-V]{2}[A-Z][\dLMNP-V]{3}[A-Z](?![A-Za-z0-9])"), cf_ok),   # Italy CF
    ("NATID", re.compile(r"(?<![\w\-] )(?<![\w\-])[2-9]\d{3} \d{4} \d{4}(?![\w\-])(?! [\w\-])"), verhoeff_ok),   # Aadhaar, spaced 4-4-4, not inside a longer grouped run
    # IBAN: see find_intl_ids (cut at the country's registry length, then mod-97)
]
# company, tax, social security, employee and account numbers: only a label gives them away
INTL_PATTERNS = [*WITH_CODE, *PLATES, *BANK_DATA, *LABELLED_NUMBERS, *DOCUMENTS, *OLDER_PATTERNS[len(WITH_CODE):]]
NO_PAPERS = [x for x in INTL_PATTERNS if x not in DOCUMENTS]
NO_BANK = [x for x in INTL_PATTERNS if x not in BANK_DATA]
NEITHER = [x for x in NO_PAPERS if x not in BANK_DATA]

LISTS = {"TAXID", "COMPANYID", "SOCIALID", "STAFFID", "CLIENTID", "NATID", "PASSPORT"}   # "matricules 4512, 4513 et 4517"

_IBAN_START = re.compile(r"(?<![A-Za-z0-9])(?P<cc>[A-Z]{2})\d{2}")


_DASH = re.compile(r"[\u2010-\u2015\u2212]")


def _find_ibans(text: str):
    """IBANs of any registry country, written grouped or not. The length comes from the country code, so a following
    uppercase word ("... 9268 19 BEFORE") is not swallowed; the mod-97 check rejects look-alikes."""
    for m in _IBAN_START.finditer(text):
        want = IBAN_LEN.get(m.group("cc"))
        if not want:
            continue
        i, n = m.start(), 0
        end = None
        while i < len(text) and n < want:
            c = text[i]
            if c.isascii() and c.isalnum():
                n += 1
                i += 1
                end = i
            elif c in " -" and n >= 4 and i + 1 < len(text) and text[i + 1].isascii() and text[i + 1].isalnum():
                i += 1
            else:
                break
        if n == want and end is not None and not (end < len(text) and text[end].isascii() and text[end].isalnum()):
            if iban_ok(text[m.start():end]):
                yield m.start(), end


def find_intl_ids(text: str, older: bool = False) -> list[tuple[str, int, int]]:
    """(type, start, end) for every international identifier found; earlier patterns win overlaps. `older` leaves out LABELLED_NUMBERS."""
    text = _DASH.sub("-", text)   # also with spaces around: "12345678 – 90"
    taken = [False] * len(text)
    out = []

    def add(etype, s, e):
        if s < e and not any(taken[s:e]):
            for i in range(s, e):
                taken[i] = True
            out.append((etype, s, e))

    for s, e in _find_ibans(text):   # first: a valid IBAN's digit groups must not be read as other IDs
        add("IBAN", s, e)
    paper, bank = A_PAPER_OR_A_CAR.search(text), A_BANK.search(text)
    for etype, rx, check in OLDER_PATTERNS if older else (INTL_PATTERNS if paper else NO_PAPERS) if bank else NO_BANK if paper else NEITHER:
        for m in rx.finditer(text):
            s, e = m.span("v") if "v" in rx.groupindex else m.span()
            if check(text[s:e]):
                add(etype, s, e)
                for a, b in more_numbers(text, s, e) if etype in LISTS else more_dates(text, e) if etype == "DOB" else ():
                    if etype not in {"NATID", "PASSPORT"} or text[b - 3:b] != "000":   # "permis n° 48213 et 52000 km"
                        add(etype, a, b)
    return out
