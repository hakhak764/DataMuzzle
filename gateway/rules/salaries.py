# SPDX-License-Identifier: MIT
"""Salaries and the other amounts of a payslip, in French, Arabic and English. Off by default: an AI can't compute with a hidden amount.

An amount has no shape of its own, so what stands around it decides. A sentence or line that speaks of pay is "warm", and so are the lines
after it for as long as they hold amounts: the rows of a list of salaries, the lines of a payslip. In a warm line everything written as an
amount is hidden; in a column with a title such as "Net", every number is. What is said of an invoice, or of everybody ("le SMIG"), stays.
"""
import re

_START, _STOP = r"(?<![^\W\d_])", r"(?![^\W\d_])"
_AR, _END = r"(?<![ء-ي])[وف]?(?:[بلك]|لل)?(?:ال)?", r"(?![ء-ي])"
_OF = r"(?:de |d['’]|du |des |pour )?(?:l['’]|la |le )?"
# These words start it.
_PAY = re.compile(
    rf"{_START}(?i:salaires?|salariale?s?|salaries|salary|r[ée]mun[ée]rations?(?! (?:dues? au|du) personnel)|r[ée]mun[ée]r[ée]e?s?|appointements|(?<!\bje )(?<!\btu )(?<!\bil )(?<!\bon )(?<!\bqui )paies?|paye de|payslips?|payrolls?|wages?|"
    r"(?:gross|net|monthly|base|basic|hourly|daily|weekly|annual|take home|(?:his|her|my|your|their|[^\W\d]+'s) (?:net )?) ?pay(?! attention)|(?<!poids )net [^\n]{0,30}\bbrute?|(?<!poids )brut [^\n]{0,30}\bnet|valeur mensuelle|S21\.G00\.5[0-4]\.\d+|m[ou]ratt?ab[iy]?|rateb[iy]?|chahri[yt]\w*|"
    r"taux(?= ?:? ?\d+[.,]\d\d(?!\d| ?%))|gagn(?:e|es|ais|ait|er)|total comp|ctc|(?:mon|ton|son|leur) net|se verse(?:nt)?|augmentation (?:de|du|salariale)|pay rise|raise of|annual package|package annuel|package(?= ?: ?\d)|fixe (?:de|brut|annuel|mensuel)|13 ?[èe]me mois|treizi[èe]me mois|[ée]l[ée]ments variables|"
    rf"primes? {_OF}(?:a[ïi]d|rendement|transport|panier|anciennet[ée]|responsabilit[ée]|pr[ée]sence|fin d['’]ann[ée]e|nuit|scolarit[ée]|risque professionnel)|"
    rf"indemnit[ée]s? {_OF}(?:fin de contrat|fin de carri[èe]re|licenciement|d[ée]part|pr[ée]avis|cong[ée]s|compensatrice|panier|transport|logement|repas|journali[èe]res?|retraite|repr[ée]sentation|rupture|chômage)|"
    r"ijss|cong[ée]s pay[ée]s|gratification|tjm|(?:taux|tarif) (?:journalier|horaire)|pensions? (?:de|nette?|brute?|alimentaire|is|of|payment)|pay me|paid me|(?:elle|il|je|tu|on) touches?|per[çc](?:oi[st]|evait)|earns?|irpp|irg|solde de tout compte|severance|"
    r"(?:he|she|they|i|we) makes?(?= ?[$€£]?\d)|(?:his|her|their|my|your|total|annual|base) compensation|(?:hourly|day|daily) rate|end[ -]of[ -]service|gratuity (?:for|of|due)|stipend|ytd|ote|commissions? (?:due|earned|[^\n]{0,30}(?:commercial|vendeur|vendeuse))|"
    r"(?:performance|annual|signing|sign-on|year-end|quarterly|retention|holiday) bonus|bonus (?:approved|for|of)|"
    r"(?:net|base) imposable|charges? patronales?|masse salariale|heures? sup(?:p?l[ée]mentaires?|p?)?|overtime)"
    rf"{_STOP}|{_AR}(?:(?:راتب|رواتب|مرتب|مرتبات|معاش|معاشات|[أا]جور|شهريت|ماهيت|مستحقات)(?:ه|ها|ي|ك|نا|هم|و)?|[أا]جر(?:ا|ه|ها|ك|هم|ي(?= (?:هو|الشهري|اليومي|الصافي|الخام|\d)))?|(?<!سيارة )(?<!سيارات )(?<!سيارة ال)(?<!سيارات ال)[أا]جرة|"   # مرتبة is a rank, أجري "was held"
    rf"شهرية|عرضوا علي|علاوة(?! على)|علاوات|عمولة|مستحق له|(?:مكاف[أا]ة|تعويض|تعويضات) (?:نهاية|ترك|ال[إا]جاز|الفصل|الطرد|العطل)[ء-ي]*|(?:ساعات|الساعات)(?: العمل)? (?:ال)?[إا]ضافية|سعر (?:اليوم|الساعة)){_END}|"
    rf"{_AR}(?:يتقاضى|[أا]تقاضى|تتقاضى|[نبي]?ي?قبض|ك?[نيت]{{0,2}}تخلص|ك?نخلص|[اآ]خذها)[ء-ي]{{0,2}}{_END}")
