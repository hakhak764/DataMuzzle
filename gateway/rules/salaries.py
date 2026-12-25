# SPDX-License-Identifier: MIT
"""Salaries and the other amounts of a payslip, in French, Arabic and English. Off by default: an AI can't compute with a hidden amount.

An amount has no shape of its own, so what stands around it decides. A sentence or line that speaks of pay is "warm", and so are the lines
after it for as long as they hold amounts: the rows of a list of salaries, the lines of a payslip. In a warm line everything written as an
amount is hidden; in a column with a title such as "Net", every number is.
"""
import re

_START, _STOP = r"(?<![^\W\d_])", r"(?![^\W\d_])"
_AR, _END = r"(?<![ء-ي])(?:[وبلف]|لل)?(?:ال)?", r"(?![ء-ي])"
# These words start it.
_PAY = re.compile(
    rf"{_START}(?i:salaires?|salariale?s?|salaries|salary|r[ée]mun[ée]rations?(?! (?:dues? au|du) personnel)|r[ée]mun[ée]r[ée]e?s?|appointements|(?<!je )(?<!tu )(?<!il )(?<!on )(?<!qui )paies?|paye de|payslips?|payrolls?|wages?|"
    r"(?:gross|net|monthly|base|basic) pay|(?<!poids )net [^\n]{0,30}\bbrute?|(?<!poids )brut [^\n]{0,30}\bnet|valeur mensuelle|S21\.G00\.5[0-4]\.\d+|m[ou]ratt?ab[iy]?|rateb[iy]?|chahri[yt]\w*|"
    r"taux(?= ?:? ?\d+[.,]\d\d(?!\d| ?%))|gagn(?:e|ais|ait|er)|total comp|net (?:[àa] payer|to pay)|take[- ]home|(?:mon|ton|son|leur) net|augmentation (?:de|du|salariale)|pay rise|raise of|annual package|package annuel|13 ?[èe]me mois|treizi[èe]me mois|"
    r"primes? (?:de |d['’]|du )(?:l['’]a[ïi]d|rendement|transport|panier|anciennet[ée]|responsabilit[ée]|pr[ée]sence|fin d['’]ann[ée]e|nuit|scolarit[ée]|risque professionnel)|pay me|paid me|(?:elle|il) touche|je touche|per[çc](?:oi[st]|evait)|earns?|irpp|irg|solde de tout compte|severance|"
    r"(?:net|base) imposable|charges? patronales?|masse salariale|heures? sup(?:p?l[ée]mentaires?|p?)?|taux horaire|hourly rate|overtime)"
    rf"{_STOP}|{_AR}(?:(?:راتب|رواتب|مرتب|مرتبات|معاش|معاشات|[أا]جور|شهريت|ماهيت|مستحقات)(?:ه|ها|ي|ك|نا|هم)?|[أا]جر(?:ا|ه|ها|ك|هم|ي(?= (?:هو|الشهري|اليومي|الصافي|الخام|\d)))?|(?<!سيارة )(?<!سيارات )(?<!سيارة ال)(?<!سيارات ال)[أا]جرة|شهرية|عرضوا علي){_END}|{_AR}(?:يتقاضى|[أا]تقاضى|تتقاضى|[نبي]?ي?قبض|نخلص|[اآ]خذها)[ء-ي]{{0,2}}{_END}")
# These only keep it going, and allow a bare number beside them.
_PART = re.compile(
    rf"{_START}(?i:brute?|net|nette|gross|base|basic|primes?|indemnit[ée]s?|retenues?|cotisations?|avances?|acomptes?|cessions?|panier|transport|bonus|commissions?|allowances?|deductions?|"
    r"housing|preavis|pr[ée]avis|notice|leave|cong[ée]s|cnss|cnas|cnr|ss|iep|ir|is|csg|crds|mutuelle|d[ée]bit|cr[ée]dit|trimestre|total|avantage|montant|amount|virement|vir|plafonn?[ée]?)"
    rf"{_STOP}|{_AR}(?:صافي|خام|[أا]ساسي|[إا]جمالي|منحة|منح|علاوة|علاوات|بدل|بدلات|خصم|خصومات|اقتطاع|تسبقة|سلفة|مكاف[أا]ة|حوافز|مبلغ|سكن|نقل|ضمان|تأمينات|ثلاثي|دفعة){_END}")
