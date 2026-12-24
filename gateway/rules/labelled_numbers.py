# SPDX-License-Identifier: MIT
"""Company, tax, social security, employee and bank account numbers, found by the word beside them.

Most of these numbers have no check digit and no shape of their own: "326084" is a Moroccan company or a price. The label
decides. So this pack is mostly a list of labels in French, Arabic and English, the way offices in Tunisia, France, Morocco
and Algeria write them, with the other Arab countries where they use the same words. Shapes and sources: docs/26-arab-formats.md.

Each entry is (type, regex, check), like INTL_PATTERNS in intl_ids.py, which runs them. Only the group "v" is replaced, so
the label stays readable: "N° CNSS : [SOCIALID_1]". All test values in this repository are invented.
"""
import re

from .country_patterns import _luhn_ok


def _ar(words: str) -> str:
    """Arabic as people type it: "رقم البطاقه الضريبيه", "رقمي الضريبي"."""
    words = words.replace("ا", "[أإآا]").replace("ة", "[ةه]").replace("ؤ", "[ؤو]").replace("ي", "[يى]")
    return words.replace("رقم ", "رقم(?:ي|ك|ه|ها|نا|كم)? ").replace("[أإآا]ل?", "(?:ال)?").replace(" ", r"\s+")


def _label(latin: str, exact: str, arabic: str) -> str:
    """latin: any case. exact: short capitals such as RC, which are ordinary letters in lower case except in a link ("?rc=").
    No letter may touch either."""
    return rf"(?:(?<![^\W\d_])(?:(?i:{latin})|{exact})(?![^\W\d_])|[?&](?i:{exact})(?==)|{_ar(arabic)})"


_COIN = r"(?:[€$%]|(?i:DT|TND|DH|DHS|MAD|DA|DZD|EUR|USD|euros?|dinars?|dirhams?)(?![^\W\d_])|دينار|درهم|دج|أورو|اورو|يورو)"
_TIME = r"(?:(?i:j|h|jours?|heures?|mois|ans?|days?|hours?|months?)(?![^\W_])|يوم|أيام|ايام|ساع|شهر|أشهر|اشهر)"
_CURRENCY = rf"(?!\s?{_COIN})"
_AMOUNT = rf" {{1,3}}\d{{1,3}}(?:[ .]?\d{{3}}){{0,3}}(?:[.,]\d|\s?(?:{_COIN}|{_TIME}))"   # " 1 250,000", " 900 DT", " 26 jours": what may follow a number on a payslip
_NOT_A_DATE = (r"(?!\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}(?!\d))(?!(?:19|20)\d\d[/.\-]\d{1,2}[/.\-]\d{1,2}(?!\d))"
               r"(?!(?:19|20)\d\d\s?[/\-]\s?(?:(?:19|20)\d\d|\d\d)(?!\d))")            # nor "2025/2026"
# "N° CNSS du salarié : 1234", or the value on the next line. Not "compte eg1837...": letters that touch the digits belong to them. Not
# "MF non reçu, RIB 1234": there another label begins after the comma.
_GAP = r"(?:(?:[^\d\n,;،]|[,;،](?!\s*(?:[A-Z]{2}|رقم|(?:ال)?(?:حساب|بطاقة|هاتف|جواز)))){0,24}?[^\dA-Za-z_\n]|[ \t:]*\r?\n(?:[^\d\n]{0,5}?[^\dA-Za-z\n])??)??"
_END = r"(?![^\W_])(?![.,]\d)" + _CURRENCY                                             # an amount is not a number of this kind
_ALONE = rf"(?![^\W_])(?:(?={_AMOUNT})|(?![ .,/\-]?\d))" + _CURRENCY                   # short numbers: nor a part of a longer one