_DUE = re.compile(rf"{_START}(?i:net (?:[àa] payer|to pay|pay[ée]|per[çc]u|vers[ée])){_STOP}")   # of a payslip, or of an invoice
# These only keep it going, and allow a bare number beside them.
_PART = re.compile(
    rf"{_START}(?i:brute?|net|nette|gross|base|basic|primes?|indemnit[ée]s?|retenues?|ret|cotisations?|avances?|acomptes?|cessions?|panier|transport|bonus|commissions?|allowances?|deductions?|advance|"
    r"housing|pay|paid|payable|earnings|withholding|preavis|pr[ée]avis|notice|leave|cong[ée]s|absences?|cnss|cnas|cnr|ss|iep|ir|is|csg|crds|mutuelle|imp[ôo]ts?|tax|d[ée]bit|cr[ée]dit|trimestre|total|avantage|montant|amount|virement|vir|plafonn?[ée]?)"
    rf"{_STOP}|{_AR}(?:صافي|خام|[أا]ساسي|[إا]جمالي|منحة|منح|بدل|بدلات|خصم|خصومات|اقتطاع|تسبقة|سلفة|مكاف[أا]ة|حوافز|مبلغ|سكن|نقل|ضمان|تأمينات|ضريبة|غياب|ثلاثي|دفعة){_END}")
_COIN = (r"\s?(?:[€$£]|(?i:dt|tnd|dhs?|mad|da|dzd|eur|euros?|usd|sar|aed|egp|qar|kwd|bhd|omr|lyd|iqd|jod|lbp|dinars?|dirhams?|riyals?|pounds?|dollars?|sr|qr|kd|bd|ld|jd|ils|mru|sdg|yer|kmf|djf)(?![^\W_])|"
         r"دينار|درهم|دج|د\.|ريال|جنيه|ليرة|[أا]ورو|يورو|شيكل|فرنك|[أا]وقية|دولار)")
# what is counted is no money
_NOT = (r"(?!\s?(?:%|٪|(?i:h|hrs?|heures?|hours?|j|jours?|days?|ans?|mois|months?|years?|kg|km|m2|m²|personnes|people|salari[ée]s|employees|recrutements|postes|emplois|agents|travailleurs|points)(?![^\W_])|"
        r"ساعة|ساعات|يوم|[أا]يام|سنة|شهر|عامل|موظف|شخص|مليون نسمة))")
