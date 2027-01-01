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
    """Arabic as people type it: "رقم البطاقه الضريبيه", "رقمي الضريبي", "أرقام الانخراط"."""
    words = words.replace("ا", "[أإآا]").replace("ة", "[ةه]").replace("ؤ", "[ؤو]").replace("ي", "[يى]")
    words = words.replace("رقم ", "(?:رقم(?:ي|ك|ه|ها|نا|كم)?|[أا]رقام|نومرو) ").replace("[أإآا]ل?", "(?:ال)?")
    return words.replace(" ", r"\s+")


def _label(latin: str, exact: str, arabic: str) -> str:
    """latin: any case, and as one word in a link ("?matricule_fiscal="). exact: short capitals such as RC, which are ordinary letters in
    lower case except in a link ("?rc="). No letter may touch either. What follows is not a reference to a law."""
    latin = latin.replace(r"\s+", r"[\s_]*")
    return rf"(?:(?<![^\W\d_])(?:(?i:{latin})|{exact})(?![^\W\d_])|[?&](?i:{exact})(?==)|{_ar(arabic)}){_NOT_A_LAW}"


_NOT_A_LAW = r"(?!\s+(?:(?i:d[ée]cret|art\.|article|loi|circulaire|arr[êe]t[ée])|فصل|الفصل|قانون|المادة|منشور|مرسوم))"
_COIN = (r"(?:[€$%](?!\d)|[kKmM]?(?:DA|da)(?![^\W\d_])|(?i:[km]?dt|tnd|[km]?dhs?|mad|dzd|k?eur|usd|sar|aed|egp|qar|kwd|bhd|omr|lyd|iqd|jod|lbp|euros?|dinars?|dirhams?|millimes?|riyals?|ll|f\s?cfa|fcfa|xof|xaf)(?![^\W\d_])|"
         r"دينار|درهم|دج|أورو|اورو|يورو|مليم|ريال|جنيه|ليرة|د(?![^\W_]|\.\s?[^\W_])|[دلجر]\.\s?[تمجكأإالسقع](?![^\W_]))")
_COUNT = (r"(?:[jJhH](?![^\W_]|\.|\s+[A-ZÀ-Þ])|(?i:jours?|heures?|mois|ans?|days?|hours?|months?|enfants?|children|salari[ée]s|employ[ée]s|agents|personnes|affili[ée]s|assur[ée]s|employees|"
          r"workers|people|lignes)(?![^\W_])|يوم|أيام|ايام|ساع|شهر|أشهر|اشهر|أبناء|ابناء|أطفال|عامل|موظف|أجير)")
# " 1 250,000", " 900 DT", " 26 jours", " 01/01/2026": what may follow a number on a payslip
_AMOUNT = (rf"(?: {{1,3}}|/)(?:(?:(?!0\d)\d{{1,3}}(?:[ .]?\d{{3}}){{0,2}}|000(?:[ .]?000){{0,2}})(?:[.,]\d|\s?(?:{_COIN}|{_COUNT}))|"
           r"\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}(?!\d)|(?:19|20)\d\d-\d\d-\d\d(?!\d))")
# a phone as people space it: "0661 23 45 67", "0612 345 678", "(212) 555-0147"; and a card or an account in groups of four
_PHONE = r"(?:0\d{3}[ .\-]\d{6}|0\d{1,3}(?:[ .\-]\d\d){3,4}|0\d{3}[ .\-]\d{3}[ .\-]\d{3}|\d\d \d{3} \d{3}|\d{3}\)?[ .\-]\d{3}[ .\-]\d{4})(?![ .\-]?\d)"
_NOT_A_DATE = (r"(?!\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}(?!\d))(?!(?:19|20)\d\d[/.\-]\d{1,2}[/.\-]\d{1,2}(?!\d))"
               r"(?!(?:19|20)\d\d\s?[/\-]\s?(?:(?:19|20)\d\d|\d\d)(?!\d))(?!(?:0?[1-9]|1[0-2])/(?:19|20)\d\d(?!\d))(?!(?:0?[1-9]|[12]\d|3[01]) (?:0?[1-9]|1[0-2]) (?:19|20)\d\d(?! ?\d))")   # nor "2025/2026", "01/2026"
