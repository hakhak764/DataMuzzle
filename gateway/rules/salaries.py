# SPDX-License-Identifier: MIT
"""Salaries and the other amounts of a payslip, in French, Arabic and English. Off by default: an AI can't compute with a hidden amount.

An amount has no shape of its own, so what stands around it decides. A line or sentence that speaks of pay is "hot", and so are the rows
near it: the rest of the payslip, the list under "Salaires de novembre :". In a hot row every number that can be an amount is hidden, in a
hot sentence what is written as an amount or stands beside a word of pay. What is said of an invoice, or of everybody ("le SMIG"), stays.
"""
import re

_START, _STOP = r"(?<![^\W\d_])", r"(?![^\W\d_])"
_AR, _END = r"(?<![ء-ي])[وف]?(?:[بلك]|لل)?(?:ال)?", r"(?![ء-ي])"
_OF = r"(?:de |d['’]|du |des |pour )?(?:l['’]|la |le )?"
_COIN = (r"\s?(?:[€$£]|(?i:dt|tnd|dhs?|mad|da|dzd|eur|euros?|usd|sar|aed|egp|qar|kwd|bhd|omr|lyd|iqd|jod|lbp|dinars?|dirhams?|riyals?|pounds?|dollars?|sr|qr|kd|bd|ld|jd|ils|mru|sdg|yer|kmf|djf)(?![^\W_])|"
         r"دينار|درهم|دج|د\.|ريال|جنيه|ليرة|[أا]ورو|يورو|شيكل|فرنك|[أا]وقية|دولار)")
