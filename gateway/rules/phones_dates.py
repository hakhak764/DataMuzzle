# SPDX-License-Identifier: MIT
"""Phone numbers of the 22 Arab countries and of Senegal, and birth dates however they are written.

Phones: the ranges are those of the ITU plans, as published in the metadata of libphonenumber (github.com/google/libphonenumber, read
December 2026); docs/26-arab-formats.md. A number with its country code speaks for itself. A local number needs its usual spacing, or a word
such as "Tél." or "هاتف" beside it. Dates: only a birth date is personal, so a word such as "né le" or "مواليد" must stand before it.

Each entry is (type, regex, check), like INTL_PATTERNS in intl_ids.py. Only the group "v" is replaced. All test values are invented.
"""
import re

_S = r"[ .\-]?"   # one separator at most: "98 765 432 - 980,500" is a phone and an amount


def _n(first: str, more: int) -> str:
    """first: the digits a number begins with; then so many more digits, each perhaps after a separator."""
    return rf"{first}(?:{_S}\d){{{more}}}"


# country code: the national numbers, without the 0 that some countries dial first
_NATIONAL = {
    "20": _n(rf"1{_S}[0-25]", 8) + "|" + _n("[2-9]", 8) + "|" + _n("[2-9]", 7),             # Egypt
    "212": _n("[5-7]", 8),                                                                    # Morocco
    "213": _n("[5-7]", 8) + "|" + _n("[1-4]", 7),                                             # Algeria
    "216": _n("[2-579]", 7),                                                                  # Tunisia
    "218": _n("[2-9]", 8),                                                                    # Libya
    "221": _n("[379]", 8),                                                                    # Senegal, from the plan itself: itu.int, T02020000B80006
    "222": _n("[2-47]", 7),                                                                   # Mauritania
    "249": _n("[19]", 8),                                                                     # Sudan
    "252": _n("[1-9]", 8) + "|" + _n("[1-9]", 7) + "|" + _n("[1-9]", 6),                      # Somalia
    "253": _n("[27]", 7),                                                                     # Djibouti
    "269": _n("[347]", 6),                                                                    # Comoros
    "961": _n("[78]", 7) + "|" + _n("[1-9]", 6),                                              # Lebanon
    "962": _n("7", 8) + "|" + _n("[2356]", 7),                                                # Jordan
    "963": _n("[1-9]", 8) + "|" + _n("[1-5]", 7),                                             # Syria
    "964": _n("7", 9) + "|" + _n("[2-6]", 8) + "|" + _n("[1-6]", 7),                          # Iraq
    "965": _n("[24569]", 7),                                                                  # Kuwait
    "966": _n("[15]", 8),                                                                     # Saudi Arabia
    "967": _n("7", 8) + "|" + _n("[1-7]", 7) + "|" + _n("[1-7]", 6),                          # Yemen
    "968": _n("[279]", 7),                                                                    # Oman
    "970": _n("5", 8) + "|" + _n("[2489]", 7),                                                # Palestine, also dialled with 972
    "972": _n("5", 8) + "|" + _n("[2489]", 7),
    "971": _n("5", 8) + "|" + _n("[2-4679]", 7),                                              # Emirates
    "973": _n("[13679]", 7),                                                                  # Bahrain
    "974": _n("[3-7]", 7),                                                                    # Qatar
}
# written without the "+", as in a link to WhatsApp, only mobile numbers: 21655529602
_MOBILE = {"20": _n(rf"1{_S}[0-25]", 8), "212": _n("[67]", 8), "213": _n("[5-7]", 8), "216": _n("[2-579]", 7), "218": _n("9", 8), "221": _n("7", 8), "222": _n("[2-4]", 7),
           "249": _n("9", 8), "253": _n("77", 6), "961": _n("7", 7), "962": _n("7", 8), "963": _n("9", 8), "964": _n("7", 9), "965": _n("[569]", 7),
           "966": _n("5", 8), "967": _n("7", 8), "968": _n("[79]", 7), "970": _n("5", 8), "972": _n("5", 8), "971": _n("5", 8), "973": _n("3", 7),
           "974": _n("[3567]", 7)}