_STREET = r"(?:(?i:bis|ter|rue|avenue|av\.|bd|boulevard|route|impasse|place|cit[ée]|chemin|quai|all[ée]e|r[ée]sidence|street|road)(?![^\W_])|شارع|نهج|طريق|زنقة|حي\s)"
_NOT_AFTER_COIN = r"(?<![€$£])(?<![€$£] )(?<!(?:SAR|AED|QAR|KWD|BHD|OMR|LBP|EGP|LYD|IQD|JOD|TND|MAD|DZD|EUR|USD) )"
# "N° CNSS du salarié : 1234", or the value on the next line. Not "compte eg1837...": letters that touch the digits belong to them. Not
# "MF non reçu, RIB 1234" or "RC et RIB : 08 006 ...": there another label begins.
_OTHER = r"(?!(?<![^\W\d_])(?:(?i:rib|iban|t[ée]l(?:[ée]phone)?|gsm|phone|mobile|passeport|passport|(?:solde|montant)\s+de)(?![^\W_])|(?:ال)?(?:[آأا]يبان|هاتف|جواز)))"
_GAP = rf"(?:(?:{_OTHER}[^\d\n,;،]|[,;،](?!\s*(?:[A-Z]{{2}}|رقم|(?:ال)?(?:حساب|بطاقة|هاتف|جواز)))){{0,24}}?[^\dA-Za-z_\n]|[ \t:]*\r?\n(?:[^\d\n]{{0,5}}?[^\dA-Za-z\n])??)??"
# After the number: no letter, no address ("4512@example.com"), no decimals and no currency: an amount is not a number of this kind.
_END = rf"(?![^\W_])(?![\w.+\-]{{0,40}}@)(?![.,]\d{{1,3}}(?!\d))(?!\s?(?:{_COIN}|{_COUNT}))(?!,?\s?{_STREET})"
_SHORT = rf"(?:(?={_AMOUNT})|(?![ .,/\-]?\d))"                                          # three digits may be the start of "412 350"


# another number right after: a phone, a tax number
_NEIGHBOUR = rf"/{_PHONE}| 0\d(?: \d\d){{4}}(?!\d)| {{1,2}}\d{{7}} ?/?[A-Za-z](?![A-Za-z])"


def _digits(least: int, most: int, marks: str = r"[.\-/]") -> str:
    """So many digits, perhaps in groups. The groups never reach into an amount, and stop at the last one when they can."""
    groups = rf"\d(?:(?!{_AMOUNT}|{_NEIGHBOUR})(?:{marks}|[/\-] | [/\-]| {{0,2}})\d){{{least - 1},{most - 1}}}"
    return _NOT_A_DATE + _NOT_AFTER_COIN + rf"(?<![\d.,])(?:{groups}(?:(?={_AMOUNT}|{_NEIGHBOUR})|(?![ .\-/]?\d))|{groups})"


def _first(least: int, most: int, separators: str = r"[ .\-/]") -> str:
    """The same for a number that stands before its label: it starts where the digits start, or a long column would be read from every digit."""
    return _NOT_A_DATE + rf"(?<![\d.,])(?<!\d{separators})\d(?:{separators}{{0,2}}\d){{{least - 1},{most - 1}}}"


def _rule(label: str, value: str, gap: str = _GAP) -> re.Pattern:
    return re.compile(rf"{label}{gap}(?P<v>{value}){_END}")


def _said_after(label: str, value: str) -> re.Pattern:
    """ "5585918073 هو رقم الاشتراك", "8302160584 est mon numéro CNSS" """
    return re.compile(rf"(?P<v>{value})(?!\d)(?:\s{{0,3}}[,،(]?\s{{0,3}}(?:هو|هي|is|est|c.est)\s+(?:(?:le|la|the|mon|son|my|his|her|our|notre)\s+)?)"
                      rf"(?:num[ée]ro\s+|n[°ºo]\s*)?{label}")