_SUM = rf"(?= [^\n\d]{{0,20}}\d[\d .,]*(?:{_COIN}|[kK]|\s?(?:nets?|bruts?|par|per|a|/|en)(?![^\W\d_])|\s*$|[,.;)] ?))"   # and then an amount
_MONTH = r"(?:janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[ûu]t|septembre|octobre|novembre|d[ée]cembre)"
# Pay, whoever says it.
_PAY = re.compile(
    rf"{_START}(?i:salaires?|salariale?s?|salaries|salary|bulletin (?:de |du )?(?:mois|{_MONTH})|r[ée]mun[ée]rations?(?! (?:dues? au|du) personnel)|r[ée]mun[ée]r[ée]e?s?|appointements|paye de|pay ?slips?|payrolls?|wages?|"
    r"(?<=[:;,(–-] )paies?(?= \d)|vir(?:ement)? paies?|paies?(?! (?:\d(?!\d?/)|une? |les? |la |des |ses |son |sa |mon |ma |moi |toi |cher |en (?:retard|esp[èe]ces|plusieurs)))|(?:on|je|nous) (?:paie|paye|payons) (?-i:[A-Z][a-zéè]+)|"
    r"(?:gross|net|monthly|base|basic|hourly|daily|weekly|annual|take[ -]home|(?:his|her|my|your|their|[^\W\d_]{2,20}'s)(?: net)?) ?pay(?! attention)|take[ -]home|(?:is|are|was|gets?|got|me|been) paid(?= [^\n]{0,20}\d)|pay me|paid me|"
    r"(?<!poids )net [^\n]{0,30}\bbrute?|(?<!poids )brut [^\n]{0,30}\bnet|(?:ce sont|en|voici) (?:les )?(?:nets|bruts)|(?:le|son|mon) (?:net|brut) (?:c|est|c['’]est)(?= ?\d)|heures (?:normales|maj\w*)|ressources mensuelles|avenant (?:de|au contrat|du contrat)|all[ -]in|valeur mensuelle|S21\.G00\.5[0-4]\.\d+|m[ou]ratt?ab[iy]?|rateb[iy]?|chahri[yt]\w*|"
    rf"taux(?= ?:? ?\d+[.,]\d\d(?!\d| ?%))|gagn(?:e|es|ais|ait|er|ent|era){_SUM}|gagn(?:e|es|ait) [^\n]{{0,16}}: ?\d|touch(?:e|es|ait|ent|era){_SUM}|(?:est|es|[ée]tait|sera) pay[ée]e?s?{_SUM}|total comp|ctc|(?:mon|ton|son|leur) net|se verse(?:nt)?|"
    r"augmentation (?:de|du|salariale)|pay rise|raise of|annual package|package annuel|package(?= ?: ?\d)|fixe (?:de|brut|annuel|mensuel)|13 ?[èe]me mois|treizi[èe]me mois|[ée]l[ée]ments variables|"
    rf"primes? {_OF}(?:a[ïi]d|rendement|transport|panier|anciennet[ée]|responsabilit[ée]|pr[ée]sence|fin d['’]ann[ée]e|nuit|scolarit[ée]|risque professionnel)|primes? de (?-i:[A-Z][a-zéè]+)|primes? (?:exceptionnelle|annuelle|mensuelle|de partage|sur objectifs?)|commissions? de (?-i:[A-Z][a-zéè]+)|(?:pigiste|vacataire|int[ée]rimaire|stagiaire|apprentie?|ouvrier|ouvri[èe]re)s?(?=[^\n]{{0,60}}\d{_COIN})|"
    rf"indemnit[ée]s? {_OF}(?:fin de contrat|fin de carri[èe]re|licenciement|d[ée]part|pr[ée]avis|cong[ée]s|compensatrice|panier|transport|logement|repas|journali[èe]res?|retraite|repr[ée]sentation|rupture|ch[ôo]mage)|"
    r"ijss|cong[ée]s pay[ée]s|gratification|tjm|ouvriers? journaliers?|(?:taux|tarif) (?:journalier|horaire)|(?:pensions?|retraite) (?:de|nette?|brute?|alimentaire|mensuelle|is|of|payment)|per[çc](?:oi[st]|evait|evra|oivent)|earns?|earned(?= [$€£]?\d)|irpp|irg|"
    r"solde de tout compte|severance|allocations? familiales?|co[ûu]t (?:total )?employeur|revenus? (?:mensuels?|nets?|annuels?)|(?:avances?|acomptes?|saisies?|oppositions?) sur (?:salaires?|paie)|honoraires vers[ée]s|(?:per[çc]u|demande|demand[ée]e?|accord[ée]e?|vers[ée]e?|prend|pris) une avance|avances? au personnel|garnishment|national insurance|paye tax|EDR(?=,)|"
    r"(?:he|she|they|i|we) (?:makes?|gets?)(?= ?[$€£]?\d)|(?:his|her|their|my|your|total|annual|base) compensation|(?:my|his|her|your|contractor|consultant)[^\n]{0,20} rate|day rate|hourly rate|end[ -]of[ -]service|gratuity (?:for|of|due)|stipend|"
    r"ytd (?:pay|gross|net|tax|earnings|wages)|ote|commissions? (?:due|earned|[^\n]{0,30}(?:commercial|vendeur|vendeuse))|(?:performance|annual|signing|sign-on|year-end|quarterly|retention|holiday) bonus|bonus (?:approved|for|of)|"
    r"(?:net|base) imposable|charges? patronales?|masse salariale|heures? sup(?:p?l[ée]mentaires?|p?)?|overtime)"
    rf"{_STOP}|(?<![^\W\d_])PAIES?{_STOP}|{_AR}(?:(?:راتب|رواتب|مرتب|مرتبات|معاش|معاشات|[أا]جور|شهريت|ماهيت)(?:ه|ها|ي|ك|نا|هم|و)?|[أا]جر(?:ا|ه|ها|ك|هم|ي(?= (?:هو|الشهري|اليومي|الصافي|الخام|\d)))?|"   # مرتبة is a rank, أجري "was held"
    rf"(?<!سيارة )(?<!سيارات )(?<!سيارة ال)(?<!سيارات ال)[أا]جرة(?! (?:ال)?(?:شحن|نقل|توصيل|تاكسي|طريق|بريد|محل|بيت|شقة))|شهرية|عرضوا علي|علاوة(?! على)|علاوات|عمولة (?:ال)?(?:مبيعات|موظف|بائع)|مستحق له|مستحقات(?:ه|ها|ي| الموظف| العامل| ال[أا]جير)|"
    rf"دخل(?:ه|ها|ي) (?:ال)?(?:شهري|سنوي|يومي)|(?:مكاف[أا]ة|تعويض|تعويضات|مستحقات) (?:نهاية|ترك|ال[إا]جاز|الفصل|الطرد|العطل)[ء-ي]*|(?:سلفة|منحة|خصم)(?= [^\n\d]{{0,20}}(?:لل)?(?:موظف|عامل|[أا]جير))|(?:ساعات|الساعات)(?: العمل)? (?:ال)?[إا]ضافية|سعر (?:اليوم|الساعة)){_END}|"
    rf"{_AR}(?:[يت]?تقاضى|[أا]تقاضى|[نبي]?ي?قبض|ك?[نيت]{{0,2}}تخلص|ك?نخلص|[اآ]خذها)[ء-ي]{{0,2}}{_END}|{_AR}(?:[يتن]?[اأ]?خذ|[يتن]كسب|[يتن]ربح|[يتن]عط[يو][ء-ي]{{0,3}})(?= [^\n\d]{{0,24}}\d[\d .,]*{_COIN})")
