# SPDX-License-Identifier: MIT
"""Identity cards, residence permits, passports, driving licences and vehicle plates, found by the word beside them.

The shapes differ from country to country and many are plain digits, so the label decides, as in labelled_numbers.py, and only the group "v" is
replaced. Shapes and sources: docs/26-arab-formats.md. A plate has a shape of its own, but "D 1234" is also a shelf, so it needs a word about a car.
All test values in this repository are invented.
"""
import re

from .labelled_numbers import _END, _N, _NOT_A_DATE, _NOT_A_TAX_NUMBER, _NOT_AFTER_COIN, _NOT_IBAN, _NOT_YEAR, _any, _ar, _label, _rule

# Not a round thousand ("permis de conduire 25000 candidats"), nor a Tunisian tax number ("0070193 Y/B/M/000"), which has a rule of its own.
_NOT_A_PAPER = rf"{_NOT_A_DATE}{_NOT_YEAR}{_NOT_IBAN}(?!\d{{1,3}}000(?![\w/%\-])){_NOT_A_TAX_NUMBER}(?!(?:RIB|IBAN|MF|NIF|RC|ICE|CNSS|CIN|CNI|TEL|GSM)(?![^\W\d_]))"
# 7651608, 1098 4060 1681 9928 99, AB-123456, 48557/2023, 401/2024/2/4579787, M806697F; in France D4K72L9M1 and 14AK29381. In a link "/" is "%2F".
# Whole or not at all, but two long numbers side by side are two numbers: "08123456 98452117".
_CODE = (rf"{_NOT_A_PAPER}{_NOT_AFTER_COIN}(?<![^\W_])(?<![\d.,]\d)(?:(?=(?:[A-Z]{{0,5}}\d){{3}})(?=\d{{0,8}}[A-Z]\w{{0,7}}\d)[A-Z\d]{{9}}(?!\w)|\d{{6,8}}[ /.\-]?[A-Z](?:[ /.\-]?[A-Z]){{1,2}}[ /.\-]?0\d\d|"
         r"(?=(?: ?\d){9})\d{2,6}(?: (?!\d{6,8} ?/? ?[A-Za-z] ?/)\d{2,7}){2,4}(?: \d{1,2})?(?![ .,/\-]?\d)|"
         r"(?:[A-Z]{1,3}[ \-]?|[a-z]{1,3})?(?:\d{7,18}(?:[/\-]\d{1,4}(?!\d))?[A-Z]{0,2}(?![.,]?\d)(?![ \-/]\d{1,6}(?!\d|[/.\-]\d))|(?=(?:(?:[/\-]|%2F| )?\d){5})\d{1,6}(?:(?:[/\-]|%2F| (?=\d{3})(?!\d{6,8} ?/? ?[A-Za-z] ?/))\d{1,7}(?!\d)){0,4}[A-Z]{0,2}(?![.,\-/]?\d)(?! \d{1,5}(?!\d|[/.\-]\d)| \d{6,}(?!\d| ?/? ?[A-Za-z] ?/))))")