_ALONE = r"(?<![\w/])(?<![\w)]-)(?<!\d[.,:\u060c\u066b\u066c])(?!0\d)"   # what stands before a number of its own; "-85,300" has a sign, "INV-85" has not
_WRITTEN = (r"\d{1,3}(?: \d{3}){1,4}[.,\u066b]\d{1,3}|\d{1,3}(?: \d{3}){1,4}(?! ?\d)|\d{1,3}(?:\.\d{3}){1,4}(?:[,\u066b]\d{1,3})?|\d{1,3}(?:[,\u060c\u066c]\d{3}){1,4}(?:[.\u066b]\d{1,3})?|\d{1,3}(?:['’]\d{3}){1,4}(?:[.,]\d{1,3})?|"
            r"\d{1,2}(?:,\d\d){1,4},\d{3}|\d{3,7}[.,\u066b]\d(?!\d)|(?!(?:0?\d|1[0-2])[.,]20\d\d(?!\d))\d{1,7}[.,\u066b]\d{2,8}")
_THOUSANDS = r"\d{1,3}(?:[.,]\d{1,2})?\s?(?:[kKmM]\d?(?=€|(?![^\W_]))|(?i:mille|thousand|millions?)(?![^\W_])|[أا]لف|[آاأ]لاف|مليون|ملايين)"
_RANGE = r"(?:\d[\d.,]{0,8}(?:\s?[\-–]\s?| à | to )[€$£]?)?"
_AMOUNT = re.compile(rf"{_ALONE}(?P<v>{_RANGE}(?:(?:{_WRITTEN}|\d{{2,9}})(?={_COIN})|(?:{_WRITTEN})(?![\w]|[.,/:]\d|-\w)|{_THOUSANDS})){_NOT}")
_BARE = re.compile(rf"{_ALONE}(?<!\d )(?P<v>\d{{3,6}}\s?[\-–]\s?\d{{3,6}}|\d{{3,8}}|\d\d)(?![\w]|[.,\u060c\u066b\u066c/:\-]\d| \d){_NOT}")
_TOLD = re.compile(rf"\d(?:[kK]\d?|{_COIN})?[ (]{{1,2}}(?i:nets?|brute?s?|gross|(?:(?:bruts?|nets?) )?annuels?)(?! de |[^\W_])|\d{_COIN}? ?(?:de l['’]heure|/ ?h(?:eure|r|our)?(?![^\W_])|per hour|an hour)|"   # "1 800 DT net", "12,45 € de l'heure"
                   r"(?i:freelance|consultant)[^\n]{0,60}\d ?[€$£]? ?/ ?(?:jour|j|day)(?![^\W_])|(?<![^\W\d_])(?:M\.|Mr|Mme|Mlle|Mrs|Ms)\.? [^\n:\d]{2,40}: ?(?:prime|acompte|avance)")