_PLUS = rf"(?:\(\s?(?:\+|00\s?)(?:{{cc}})\s?\)|(?:\+\s?|(?<!\d[ .\-])00[ \-]?)(?:{{cc}})){_S}(?:\(0\)\s?|0(?=[ .\-]?[1-9]))?"
_WITH_CODE = "|".join(_PLUS.format(cc=cc) + rf"(?:{national})(?!\d)" for cc, national in _NATIONAL.items()) + rf"|(?:\+\s?|00)(?:{'|'.join(_NATIONAL)})\s?\(0?[1-9]\d?\)\s?\d{{3,4}}{_S}\d{{2}}{_S}?\d{{1,2}}(?!\d)"   # +961 (3) 123 456
_NO_PLUS = "|".join(rf"{cc}{_S}(?:{mobile})(?!\d)" for cc, mobile in _MOBILE.items())
# 0 and 7 to 10 more digits, in the groups people write: 04 289 5253, 041 74 14 36, 078-701804, 079 422 441, 03 123 456
_G = r"[ .\-]"
_LOCAL = (rf"0[1-9]/\d{{3}}{_S}\d{{3}}|0[1-9]{_G}(?!20\d\d)\d{{3,4}}{_G}?\d{{4}}|0[1-9]{_G}\d\d{_G}\d\d{_G}\d\d{_G}\d\d|0[1-9][ \-]\d\d[ \-]\d\d[ \-]\d\d|0[1-9]\d{_G}\d\d{_G}\d\d{_G}\d\d(?:{_G}\d\d)?|"
          rf"0[1-9]\d?{_G}(?!20\d\d)\d{{6}}|0[1-9][ \-]\d{{3}}[ \-]\d{{3}}|0[1-9]\d{_G}\d{{3}}{_G}\d{{3,4}}|0[1-9]\d{_G}\d{{3}}{_G}\d\d{_G}\d\d|"
          rf"0[1-9]\d\d{_G}\d{{3}}{_G}\d{{3,4}}|0[1-9]\d\d{_G}\d\d{_G}\d\d{_G}\d\d|"
          rf"7[025-9](?!.\d00)(?: \d{{3}} \d\d \d\d|\.\d{{3}}\.\d\d\.\d\d|-\d{{3}}-\d\d-\d\d)")   # a mobile of Senegal: 77 123 45 67
_COIN = (r"\s?(?:[€$£]|(?:DA|da)(?![^\W\d_])|(?i:dt|tnd|dzd|dhs?|mad|eur|euros?|usd|sar|aed|egp|qar|kwd|bhd|omr|lyd|iqd|jod|lbp|ll|f?cfa|dollars?|dinars?|dirhams?|riyals?|pounds?)(?![^\W\d_])|"
         r"دينار|درهم|ريال|جنيه|ليرة|دولار|[دلجر]\.\s?[تجملس](?![^\W_]))(?!\s(?!TTC|HT|TVA|NET|Net|Brut)[A-Z][A-Za-z])")
_ROUND = r"(?!\d{1,3}(?: \d{3})+\.\d{2,3}(?!\d))(?!(?:19|20)\d\d[\-/]\d{5}(?!\d))(?!\d[\d .]{0,12}0(?: ?0){4}(?!\d))"   # "1 500 000 abonnés", "1 245.300", a file "2026-00451"
MONEY = rf"(?!(?!\n){_COIN}(?!\s?\d))"   # "21 655 529 DT" is an amount, "98 123 456 KWD 250" a phone and an amount
# " 1 250,000 DT", " 01/03/2026" beside a phone
_SUM = rf"(?: {{1,3}}\d{{1,3}}(?: ?\d{{3}}){{0,2}}(?:,\d|{_COIN})| {{1,3}}\d{{1,2}}[/.\-]\d{{1,2}}[/.\-]\d\d)"
_DATE = (r"(?!\d{1,2}[ ./\-]\d{1,2}[ ./\-](?:19|20)\d\d(?!\d))(?!(?:19|20)\d\d[ ./\-]\d\d[ ./\-]\d\d(?!\d))"
         r"(?!(?:0?[1-9]|[12]\d|3[01])[./\-](?:0?[1-9]|1[0-2])[./\-]\d\d(?![./\-]?\d))(?!\d\d[.:h]\d\d\s?[\-à])")   # nor "05-01-26 14:30", "08.30-12.30"