_TOLD = re.compile(rf"\d(?:\s?[kK]\d?\s?€?|{_COIN})?[ (]{{1,2}}(?i:(?:en )?(?:nets?|brute?s?)|gross|(?:(?:bruts?|nets?) )?annuels?|fixe)(?! de |[^\W_])|\d{_COIN}? ?(?:de l['’]heure|/ ?h(?:eure|r|our)?(?![^\W_])|per hour|an hour)|"   # "1 800 DT net", "12,45 € de l'heure"
                   r"(?i:demande|vise|propose|offre)[^\n\d]{0,20}\d+(?: ?[-–à] ?\d+)? ?[kK]|(?i:freelance|consultant|ma[çc]on)[^\n]{0,60}\d(?: ?[^\W\d_]{2,8}| ?[€$£])? ?(?:/|par|per|a) ?(?:jour|j|day)(?![^\W_])|(?<![^\W\d_])(?:M\.|Mr|Mme|Mlle|Mrs|Ms)\.? [^\n:\d]{2,40}: ?(?:prime|acompte|avance)")
_DUE = re.compile(rf"{_START}(?i:net (?:[àa] payer|to pay|pay[ée]|per[çc]u|vers[ée])|n\.?a\.?p){_STOP}")   # of a payslip, or of an invoice
# The wages of a whole company, one line among the rent and the taxes: the lines around it are not of pay.
_COSTS = re.compile(rf"{_START}(?i:salaires? et traitements?|(?:charges|frais) de personnel|masse salariale|wages and salaries|salaries and wages){_STOP}|(?:الرواتب والأجور|الأجور والرواتب)|^\W*(?:4[2-4]|6[34])\d{{1,6}}[\s;|,.-]")
_GOODS = re.compile(r"(?i)(?<![^\W\d_])(?:logiciels?|software|formation|cabinet|module|abonnement|externalisation|prestation)[^\n.:]{0,24}(?:paies?|payroll|salaires?)(?![^\W\d_])|par (?:bulletin|fiche)s? de paie|payroll processing|(?:net|brut)[^\n\d]{0,20}\d[\d ]* ?(?:g|kg|ml|cl|l)(?![^\W_])")   # what is sold to do it
# Words of a payslip that mean other things elsewhere.
_PART = re.compile(
    rf"{_START}(?:(?i:brute?|(?<!sultat )net|nette|gross|base|basic|primes?|indemnit[ée]s?|retenues?|ret|cotisations?|avances?|acomptes?|cessions?|panier|transport|bonus|commissions?|allowances?|deductions?|advance|"
    r"housing|pay|paid|payable|earnings|withholding|pr[ée]avis|cong[ée]s|absences?|cnss|cnas|cnr|iep|csg|crds|mutuelle|imp[ôo]ts?|tax|trimestre|avantage|plafonn?[ée]?|opposition|assiette)|T[1-4]|SS|IR|IS|HS|SB|HRA|PF|NI|PAYE)"
    rf"{_STOP}|{_AR}(?:صافي|خام|[أا]ساسي|منحة|منح|بدل|بدلات|خصم|خصومات|اقتطاع|تسبقة|سلفة|مكاف[أا]ة|حوافز|سكن|نقل|ضمان|تأمينات|ضريبة|غياب|ثلاثي|دفعة){_END}")