# With these in its titles, a table of amounts is one of salaries: "matricule", or "nom" beside "net".
_STAFF = re.compile(rf"{_START}(?i:salari[ée]e?s?|employ[ée]e?s?|employees?|matricule|cnss|staff){_STOP}|{_AR}(?:موظف|[أا]جير|عامل|ضمان){_END}")
_NAME = re.compile(rf"{_START}(?i:nom|pr[ée]nom|name){_STOP}|{_AR}[اإ]سم{_END}")
_NET = re.compile(rf"{_START}(?i:net|brute?|gross){_STOP}|{_AR}(?:صافي|خام){_END}")
# What the law, the statistics or a price list says is nobody's secret.
_LAW = re.compile(rf"{_START}(?i:smig|smag|salaire minimum|minimum wage|plafond(?: de salaire)?|bar[èe]me(?: (?:de l['’])?(?:irpp|irg|ir))?|threshold|applies to the first|salaire (?:m[ée]dian|moyen)|(?:average|median) (?:salary|wage|pay)){_STOP}|الحد ال[أا]دنى(?: (?:لل|ال)?[أا]ج[ء-ي]*)?|{_AR}سقف(?: ال[أا]ج[ء-ي]*)?{_END}|متوسط (?:ال)?(?:راتب|رواتب|[أا]جور|[أا]جر)")
_SHOP = re.compile(rf"{_START}(?i:factures?|invoices?|devis|quotation|bon de commande|fournisseurs?|tva|vat|ttc|ht|timbre fiscal|logiciel|software|abonnement|subscription|formation (?!prof)){_STOP}|{_AR}(?:فاتورة|فواتير|قيمة المضافة){_END}")
_YEAR = re.compile(r"(?:(?:19[5-9][1-9]|200[1-9]|20[1-3]\d)(?:\s?[\-–]\s?)?)+|\d{1,2}[./ ]\d{1,2}[./ ](?:\d\d){1,2}")   # 1900 and 2000 are pay
# a row of a table, or a line, or a sentence of it; "M." ends none
_UNIT = re.compile(r"[^\n\t|]{0,200}[\t|][^\n]*|[^\n;]{0,60};[^\s;][^\n]*|(?:[^\n.!?؟]|(?<![^\W\d_]{3})\.|[.!?؟](?!\s))+")
_NUMBERED = re.compile(r"(?i)(?:n[°ºo]\.?|num[ée]ro|ref|r[ée]f\.?|art(?:\.|icle)|page|compte|ligne|rubrique|code|form|section|poste|bureau|ext(?:\.|ension)?|salle|matricule|mle|id|identifiant|hours?|heures?|jours?|days?|[ée]tage|ending|account|loi|d[ée]cret|t[ée]l\.?|رقم(?: [ء-ي]+)?|الساعات|عدد[^\d\n]{0,20}|حساب|المادة|الفصل|نموذج|سطر|القرار|العام|عام|سنة)\s*[:=]?\s*$")
_NUMBER = re.compile(r"""[\s"'(:=]*[\-−+]?\s?[$€£₹]?\s?(?P<v>\d(?:[\d .,'’\u060c\u066b\u066c]*\d)?)(?:\s?(?:[€$£]|[^\W\d]{1,8}\.?))?[)\s"']*""")
_CODE = re.compile(r"(?i)\s*\"?(?:n[°ºo]|num|mat|code|رقم)")
_COMMAS = re.compile(r"""[^\s,"{}:=]*(?:,[^\s,"{}:=]*){3,}""")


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


def _amount(cell: str, start: int, least: int, years: bool) -> list[tuple[int, int]]:
    """The number of a cell that holds nothing else, when it can be an amount."""
    whole = _NUMBER.fullmatch(cell)
    if whole is None:
        return []
    v, (a, b) = whole.group("v"), whole.span("v")
    digits = len(re.findall(r"\d", v))
    if digits < least or digits > 10 or re.match(r"0\d", v) is not None or (not years and _YEAR.fullmatch(v) is not None):
        return []
    return [(start + a, start + b)]


def _of_pay(words: str) -> bool:
    return _PAY.search(words) is not None or _DUE.search(words) is not None or _PART.search(words) is not None


def _titles(line: str) -> tuple[str, list[int], int]:
    """A row of titles: what stands between its cells, which columns are amounts, and how many there are."""
    for mark in "\t;|,":
        cells = _cells(line, mark)
        if len(cells) > 1 and not (mark == "," and re.search(r", |:\s*$", line) is not None):
            if any(_NUMBER.fullmatch(line[a:b]) is not None for a, b in cells):
                return "", [], 0
            return mark, [n for n, (a, b) in enumerate(cells) if b - a < 40 and _of_pay(line[a:b]) and _CODE.match(line[a:b]) is None], len(cells)
    return "", [], 0


def _bare(line: str) -> list[tuple[int, int]]:
    out = []
    for x in _BARE.finditer(line):
        a, b = x.span("v")
        if b - a == 2 and re.search(r"(?i)(?:[:=]|salaire|transport|panier|primes?|bonus|avance|acompte|retenue)\s*$", line[max(0, a - 14):a]) is None:
            continue
        if re.match(r"\s*(?:4[2-4]|6[34])\d{1,6} [^\W\d_]", line) is not None and re.search(r"\d", line[:a]) is None:   # "421 Personnel": an account
            continue
        named = re.search(r"[:=]\s*\"?$", line[max(0, a - 4):a]) is not None and _PAY.search(line[max(0, a - 24):a]) is not None   # "salary": 1985
        if (named or _YEAR.fullmatch(x.group("v")) is None) and _NUMBERED.search(line[max(0, a - 30):a]) is None:
            out.append((a, b))
    return out