_BETWEEN = r"(?:(?!(?i:version|r[ée]f|factur|invoice|dossier|commande\s+n))[^\d\n+\ue000]){0,25}?"
_PHONE_WORD = (r"(?<!(?i:frais ))(?<!(?i:frais de ))(?<!(?i:facture de ))(?<!(?i:facture ))(?<!(?i:forfait ))(?<!(?i:abonnement ))(?<!مصاريف )(?<!مصاريف ال)(?<!فاتورة )(?<!فاتورة ال)(?:(?<![^\W_])(?i:t[ée]l(?:[ée]phone|s)?|phones?|mobiles?|cell|landline|gsm|(?<!pc )(?<!ordinateur )portables?|(?<![^\W\d_]{4} )fixe|whats\s?app|fax|joindre(?=\s+(?:au|sur|le\s\d)|\s?:)|(?:me|nous)\s+joindre(?=\s\d)|appel(?:ez|er|le)|call|reach|"
               r"nouveau\s+num(?:[ée]ro)?(?!\s+(?:de|d.)\s?(?!t[ée]l|mobile|portable))|new\s+number)(?![^\W\d_])|هاتف|جوال|موبايل|محمول|خليوي|واتساب|واتس|فاكس|تلفون|تليفون|اتصل|للاتصال|للتواصل)")
_NOT_AN_ORDER = r"(?i:(?<!n° )(?<!n°)(?<!commande )(?<!facture )(?<!devis )(?<!contrat )(?<!dossier )(?<!ch[èe]que )(?<!article )(?<!lot )(?<!r[ée]f )(?<!order )(?<!invoice ))"

# "22 كانون الثاني 1952", "28 mars 1965", "May 25, 1988", "8 ربيع الأول 1372 هـ"
_MONTH = (r"(?:(?i:janv(?:ier)?|f[ée]v(?:rier)?|mars|avr(?:il)?|mai|juin|juil(?:let)?|ao[ûu]t|sept(?:embre)?|oct(?:obre)?|nov(?:embre|ember)?|d[ée]c(?:embre)?|"
          r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|september|october|december)\.?|"
          r"جانفي|فيفري|مارس|أفريل|افريل|ماي|جوان|جويلية|أوت|اوت|سبتمبر|شتنبر|أكتوبر|اكتوبر|نوفمبر|نونبر|ديسمبر|دجنبر|يناير|فبراير|أبريل|ابريل|مايو|يونيو|يوليوز|يوليو|"
          r"أغسطس|اغسطس|غشت|كانون\s+(?:ال)?(?:ثاني|أول|اول)|شباط|آذار|اذار|نيسان|أيار|ايار|حزيران|تموز|آب|أيلول|ايلول|تشرين\s+(?:ال)?(?:ثاني|أول|اول)|"
          r"محرم|صفر|ربيع\s+(?:ال)?(?:ثاني|أول|اول|آخر|اخر)|جماد[ىي]\s+(?:ال)?(?:أولى|اولى|ثانية|آخرة|اخرة)|رجب|شعبان|رمضان|شوال|ذو\s+(?:القعدة|الحجة)|ذي\s+(?:القعدة|الحجة))")
_YEAR = r"(?:1[34]|19|20)\d\d"   # Hijri years too
_DAY = r"(?:0?[1-9]|[12]\d|3[01])"   # or a month: 04/23/1988
_ERA = r"(?:\s?(?:هـ|هجري|[هم](?!\w)))?"
_BIRTH_DATE = (rf"(?:\d{{1,2}}(?:er|st|nd|rd|th)?[\s\-]{{1,3}}(?:من\s)?{_MONTH}[\s\-]{{0,2}},?\s{{0,2}}(?:(?:سنة|عام)\s)?{_YEAR}|{_MONTH}\s{{1,3}}\d{{1,2}}(?:st|nd|rd|th)?,?\s{{1,3}}{_YEAR}|"
               rf"{_DAY}\s?[/.\-]\s?{_DAY}\s?[/.\-]\s?(?:{_YEAR}|\d\d(?![/.\-]\d))|{_YEAR}[/.\-]\d{{1,2}}[/.\-]\d{{1,2}}|\d\d\s\d\d\s{_YEAR})(?!\d){_ERA}")