_N = r"(?:n[°ºo]?\.?|num(?:[ée]ros?)?\.?|numbers?|nos?\.?|codes?)[\s_]*(?:d[eu]s?[\s_]+|d.|de\s+la\s+|de\s+l.)?"
_SOCIAL = _label(
    rf"c\.?n\.?s\.?s\.?|cnrps|cnas|casnos|cnops|cimr|cnam|urssaf|nssf|gosi|{_N}(?:s\.?\s?s\.?|s[ée]cu(?:rit[ée])?|assur[ée]e?s?|affili[ée]e?s?|affiliation|immatriculation|"
    r"employeurs?|adh[ée]rente?s?)|n\.?i\.?r\.?|s[ée]curit[ée]\s+sociale|social\s+(?:security|insurance)|(?:insurance|pension|employer)\s+(?:numbers?|no\.?|card)|"
    r"affili[ée]e?|assur[ée]e?|affiliation|adh[ée]rent|raqa?m\s+(?:el\s+)?(?:damen|daman|dhaman)|S21\.G00\.30\.001",
    r"NSS|AMO(?=\s*(?:n[°o]|:))",
    "رقم ال?ضمان|ال?ضمان ال?اجتماعي|رقم ال?انتساب|رقم بطاقة ال?(?:تامين|ضمان)|رقم ال?تامين(?:ات)?|الرقم التاميني|ال?تامينات ال?اجتماعية|"
    "رقم ال?(?:انخراط|اشتراك|مشترك|منخرط|مؤمن|تقاعد|معاش|كناس)|رقم (?:صاحب العمل|ال?مؤجر|ال?مشغل)|رقم ال?صندوق")
_TAX = _label(
    rf"matricules?\s+fisca(?:le?|ux)|identifiants?\s+fisca(?:l|ux)|{_N}(?:fiscal|tva|identification\s+fiscale)|tva\s+intra\w*|(?:tva|vat)(?=\s*:?\s*[a-z]{{2}}\s?\d{{8}})|(?:patente|taxe\s+professionnelle)(?=\s*(?:n[°o]|:))|"
    r"(?:sales\s+)?(?:tax|vat)\s+(?:id|numbers?|no\.?|registration|reg\.?|card|file)(?:\s+(?:number|no\.?))?|"
    r"raqa?m\s+(?:el\s+)?(?:tharibi|dharibi|daribi|jibaei|jibai)",
    r"M\.?F\.?|N\.?I\.?F\.?|I\.?F\.?(?!\s+\w+\s*[<>=]|\()|TRN|TIN",
    "ال?(?:معرف|تعريف|رقم|ملف)ي? ال?(?:جبائي|ضريبي)|بطاق(?:ة|ت)(?:ي|ك|ه|ها|نا)? ال?ضريبية|رقم ال?ضريبة|رقم ال?تسجيل ال?ضريبي|رقم (?:حساب )?(?:ضريبة )?القيمة المضافة|"
    "رقم المكلف|الرقم المالي|ال?باتيندة")
_COMPANY = _label(
    r"sir(?:en|et)s?|S21\.G00\.(?:06\.001|11\.001)|r\.?c\.?s\.?|registre\s+d[eu]\s+commerce|identifiant\s+(?:unique|statistique)|article\s+d.imposition|"
    r"art\.?\s+imp(?:osition|\.)?|commercial\s+regist(?:er|ry|ration)|(?:trade|business|commercial)\s+licen[cs]e|company\s+(?:numbers?|no\.?|registration)|"
    r"registration\s+(?:number|no\.?)|sijil+\s+(?:el\s+)?t[iou]jari",
    r"(?<![Aa]ssurance )R\.?C\.?(?!\s+(?i:pro|exploitation|d[ée]cennale|auto|vie))|RNE|I\.?C\.?E\.?|A\.I\.?|IU|CR(?=\s*(?:n[°o]|no\.?|number|[:=]))",
    "ال?سجل ال?تجاري|ال?سجل الوطني للمؤسسات|الرقم (?:الموحد|الاحصائي)|رقم التعريف الاحصائي|رقم ال?(?:منشاة|رخصة|شركة)|ال?رخصة ال?تجارية|"
    "التعريف الموحد للمقاولة|ال?مادة ال?ضريبية")