# identity card, residence permit, visa, driving licence: one tag, so one label
_PAPERS = _label(
    rf"(?:{_N}|matricule\s+)(?:national(?:\s+d.identi(?:fication|t[ée]))?|permis(?!\s+de\s+(?!conduire))(?:\s+de\s+conduire)?|(?:carte\s+)?(?:nationale\s+)?d?.?identit[ée]|carte\s+nationale|c[in]{{2}}|(?:d.)?[ée]tranger)|"
    r"cnie|(?:cni|nid|nni|nin|cpr|qid)(?=\W{1,3}[a-z]{0,2}\d{7})|cin(?=[\s:]{1,3}[a-z]{1,2}\s?\d{4,7}(?!\d))|pi[èe]ce\s+d.identit[ée]|(?:titre|carte)\s+de\s+s[ée]jour|carte\s+(?:nationale\s+)?d.identit[ée](?:\s+nationale)?|(?:cartes\s+d.identit[ée]|driving\s+licen[cs]es)(?=[\s:]{1,3}(?:[A-Z]{1,2} ?\d{5}|\d{7}))|"
    r"r[ée]c[ée]piss[ée]\s+(?:n[°ºo]|num[ée]ro)|permis(?:(?:\s+de\s+conduire)?\s+(?:n[°ºo]\.?|num[ée]ro)|\s+de\s+conduire|(?=\s*:))|"
    r"(?:(?:national|identity|id|civil|identification)(?:\s+id)?(?:\s+card)?|residen(?:ce|cy|t)(?:\s+(?:permit|card|id|visa))?|(?:work|labou?r|entry|stay)\s+permit|border|iqama|(?:driv(?:ing|er.?s?)\s+)?lic(?:en[cs]e)?|driv(?:ing|er.?s?)\s+permit)\s+(?:numbers?|no\.?|#)|"
    r"national\s+id(?:entity)?(?:\s+card)?(?!\s+cards)|(?:identity|identification|id)\s+card|civil\s+(?:id|card)|emirates\s+id|visa\s+(?:number|no\.?|#|n[°ºo])(?!s)|residen(?:ce|cy|t)\s+(?:permit|card|id|visa)|iqama|visa(?=\s+\d{7,10}(?!\d))|(?<=[?&])permit|driv(?:ing|er.?s?)\s+(?:licen[cs]e|permit)|"
    r"raqa?m\s+(?:el\s+)?(?:hawiy+a|bita[kq]a)",
    r"CIN|CNI|NID|NNI|NIN|CPR|QID|(?<=ال )ID",
    "رقم (?:ال?(?:هوية|تعريف|احوال|حفيظة|اقامة|تاشيرة|حدود|رخصة|ليسن|برمي|بيرمي)|هويت(?:ي|ك|ه|ها)|(?:بطاقة )?اقامت(?:ي|ك|ه|ها)|بطاقت(?:ي|ك|ه|ها)|سجل ال?قيد|(?:كتيب|دفتر) ال?(?:عائلة|عايلة)|قومي|وطني)|رقم ال?بطاقة(?: ال?(?:شخصية|وطنية|قومية|مدنية|ذكية|موحدة|تعريف|هوية|اقامة))?|"
    "رقم ال?تعريف ال?وطني|رقم رخصة ال?(?:قيادة|سياقة|سواقة|سوق)|رقم اجازة ال?(?:سوق|سياقة|قيادة)|ال?رقم ال?(?:وطني|قومي|مدني|شخصي|سكاني)|(?:رقم )?ال?سجل ال?مدني|ال?معرف ال?وطني|(?:هويت|اقامت|رخصت)(?:ي|ك|ه|ها)|"
    "بطاقة ال?(?:تعريف|هوية|احوال|اقامة)(?: ال?وطنية)?|ال?بطاقة ال?(?:وطنية|قومية|مدنية|موحدة)|بطاقت(?:ي|ك|ه|ها)(?: ال?(?:شخصية|مدنية|وطنية))?|ال?(?:بطاقة|هوية|اقامة) رقم|ب\\.ت\\.و\\.?|"
    "(?:تصريح|رخصة|كرت|كارت) ال?اقامة|رخصة (?:رقم|ال?(?:قيادة|سياقة|سواقة|سوق|سير))|اجازة ال?(?:سوق|سياقة)|ال?(?:بيرمي|برمي)|شهادة ال?سياقة")
_PASS = _label(
    r"travel\s+document(?:\s+(?:numbers?|no\.?))?|(?:titre|document)\s+de\s+voyage|pas+e?port(?:e|s(?=[\s:]{1,3}(?:numbers?[\s:]{1,3})?(?:[A-Z]{1,2} ?\d{5}|\d\d[A-Z]|\d{7})))?(?:\s+(?:numbers?|no\.?|n[°ºo]|#))?",
    r"PP(?=[\s:#no°.]{1,6}[A-Z]{1,2}\d{6})",
    "رقم ال?(?:جواز|باسبور|باسبورت|بسبور)(?: ال?سفر)?|رقم جواز ال?سفر|جواز ال?سفر|جواز(?:ي|ك|ه|ها)|جواز رقم|جواز سفر(?:ي|ك|ه|ها)|وثيقة ال?سفر|ال?(?:باسبور|بسبور)(?:ي|ك|ه|ها)?|ج\\.س|ج\\.س\\.")