_NAME = re.compile(rf"{_START}(?i:nom|pr[ée]nom|name|salari[ée]e?s?|employ[ée]e?s?|employees?|matricule|mat|staff){_STOP}|{_AR}(?:[اإ]سم|موظف|[أا]جير|عامل){_END}")
_NET = re.compile(rf"{_START}(?i:net|brute?|gross){_STOP}|{_AR}(?:صافي|خام){_END}")
# A title or a word whose number is no amount.
_OTHER = re.compile(rf"(?i)^\W*(?:n[°ºo]?|num[ée]ro|no|rang|ordre|#|م)\W*$|(?<![^\W\d_])(?:mat(?:ricule)?|mle|n[°º]|num|code|id|cin|s[ée]cu|rib|iban|compte|account|t[ée]l|t[ée]l[ée]phone|phone|date|jours?|days?|heures?(?! sup)|hours?|nb|nombre|enfants?|age|[âa]ge|[ée]chelon|coef|coefficient|"
                    rf"cat[ée]gorie|ann[ée]e|year|p[ée]riode|mois|month|taux(?! horaire| journalier)|bureau|service|salle|room|poste){_STOP}|{_AR}(?:رقم|هوية|هاتف|حساب|تاريخ|[أا]يام|ساعات|عدد|سنة){_END}")
# What the law, the statistics or a price list says is nobody's secret.
_LAW = re.compile(rf"{_START}(?i:smig|smag|smic|salaire minimum|minimum wage|plafond(?: de salaire)?|salaire (?:m[ée]dian|moyen)|(?:average|median) (?:salary|wage|pay)){_STOP}|الحد ال[أا]دنى(?: (?:لل|ال)?[أا]ج[ء-ي]*)?|{_AR}سقف(?: ال[أا]ج[ء-ي]*)?{_END}|متوسط (?:ال)?(?:راتب|رواتب|[أا]جور|[أا]جر)")
_SCALE = re.compile(rf"{_START}(?i:bar[èe]me|tranches? (?:irpp|irg|ir|d['’]imposition|du|de revenu)|wage base|threshold|applies to the first){_STOP}")
_SHOP = re.compile(rf"{_START}(?i:factures?|invoices?|devis|quotation|bon de commande|fournisseurs?|tva|vat|ttc|timbre fiscal){_STOP}|{_AR}(?:فاتورة|فواتير|قيمة المضافة){_END}")
# What is counted or weighed is no money.
_NOT = (r"(?!\s?(?:%|٪|(?i:h|hrs?|heures?|hours?|j|jours?|days?|ans?|mois|months?|years?|g|kg|ml|cl|km|m2|m²|personnes|people|salari[ée]s|employees|recrutements|postes|emplois|agents|travailleurs|clients|points|spectateurs|avenue|rue)(?![^\W_])|"
        r"ساعة|ساعات|يوم|[أا]يام|سنة|شهر|عامل|موظف|شخص|مليون نسمة))")