_STAFF = _label(
    r"(?:matricules?|mles?|matr?\.)(?!\s+(?:fisca|cnss|cnrps|social))|mat(?=\s*[:.]?\s*[a-z]{0,3}\d{3,6}(?!\s?(?:[g×x*]|inox|acier|\d)))|emp\.?\s+no\.?|id\s+(?:salari[ée]|employ[ée])e?|"
    r"(?:employees?|staff|personnel|payroll|worker|student|badge)[\s_]*(?:ids?|numbers?|no\.?|codes?|#)|(?:badge|employee|employ[ée]e?|salari[ée]e?)\s?n[°o]|"
    rf"{_N}(?:salari[ée]e?|employ[ée]e?|agent|badge|[ée]tudiante?|inscription|dossier\s+(?:du\s+)?personnel)|identifiant\s+(?:interne|salari[ée]e?|agent)|S21\.G00\.30\.019",
    r"MLE|BADGE",
    "ال?رقم ال?(?:وظيفية?|جامعي|دراسي|امتحاني|اداري|ذاتي|مهني)|الرقم الالي|"
    "رقم ال?(?:موظف|موظفة|اجير|اجيرة|تاجير|عامل|عاملة|عون|مستخدم|طالب|طالبة|تلميذ|قيد|تسجيل|جلوس|شارة)|معرف ال?اجير|الاجير (?:رقم|عدد)|رقم الامتحاني|"
    "المعرف (?:الداخلي|الوحيد)")
# The file of a patient, and the policy of a health insurance: MRN-194077, P-7707-74455, 386704.
_MEDICAL = _label(
    r"(?:medical|patient|hospital|clinic)\s+(?:(?:records?|files?|charts?)\s*(?:numbers?|no\.?|ids?|#)|record|file|chart)|(?:hospital|chart)\s+(?:numbers?|no\.?)|(?:health\s+)?insurance\s+id|member(?:ship)?\s+(?:id|no\.?)|patient\s+(?:ids?|numbers?|no\.?)|(?:insurance\s+)?policy\s+(?:numbers?|no\.?|#)|"
    rf"(?:{_N})?dossier\s+(?:m[ée]dical|patient|hospitalier|d.hospitalisation)|{_N}(?:patiente?|police)|police\s+(?:d.assurance\s+)?(?:(?:sant[ée]|maladie)\s+)?(?:n[°ºo]|num[ée]ro)|contrat\s+(?:de\s+)?(?:sant[ée]|mutuelle|pr[ée]voyance)\s+(?:n[°ºo]|num[ée]ro)",
    r"MRN|IPP",
    "رقم ال?ملف ال?(?:طبي|صحي)|ال?ملف ال?(?:طبي|صحي)|رقم ملف(?:ي|ك|ه|ها)|رقم ال?ملف (?:بتاعي|ديالي|متاعي|حقي)|(?:رقم )?ملف ال?(?:مريض|مريضة|طبي)(?: رقم)?|رقم ال?(?:مريض|مريضة)|رقم ال?وثيقة ال?(?:صحية|طبية)|رقم وثيقة ال?تامين|(?:رقم )?بوليصة ال?تامين|رقم ال?بوليصة|رقم ال?عضوية(?: في ال?تامين(?: ال?(?:طبي|صحي))?)?")
_NOT_YEAR = r"(?!(?:19|20)\d\d(?![ ./\-]?\d))"
# 386704, 1234 5678, AB-1234-CD-567, 55/2023/900871
_FILE = (rf"{_NOT_YEAR}{_NOT_A_DATE}{_NOT_AFTER_COIN}(?<![^\W_])(?!{_PHONE})(?=[A-Z]{{0,4}}[\-/ ]?(?:[\-/ ]?\d){{4}})(?:[A-Z]{{1,4}}[\-/ ]?)?\d{{1,10}}"
         rf"(?:[\-/]\d{{1,8}}|(?!{_AMOUNT}) \d{{3,4}}(?!\d)|[\-/][A-Z]{{1,4}}(?![^\W\d_])[\-/]?(?:\d{{1,8}})?){{0,4}}[A-Z]?(?![\-/]?\d)")