# 3303 GG 03, 12345 | ب | 26, 409 ب م, 1233D73, 14-604392, 8-9447-N, 13820 118 26, 02639-126-09, 99782 البصرة أ
_CITY = r"(?i:dubai|abu dhabi|sharjah|ajman|fujairah|ras al khaimah|umm al quwain|erbil|baghdad)|دبي|ابوظبي|أبوظبي|ابو ظبي|أبو ظبي|الشارقة|عجمان|الفجيرة|رأس الخيمة|راس الخيمة|ام القيوين|أم القيوين|بغداد|البصرة|نينوى|[أا]ربيل|كركوك|النجف|كربلاء|ذي قار|ميسان|ديالى|الأنبار|الانبار|بابل|واسط|المثنى|القادسية|صلاح الدين|دهوك|السليمانية"
# A bill or an order is no plate: "voiture de service, facture F 12845".
_THEN = r"(?:(?!(?i:factur|bon |contrat|commande|devis|invoice|order|contract|receipt|quote|warranty|garantie|r[ée]f|article|n[°ºo] de)|فاتورة|عقد|طلب|وصل|ضمان)[^\d\n.|;])"
_UNIT = r"(?! ?(?i:kgs?|kms?|cv|ch|cc|tonnes?|t|l|lbs?|miles?|mm|cm|m|g|km/h|ex\w*|pcs|pi[èe]ces|units?|كم|كغ|كلم|متر|غرام|طن)(?![^\W_]))"
_LETTERS = r"(?:[A-Z](?: ?[A-Z]){0,2}|[ء-ي](?: [ء-ي]){0,2})(?![^\W\d_])"   # Arabic letters stand apart: "عام 1997" is a year
_MARK = r"(?:[ |/\-]{0,3}|\+|%20|%2F)"
_WITH_LETTERS = (rf"(?:(?:{_CITY}) (?:[A-Z]{{1,2}}|\d{{1,2}}) ?\d{{1,5}}|\d{{1,6}} (?:{_CITY})(?: {_LETTERS})?|\d{{1,2}}{_MARK}{_LETTERS}{_MARK}\d{{1,6}}|\d{{1,6}}{_MARK}{_LETTERS}(?:{_MARK}\d{{1,3}})?|"
                 rf"{_LETTERS}{_MARK}\d{{1,6}}(?: ?[/\-] ?\d{{1,6}})?)(?![ |/\-]{{0,3}}\d)")