_COIN = (r"\s?(?:[€$]|(?i:dt|tnd|dhs?|mad|da|dzd|eur|euros?|usd|sar|aed|egp|qar|kwd|bhd|omr|lyd|iqd|jod|lbp|dinars?|dirhams?|riyals?|sr|qr|kd|bd|ld|jd|ils|mru|sdg|yer|kmf|djf)(?![^\W_])|"
         r"دينار|درهم|دج|د\.|ريال|جنيه|ليرة|[أا]ورو|يورو|شيكل|فرنك|[أا]وقية)")
_NOT = r"(?!\s?(?:%|٪|(?i:h|hrs?|heures?|hours?|j|jours?|days?|ans?|mois|years?|kg|km|m2|m²|x|personnes|salari[ée]s)(?![^\W_])|ساعة|ساعات|يوم|أيام|سنة|شهر))"
_ALONE = r"(?<![\w/\-])(?<!\d[.,\u066b\u066c:])(?<!\d )"   # what stands before a number of its own
_WRITTEN = r"\d{1,3}(?:[ .,'’\u066b\u066c]\d{3})+(?:[.,\u066b]\d{1,3})?|\d{1,7}[.,\u066b]\d{2,3}"
_AMOUNT = re.compile(rf"{_ALONE}(?P<v>(?:{_WRITTEN}|\d{{2,9}})(?={_COIN})|(?:{_WRITTEN})(?![\w]|[.,/:\-]\d| \d{{3}}(?!\d))|\d{{1,3}}(?:[.,]\d)?\s?(?:[kK](?=€|(?![^\W_]))|(?i:mille|thousand)|[أا]لف|[آا]لاف)){_NOT}")
_BARE = re.compile(rf"{_ALONE}(?P<v>\d{{3,6}}\s?[\-–]\s?\d{{3,6}}|\d{{3,8}})(?![\w]|[.,\u066b\u066c/:\-]\d| \d){_NOT}")
_TOLD = re.compile(rf"\d(?:{_COIN})?[ (]{{1,2}}(?i:nets?|brute?s?|gross)(?! de |[^\W_])")   # "1 800 DT net"
# With these in its titles, a table of amounts is one of salaries: "matricule", or "nom" beside "net".
_STAFF = re.compile(rf"{_START}(?i:salari[ée]e?s?|employ[ée]e?s?|employees?|matricule|cnss|staff){_STOP}|{_AR}(?:موظف|[أا]جير|عامل|ضمان){_END}")
_NAME = re.compile(rf"{_START}(?i:nom|pr[ée]nom|name){_STOP}|{_AR}[اإ]سم{_END}")
_NET = re.compile(rf"{_START}(?i:net|brute?|gross){_STOP}|{_AR}(?:صافي|خام){_END}")
_LAW = re.compile(rf"{_START}(?i:smig|smag|salaire minimum|minimum wage|plafond){_STOP}|الحد ال[أا]دنى|{_AR}سقف{_END}")   # what the law says is nobody's secret
_YEAR = re.compile(r"(?:(?:19[5-9][1-9]|200[1-9]|20[1-3]\d)(?:\s?[\-–]\s?)?)+")   # 1900 and 2000 are pay
# a line, or a sentence of it; "M." ends none
_UNIT = re.compile(r"(?:[^\n.!?؟]|(?<![^\W\d_]{3})\.|[.!?؟](?!\s))+")
_NUMBERED = re.compile(r"(?i)(?:n[°ºo]\.?|num[ée]ro|ref|art(?:\.|icle)|page|compte|ligne|rubrique|code|form|section|رقم|عدد|حساب|المادة|الفصل|نموذج|سطر)\s*:?\s*$")
_NUMBER = re.compile(r"""[\s"]*(?P<v>\d(?:[\d .,'’\u066b\u066c]*\d)?)(?:\s?[^\W\d]{1,4}\.?)?[\s"]*""")