_INSURER = rf"(?:(?<![^\W\d_])(?i:mutuelle|assurance|assureur|insurer|insurance)(?![^\W\d_])|{_ar('ال?تامين')})[^\n.\d]{{1,60}}?(?:(?<![^\W\d_])(?i:police|policy|contrat|claim|sinistre)|{_ar('ال?(?:وثيقة|بوليصة|مطالبة)(?: رقم)?')})"
# What stands before such a number: its label; an insurer and its policy; the word file, when the rest of the line speaks of a doctor; a link of a laboratory.
_MEDICAL_BEFORE = (rf"(?:{_MEDICAL}{_GAP}|{_INSURER}\s{{1,2}}|(?:(?i:{_N}dossier)|{_ar('(?:رقم ال?ملف|ال?ملف رقم)')})\s{{0,2}}:?\s{{0,2}}(?=[^\n]{{0,80}}?(?:(?<![A-Za-zÀ-ÿ])(?i:patient|h[oô]pital|clinique|cardio|"
                   r"chirurg|m[ée]dec|m[ée]dical|radiolog|urgences|consultation|maternit[ée]|hospital|clinic|doctor)|مستشفى|عياد|مصح|طبيب|الدكتور|مريض|موعد|جراح|أشعة|اشعة|تحاليل))|"
                   r"(?i:https?://[^\s?]{0,80}?(?<![a-z])(?:labo\w{0,10}|lab|clini\w{1,6}|hospit\w{1,4}|patients?|health\w{0,8}|sant[eé]|medic\w{1,8})(?![a-z])[^\s?]{0,80}\?(?:[^\s&]{0,80}&){0,6}?"
                   r"(?:file|dossier|patient|mrn|record|malaf)(?:_?(?:id|no|num))?=))")
_ACCOUNT_WORDS = (rf"r\.?i\.?b\.?|c\.?c\.?p\.?|{_N}comptes?|comptes?\s+(?:bancaires?|postal|postaux|courants?)|(?:bank\s+)?(?:account|acct?)[\s_]*(?:numbers?|no\.?|#|details)|bank\s+details",
                  "رقم ال?حساب|ال?حساب ال?(?:بنكي|بريدي|مصرفي|جاري)|ال?حساب رقم|الريب")
_ACCOUNT = _label(_ACCOUNT_WORDS[0], r"RIB", _ACCOUNT_WORDS[1])
_ACCOUNT_WORD = _label(r"comptes?|accounts?|acct?", r"RIB", "ال?حساب(?:ي|ه|ها|ك)?")   # ledger accounts have up to 8 digits

_VAT_FR = r"(?i:FR)\s?\d{2}(?:\s?\d{3}){3}"
_L = r"[A-Za-zء-ي]"
_LONE = r"(?![A-Za-zء-ي°'’]|\. ?[A-Za-zء-ي])"                                                 # a letter alone, not the start of "Le", "R.C." or "n°"
# 1234567A, 1234567/A/B/M/000, 1234567 A B M 000, 1234567a/m/000, 1234567أ/م/000. Not the next label: "1234567 CIN AB123456", "1250000 DT".
_TN_TAX = (rf"\d{{6,7}}(?:{_L}|(?:[/.\-]| [/\-] (?!{_L}-)){_L}{_LONE}|[/.\-]{_L}{{2,3}}(?=[/.\-]?0\d\d(?!\d))| [A-Z](?![A-Za-z°]|\. ?[A-Z])| (?=[A-Z]{{2,3}} ?00\d(?! ?\d))[A-Z])"
           rf"(?:{_L}|(?:[/.\-]| [/\-] (?!{_L}-)){_L}{_LONE}|[/.\-]{_L}{{2,3}}(?=[/.\-]?0\d\d(?!\d))| [A-Z](?![A-Za-z°]|\. ?[A-Z])){{0,2}}(?:(?:(?: ?[/.\-] ?| )?0\d\d|/\d{{3}})(?!\d|[ .\-]\d{{3}}[ .\-]\d{{4}}))?(?![A-Za-zء-ي\d])")