_SIV = r"(?!SS|WW)[A-HJ-NP-TV-Z]{2}"   # the letters of a French plate, without I, O and U
_TWO_PARTS = r"(?<![\d.,/\-])(?<!\d [\-/|] )\d{1,2} ?(?:[/\-|]|%2F) ?(?!(?:19|20)\d\d(?!\d))\d{4,6}(?![ .\-/]?\d)"
_PLATE = rf"{_NOT_A_DATE}{_NOT_A_TAX_NUMBER}(?<![^\W_])(?:\d{{1,3}} ?(?:تونس|تون|تن|ت ن|ت|ن ت|نت|T[UN]{{1,2}}|(?i:tunis(?:ie)?)|RS) ?\d{{1,5}}(?!\d)|{_WITH_LETTERS}|\d{{3,4}} [ء-ي]{{2,3}}و(?= \d)|\d{{5,6}}[ .\-]\d{{3}}[ .\-]\d{{2}}|\d{{1,3}} ?(?:[/\-|]|%2F) ?\d{{1,6}}(?:[/\-][A-Z\d]{{1,3}})?(?![ .\-/]?\d)|(?=(?:[^\n\d]{{0,3}}\d){{4}})[A-Z\d]{{1,6}}(?:[ .\-/][A-Z\d]{{1,6}}){{1,3}}(?![ .\-/]?\d)|{_NOT_YEAR}(?!\d{{1,3}}000(?!\d))\d{{3,7}}(?![ .\-/]\d| [A-Z]{{1,3}}(?!\w)|(?<!\d{{4}}) [^\d\n]{{1,8}} \d{{3}}))"
_CAR_PLATE = _label(
    r"(?:licen[cs]e|number|registration|car)\s*plates?(?:\s+(?:numbers?|no\.?))?|plate(?=\s+(?:numbers?|no)|\s*:)(?:\s+(?:numbers?|no\.?))?|plaques?\s+(?:d.immatriculation|min[ée]ralogiques?)|plaque(?=\s*(?:n[°ºo]|:))|(?:n[°ºo]\s*(?:d.)?|num[ée]ro\s+d.)?immatricul(?:ation|[ée]e?s?)|(?<=[?&])plate",
    r"(?!)",
    "ال?لوحة رقم|لوحات(?: ال?(?:سيارة|مركبة))?|ال?نمرة|نمرت(?:ه|ها|ي)|(?:سيارة|مركبة|شاحنة|عربة) رقم(?:ها)?|رقم ال?لوحة(?: ال?(?:سيارة|مركبة|عربة|معدنية))?|رقم لوحة ال?(?:سيارة|مركبة|عربة)|ال?لوحة(?: ال?معدنية)?|لوحت(?:ه|ها|ي|ك)|(?:رقم|نمرة|ترقيم) ال?(?:سيارة|عربة|مركبة)|(?:راعي|صاحب) ال?(?:سيارة|مركبة)")
_CAR = _label(r"cars?|voitures?|v[ée]hicules?|vehicles?|trucks?|camions?|camionnettes?|pick-?ups?|taxis?|vans?|lorry|minibus|motos?|motorbike|scooters?|(?:el\s+)?[3a]a?ra?beya|(?:el\s+|al\s+)?s[ae]y+ara", r"(?!)", "ال?(?:سيارة|مركبة|عربة|عربيت(?:ي|ك|ه|ها)|شاحنة|سيارت(?:ي|ك|ه|ها|نا)|بيك ?ا?ب|تاكسي|حافلة|باص|دراجة(?: نارية)?|ونيت)")

# "la plaque c'est 619517", "taxi number 619517", "نمرة العربية 619517", "carte grise 4704 CF 11", "My Toyota Camry, 21-30000"
_ON_A_CAR = _label(r"plates?|plaques?|immatriculation|immatricul[ée]e?s?|carte\s+grise|(?:car|taxi|cab|truck|vehicle|v[ée]hicule|voiture|camion|moto)\s+(?:with\s+(?:the\s+)?)?(?:number|no\.?|n[°ºo]|reg\w*\.?)", r"(?!)",
                   "(?:ال?لوحة|لوحت(?:ي|ك|ه|ها)|ال?نمر(?:ة|ه)?)(?: ال?(?:عربية|سيارة|مركبة|عربيت(?:ي|ك|ه|ها)|سيارت(?:ي|ك|ه|ها)))?|(?:ال?(?:سيارة|مركبة|عربة|شاحنة|حافلة)|تاكسي)(?: ال?(?:ذات|تحمل))? ال?رقم(?:ه|ها)?|استمارة ال?(?:سيارة|مركبة)")
_MAKES = ("Toyota|Hyundai|Kia|Nissan|Renault|Peugeot|Citroen|Dacia|Volkswagen|Ford|Fiat|Honda|Mazda|Suzuki|Mitsubishi|Isuzu|Chevrolet|Mercedes|BMW|Audi|Opel|Skoda|Jeep|Lexus|Chery|Geely|Citroën",
          "تويوتا|هيونداي|هيونداى|كيا|نيسان|رينو|بيجو|سيتروين|داسيا|فولكس|فورد|فيات|هوندا|مازدا|سوزوكي|ميتسوبيشي|شيفروليه|مرسيدس|اودي|اوبل|لكزس|شيري|كامري|كورولا")