def _beside(line: str, mark: str) -> list[tuple[int, int]]:
    """"Salaire de base | 1850.5 | 1100": the numbers after the words. Before them, "421000" is the account and "1001" the number of the person."""
    out, label, least = [], False, 2
    for a, b in _cells(line, mark):
        cell = line[a:b]
        if _NUMBER.fullmatch(cell) is not None:
            if label:
                out += _amount(cell, a, least, False)
        elif cell.strip():
            label = _of_pay(cell)
            least = 3 if re.search(r"(?i)heure|hour|jour|day|nombre|nb|taux|rate|ساعات|[أا]يام", cell) is not None else 2
            if label:
                out += [(a + x, a + y) for x, y in _bare(cell)]
    return out


def _decimals(line: str) -> list[tuple[int, int]]:
    return [(a, b) for a, b in _cells(line, ",") if re.fullmatch(r"\d{1,7}\.\d{2,3}", line[a:b]) is not None]


def _law(line: str, a: int) -> bool:
    """Does the amount at `a` belong to the minimum wage, a tax table or the like?"""
    before, end = line[max(0, a - 200):a], -1
    for m in _LAW.finditer(before):
        end = m.end()
    return end >= 0 and _PAY.search(before[end:]) is None


def find_salaries(text: str) -> list[tuple[int, int]]:
    """(start, end) of each amount, in order."""
    out: list[tuple[int, int]] = []
    warm, shop, mark, columns, width = 0, 0, "", [], 0
    for m in _UNIT.finditer(text):
        unit, at = m.group(), m.start()
        words = re.sub(r"[_\s]+", " ", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", unit))   # netPay, salaire_base
        pay, part = _PAY.search(words) is not None or _TOLD.search(unit) is not None, _PART.search(words) is not None
        pay = pay or (shop == 0 and _DUE.search(words) is not None)
        cells = _cells(unit, mark) if columns else []
        row = len(cells) == width or (len(cells) == width + 1 and unit[-1:] == mark)
        shop = 0 if pay else shop - 1 if shop > 0 else 0
        if _SHOP.search(unit) is not None and not (columns and row) and re.search(r"(?i)salai?r|tjm|راتب|رواتب", unit) is None:
            warm, shop, columns = 0, 12, []
            continue
        if not pay and warm == 0:
            staff = _STAFF.search(words) is not None or (_NAME.search(words) is not None and _NET.search(words) is not None)
            if not (part and staff and _titles(unit)[1]):
                continue
            warm = 3
        found = [x.span("v") for x in _AMOUNT.finditer(unit)]
        marks = [c for c in "\t|;" if c in unit and (c != ";" or re.search(r";[^\s;]", unit) is not None)]
        if columns and row:
            if mark == ",":   # "4329798,420" is two cells
                found = _decimals(unit)
            for n in columns:
                found += _amount(unit[cells[n][0]:cells[n][1]], cells[n][0], 2, True)
        elif marks and (pay or part):
            found += _beside(unit, marks[0])
        elif _COMMAS.fullmatch(unit) is not None:   # a bank's file: EDR,000123,30,4500.00,350.00
            found = _decimals(unit)
        elif pay or part or re.fullmatch(r"\s*(?:[^\W\d][^\d\n]{1,40}[\s:=])?\s*\d+\s*", unit) is not None:   # "Net à payer" and below it "1650"; a list, "Hajer 850"
            found += _bare(unit)
        titles = _titles(unit) if (pay or part) and not found else ("", [], 0)
        if titles[1]:
            mark, columns, width = titles
        last = 0
        for a, b in sorted(found, key=lambda x: (x[0], -x[1])):
            if a >= last and not _law(unit, a):
                out.append((at + a, at + b))
                last = b
        if pay or (part and warm > 0) or (columns and row):
            warm = 3
        elif len(found) == 0:
            warm -= 1
        elif warm < 3:
            warm += 1
        if warm == 0:
            columns = []
    return out
