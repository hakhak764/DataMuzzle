# SPDX-License-Identifier: MIT
"""Country identifier and phone formats used by the detector: regex patterns and checksum validators.

This file is a rule pack under the MIT licence (see gateway/rules/LICENSE), so anyone can reuse the formats freely.
The detection engine that applies them (gateway/pii.py and the rest of the gateway) stays under AGPL-3.0.
Order of PATTERNS = priority when spans overlap. A pattern with a group "v" hides only that group. All test values in this repository are invented.
"""
import re

from .phones_dates import AFTER_A_WORD, LOCAL_PHONES, MONEY

_SEP = r"[\s.\-/|_·]{0,3}"      # up to 3 separator chars: "0551 - 234 - 567", "4111/1111/1111/1111", "0551_234_567"
_SEP_P = r"[\s.\-/|_·,:]{0,3}"  # after an explicit phone prefix only, "," and ":" too ("0551,234,567"); elsewhere they are thousands/time/list separators
# letters typed for digits: "055l234567", "O551234567" (O/o -> 0, I/l -> 1). 1 char -> 1 char; used for the number patterns only
_LOOKALIKE = re.compile(r"(?<=\d)[OoIl](?=\d)|(?<!\w)[Oo](?=\d{3})|(?<=[^\W_])[\u2010\u2011](?=[^\W_])")   # and the hyphens and dashes of Word and PDF files


def _fold_lookalikes(s: str) -> str:
    return _LOOKALIKE.sub(lambda m: "0" if m.group() in "Oo" else "1" if m.group() in "Il" else "-", s)


_CC = r"(?:970|972|222|249|252|253|269|966|971|974|965|973|968|20|961|962|963|964|212|213|216|218|33|32|34|39|31|49|44|55|351|1)"  # Gulf, Egypt, Levant, Maghreb, + FR/EU/UK/US
_IBAN_CC = r"(?:SA|AE|QA|KW|BH|OM|EG|LB|JO|IQ|MA|DZ|TN|LY|FR|BE|DE|GB|ES|IT|NL)"
_NUMWORDS = (r"zero|one|two|three|four|five|six|seven|eight|nine|oh|"
             r"z[ée]ro|un|deux|trois|quatre|cinq|sept|huit|neuf|dix|onze|douze|treize|quatorze|quinze|seize|vingts?|trente|quarante|cinquante|soixante|cent|"
             r"صفر|واحد|اثنين|اثنان|إثنين|ثنين|ثلاثة|ثلاثه|تلاتة|تلاتة|ثلاث|اربعة|أربعة|أربع|اربع|خمسة|خمس|ستة|ست|سبعة|سبع|"
             r"ثمانية|ثمانيه|تمانية|ثماني|تسعة|تسع|"
             r"zéro|sifr|wahed|ithnin|tnin|thletha|tlata|arb3a|arba3a|khamsa|sitta|sab3a|tmanya|tes3a|tis3a")
