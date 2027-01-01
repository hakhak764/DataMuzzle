# SPDX-License-Identifier: MIT
"""What a bank knows of a customer besides the account number: the customer number, the balance, and in Libya the number of the family's paper.

None of them has a shape of its own, so the label decides, as in labelled_numbers.py, and only the group "v" is replaced. A balance is hidden
only when the words speak of an account or of money: "رفع رصيده إلى 45 نقطة" is football, "leave balance: 12 days" is a holiday, and
"solde du compte 512" speaks of the books of an accountant. Labels and sources: docs/34-bank-data.md. All test values are invented.
"""
import re

from .labelled_numbers import _AMOUNT, _END, _NOT_A_DATE, _NOT_YEAR, _any, _ar, _label

_NO = r"(?:n[°ºo]\.?|num[ée]ro)"
_COIN = (r"(?:[€$£]|(?i:dt|tnd|dzd|da|dhs?|mad|eur|euros?|usd|sar|aed|egp|qar|kwd|bhd|omr|lyd|ld|iqd|jod|lbp|(?:f\s?)?cfa|fcfa|xof|xaf|dollars?|dinars?|dirhams?|riyals?|pounds?|francs?)(?![A-Za-zÀ-ÿء-ي])|"
         r"دينار|درهم|دج|[أا]ورو|يورو|ريال|جنيه|ليرة|دولار|فرنك|[دلجر]\.\s?[تمجكأإالسقعدليب]\.?(?![A-Za-zÀ-ÿء-ي\d]))")
# Between a label and its number: "is", "n°", "متاعنا رقمها", up to three other words and a colon, or the end of the line. Not "numbers rose to 52000".
_LINK = (rf"(?:[ \t\u00a0\"',]{{0,4}}(?:[:=#(/]|[–—-](?= )|\([A-Z]{{2,6}}\)|(?:is|was|est(?: le)?|c['’]est(?: le)?|{_NO}|no\.?|number|رقم(?:ه|ها)?|هو|هي|(?:لد[يى]|عند)(?:كم|نا| ال[A-Za-zÀ-ÿء-ي]{{2,10}})|(?:متاع|بتاع|تبع|حق)(?:ي|ك|ه|ها|نا|هم|كم)?|ال?خاص(?:ة)? ب(?:ي|ك|ه|ها|نا|هم|كم))(?![A-Za-zÀ-ÿء-ي]))){{0,4}}"
         r"(?:(?:[ \t]{1,3}[A-Za-zÀ-ÿء-ي]{1,14}){1,3}?[ \t]{0,3}:)?[ \t\u00a0\"']{0,12}(?:\r?\n[ \t]{0,12})?")

# "customer_id = 12345", "soldeCompte = 0": lines of a program, not "Customer ID = 458213"
_NOT_CODE = r"(?:(?<=[?&])|(?-i:(?![A-Za-z]{2,12}(?:_[a-z]|(?<=[a-z])[A-Z])\w{0,20} ?=)))"
_CUSTOMER = _label(
    rf"{_NOT_CODE}(?:cust(?:omer(?:['’]s)?|\.)?\s+(?:(?:reference\s+)?(?:number|no\.?|#|code)|id(?:entification)?)(?!\s+(?:in|rose|fell|grew)(?![A-Za-zÀ-ÿء-ي\d]))|client\s+(?:id|number|no\.?|#)|(?:{_NO}|id|code|identifiant|r[ée]f(?:[ée]rence|\.)?)\s+(?:du\s+|de\s+)?client|client\s+{_NO}|cif\s+(?:number|no\.?|#))",
    r"(?<!(?i:valeur ))(?<!(?i:value ))(?<!(?i:price ))(?<!(?i:prix ))(?<!(?i:cost ))(?<!(?i:total ))(?<!(?i:incoterm ))CIF(?=\s*:)",
    "(?:رقم|كود|معرف|رمز) (?:ملف )?ال?(?:عميل|عميلة|زبون|زبونة|حريف)(?:ي|ك|ه|ها|نا|هم|كم)?|ال?(?:عميل|عميلة|زبون|زبونة|حريف) رقم|رقم ك(?:عميل|زبون|حريف)(?:ة)?(?: (?:عندكم|لديكم|معكم))?|ارقام ال?(?:عملاء|زبائن|حرفاء)")
# 458213, 00458213, 458 213, C-458213, 1002-458213, 33910-B, 458213/LY
_NUMBER = (rf"{_NOT_YEAR}{_NOT_A_DATE}(?<![A-Za-zÀ-ÿء-ي\d])(?=[A-Z]{{0,4}}(?:[\-/]?\d){{4}}|\d{{1,3}}(?!{_AMOUNT}) \d{{3,4}}(?![\d.,]))(?:[A-Z]{{1,4}}[\-/]?)?\d{{1,14}}(?:[\-/]\d{{1,10}}|(?!{_AMOUNT}) \d{{3,4}}(?![\d.,])){{0,5}}"
           rf"(?:[\-/]?(?!{_COIN})[A-Z]{{1,3}}(?![A-Za-zÀ-ÿء-ي]))?(?![.\-/]?\d|-[A-Za-z])|(?<![A-Za-zÀ-ÿء-ي\d])(?=(?:[A-Z]{{0,6}}\d){{3}})[A-Z\d]{{6,16}}")   # no "1234567890-abc.apps.googleusercontent.com"