_KEY = r"\s?(?:(?i:cl[ée])|ال?مفتاح)\s?:?\s?\d{2}".replace("ال?", "(?:ال)?")
_POSTAL = r"\d{6,12}" + _KEY                                                            # Algerian postal account (CCP)
# French social security number: 13 digits (2A and 2B are Corsica) and a key of two, which is not "26 jours"
_NIR = rf"(?:[12]\d{{4}}(?:\d\d|2[AB])\d{{6}}|[12]\s\d\d\s\d\d\s(?:\d\d|2[AB])\s\d{{3}}\s\d{{3}})(?: ?\d\d(?!\d)(?!\s?(?:{_COIN}|{_COUNT})))?(?!\d)"
_NOT_IBAN = r"(?![A-Za-z]{2}\d\d ?(?:[\dA-Z]{4} ?){3})"
# Employee numbers: 412, 4512, E-3845, TN-HR-4512, 4512-A. "Matricule" is also the plate of a car: 12345-A-67 whole, "136 تونس 3518" is a plate.
_BADGE = (r"(?!\d{1,3}\s?(?:تونس|(?i:tun?)(?![a-zA-Z]))\s?\d)" + _NOT_YEAR + _NOT_A_DATE + rf"(?!{_PHONE}|\d{{4}}(?: \d{{4}}){{3,4}}(?!\d))(?<![^\W_])(?:\d{{3}}{_SHORT}|"
          rf"(?=[A-Za-z\-/]{{0,9}}\d[\dA-Za-z\-/]{{0,9}}\d|[A-Z]{{1,3}} \d\d)(?!\d{{1,3}}(?![\dA-Za-z\-/])|[A-Z]{{1,3}} \d{{1,3}} \d{{3}}[.,]\d)(?:[A-Za-z]{{1,5}}[\-/]){{0,2}}[A-Za-z]{{0,5}} ?{_NOT_A_DATE}\d{{1,12}}[A-Za-z]{{0,2}}"
          rf"(?:(?!{_AMOUNT}|/{_PHONE})[\-/](?:\d{{1,8}}[A-Za-z]{{0,2}}|[A-Za-z]{{1,2}}(?![A-Za-z]|\.? [A-Z][a-z]))){{0,3}}(?: ?[ء-ي] ?\d{{1,2}}(?![\d/]))?)")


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
    ("CARD", re.compile(r"(?<![\w.,])(?<!(?<!\d)\d{4}[ \-])(?P<v>\d{4}[ \-]\d{4}[ \-]\d{4}[ \-]\d{4})(?!\d|[ \-]\d{4}(?!\d))"), _luhn),                       # "matricule et carte 4532 ..."
    ("TAXID", re.compile(rf"(?<![^\W_])(?P<v>{_VAT_FR})(?!\d)"), _vat_fr),
    ("COMPANYID", re.compile(r"(?<![\d.,])(?P<v>\d{3} \d{3} \d{3} \d{5})(?!\d)"), _luhn),                              # SIRET as printed
    ("COMPANYID", re.compile(r"(?<![\d.,])(?P<v>00\d{13})(?!\d)"), _mod97),                                             # Moroccan ICE
    ("COMPANYID", re.compile(r"(?<!\d)(?P<v>\d{2}\s?/\s?\d{2}\s?-?\s?\d{6,8}\s?[A-Z]\s?\d{2})(?![^\W_])"), _any),      # Algerian company register
    ("RIB", re.compile(r"(?<![\w.,])(?<![A-Za-z]\d\d )(?P<v>\d(?:[ \-]?\d){22,23})(?![ \-]?\d)"), _mod97),              # France 23, Morocco 24; not in an IBAN
    ("RIB", re.compile(r"(?<![\w.,])(?P<v>\d\d(?: \d{3} \d{13} |-\d{3}-\d{13}-)\d\d)(?!\d)"), _any),                                       # Tunisia, as printed
    ("ACCOUNT", re.compile(r"(?<![\w.+\-])(?P<v>[\w.+\-]{2,64}@instapay)(?![\w.])"), _any),                             # Egypt
    ("STAFFID", re.compile(r"(?<![^\W_])(?P<v>MRN-\d{4,10})(?![^\W_])"), _any),                                        # the file of a patient
    # the rest need their label
    ("TAXID", _rule(_TAX, rf"{_VAT_FR}|{_TN_TAX}|{_NOT_IBAN}(?:[A-Za-z]{{2}} ?)?{_digits(6, 20)}"), _any),
    ("TAXID", _rule(rf"(?:{_ar('المعرف')}|(?i:identifiant|login))", _TN_TAX, gap=r"\s*[:=]?\s*"), _any),
    ("SOCIALID", _rule(_SOCIAL, rf"{_NIR}|{_TN_TAX}|\d{{8}} ?[/-] ?\d\d(?![\d/]|[.,]\d| \d)|\d{{8}}[/-]\d\d(?!\d)|{_digits(7, 20, '[./_-]')}(?:{_KEY})?|{_NOT_AFTER_COIN}\d{{6}}"), _any),
    ("COMPANYID", _rule(_label("sirens?", "SIREN", "رقم سيران"), r"\d{3} \d{3} \d{3}(?! ?\d{3} ?\d\d(?!\d))(?!\d)"), _any),
    ("COMPANYID", _rule(_COMPANY, r"\d{1,7}\s?/\s?[A-Z]\s?/\s?\d{2,4}|" + _TN_TAX + r"|(?:[A-Z]{1,2}[ \-]?|[A-Z]{3,6}[/\-])?" + _NOT_YEAR + _digits(4, 15)), _any),
    ("RIB", _rule(_ACCOUNT, r"\d{5}\s?\d{5}\s?[\dA-Z]{11}\s?\d{2}|\d{20}(?!\d)|\d\d \d{3} \d{13} \d\d(?!\d)|" + _digits(20, 24)), _any),
    ("COMPANYID", _rule(_label(r"n[°o]\s*nis", r"N\.?I\.?S\.?", "الرقم الاحصائي"), _digits(15, 15)), _any),                 # NIS is a currency too
    ("ACCOUNT", _rule(_ACCOUNT, rf"{_POSTAL}|{_digits(8, 28)}"), _any),
    ("ACCOUNT", _rule(_ACCOUNT_WORD, rf"{_POSTAL}|{_digits(10, 28)}"), _any),
    ("STAFFID", _rule(_STAFF, _BADGE), _any),
    ("STAFFID", _rule(_MEDICAL_BEFORE, _FILE, gap=""), _any),                                                          # one pattern: the browser compiles each one again
    ("STAFFID", re.compile(rf"(?<![A-Za-z0-9.,\-])(?P<v>[A-Z]{{0,4}}[\-/]?\d{{4,10}})\s{{1,2}}(?:{_ar('(?:هو |هي )?رقم (?:ال?ملف ال?طبي|ملف)')}|(?:is|est)\s+(?i:(?:my|the|his|her|mon|son|le)\s+)?"
                           r"(?i:(?:medical|patient|hospital)\s+(?:file|record|chart)|mrn|(?:insurance\s+)?policy\s+number|(?:num[ée]ro\s+(?:de\s+|du\s+)?)?dossier\s+(?:m[ée]dical|patient)))"), _any),
    ("STAFFID", re.compile(r"(?<![^\W_])(?P<v>EMP[ \-_#]?\d{2,8})(?![^\W_]|[\w.+\-]{0,40}@)"), _any),
    ("SOCIALID", _said_after(_SOCIAL, _first(7, 20, "[ /-]")), _any),
    ("TAXID", _said_after(_TAX, _first(6, 20)), _any),
    ("COMPANYID", _said_after(_COMPANY, _first(5, 15)), _any),
    # in brackets, whole numbers only: "Charges 1250000 (CNSS)" is an amount
    ("COMPANYID", re.compile(r"(?<![\d.,])(?P<v>\d(?: ?\d){8,14})(?=\s?\(\s?(?:SIREN|SIRET|ICE|NIF|NIS)\s?\))"), _any),
    ("SOCIALID", re.compile(r"(?<![\d.,])(?P<v>\d{8}[/\-]?\d\d)(?=\s?\(\s?(?:n[°o]\s?)?CNSS\s?\))"), _any),
    ("STAFFID", re.compile(r"(?<![\w.,])(?P<v>[A-Z]{0,3}-?\d{3,8})(?=\s?\(\s?(?i:matricule|mle)\s?\))"), _any),
    ("COMPANYID", re.compile(r"(?<![\d.,])(?P<v>\d{3} ?\d{3} ?\d{3})(?= ?R\.?C\.?S\.?(?![^\W_]))"), _any),              # "732 829 320 RCS Paris"
    ("STAFFID", _said_after(_STAFF, r"(?<![^\W_])[A-Z]{1,4}[ \-/]?\d{2,10}|" + _first(3, 12, "[-/]")), _any),
    ("ACCOUNT", _said_after(_ACCOUNT, _first(8, 28)), _any),
]