_MAKE = _label(r"land\s+(?:rover|cruiser)", *_MAKES)
_BRAND = r"(?:VW|DS|MG|CB|CV|KM|HP|GT|MT|CC|KG|RN|[A-Z]{1,3} \d{1,2}000(?!\d))"   # "moto CB 1000", "DS 4000"
_SURE_PLATE = (rf"(?<![^\W_])(?<![\d.,/%\-])(?:{_SIV}[ \-]?\d{{3}}[ \-]?{_SIV}|[A-Z] ?\d{{5,6}}|\d{{4}} [A-Z]{{2}} \d\d|\d{{1,2}} (?!T)[A-Z] \d{{5}}(?<!000)|(?![235]008)\d{{4,5}} (?!DT|DA|DH|KD|BD|QR|SR|LE|LL|LD|RO|JD|GT|SW|CC|CV|KM|HP|KG|CH|HT)[A-Z]{{2}}|[A-Z](?: [A-Z]){{1,2}}(?: ?- ?| )\d{{3,4}}|\d{{1,5}} ?\| ?[ء-ي] ?\| ?\d{{1,2}}(?!\d| ?\|)|"
               rf"\d{{3,4}}(?: [ء-ي]){{2,3}}|[ء-ي](?: [ء-ي]){{1,2}} \d{{3,4}}|\d-\d{{4}}-[A-Z\d]{{1,2}}|\d{{5,6}}-\d{{3}}-\d\d|(?:{_CITY}) (?:[A-Z]{{1,2}}|\d{{1,2}}) ?\d{{3,5}}|\d{{4,6}} (?:{_CITY}) [ء-ي](?![^\W\d_]))")   # few other things look like this

# A paper named earlier or later in the sentence: "the passport on the desk, B05368272". Only codes that a price, a date or a count never look like.
_PAPER = _label(r"pas+e?ports?|visas?(?=[^\d\n]{0,40}[A-Z]{1,3}\d{6})|cnie|iqama|residen(?:ce|cy)\s+(?:permit|card|visa)|(?:titre|carte)\s+de\s+s[ée]jour|(?:national|identity|civil)\s+(?:id|card)|carte\s+(?:nationale|d.identit[ée])|pi[èe]ce\s+d.identit[ée]|"
                r"permis\s+de\s+conduire|driv\w+\s+(?:licen[cs]e|permit)", r"CIN|CNI",
                "ال?(?:جواز(?:ه|ها|ي|ك)?|هوية|هويت(?:ي|ك|ه|ها)|اقامة|اقامت(?:ي|ك|ه|ها)|تاشيرة|تاشيرت(?:ي|ه|ها)|باسبور)|(?:رخصة|اجازة) ال?(?:قيادة|سياقة|سواقة|سوق)|بطاقة ال?(?:تعريف|هوية|اقامة|شخصية|وطنية|مدنية)|ال?بطاقة ال?(?:شخصية|وطنية|مدنية)")
# A looser word right before a longer code: "my licence is 5452917", "السائق أحمد، رخصة 5452917"
_WEAK = _label(r"(?:my|his|her|their|our|your)\s+(?:id|identity|residency|licen[cs]e|permit)(?:\s+(?:number|no\.?))?|holder\s+of\s+(?:id|identity)(?:\s+(?:number|no\.?))?|"
               rf"identity|residency|(?:identifiant|personal)\s+(?:national|number|no\.?)|(?:{_N}|num[ée]ro\s+)d.identification(?:\s+national[e]?)?|{_N}s[ée]jour|s[ée]jour\s+n[°ºo]|carte\s+de\s+r[ée]sident(?:\s+n[°ºo])?", r"(?!)", "ال?هوية|ال?اقامة")