PATTERNS = [  # order = priority when spans overlap
    ("EMAIL", re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),   # a sentence's final "." stays outside the mask   # lookbehind: one scan per run, not one per start (was O(n^2))
    ("EMAIL", re.compile(r"(?<![\w.+-])[\w.+-]+\s*[\[(]\s*(?:at|arobase)\s*[\])]\s*[\w-]+(?:\s*[\[(]\s*(?:dot|point)\s*[\])]\s*[\w-]+)+", re.I)),
    ("TAXID", re.compile(r"(?<![\w/])\d{6,7}\s*/?\s*[A-Za-z]\s*/\s*[A-Za-z]\s*/\s*\d{3}(?!\d)")),   # Tunisia matricule fiscal
    # Tunisia (formats from public descriptions; all test values are invented)
    ("TAXID", re.compile(r"(?<![\w/])\d{7}\s*/?\s*[A-HJ-NP-TV-Z]\s*/\s*[ABDNP]\s*/\s*[MPCNE]\s*/\s*\d{3}(?!\d)")),   # 4-part matricule fiscal 1234567/A/B/M/000
    ("TAXID", re.compile(r"(?i:matricule fiscale?|identifiant fiscal|m\.?f\.?|المعرف الجبائي|المعرّف الجبائي)\s*[:\-]?\s*\d{7}\s*/?\s*[A-HJ-NP-TV-Z](?![A-Za-z])")),   # short form needs its label
    ("NATID", re.compile(r"(?i:\bCIN\b|بطاقة (?:ال)?تعريف(?: الوطنية)?|carte d.identit[ée])\W{0,12}(?:(?:n[°o]|numéro|رقم)\W{0,6})?\d{8}(?!\d)")),   # CIN of any first digit, after its label
    ("NATID", re.compile(r"(?:\bCIN\b|\bCNIE\b|(?i:carte nationale|البطاقة الوطنية))\W{0,12}(?:(?i:n[°o]|numéro|رقم)\W{0,6})?[A-Z]{1,2}\s?\d{5,6}(?![\dA-Za-z])")),   # Morocco CIN/CNIE: 1-2 letters + digits, after its label
    ("DOB", re.compile(r"(?i:\bn[ée]e? le|date de naissance|date of birth|\bDOB\b|born on|تاريخ (?:ال)?(?:ميلاد(?:ه|ها|ي|ك)?|ولادة|ولادت(?:ه|ها|ي|ك))|من مواليد|(?:ال)?مولودة? (?:في|بتاريخ|يوم))\s*:?\s*"
                       r"(?:\d{1,2}[/.\-]\d{1,2}[/.\-](?:19|20)?\d{2}|(?:19|20)\d{2}-\d{2}-\d{2})(?!\d)")),   # date of birth, only after its label
    ("PLATE", re.compile(r"(?i)(?<!\d)\d{1,4}\s*(?:(?:تونس|TUN)\s*\d{1,4}(?!\d)|TU\s*\d{1,4}(?!\d|/\d\d/\d\d))")),   # Tunisian plate: serial, تونس / TUN / TU, number
    ("PLATE", re.compile(r"(?<![A-Za-z])RS\s*\d{5,6}(?!\d)")),   # régime suspensif plates
    ("IBAN", re.compile(r"\b" + _IBAN_CC + r"\d{2}(?:\s?[A-Z0-9]){11,30}\b", re.I)),
    # Brazil: CPF / CNPJ (check digits validated below), formatted first
    ("CPF", re.compile(r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)")),
    ("CNPJ", re.compile(r"(?<!\d)\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}(?!\d)")),
    # national IDs
    ("NATID", re.compile(r"(?<!\d)[12]\s?\d{2}\s?(?:0[1-9]|1[0-2]|[2-9]\d)\s?(?:\d{2}|2[AB])\s?\d{3}\s?\d{3}\s?\d{2}(?!\d)")),   # French NIR (15)
    ("NATID", re.compile(r"(?<!\d)784-?\d{4}-?\d{7}-?\d(?!\d)")),        # UAE Emirates ID (also run before the labelled-number rule, see pii.detect)
    ("NATID", re.compile(r"(?<!\d)[23]\d{13}(?!\d)")),                    # Egypt national ID (14)
    ("CARD", re.compile(r"(?<!\d)(?:\d" + _SEP + r"){12,18}\d(?!\d)")),
    ("RIB", re.compile(r"(?<!\d)(?:\d" + _SEP + r"){19}\d(?!\d)")),
    # phones: international, then local mobile formats
    ("PHONE", re.compile(r"(?:\+|00)" + _CC + r"(?:\s?\(0\))?" + _SEP_P + r"\d(?:" + _SEP_P + r"\d){6,10}(?!\d)")),
    ("PHONE", re.compile(r"(?<![\d.,])(?<!\d-)0[1-9](?:(?: \d\d){4}|(?:\.\d\d){4}|(?:-\d\d){4})(?!\d)")),   # France, Morocco, in pairs: 01 42 68 53 00
    *[(etype, rx) for etype, rx, _ in LOCAL_PHONES],   # the 22 Arab countries
    ("PHONE", re.compile(r"(?<!\d)0(?:5\d|1[0125]|[67]" + _SEP_P + r"\d)(?:" + _SEP_P + r"\d){7,8}(?!\d)")),  # SA/AE 05x, EG 01x, MA 06/07
    ("PHONE", re.compile(r"(?<!\d)09[1-5]" + _SEP_P + r"\d(?:" + _SEP_P + r"\d){6}(?!\d)")),   # Libya mobile 091-095 + 7 digits
    ("PHONE", re.compile(r"(?<!\d)\(0\d{2}\)[\s.\-]?\d{3}[\s.\-]?\d{4}(?!\d)")),              # local with bracketed prefix: (055) 123 4567
    ("PHONE", re.compile(r"(?<![\d+])(?:966|971)5\d{8}(?!\d)")),                              # Gulf mobile written without "+": 966551234567
    ("PHONE", re.compile(r"(?<![\d+])(?:\+?1[\s.\-])?(?:\(\d{3}\)\s?|\d{3}[\s.\-])\d{3}[\s.\-]\d{4}(?!\d)")),   # US/CA: (415) 555-2671, 415-555-2671
    ("NATID", re.compile(r"(?<!\d)[12]\d{9}(?!\d)")),                     # Saudi national ID / iqama (10)
    ("PHONE", re.compile(r"(?<!\d)(?<!0x)(?<!(?:19|20)\d\d-)(?!\d\d[ .]\d{3}[ .]\d{3},\d{1,3}(?!\d|,[^\W\d_]| \d{3}| (?:rue|av)))(?!(?<=\d[/.\-])(?:19|20)\d\d(?!\d))(?!(?:19|20)\d\d-\d{4}(?!\d))(?!\d\d[-/.]\d\d[-/.](?:19|20)\d\d(?!\d))(?!(?:19|20)\d\d[-/.]\d\d[-/.]\d\d)(?!(?:19|20)\d\d\s?/\s?\d{3,4}(?!\d))[2-9](?:" + _SEP + r"\d){7}(?!\d)" + MONEY)),  # Tunisia 8-digit (also spaced out)
    ("NATID", re.compile(r"(?<!\d)[01]\d{7}(?!\d)")),                     # Tunisia CIN (8)
    ("PHONE", re.compile(r"(?<!\d)\(\d{2}\)\s?9?\d{4}-?\d{4}(?!\d)")),             # Brazil local: (11) 91234-5678
    *[(etype, rx) for etype, rx, _ in AFTER_A_WORD],   # "Tél. : 3215230"
    ("CPF", re.compile(r"(?<!\d)\d{11}(?!\d)")),                                  # raw CPF, accepted only if check digits match
    # fail-closed catch-alls: long digit runs written one digit at a time, or spelled out in words
    ("NUMSEQ", re.compile(r"(?<!\d)(?:\d[\s.\-]){7,}\d(?!\d)")),
    ("SPOKEN_NUMBER", re.compile(r"(?<![\w])(?:(?:" + _NUMWORDS + r")[\s,.\-]+){5,}(?:" + _NUMWORDS + r")(?![\w])", re.I)),
]


def _cpf_ok(d: str) -> bool:
    if len(d) != 11 or d == d[0] * 11:
        return False
    for n in (9, 10):
        total = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if int(d[n]) != (total * 10 % 11) % 10:
            return False
    return True


def _cnpj_ok(d: str) -> bool:
    if len(d) != 14 or d == d[0] * 14:
        return False
    for n, w in ((12, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]), (13, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])):
        r = sum(int(d[i]) * w[i] for i in range(n)) % 11
        if int(d[n]) != (0 if r < 2 else 11 - r):
            return False
    return True


def _luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0
