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
    r"taux(?= ?:? ?\d+[.,]\d\d(?!\d| ?%))|gagn(?:e|ais|ait|er)|total comp|pay me|paid me|(?:elle|il) touche|je touche|per[çc](?:oi[st]|evait)|earns?|irpp|irg|solde de tout compte|severance|"
    r"(?:net|base) imposable|charges? patronales?|masse salariale|heures? sup(?:p?l[ée]mentaires?|p?)?|taux horaire|hourly rate|overtime)"
    rf"{_STOP}|{_AR}(?:راتب|عرضوا علي|رواتب|مرتب(?:ات)?|[أا]جور|[أا]جر|معاش|ماهية|شهرية|شهريت|مستحقات)(?:ة|ه|ها|ي|ك|نا|هم)?{_END}|{_AR}(?:يتقاضى|[أا]تقاضى|تتقاضى|[نبي]?ي?قبض|نخلص|[اآ]خذها)[ء-ي]{{0,2}}{_END}")
# These only keep it going, and allow a bare number beside them.
_PART = re.compile(
    rf"{_START}(?i:brute?|net|nette|gross|base|basic|primes?|indemnit[ée]s?|retenues?|cotisations?|avances?|acomptes?|cessions?|panier|transport|bonus|commissions?|allowances?|deductions?|"
    r"housing|preavis|pr[ée]avis|notice|leave|cong[ée]s|cnss|cnas|cnr|ss|iep|ir|is|csg|crds|mutuelle|d[ée]bit|cr[ée]dit|trimestre|total|avantage|montant|amount|virement|vir|plafonn?[ée]?)"
    rf"{_STOP}|{_AR}(?:صافي|خام|[أا]ساسي|[إا]جمالي|منحة|منح|علاوة|علاوات|بدل|بدلات|خصم|خصومات|اقتطاع|تسبقة|سلفة|مكاف[أا]ة|حوافز|مبلغ|سكن|نقل|ضمان|تأمينات|ثلاثي|دفعة){_END}")
_COIN = (r"\s?(?:[€$]|(?i:dt|tnd|dhs?|mad|da|dzd|eur|euros?|usd|sar|aed|egp|qar|kwd|bhd|omr|lyd|iqd|jod|lbp|dinars?|dirhams?|riyals?|sr|qr|kd|bd|ld|jd|ils|mru|sdg|yer|kmf|djf)(?![^\W_])|"
         r"دينار|درهم|دج|د\.|ريال|جنيه|ليرة|[أا]ورو|يورو|شيكل|فرنك|[أا]وقية)")
_NOT = r"(?!\s?(?:%|٪|(?i:h|hrs?|heures?|hours?|j|jours?|days?|ans?|mois|years?|kg|km|m2|m²|x|personnes|salari[ée]s)(?![^\W_])|ساعة|ساعات|يوم|أيام|سنة|شهر))"
_WRITTEN = r"\d{1,3}(?:[ .,'’\u066b\u066c]\d{3})+(?:[.,\u066b]\d{1,3})?|\d+[.,\u066b]\d{2,3}"
_AMOUNT = re.compile(rf"(?<![\w.,/:\-])(?<!\d )(?P<v>{_WRITTEN}|\d{{2,9}}(?={_COIN}))(?![\w]|[.,/:\-]\d| \d{{3}}(?!\d)){_NOT}")
_BARE = re.compile(rf"(?<![\w.,\u066b\u066c/:\-])(?<!\d )(?P<v>\d{{3,8}})(?![\w]|[.,\u066b\u066c/:\-]\d| \d){_NOT}")
# With these in its titles, a table of amounts is one of salaries: "matricule", or "nom" beside "net".
_STAFF = re.compile(rf"{_START}(?i:salari[ée]e?s?|employ[ée]e?s?|employees?|matricule|cnss|staff){_STOP}|{_AR}(?:موظف|[أا]جير|عامل|ضمان){_END}")
_NAME = re.compile(rf"{_START}(?i:nom|pr[ée]nom|name){_STOP}|{_AR}[اإ]سم{_END}")
_NET = re.compile(rf"{_START}(?i:net|brute?|gross){_STOP}|{_AR}(?:صافي|خام){_END}")
_LAW = re.compile(rf"{_START}(?i:smig|smag|salaire minimum|minimum wage){_STOP}|الحد ال[أا]دنى")   # everybody's
_YEAR = re.compile(r"19[5-9][1-9]|200[1-9]|20[1-3]\d")   # 1900 and 2000 are pay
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


def _titles(line: str) -> tuple[str, list[int], int]:
    """A row of titles: what stands between its cells, which columns are amounts, and how many there are."""
    if not re.search(r"\d\d", line):
        for mark in "\t;|,":
            cells = _cells(line, mark)
            if len(cells) > 1:
                return mark, [n for n, (a, b) in enumerate(cells) if b - a < 40 and (_PAY.search(line[a:b]) or _PART.search(line[a:b]))], len(cells)
    return "", [], 0


def find_salaries(text: str) -> list[tuple[int, int]]:
    """(start, end) of each amount, in order."""
    out: list[tuple[int, int]] = []
    warm, mark, columns, width = 0, "", [], 0
    for m in _UNIT.finditer(text):
        unit, at = m.group(), m.start()
        pay, part = _PAY.search(unit) is not None, _PART.search(unit) is not None
        if _LAW.search(unit) is not None:
            continue
        if not pay and warm == 0:
            staff = _STAFF.search(unit) is not None or (_NAME.search(unit) is not None and _NET.search(unit) is not None)
            if not (part and staff and _titles(unit)[1]):
                continue
            warm = 3
        found = [x.span("v") for x in _AMOUNT.finditer(unit)]
        if (pay or part) and re.search(r"[\t;|]", unit) is None:   # in a row, "421000" is the account and "1001" the number of the person
            found += [x.span("v") for x in _BARE.finditer(unit) if _YEAR.fullmatch(x.group("v")) is None and _NUMBERED.search(unit[:x.start("v")]) is None]
        if (pay or part) and not found:
            mark, columns, width = _titles(unit)
        elif columns:
            cells = _cells(unit, mark)
            if len(cells) == width:
                for n in columns:
                    whole = _NUMBER.fullmatch(unit[cells[n][0]:cells[n][1]])
                    if whole is not None:
                        a, b = whole.span("v")
                        found.append((cells[n][0] + a, cells[n][0] + b))
        last = 0
        for a, b in sorted(found, key=lambda x: (x[0], -x[1])):
            if a >= last:
                out.append((at + a, at + b))
                last = b
        warm = 3 if pay or (part and warm > 0) else warm if found else warm - 1
        if warm == 0:
            columns = []
    return out