# "ولد في", "ولد سامي في" at the start of a sentence, not the "ولد" inside a Mauritanian name
_WAS_BORN = r"(?:و?ولد(?=\s{0,2}(?:في|بتاريخ|سنة|عام|يوم|ب\w|:|\d))|(?<!\w\s)و?ولد|(?<=قد\s)ولد)"
_BORN = (r"(?:(?<=[a-z])(?:DOB|BirthDate|DateOfBirth|DateNaissance)(?![^\W_])|(?<![^\W_])(?i:(?<!nouveau-)(?<!nouveaux-)(?:né|nee)(?:e?s?|\(e\)|[·./]e)(?=[\s:(|;,*_])|ne(?:\(e\))?(?=\s+(?:le|en)\s+\d|\s+(?:a|à|au)\s|\s?:)|(?<!prime )(?<!prime de )(?<!allocation )(?<!cong[ée] )(?<!cong[ée] de )(?<!extrait de )(?<!extraits de )(?<!acte de )(?:date(?:de)?)?nais(?:s(?:ances?)?)?\.?|d\.?d\.?n\.?|d\.?n\.?(?=\s?:|\s\d\d?[/.\-])|b-?day|date[\s_]?of[\s_]?birth|birth(?:[\s_]?da(?:te|y))?(?!\s(?:certif|party|cake|gift))|(?<!f[êe]te d.)(?<!g[âa]teau d.)anniv(?:ersaire(?!\s(?:de\s(?:mariage|la|notre)|pour)\s)|\.)?|mawlouda?|natifs?|native|vu\s+le\s+jour|d\.?o\.?b\.?|born)(?![^\W_])|"
         rf"(?<!حفلة عيد )(?<!مضمون )(?<!شهادة )(?<!مضمون ال)(?<!شهادة ال)(?:(?:ال)?(?:ميلاد|ولاد[ةه]|تولد|ازدياد)|(?<!ال)(?:ميلاد|ولادت|ازدياد)(?:ي|ك|ه|ها|نا))(?!\w)|ت\.\s?م\.?|(?:ال)?(?:مولود|مزداد)(?:[ةه]|ين|ون|ات)?(?!\w)|مواليد|(?<!\w)(?:و?ولدت|انولدت?|ازدادت?|{_WAS_BORN})(?!\w)|خلقان|خلقت|زايدة?)")
# what else has a date in the same line: "né à Tunis, embauché le 01/02/2020"
_LATER = (r"(?!(?i:(?:embauch|recrut)(?!ée?\s?:)|(?<![^\W_])(?:entr[ée]e|d[ée]livr|expir|issued|hired|joined|sign[ée]|contrat(?:\s\w+)?\s(?:du|le)|depuis|jusqu|factur|invoice|police(?!\s?:)|d[ée]pos|avant\s+le|before|pay[ée]|re[çc]u|received|consult|rendez|rdv|(?:admis|op[ée]r[ée]|mari[ée]e?s?(?![^\W_])|hospitalis|vaccin)(?!\w*\s?:)|livr(?:[ée]|aison)e?s?(?![^\W_])))|"
          r"توظيف|انتداب|تعيين|صدر|إصدار|انتهاء|عقد(?!\s?:)|موعد|فاتورة|قبل(?!\w)|اجتماع|دفع|تسليم)")

_DISTRICT = r"(?<!\d)(?:\d{1,2}(?:er?|[èe]me)(?![^\W_])|\d{1,2}(?=,?\sle\s\d)|\d{5}(?=\s[^\W\d_])|\([^\d\n()]{0,8}\d{1,5}[^\d\n()]{0,6}\))"   # "née à Paris 12e", "née à Lyon (69)", "DOB (age 38)"


def _any(_value: str) -> bool:
    return True