def _digits(least: int, most: int, separators: str = r"[ .\-/]") -> str:
    """So many digits, perhaps in groups. The groups never reach into an amount, and stop at the last one when they can."""
    groups = rf"\d(?:(?!{_AMOUNT}){separators}{{0,2}}\d){{{least - 1},{most - 1}}}"
    return _NOT_A_DATE + rf"(?<![\d.,])(?:{groups}(?:(?={_AMOUNT})|(?! ?\d))|{groups})"


def _first(least: int, most: int, separators: str = r"[ .\-/]") -> str:
    """The same for a number that stands before its label: it starts where the digits start, or a long column would be read from every digit."""
    return _NOT_A_DATE + rf"(?<![\d.,])(?<!\d{separators})\d(?:{separators}{{0,2}}\d){{{least - 1},{most - 1}}}"


def _rule(label: str, value: str, end: str = _END, gap: str = _GAP) -> re.Pattern:
    return re.compile(rf"{label}{gap}(?P<v>{value}){end}")


def _said_after(label: str, value: str) -> re.Pattern:
    """ "5585918073 هو رقم الاشتراك", "8302160584 est mon numéro CNSS" """
    return re.compile(rf"(?P<v>{value})(?!\d)\s{{0,3}}[,،(]?\s{{0,3}}(?:هو|هي|is|est|c.est)\s+(?:(?:le|la|the|mon|son|my|his|her|our|notre)\s+)?"
                      rf"(?:num[ée]ro\s+|n[°ºo]\s*)?{label}")


_N = r"(?:n[°ºo]?\.?|num(?:[ée]ro)?\.?|numbers?|no\.?|code)[\s_]*(?:d[eu]s?[\s_]+|d.|de\s+la\s+|de\s+l.)?"
_SOCIAL = _label(
    rf"c\.?n\.?s\.?s\.?|cnrps|cnas|casnos|cnops|cimr|cnam|urssaf|nssf|gosi|{_N}(?:s\.?\s?s\.?|s[ée]cu(?:rit[ée])?|assur[ée]e?|affili[ée]e?|affiliation|immatriculation)|"
    r"n\.?i\.?r\.?|s[ée]curit[ée]\s+sociale|social\s+(?:security|insurance)|(?:insurance|pension|employer)\s+(?:number|no\.?|card)|affili[ée]e?|assur[ée]e?|affiliation|"
    r"raqa?m\s+(?:el\s+)?(?:damen|daman|dhaman)|S21\.G00\.30\.001",
    r"NSS",
    "رقم ال?ضمان|ال?ضمان ال?اجتماعي|رقم ال?انتساب|رقم بطاقة ال?(?:تامين|ضمان)|رقم ال?تامين(?:ات)?|الرقم التاميني|ال?تامينات ال?اجتماعية|رقم ال?(?:انخراط|اشتراك|مشترك|منخرط|مؤمن|تقاعد|معاش)|"
    "رقم (?:صاحب العمل|ال?مؤجر|ال?مشغل)|رقم ال?صندوق")
_TAX = _label(
    rf"matricule\s+fiscale?|identifiant\s+fiscal|num[ée]ro\s+fiscal|{_N}(?:tva|identification\s+fiscale)|tva\s+intra\w*|"
    r"(?:sales\s+)?(?:tax|vat)\s+(?:id|number|no\.?|registration|reg\.?|card|file)(?:\s+(?:number|no\.?))?|"
    r"raqa?m\s+(?:el\s+)?(?:tharibi|dharibi|daribi|jibaei|jibai)",
    r"M\.?F\.?|N\.?I\.?F\.?|I\.?F\.?(?!\s+\w+\s*[<>=])|TRN|TIN",
    "ال?(?:معرف|تعريف|رقم|ملف) ال?(?:جبائي|ضريبي)|رقم ال?ضريبي|بطاق(?:ة|ت)(?:ي|ك|ه|ها|نا)? ال?ضريبية|رقم ال?ضريبة|رقم ال?تسجيل ال?ضريبي|رقم (?:حساب )?(?:ضريبة )?القيمة المضافة|رقم المكلف|"
    "الرقم المالي")