LABELLED_TYPES = {"TAXID", "COMPANYID", "SOCIALID", "STAFFID", "ACCOUNT", "RIB", "CLIENTID", "BALANCE"}
_BESIDE = re.compile(_AMOUNT)


def amount_or_date(text: str, start: int) -> bool:
    return _BESIDE.match(" " + text[start:start + 40]) is not None


_NOT_A_TAX_NUMBER = r"(?!(?:[A-Z]{1,4}[ \-]?)?\d{6,8}\s*/?\s*[A-Za-z]\s*/\s*[A-Za-z]\s*/\s*(?:[A-Za-z]\s*/\s*)?\d{3}(?!\d))"   # "0070193 Y/B/M/000"
_NEXT = re.compile(rf"[\"']?\s{{0,2}}(?P<mark>[,;،/|\-]|(?:et|and|ou|or|à|to|&)(?![^\W_]))?\s{{0,3}}(?:(?:et|and)\s|و\s?)?[\"']?{_NOT_YEAR}{_NOT_A_DATE}{_NOT_A_TAX_NUMBER}(?!{_PHONE})"
                   rf"(?P<v>\d\d[A-Z]{{2}}\d{{5}}|(?:[A-Z]{{1,3}} (?=\d{{5}})|[A-Za-z]{{1,4}}[\-/]?)?\d(?:(?!{_AMOUNT})[ .\-/]?\d){{2,27}}){_END}(?!\s?(?i:de|kms?|miles?|kg|nets?|bruts?|primes?|salaires?|total|montant|points?|pi[èe]ces?)(?![^\W_]))")