WITH_CODE = [
    ("PHONE", re.compile(rf"(?<![\w+])(?P<v>(?:{_WITH_CODE})(?:\s?/\s?\d{{1,3}}(?![\d.,:/ h\-]))?)"), _any),
    ("DOB", re.compile(rf"{_BORN}(?=[^\d\n]{{0,60}}(?:\n[^\d\n]{{0,15}})?\d)(?:{_LATER}(?:[^\d\n]|{_DISTRICT})){{0,45}}?(?:\n[^\d\n]{{0,3}}?)?(?<![\d.,/\-])(?P<v>{_BIRTH_DATE})"), _any),
    ("DOB", re.compile(rf"(?:(?<![^\W_])(?i:(?<!entreprise )(?<!société )n[ée]e?\s(?:en|in)|born\s(?:in|on)|ann[ée]e\s+de\s+naissance)|مواليد|مولودة?|ولدت?|زايدة?)\s?[:=]?\s?(?:(?:في|سنة|عام)\s){{0,2}}(?P<v>{_YEAR})(?!\d|[/.\-]\d){_ERA}"), _any),
]
_AFTER = rf"(?:(?!{_SUM})[ .\-]{{0,2}}\d)"
# the columns of a budget: "Téléphone 1 450 1 480", "1200 1350 1400", "31231 49710", "67.029 25.375"
_AMOUNTS = r"(?![1-9]\d{0,2} \d{3} \d{1,3} \d{3}(?!\d))(?!\d{3} \d \d{3}(?!\d))(?!\d{4} \d{4} \d{4}(?!\d))(?![1-9]\d{3,4} [1-9]\d{4}(?!\d))(?![1-9]\d{4} [1-9]\d{3}(?!\d))(?!\d{1,3}\.\d{2,3} \d)"
_BARE = rf"{_DATE}{_ROUND}{_AMOUNTS}(?!\d \d{{3}} \d{{3}}(?!\d))(?P<v>\(\d{{2,4}}\){_AFTER}{{5,9}}|\d{_AFTER}{{6,10}})(?![\d%]|[.,]\d){MONEY}"
# the next number of a list: "Tél : 98123456/20345678". What is found already reads \ue000.
_NEXT = ("PHONE", re.compile(rf"{_PHONE_WORD}{_BETWEEN}(?:\ue000+\s?(?:[/,;\-]|et|ou|or|and|و|أو)\s?){{1,3}}{_BARE}"), _any)
AFTER_A_WORD = [
    ("PHONE", re.compile(rf"{_PHONE_WORD}{_BETWEEN}(?<![\d.,])(?<!(?<!\w)[A-Z])(?!\d{{4,}}\.\d{{2,3}}(?!\d)){_BARE}"), _any), _NEXT, _NEXT,
]
LOCAL_PHONES = [
    ("PHONE", re.compile(rf"(?<![\w+.,\-])(?<!\d/){_NOT_AN_ORDER}{_ROUND}(?!20\d\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{{4}})(?P<v>{_NO_PLUS}){MONEY}"), _any),
    ("PHONE", re.compile(rf"(?<![\w+.,/\-])(?<!\d:)(?<!(?<!\d)0[1-9][ .\-]){_NOT_AN_ORDER}{_DATE}(?P<v>{_LOCAL})(?![ .\-]?\d){MONEY}"), _any),
    ("PHONE", re.compile(r"(?<![\w+.,/\-])(?P<v>0[19]\d{8})(?![\w.,\-/]?\d)"), _any),                       # Sudan, Syria, Somalia: 0997662228
]

_NEXT_DATE = re.compile(rf"\s?(?:et|and|و|[/,&])\s?(?P<v>{_BIRTH_DATE})(?!\s?(?:à|at|الساعة)\s?\d)")


def more_dates(text: str, end: int) -> list[tuple[int, int]]:
    """"Enfants nés le 23/04/2018, 25/05/2020 et 28/09/2022": the birth dates that follow the first one."""
    spans = []
    m = _NEXT_DATE.match(text[end:end + 40])
    while m:
        spans.append((end + m.start("v"), end + m.end("v")))
        end += m.end("v")
        m = _NEXT_DATE.match(text[end:end + 40])
    return spans