# Of a family: the paper and the booklet of the Libyan civil registry. No source tells how many digits they have.
_FAMILY = _label(
    rf"family\s+(?:paper|sheet|booklet)(?:\s+(?:number|no\.?|#))?|family\s+book\s+(?:number|no\.?|#)|(?:{_NO}\s+(?:du\s+|de\s+)?)?livret\s+de\s+famille", r"(?!)",
    "(?:رقم )?ال?(?:ورقة|كتيب|دفتر|قيد) ال?(?:عائلة|عايلة|عيلة|عائلية|عائلي|عايلي)")
_PAPER = rf"{_NOT_YEAR}{_NOT_A_DATE}(?<![A-Za-zÀ-ÿء-ي\d])(?:[أ-ي][\-/ ]?)?\d{{2,12}}(?:[\-/]\d{{1,6}}|(?!{_AMOUNT}) \d{{2,4}}(?![\d.,])){{0,5}}(?![ \-/.]?\d)(?! ?(?:[أا]رقام|خانات|صفح|digits|pages|chiffres))"

_SUM = rf"(?:-?\d{{1,3}}(?:[ .,'٬]\d{{3}})+(?:[.,٫]\d{{1,4}})?(?!\d)|-?\d{{1,2}}(?:,\d\d)+,\d{{3}}(?:\.\d\d)?(?!\d)|-?\d+(?:[.,٫]\d{{1,8}})?(?!\d))"
_DATE = r"(?:\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}|\d{4}-\d\d-\d\d)(?!\d)"
# "is", "on 31/12/2026", "(LYD)", "fell to", "n° 0012 345678": what may stand between the label and the amount
_IS = (rf"(?:[ \t\u00a0\"]{{0,12}}(?:[:=،]|[–—-](?= )|\({_COIN}\)|(?:is|was|now|today|currently|est|c['’]est|était|de|affiche|shows?|st(?:ands|ood)\s+at|atteint|s['’][ée]l[èe]ve\s+[àa]|(?:est\s+)?(?:pass[ée]|descendu|mont[ée])\s+[àa]|(?:fell|dropped|rose|went)\s+to|"
       rf"(?:au|as\s+of|on|as\s+at|في|بتاريخ|يوم|حتى)\s+(?:{_DATE})|هو|كان|يبلغ|بلغ|يساوي|(?:نزل|انخفض|ارتفع|وصل|هبط|زاد)\s+(?:إلى|الى|ل)|صار|أصبح|اصبح|حاليا|حاليًا|الآن|الان|اليوم|للحساب|لحساب(?:ي|ك|ه|ها|نا|هم|كم))(?![A-Za-zÀ-ÿء-ي])|"
       rf"(?:رقم|{_NO}|no\.?|number)?\s{{0,3}}:?\s{{0,3}}[A-Z]{{0,2}}\d(?:[ \-/]?\d){{7,29}}(?=\s{{0,3}}(?:[:=،]|هو|is|est))))")
_BALANCE = _label(
    _NOT_CODE + r"(?:(?:account|bank|savings|checking|opening|closing|(?:current|available)(?:\s+account)?)\s+balance(?!\s+sheet)|balance\s+(?:of|on|in)\s+(?:(?:my|his|her|the|your|their|our)\s+)?(?:(?:bank|savings|current|checking)\s+)?accounts?|"
    r"solde\s+(?:(?:actuel|disponible|r[ée]el)\s+)?(?:(?:du|de|de\s+(?:mon|son|votre|notre|leur|ton)|sur\s+(?:le|mon|son|votre))\s+)?comptes?(?:\s+(?:bancaire|courant|[ée]pargne|ch[èe]ques?|joint))?|solde\s+(?:bancaire|disponible)|"
    r"(?:ancien|nouveau)\s+solde|(?:mon|son|votre|notre|leur|ton)\s+compte\s+(?:[a-zà-ÿ]+\s+){1,4}solde\s+(?:d[ée]biteur|cr[ée]diteur))",
    r"(?!)",
    "(?:باقي|بقي|بقى|تبقى|متبقي)(?: لي| له| لها| عندي)? في ال?حساب(?:ي|ك|ه|ها|نا|هم|كم)?|رصيد ال?(?:سيد|سيدة|زبون|زبونة|عميل|عميلة|حريف)(?: \\S{1,14}){0,4} (?=(?:بلغ|يبلغ|هو|كان) )|(?:فيه|فيها) رصيد|رصيد ال?حساب(?:ي|ك|ه|ها|نا|هم|كم)?(?: ال?(?:زبون|عميل|حريف|شركة|جاري|بنكي|مصرفي|توفير|ادخار|حالي))?|ال?رصيد(?:ي|ك|ه|ها|نا|هم|كم)?(?: ال?متاح)? في (?:ال?حساب(?:ي|ك|ه|ها|نا|هم|كم)?|ال?(?:مصرف|بنك))|ال?رصيد(?:ي|ك|ه|ها|نا|هم|كم)? ال?(?:حالي|متاح|متوفر|فعلي|دفتري|دائن|مدين|بنكي|مصرفي|افتتاحي|ختامي)")