_COMPANY = _label(
    r"sir(?:en|et)|S21\.G00\.06\.001|r\.?c\.?s\.?|registre\s+d[eu]\s+commerce|identifiant\s+(?:unique|statistique)|article\s+d.imposition|art\.?\s+imp(?:osition|\.)?|"
    r"commercial\s+regist(?:er|ry|ration)|(?:trade|business|commercial)\s+licen[cs]e|company\s+(?:number|no\.?|registration)|registration\s+(?:number|no\.?)|sijil+\s+(?:el\s+)?t[iou]jari",
    r"R\.?C\.?|RNE|I\.?C\.?E\.?|A\.I\.?|CR(?=\s*(?:n[°o]|no\.?|number|[:=]))",
    "ال?سجل ال?تجاري|ال?سجل الوطني للمؤسسات|الرقم (?:الموحد|الاحصائي)|رقم التعريف الاحصائي|رقم ال?(?:منشاة|رخصة|شركة)|ال?رخصة ال?تجارية|"
    "التعريف الموحد للمقاولة|ال?مادة ال?ضريبية")
_STAFF = _label(
    r"(?:matricule|mle|matr?\.)(?!\s+(?:fiscale?|cnss|cnrps|social))|(?:employee|staff|personnel|payroll|worker|student|badge)[\s_]*(?:id|number|no\.?|code|#)|"
    rf"{_N}(?:salari[ée]e?|employ[ée]e?|agent|badge|[ée]tudiante?|inscription|dossier\s+(?:du\s+)?personnel)|identifiant\s+(?:interne|salari[ée]e?|agent)",
    r"MLE|BADGE",
    "الرقم (?:الوظيفي|الجامعي|الدراسي|الامتحاني|الاداري|الذاتي|الالي)|رقم ال?(?:موظف|موظفة|اجير|اجيرة|عامل|عاملة|عون|مستخدم|طالب|طالبة|تلميذ|قيد|تسجيل|جلوس|شارة)|"
    "رقم الامتحاني|المعرف (?:الداخلي|الوحيد)|ال?رقم ال?وظيفي")
_ACCOUNT_WORDS = (rf"r\.?i\.?b\.?|c\.?c\.?p\.?|{_N}comptes?|comptes?\s+(?:bancaires?|postal|postaux|courants?)|(?:bank\s+)?(?:account|acct?)[\s_]*(?:number|no\.?|#|details)|bank\s+details",
                  "رقم ال?حساب|ال?حساب ال?(?:بنكي|بريدي|مصرفي|جاري)|ال?حساب رقم|الريب")
_ACCOUNT = _label(_ACCOUNT_WORDS[0], r"RIB", _ACCOUNT_WORDS[1])
_ACCOUNT_WORD = _label(r"comptes?|accounts?|acct?", r"RIB", "ال?حساب(?:ي|ه|ها|ك)?")   # ledger accounts have up to 8 digits

_VAT_FR = r"FR\s?\d{2}(?:\s?\d{3}){3}"
_TN_TAX = r"\d{6,7}\s?/?\s?[A-Z](?:\s?/?\s?[A-Z]){0,2}(?:\s?/?\s?\d{3})?(?![A-Za-z\d])"
_KEY = r"\d{6,12}\s?(?:(?i:cl[ée])|مفتاح|المفتاح)\s?:?\s?\d{2}"                             # Algerian postal account (CCP)
_CODE = r"(?<![^\W_])[A-Z]{1,4}[ \-/]?\d{2,10}(?:[\-/]\d{1,6})?"


def _luhn(value: str) -> bool:
    return _luhn_ok(re.sub(r"\D", "", value))


def _vat_fr(value: str) -> bool:
    digits = re.sub(r"\D", "", value)
    return int(digits[:2]) == (12 + 3 * (int(digits[2:]) % 97)) % 97


def _mod97(value: str) -> bool:
    """The Moroccan ICE, and bank account numbers (RIB) of 20 to 24 digits: the last two digits make the whole divisible by 97."""
    return int(re.sub(r"\D", "", value)) % 97 == 0