_LISTED = re.compile(r"(?i)(?:s|ids|numbers|numéros|cartes\s\S{1,12}|[أا]رقام\s\S{1,12}|\sin)[\s\"':=>(\[]{0,6}$")


def more_numbers(text: str, start: int, end: int) -> list[tuple[int, int]]:
    """ "matricules 4512, 4513 et 4517": the numbers that follow a labelled one in a list, as long as they have about as many digits. After a
    label in the singular, "matricule 4512, 1850" is an employee and a salary: there a list of short numbers needs "et", "/" or "-"."""
    digits, spans = len(re.sub(r"\D", "", text[start:end])), []
    joined = _LISTED.search(text[max(0, start - 30):start]) is not None
    m = _NEXT.match(text[end:end + 60])
    while m and m.start("v") > 0 and digits - 2 < len(re.sub(r"\D", "", m.group("v"))) < digits + 2:
        between, same = text[end:end + m.start("v")], text[start] == m.group("v")[0]          # "4512 / 4513", not "RC 12345 - 75001 Paris"
        joined = joined or re.search(r"[^\W\d_&]|&", between) is not None or (same and re.search(r"[/\-]", between) is not None) or (digits > 8 and between.strip() != "")
        spans.append((end + m.start("v"), end + m.end("v")))
        end += m.end("v")
        m = _NEXT.match(text[end:end + 60])
    return spans if joined else []