_MINE = _label(r"(?:my|his|her|your|their)\s+balance|(?:mon|son|votre|notre|leur|ton)\s+solde", r"(?!)", "رصيد(?:ي|ك|ه|ها|نا|هم|كم)|ال?رصيد(?=\\s*:)")
_THINGS = (r"(?!\s?(?:%|٪|(?i:days?|jours?|hours?|heures?|h|points?|pts|shares?|actions?|units?|unit[ée]s?|vouchers?|tickets?|bons?|articles?|pi[èe]ces?|pcs|kg|tonnes?|sms|min|minutes?|gb|go|mb|mo|users?|lines?|lignes?|months?|mois|weeks?|semaines?|years?|ans|tests?)(?![A-Za-zÀ-ÿء-ي\d])|"
           r"يوم|[أا]يام|ساعة|ساعات|نقطة|نقاط|هدف|[أا]هداف|سهم|[أا]سهم|لقب|[أا]لقاب|دقيقة|دقائق|رسالة|قطعة|قطع|طن|جيجا|ميجا))(?![\d%]|[/\-:]\d| \d[\d ]{6})")
_THOUSAND = r"(?:\s?(?:(?i:k|m|mille|millions?|thousand)(?![A-Za-zÀ-ÿء-ي\d])|(?:[أا]لف|آلاف|مليون|ملايين)(?:\s+و\s?\d{1,3})?))?"
# with nothing but a space before it, a number must be written like money: "12 450,75", "750 DT"; "512.100" is also an account in the books
_MONEY = rf"(?:{_COIN}|-?\d{{1,3}}(?:[ .,'٬]\d{{3}})+[.,٫]\d{{2,3}}(?!\d)|-?\d+[.,٫]\d\d(?!\d)|{_SUM}{_THOUSAND}\s?{_COIN})"


def _short(pattern: str) -> re.Pattern:
    """Digits are 0-9 by the time these rules read a text. Written out for the browser, \\d, \\s and [^\\W\\d_] name every digit, space and letter of
    Unicode each time, and patterns that long slow down every paste."""
    pattern = pattern.replace(r"[^\W\d_]", "[A-Za-zÀ-ÿء-ي]").replace(r"[^\W_]", r"[A-Za-zÀ-ÿء-ي\d]")
    out, inside = [], False
    for part in re.findall(r"\\.|.", pattern, re.S):
        inside = part == "[" or (inside and part != "]")
        what = {r"\d": "0-9", r"\s": r" \t\r\n\u00a0\u202f"}.get(part, part)
        out.append(what if inside or what == part else f"[{what}]")
    return re.compile("".join(out))


# Every text these rules find something in holds one of these words. Without one they are not tried, and a browser does not build them.
A_BANK = re.compile(r"(?i:cust|client|cif|compte|balance|solde|family|livret)|" + _ar("عميل|عملاء|زبون|زبائن|حريف|حرفاء|عائل|عايل|عيل|رصيد|حساب"))
BANK_DATA = [
    ("CLIENTID", _short(rf"{_CUSTOMER}{_LINK}(?P<v>{_NUMBER}){_END}"), _any),
    ("NATID", _short(rf"{_FAMILY}{_LINK}(?P<v>{_PAPER}){_END}"), _any),
    ("BALANCE", _short(rf"(?:{_BALANCE}(?:{_IS}{{1,4}}[ \t\u00a0]{{0,12}}|[ \t\u00a0]{{0,12}}(?={_MONEY}))|{_MINE}{_IS}{{0,4}}[ \t\u00a0]{{0,12}}(?={_COIN}|{_SUM}{_THOUSAND}\s?{_COIN}))"
                       rf"(?:{_COIN}\s?|\()?(?P<v>(?:{_SUM}){_THINGS}{_THOUSAND})"), _any),
    ("BALANCE", _short(rf"(?i:(?:me|te|lui|nous|vous|leur)\s+reste\s+)(?P<v>{_SUM}{_THOUSAND})(?=\s?{_COIN}\s+(?i:(?:sur|dans)\s+(?:le|mon|ton|son|notre|votre|leur)\s+compte))"), _any),
]