def _any(_value: str) -> bool:
    return True


LABELLED_NUMBERS = [
    # these shapes speak for themselves
    ("TAXID", re.compile(rf"(?<![^\W_])(?P<v>{_VAT_FR})(?!\d)"), _vat_fr),
    ("COMPANYID", re.compile(r"(?<![\d.,])(?P<v>\d{3} \d{3} \d{3} \d{5})(?!\d)"), _luhn),                              # SIRET as printed
    ("COMPANYID", re.compile(r"(?<![\d.,])(?P<v>00\d{13})(?!\d)"), _mod97),                                             # Moroccan ICE
    ("COMPANYID", re.compile(r"(?<!\d)(?P<v>\d{2}\s?/\s?\d{2}\s?-?\s?\d{6,8}\s?[A-Z]\s?\d{2})(?![^\W_])"), _any),      # Algerian company register
    ("RIB", re.compile(r"(?<![\w.,])(?<![A-Za-z]\d\d )(?P<v>\d(?:[ \-]?\d){22,23})(?![ \-]?\d)"), _mod97),              # France 23, Morocco 24; not in an IBAN
    ("ACCOUNT", re.compile(r"(?<![\w.+\-])(?P<v>[\w.+\-]{2,64}@instapay)(?![\w.])"), _any),                             # Egypt
    # the rest need their label
    ("TAXID", _rule(_TAX, rf"{_VAT_FR}|{_TN_TAX}|(?:[A-Z]{{2}} ?)?{_digits(6, 20)}"), _any),
    ("TAXID", _rule(rf"(?:{_ar('المعرف')}|(?i:identifiant|login))", _TN_TAX, gap=r"\s*[:=]?\s*"), _any),
    ("SOCIALID", _rule(_SOCIAL, rf"[12]\s?\d\d\s?\d\d\s?2[AB]\s?\d{{3}}\s?\d{{3}}(?:\s?\d\d)?|{_digits(7, 20, '[ /-]')}|\d{{6}}"), _any),
    ("COMPANYID", _rule(_COMPANY, r"\d{1,7}\s?/\s?[A-Z]\s?/\s?\d{2,4}|" + _TN_TAX + r"|(?:[A-Z]{1,2}[ \-]?|[A-Z]{3,6}[/\-])?(?!(?:19|20)\d\d(?![ ./\-]?\d))" + _digits(4, 15), _ALONE), _any),
    ("RIB", _rule(_ACCOUNT, r"\d{5}\s?\d{5}\s?[\dA-Z]{11}\s?\d{2}|" + _digits(20, 24)), _any),
    ("COMPANYID", _rule(_label(r"n[°o]\s*nis", r"N\.?I\.?S\.?", "الرقم الاحصائي"), _digits(15, 15)), _any),                 # NIS is a currency too
    ("ACCOUNT", _rule(_ACCOUNT, rf"{_KEY}|{_digits(8, 28)}"), _any),
    ("ACCOUNT", _rule(_ACCOUNT_WORD, rf"{_KEY}|{_digits(10, 28)}"), _any),
    ("STAFFID", _rule(_STAFF, rf"{_CODE}|(?!(?:19|20)\d\d(?!\d)){_digits(3, 12, '[-/]')}", _ALONE), _any),
    ("STAFFID", re.compile(r"(?<![^\W_])(?P<v>EMP[ \-_#]?\d{2,8})(?![^\W_])"), _any),
    ("SOCIALID", _said_after(_SOCIAL, _first(7, 20, "[ /-]")), _any),
    ("TAXID", _said_after(_TAX, _first(6, 20)), _any),
    ("COMPANYID", _said_after(_COMPANY, _first(5, 15)), _any),
    ("STAFFID", _said_after(_STAFF, rf"{_CODE}|{_first(3, 12, '[-/]')}"), _any),
    ("ACCOUNT", _said_after(_ACCOUNT, _first(8, 28)), _any),
]