_LICENCE = _label(r"licen[cs]e|licen[cs]e\s+de\s+conduire|permis(?:\s+(?:cat\w*\.?\s*)?[a-e]\d?)?(?:\s+n[°ºo]\.?)?", r"DL|D\.L\.", "ال?رخصة(?: ال?(?:قيادة|سياقة|سواقة|سوق))?|رخصة قيادت(?:ي|ك|ه|ها)|رخصت(?:ي|ك|ه|ها)")
_SAYS = r"(?:\s*(?:no\.?|n[°ºo]|#))?[\s:：=#(«\"]{0,3}(?:(?:is|was|reads?|est|c.est|porte\s+le\s+num[ée]ro|هو|هي|رقم(?:ه|ها)?)[\s:]{1,2})?"
_LOOSE = rf"(?:(?!{_BRAND})(?:[A-Z]{{1,3}} \d{{3,6}}|\d{{3,6}} (?!DT|DA|DH|TND|MAD|DZD|USD|EUR|HT|TTC|KG|KM|GT|SW|CV|LBP|SAR|AED|QAR|KWD|BHD|OMR|EGP|LYD|IQD|JOD|SYP|SDG|YER|MRU|DJF|KMF|SOS)[A-Z]{{1,3}}(?: \d{{1,3}})?|\d{{4,6}}/\d{{1,2}})(?![ \-/.]?\d)|(?<![\d.,/%\-+]){_NOT_A_TAX_NUMBER}\d{{5,7}}(?<!000))"
_SURE_CODE = rf"(?<![^\W_])(?<![\d.,/%\-+]){_NOT_A_PAPER}(?:(?:[A-Z]{{1,3}} ?\d{{5,9}}|\d{{7,18}}(?! \d{{1,6}}(?!\d|[/.\-]\d))|\d{{6}}(?! \d+(?!\d|[/.\-]\d)))(?<!000)|\d\d[A-Z]{{2}}\d{{5}}|\d{{4,6}}/\d{{2,6}}){_END}(?![%/@]|[.,\-]\w)"
_UNTIL = r"(?:(?i:valid\s+(?:un)?til(?:l)?|valid\s+(?:to|through)|expir(?:es|ing|y)|valable\s+jusqu.(?:au|en)|expire\s+le)|صالحة? (?:حتى|لغاية|[إا]لى)|[تي]نتهي)(?![^\W\d_])"

# https://services.example/inquiry?national_id=19575592086
_IN_LINK = (r"[?&;#](?![\w\-]*(?:date|expir|year|type|status|count|lang|page|step|price))(?i:{names})(?:[_\-]?(?:no|num|number|numero|id|code|n))?"
            r"=(?!(?:19|20)\d\d(?!\w)|\d{{4}}-\d\d-\d\d)(?P<v>(?=(?:[^\s&\d]*\d){{4}})[\w%+\-./]{{4,60}})")
_LINKS = [
    ("PASSPORT", r"(?:[a-z]+[_\-]?)?(?:passe?port|travel[_\-]?doc(?:ument)?|jawaz)|pp(?=[_\-]?n|=)|doc(?:ument)?(?=[_\-]?(?:no|num|id))"),
    ("PLATE", r"(?:[a-z]+[_\-]?)?(?:plate|plaque|immat(?:riculation)?|vrn|vehicle|v[ée]hicule|lawha)"),
    ("NATID", r"(?:national|nat|civil|citizen|personal|person|emirates|identity|resident|holder)[_\-]?(?:id|card|no|number|num)|n(?:id|ni|in)|cin|cnie?|cpr|qid|idno|id[_\-]?(?:no|num|number|card)|identity|identite|hawiya|huwiya|carte[_\-]?(?:identite|sejour|nationale)|"
              r"iqama|residence|residency|sejour|titre|visa|(?:[a-z]+[_\-]?)?permit|permis|(?:driv(?:er|ing)[_\-]?)?licen[cs]e|dl|rukhsa"),
]