_ALONE = r"(?:(?<![\w/])|(?<=(?<![ء-ي])[وبلفك])|(?<=[a-zé]{4}))(?<![\w)]-)(?<!\d[.,:\u060c\u066b\u066c])(?!0\d)"   # what stands before a number of its own; "-85,300" has a sign, "INV-85" has not
_WRITTEN = (r"\d{1,3}(?: \d{3}){1,4}[.,\u066b]\d{1,3}|\d{1,3}(?: \d{3}){1,4}(?! ?\d)|\d{1,3}(?:\.\d{3}){1,4}(?:[,\u066b]\d{1,3})?|\d{1,3}(?:[,\u060c\u066c]\d{3}){1,4}(?:[.\u066b]\d{1,3})?|\d{1,3}(?:['’]\d{3}){1,4}(?:[.,]\d{1,3})?|"
            r"\d{1,2}(?:,\d\d){1,4},\d{3}|\d{3,7}[.,\u066b]\d(?!\d)|(?!(?:0?\d|1[0-2])[.,]20\d\d(?!\d))\d{1,7}[.,\u066b]\d{2,8}")
_THOUSANDS = r"\d{1,3}(?:[.,]\d{1,2})?\s?(?:[kKmM]\d?(?=€|(?![^\W_]))|(?i:mille|thousand|millions?)(?![^\W_])|[أا]لف|[آاأ]لاف|مليون|ملايين)"
_RANGE = r"(?:\d[\d.,]{0,8}(?:\s?[\-–]\s?| à | to )[€$£]?)?"
_AMOUNT = re.compile(rf"{_ALONE}(?P<v>{_RANGE}(?:(?:{_WRITTEN}|\d{{2,9}})(?={_COIN})|(?:{_WRITTEN})(?![\w]|[.,/:]\d|-\w)|{_THOUSANDS})){_NOT}")
_BARE = re.compile(rf"{_ALONE}(?<!\d )(?P<v>\d{{3,6}}\s?[\-–]\s?\d{{3,6}}|\d{{3,8}}|\d\d)(?![\w]|[.,\u060c\u066b\u066c/:\-]\d| \d{{2,}}(?!\d| ?(?i:j|jours?|h|heures?|days?)(?![^\W_]))){_NOT}")
_YEAR = re.compile(r"(?:(?:19[5-9][1-9]|200[1-9]|20[1-3]\d)(?:\s?[\-–]\s?)?)+|(?:19|20)\d\d\s?[\-–]\s?(?:19|20)\d\d|\d{1,2}[./ ]\d{1,2}[./ ](?:\d\d){1,2}")   # 1900 and 2000 are pay
_NUMBERED = re.compile(r"(?i)(?:n[°ºo]\.?|num[ée]ro|ref|r[ée]f\.?|art(?:\.|icle)|page|compte|ligne|rubrique|code(?: is)?|form|section|poste|bureau|ext(?:\.|ension)?|salle|room|matricule|mle|id|identifiant|hours?|heures?|jours?|days?|[ée]tage|ending|account|loi|d[ée]cret|t[ée]l\.?|"
                       r"رقم(?: [ء-ي]+)?|الساعات|عدد[^\d\n]{0,20}|حساب|المادة|الفصل|نموذج|سطر|القرار|العام|عام|سنة)\s*[:=]?\s*$")
_NUMBER = re.compile(r"""[\s"'(:=]*[\-−+]?\s?[$€£₹]?\s?(?P<v>\d(?:[\d .,'’\u060c\u066b\u066c]*\d)?)(?:\s?(?:[€$£]|[^\W\d]{1,8}\.?))?[)\s"']*""")
# a row of a table, or a line, or a sentence of it. The dot of "M." ends none, that of "1 450 DT." does.
_UNIT = re.compile(r"[^\n\t|]{0,200}[\t|][^\n]*|[^\n;]{0,60};[^\s;][^\n]*|(?:[^\n.!?؟]|(?<=(?<![^\W\d_])[^\W\d_])\.|(?<=(?<![^\W\d_])(?<!\d )(?<!\d)[^\W\d_]{2})\.|[.!?؟](?!\s))+")
_LINE = re.compile(r"\s*(?:(?:[-•*–·]|\d{1,3}[.)\-])\s*)?[^\W\d][^\d\n]{0,60}\s?[-−$€£]?\d[^\n]{0,40}")   # "- Ali : 1450", "Khaoula   1 204   26 jours"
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