def _cells(line: str, mark: str) -> list[tuple[int, int]]:
    """Where the cells of a row are. In "12,000" the comma stands between quotes and parts nothing."""
    out, start, quoted = [], 0, False
    for i, c in enumerate(line + mark):
        if c == '"' and mark == ",":
            quoted = not quoted
        elif c == mark and not quoted:
            out.append((start, i))
            start = i + 1
    return out


def _amount(cell: str, start: int) -> list[tuple[int, int]]:
    whole = _NUMBER.fullmatch(cell)
    if whole is None:
        return []
    a, b = whole.span("v")
    return [(start + a, start + b)]


def _titles(line: str) -> tuple[str, list[int], int]:
    """A row of titles: what stands between its cells, which columns are amounts, and how many there are."""
    if not re.search(r"\d\d", line):
        for mark in "\t;|,":
            cells = _cells(line, mark)
            if len(cells) > 1:
                return mark, [n for n, (a, b) in enumerate(cells) if b - a < 40 and _of_pay(line[a:b])], len(cells)
    return "", [], 0


def _of_pay(words: str) -> bool:
    return _PAY.search(words) is not None or _PART.search(words) is not None


def _beside(line: str, mark: str) -> list[tuple[int, int]]:
    """"Salaire de base | 1850.5 | 1100": the numbers after the words. Before them, "421000" is the account and "1001" the number of the person."""
    out, label = [], False
    for a, b in _cells(line, mark):
        cell = line[a:b]
        if _NUMBER.fullmatch(cell) is not None:
            if label and len(re.findall(r"\d", cell)) > 2 and _YEAR.fullmatch(cell.strip()) is None:
                out += _amount(cell, a)
        elif cell.strip():
            label = _of_pay(cell)
    return out


def find_salaries(text: str) -> list[tuple[int, int]]:
    """(start, end) of each amount, in order."""
    out: list[tuple[int, int]] = []
    warm, mark, columns, width = 0, "", [], 0
    for m in _UNIT.finditer(text):
        unit, at = m.group(), m.start()
        pay, part = _PAY.search(unit) is not None or _TOLD.search(unit) is not None, _PART.search(unit) is not None
        if not pay and warm == 0:
            staff = _STAFF.search(unit) is not None or (_NAME.search(unit) is not None and _NET.search(unit) is not None)
            if not (part and staff and _titles(unit)[1]):
                continue
            warm = 3
        found = [x.span("v") for x in _AMOUNT.finditer(unit)]
        cells = _cells(unit, mark) if columns else []
        marks = [c for c in "\t;|" if c in unit]
        if columns and len(cells) == width:
            if mark == ",":   # "4329798,420" is two cells
                found = []
            for n in columns:
                found += _amount(unit[cells[n][0]:cells[n][1]], cells[n][0])
        elif marks and (pay or part):
            found += _beside(unit, marks[0])
        elif pay or part or re.fullmatch(r"\s*\d+\s*", unit) is not None:   # "Net à payer" and below it "1650"
            found += [x.span("v") for x in _BARE.finditer(unit) if _YEAR.fullmatch(x.group("v")) is None and _NUMBERED.search(unit[:x.start("v")]) is None]
        titles = _titles(unit) if (pay or part) and not found else ("", [], 0)
        if titles[1]:
            mark, columns, width = titles
        last = 0
        for a, b in sorted(found, key=lambda x: (x[0], -x[1])):
            if a >= last and _LAW.search(unit[max(0, a - 60):a]) is None:
                out.append((at + a, at + b))
                last = b
        warm = 3 if pay or (part and warm > 0) else warm if found else warm - 1
        if warm == 0:
            columns = []
    return out