_AFTER = r"(?:هو|هي|is|est|c.est)\s+(?:(?:le|la|the|mon|son|my|his|her|our|notre)\s+)?(?:num[ée]ro\s+(?:de\s+|d.)?|n[°ºo]\s*)?"
_FIRST = r"(?<![\w.,/%\-])(?P<v>(?:[A-Z]{1,3}[ \-]?)?\d(?:[/\-]?\d){4,17}[A-Z]{0,2})(?![\w])"

PLATES = [   # before the numbers of an office, whose word "matricule" also stands on a car; the next three shapes speak for themselves
    ("PLATE", _rule(_label(r"matricule\s+(?:du\s+|de\s+la\s+|de\s+)?(?:v[ée]hicule|voiture|camion)", r"(?!)", "رقم تسجيل ال?(?:سيارة|مركبة)"), _PLATE, gap=r"[ \t]*[:=]?[ \t]*"), _any),
    ("PLATE", re.compile(r"(?<![\w.,\-])(?P<v>\d{4,5}-[ء-ي]-\d{1,2})(?![\w\-])"), _any),                      # Morocco
    ("PLATE", re.compile(r"(?:(?<=[^\W\d_])|(?<=[:,،(]))[ \t](?P<v>\d{4,5} ?\| ?[ء-ي] ?\| ?\d{1,2})(?![\w\-])(?!\s?\|)"), _any),   # not at the start of a line: there it may be three cells
    ("PLATE", re.compile(rf"(?<![\w\-])(?P<v>{_SIV}-\d{{3}}-{_SIV})(?![\w\-])"), _any),                             # France since 2009
]
DOCUMENTS = [
    ("PASSPORT", _rule(_PASS, _CODE), _any),
    ("NATID", _rule(_PAPERS, _CODE), _any),
    ("NATID", _rule(_ar("رقم (?:سجل ال?قيد|ال?سجل)"), r"\d{1,6}(?:/\d{2,4})?"), _any),   # Lebanon: the register of the family
    ("PLATE", _rule(_CAR_PLATE, _PLATE, gap=r"(?:(?:\s+(?:is|est|هو|هي))?[ \t]*[:：=(\"«]?[ \t]*)"), _any),
    ("PLATE", _rule(_CAR, rf"{_NOT_A_DATE}(?=(?:[^\d\n]{{0,8}}\d){{4}}|[^A-Z\n]{{0,12}}[ء-ي] [ء-ي]|[ء-ي] [ء-ي])(?!ب \d{{1,5}}(?!\d)|[235]008(?!\d)|{_BRAND})(?:{_WITH_LETTERS}|{_TWO_PARTS})(?!\d){_UNIT}", gap=r"[,،:]? {1,2}\(?"), _any),   # "voiture C 180" and "voiture 5008 GT" are models, "السيارة ب 45000" is a price
    ("PLATE", re.compile(rf"(?:{_CAR}|{_MAKE})(?:{_THEN}|(?:19|20)\d\d(?!\d)){{0,80}}?(?P<v>{_SURE_PLATE}|{_TWO_PARTS}){_END}{_UNIT}"), _any),
    ("PLATE", re.compile(rf"{_ON_A_CAR}(?:(?:\s[A-Z][a-zé]{{3,14}})?{_SAYS}(?={_LOOSE})|{_THEN}{{0,30}}?(?=(?:{_SURE_PLATE}|{_TWO_PARTS})(?![^\W_])))(?P<v>{_SURE_PLATE}|{_TWO_PARTS}|{_LOOSE}){_END}{_UNIT}(?! ?[x×*]|[\-/.]\w)"), _any),
    ("PLATE", re.compile(rf"{_ar('(?:رقم ال?لوحة|لوحة ال?(?:سيارة|مركبة|باص|حافلة|شاحنة))')}{_THEN}{{0,25}}?(?P<v>\d{{5,7}}(?<!000)|\d{{4,6}}/\d{{1,2}}){_END}{_UNIT}(?![\-/.]\d)"), _any),
    ("PLATE", re.compile(rf"(?P<v>{_SURE_PLATE})(?![\w%/]|[.,\-]\w){_THEN}{{1,60}}?{_CAR}"), _any),
    ("PLATE", re.compile(rf"(?<![^\W\d_])(?i:reg(?:istration)?\.?\s*(?:numbers?|no\.?|mark)?|matricule|mat\.?)\s*[:=]?\s*(?P<v>[A-Z]{{1,3}}[ \-]\d{{4,6}}|\d{{1,6}} ?[\-/| ] ?(?:[A-Z]|[ء-ي]) ?[\-/| ] ?\d{{1,6}}|\d{{4}} [A-Z]{{2}} \d\d){_END}"), _any),
    *[(kind, re.compile(_IN_LINK.format(names=names)), _any) for kind, names in _LINKS],
    ("NATID", re.compile(rf"(?:{_WEAK},?{_SAYS}(?=[A-Z]|\d{{4,6}}/|\d{{7}})|{_LICENCE},?{_SAYS})(?P<v>{_SURE_CODE})"), _any),
    ("NATID", re.compile(rf"(?<!\S)(?<!\S )(?P<v>{_CODE}),?\s{{1,2}}{_UNTIL}"), _any),
    *[(kind, re.compile(rf"{_FIRST}\s{{0,3}}[,،]?\s{{0,3}}{_AFTER}{label}"), _any) for kind, label in (("PASSPORT", _PASS), ("NATID", _PAPERS))],
    ("NATID", re.compile(rf"{_PAPER}{_THEN}{{1,60}}?(?=[A-Z]|\d{{4,6}}/|\d{{7}})(?P<v>{_SURE_CODE})"), _any),
    ("NATID", re.compile(rf"(?P<v>(?=[A-Z]|\d\d[A-Z]){_SURE_CODE}|(?<!\S)(?<!\S )(?=\d{{4,6}}/|\d{{7}}){_SURE_CODE}(?=,? (?:is|was|est|هو|هي)\s)){_THEN}{{1,60}}?{_PAPER}"), _any),
]