def _words(line: str) -> str:
    return re.sub(r"[_\s]+", " ", re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", line))   # netPay, salaire_base


def _of_pay(words: str) -> bool:
    return _PAY.search(words) is not None or _DUE.search(words) is not None or _PART.search(words) is not None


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


def _titles(line: str) -> tuple[str, list[int], int]:
    """A row of titles of a table of salaries: what stands between its cells, which columns can hold amounts, and how many there are."""
    for mark in "\t;|,":
        cells = _cells(line, mark)
        if len(cells) > 1 and not (mark == "," and re.search(r", |:\s*$", line) is not None):
            if len(cells) > 200 or any(_NUMBER.fullmatch(line[a:b]) is not None for a, b in cells) or re.search(r"\d{3}", re.sub(r"(?<!\d)20\d\d(?!\d)", "", line)) is not None:
                return "", [], 0
            names = [_words(line[a:b])[:60] for a, b in cells]
            pay = len([w for w in names if _of_pay(w)])
            if pay > 1 or (pay == 1 and any(_NAME.search(w) is not None for w in names)):
                return mark, [n for n, w in enumerate(names) if w.strip() != "" and _OTHER.search(w) is None], len(cells)
            return "", [], 0
    return "", [], 0


def _bare(line: str) -> list[tuple[int, int]]:
    """Numbers with nothing to say that they are amounts, in a line that speaks of pay."""
    out = []
    for x in _BARE.finditer(line):
        a, b = x.span("v")
        if b - a == 2 and re.search(r"(?i)(?:[:=]|salaire|transport|panier|primes?|bonus|avance|acompte|retenue|[$€£]|(?-i:(?<![^\W\d_])[A-Z]{3}))\s*$", line[max(0, a - 14):a]) is None:
            continue
        named = re.search(r"[:=]\s*\"?$", line[max(0, a - 4):a]) is not None and _PAY.search(line[max(0, a - 24):a]) is not None   # "salary": 1985
        if re.match(r"\s*(?:4[2-4]|6[34])\d{1,6} [^\W\d_]", line) is not None and re.search(r"\d", line[:a]) is None:   # "421 Personnel": an account
            continue
        if (named or _YEAR.fullmatch(x.group("v")) is None) and _NUMBERED.search(line[max(0, a - 30):a]) is None:
            out.append((a, b))
    return out


def _row(line: str, mark: str) -> list[tuple[int, int]]:
    """"Salaire de base | 1850.5 | 1100": the numbers after words. Before them, "421000" is the account and "1001" the number of the person."""
    out, words, least = [], False, 3
    for a, b in _cells(line, mark):
        cell = line[a:b]
        if _NUMBER.fullmatch(cell) is not None:
            if words and not (least == 3 and re.fullmatch(r"\s*(?:4[2-4]|5[1-3]|6[3-5])\d{1,6}\s*", cell) is not None):   # an account
                out += _amount(cell, a, least, False)
        elif cell.strip():
            label = _words(cell[:120])
            other = _OTHER.search(label) is not None
            words, least = not other, 2 if _of_pay(label) and not other else 3
            if _of_pay(label):
                out += [(a + x, a + y) for x, y in _bare(cell)]
    return out


def _decimals(line: str) -> list[tuple[int, int]]:
    return [(a, b) for a, b in _cells(line, ",") if re.fullmatch(r"\d{1,7}\.\d{2,3}", line[a:b]) is not None]


def _law(line: str, a: int) -> bool:
    """Is the amount at `a` the minimum wage, a limit of a tax table or the like?"""
    before = line[max(0, a - 200):a]
    if _SCALE.search(before) is not None:
        return True
    end = -1
    for m in _LAW.finditer(before):
        end = m.end()
    if end < 0 or re.search(r"[;(]|, ?[^\W\d]", before[end:]) is not None:
        return False
    pay = _PAY.search(line[a - len(before) + end:a + 60])   # "SMIG + ancienneté : l'ouvrier est payé 17,10 MAD"
    return pay is None or pay.start() >= len(before) - end


def find_salaries(text: str) -> list[tuple[int, int]]:
    """(start, end) of each amount, in order."""
    units = []   # where, how sure that it speaks of pay (3: and the rows around it do too), is it a row, is it an invoice's
    bill = False
    for m in _UNIT.finditer(text):
        unit = m.group()
        words = _GOODS.sub(" ", _words(unit))
        pay = _PAY.search(words) is not None or _TOLD.search(unit) is not None or (not bill and _DUE.search(words) is not None and _SHOP.search(unit) is None)
        marks = [c for c in "\t|;" if c in unit and (c != ";" or re.search(r";[^\s;]", unit) is not None)]
        row = len(marks) > 0 or len(re.findall(r"[^\W\d_]{3,}", unit[:400])) < 7   # not a sentence
        titles = _titles(unit)
        titled = (len(titles[1]) > 0 or (len(marks) == 0 and row and re.search(r"\d", unit) is None)) and (pay or (_NAME.search(words) is not None and (_NET.search(words) is not None or len([x for x in _PART.finditer(words)]) > 1)))
        sure = 0 if not (pay or titled) else 2 if _COSTS.search(unit) is not None and re.search(r"\d[ .,]?\d\d", unit) is not None else 3
        shop = sure == 0 and _SHOP.search(unit) is not None
        bill = shop or (bill and sure < 3)
        units.append((m.start(), unit, sure, row, shop, marks, titles if titled else ("", [], 0)))
    out: list[tuple[int, int]] = []
    heat, costs, mark, columns, width = 0, 0, "", [], 0
    for n, (at, unit, sure, row, shop, marks, titles) in enumerate(units):
        if sure == 3:
            heat = 15
        elif shop:
            heat, columns = 0, []
        elif heat > 0:
            heat -= 1
        costs = 6 if sure == 2 else costs - 1 if costs > 0 and not shop else 0
        part = _PART.search(_words(unit)) is not None or re.match(r"\W*(?:4[2-5]|6[34])\d{1,6}(?!\d)", unit) is not None
        soon = row and any(x[2] == 3 for x in units[n + 1:n + 4]) and not any(x[4] for x in units[n + 1:n + 4])   # "Total brut 3 215,44", and pay is named on the next line
        if titles[1]:
            mark, columns, width = titles
            continue
        if not (sure > 0 or (heat > 0 and (row or heat > 12)) or (costs > 0 and part) or (soon and not shop)):   # beside the wages of a company, only its contributions
            continue
        cells = _cells(unit, mark) if columns else []
        if columns and (len(cells) == width or (len(cells) == width + 1 and unit[-1:] == mark)):
            found = _decimals(unit) if mark == "," else []
            for k in columns:
                found += _amount(unit[cells[k][0]:cells[k][1]], cells[k][0], 2, True)
        else:
            found = [x.span("v") for x in _AMOUNT.finditer(unit)]
            if marks:
                found += _row(unit, marks[0])
            elif _COMMAS.fullmatch(unit) is not None or unit.startswith("EDR,"):   # a bank's file: EDR,000123,30,4500.00,350.00
                found = _decimals(unit)
            elif sure > 0 or part or _LINE.fullmatch(unit) is not None or re.fullmatch(r"\s*\d+\s*", unit) is not None:   # "Net à payer" and below it "1650"
                found += _bare(unit)
        if heat > 0 and (len(found) > 0 or "\u25a1\u25a1\u25a1" in unit):   # squares: the extension hid something there before
            heat = 13 if heat < 13 else heat
        last = 0
        for a, b in sorted(found, key=lambda x: (x[0], -x[1])):
            if a >= last and not _law(unit, a):
                out.append((at + a, at + b))
                last = b
    return out