# A word of each rule above. Without one of them the rules are not tried: together they are so long that a browser slows down on a long text.
A_PAPER_OR_A_CAR = re.compile(
    r"(?i:pas+e?port|travel|voyage|jawaz|visa|resid|r[ée]c[ée]pi|s[ée]jour|[ée]tranger|iqama|permi|lic|driv|ident|national|civil|emirates|person|citizen|holder|border|raqa?m|hawiy|huwiy|rukhsa|titre|"
    r"c[in]{2}|nat[_\-]?(?:id|card|n)|nid|nni|nin|cpr|qid|(?:my|h?is|her|their|our|your)[\s_]*id|id(?:no|card)|\b(?:id|dl|d\.l|pp|doc)|valid|expir|valable|"
    r"plate|plaque|immat|\bmat|reg|v[ée]hic|voiture|\bcars?|taxi|\bcab|truck|camion|pick|\bvan|lorry|minibus|moto|scooter|carte|lawha|vrn|a?ra?beya|s[ae]y+ara|land)|"
    rf"{_MAKES[0]}|" + _ar(rf"{_MAKES[1]}|رقم|رقام|نومرو|هوي|بطاق|سجل|قام|رخص|جاز|يرم|برم|شهاد|معرف|تصري|كرت|كارت|جواز|بور|وثيق|ج\.س|ب\.ت|تاشي|حدود|سيار|مركب|عرب|شاحن|بيك|تاكسي|حافل|باص|دراج|ونيت|لوح|نمر|استمار|راعي|صاحب|صالح|نتهي"))
# "Adnan Al-Halabi N04214411", "Shahad Al-Saadi (1453437488204)": a code right behind a person's name
BESIDE_A_NAME = re.compile(rf"[ \t]\(?(?P<v>(?!F[AC]|B[CLR]|PO|INV|REF|CMD|DEV|AV)[A-Z]{{1,3}}\d{{6,9}}|\d{{9,15}}(?<!000)){_END}(?![%/]|[.,\-]\w)")
