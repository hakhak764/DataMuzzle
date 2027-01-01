# SPDX-License-Identifier: MIT
"""Tables (CSV, TSV, Markdown): the label of a value stands at the top of its column, not next to it.

The detector needs a label to recognise a password, a passport or a Moroccan CIN, and reads it beside the value. In
"user,password" it sees none, so this module masks whole columns whose title says what they hold.

Those with tabs or semicolons, and Markdown and psql tables, are found anywhere. Titles separated by commas or bare "|"
count in the first five lines only, because further down they are more often prose or code; with commas, a line such as
"login,password" (no space after the comma) counts anywhere.

Rule for every doubt here: when a title says "password", "CIN" or "passport", mask. The checks that keep ordinary text
readable apply to the other titles, and to lines that look like code or a sentence.

Two ways to read (message=True is the one of the gateway and the coding plugins, and of the browser extension's port):
a document is a file, whose table starts near the top. A message is what somebody pastes or a command prints: the table
can stand below any greeting, its columns can be lined up with spaces, it can be a string inside JSON or an HTML table, and
the text around it is often source code.
"""
import unicodedata
from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import zip_longest
from typing import NamedTuple

from .re_compat import re
from .escapes import bare_lines, html_rows, json_strings, python_quotes, unescape
from .row_formats import json_rows, sql_rows

Span = tuple[str, int, int]
FIRST_LINES = 5

# Arabic letters that people type in more than one way, and marks that change nothing.
_FOLD = str.maketrans("أإآٱىة", "اااايه", "ـ" + "".join(map(chr, range(0x064B, 0x0653))))

_TITLES = {   # the first match wins; titles go through _plain() first
    "SECRET": r"[a-z]{0,12}pass ?words?(?: ?hash)?|passwd|pwd|^pw$|^passe$|m d p|^pass$|"
              r"(?:user|ssh|db|sql|smtp|ftp|wi ?fi|admin|root|mail|api|login|app) ?pass|credentials?|recovery (?:codes?|keys?)|"
              r"psw|p w|(?:root|user|admin|login|db) ?pw|(?:access|alarm|door|gate|activation) codes?|code (?:d )?(?:alarme?|acc[èe]s|activation|porte)|"
              r"licen[sc]e keys?|"
              r"pass ?(?:code|phrase)s?|mots?(?: de)? ?passe|mot ?de ?passe|"
              r"mdps?|secrets?(?: ?key)?|puk|psk|(?:recovery|seed|backup|mnemonic) phrases?|backup codes?|(?:wi ?fi|wpa ?\d?|wep|network|encryption|signing|licen[sc]e|activation|product) keys?|"
              r"(?:unlock|entry|lockbox|keypad|entrance) codes?|code (?:d |de |du |de la )?(?:entr[ée]e|d[ée]verrouillage|puk|sim|porte|coffre|portail|cadenas|badge)|"
              r"cl[ée]s? (?:r[ée]seau|priv[ée]es?|wep|de (?:chiffrement|licence|s[ée]curit[ée])|d activation)|(?:api|access|private|security|ssh) ?keys?|(?:access|auth|api) ?tokens?|token|jetons?|totp|otp(?: ?auth)?|"
              r"pin(?: code)?|code (?:pin|secret|confidentiel|wi ?fi)|cl[ée]s? (?:api|secr[èe]tes?|d acc[èe]s|wi ?fi|wpa ?\d?)|r[ée]ponse (?:[àa] (?:la|une|ma) question )?secr[èe]te|pass ?wi ?fi|pass cle?a[ir]r?|(?:ntlm|nt|lm) hash|"
              r"security (?:code|answer)|phrases? secr[èe]tes?|(?:safe|lock|locker) (?:combinations?|codes?)|"
              r"combinaisons? (?:du |de la |des )?(?:coffres?|cadenas)|invit(?:e|ation) codes?|codes? (?:d )?invitation|رمز (?:ال)?(?:قفل|باب|بوابة|خزنة|خزانة|إنذار|فتح|دعوة)|"
              r"كلم(?:ة|ات) (?:ال)?(?:مرور|سر|عبور)|(?:ال)?(?:رقم|رمز|كود|مفتاح|عبارة) (?:ال)?(?:سري|سرية|مرور|دخول|عبور|تحقق|أمان|حماية|شبكة|واي فاي|تفعيل|api|pin)|(?:ال)?باس ?وورد|"
              r"(?:ال)?باسورد|contrase[ñn]a|senha|passwort|kennwort|[şs]ifre|wachtwoord|пароль|密码|密碼|パスワード",
    "CARD": r"(?:card|cc) ?(?:number|no|n)|credit ?card|(?:num[ée]ro|n) (?:de |de la )?(?:carte|cb)|carte (?:bancaire|de cr[ée]dit|bleue)|^cb$|cvv2?|cvc|"
            r"رقم البطاقة البنكية|(?:رقم )?بطاقة (?:ال)?(?:ائتمان|ائتمانية|بنكية|مصرفية)",
    "ACCOUNT": r"iban|r ?i ?b|c ?c ?p|acc(?:oun)?t ?(?:number|no|n)|bank ?account|(?:num[ée]ro|n) (?:de |du )?compte|compte (?:bancaire|postal|ccp|[àa] (?:cr[ée]diter|d[ée]biter)|b[ée]n[ée]ficiaire|de (?:paie|virement))|(?:salary|payroll|beneficiary) account|coordonn[ée]es bancaires|"
               r"(?:refund|transfer|pay|credit|to|from) account|رقم (?:ال)?حساب|(?:ال)?حساب (?:ال)?(?:بنكي|بريدي|جاري|راتب)|(?:ال)?آيبان",
    "SOCIALID": r"(?:n |num |matricule |numero )?(?:cnss|cnrps|cnas|casnos|cnops|cimr|urssaf|nssf|gosi)(?: n| number| no)?|n ?s ?s|n s s|social (?:security|insurance)(?: (?:number|no|n))?|insurance (?:number|no)|"
                r"s[ée]curit[ée] sociale|n s[ée]cu|(?:n|num[ée]ro) (?:d )?(?:affili[ée]?|affiliation|assur[ée](?: social)?|immatriculation)|"
                r"(?:n(?:um[ée]ro)? )?(?:de )?cnam|nhs (?:number|no)|رقم (?:ال)?ضمان|(?:رقم )?(?:ال)?ضمان (?:ال)?اجتماعي|(?:رقم|عدد) (?:ال)?(?:تأمين|تأمينات|انخراط|اشتراك|مشترك|منخرط|مؤمن|تقاعد)(?: (?:ال)?اجتماعي(?:ة)?)?|الرقم التأميني|"
                r"رقم (?:الصندوق|cnss)",
    "LONGID": r"^(?:n )?(?:ice|nis)$",   # a company number of 15 digits in Morocco and Algeria; also frozen water and a currency
    "COMPANYID": r"siren|siret|r ?c ?s|^r ?c$|n r ?c|rne|article d imposition|identifiant unique|registre (?:de |du )?commerce|commercial regist(?:er|ry|ration)(?: (?:number|no|n))?|"
                 r"(?:trade|business|commercial) licen[cs]e(?: (?:number|no|n))?|company (?:number|no|registration)|(?:رقم )?(?:ال)?سجل (?:ال)?تجاري|السجل الوطني للمؤسسات|"
                 r"الرقم (?:الموحد|الإحصائي)|رقم التعريف الموحد|رقم (?:ال)?(?:منشأة|رخصة|شركة)|(?:ال)?رخصة (?:ال)?تجارية",
    "PASSPORT": r"pass ?ports?(?: ?(?:number|no|num))?|(?:num ?)?passeports?|pasaporte|travel document(?: (?:number|no))?|pp (?:number|no)|(?:رقم )?(?:ال)?جواز(?: السفر| سفر)?|(?:رقم )?(?:ال)?(?:باسبور|بسبور)|وثيقة (?:ال)?سفر",
    "NATID": r"(?:n|num)?c ?i ?ns?|c ?n ?i|cnie|ب ?ت ?و|nin|nir|ssn|qid|cpr|iqama|civil (?:id|number|no)|nira(?: (?:id|number|no))?|emirates id|national ?(?:id|number)|n(?:id|ni)(?: (?:number|no))?|personal (?:id|number|no)|(?:algerian|bahraini|egyptian|iraqi|jordanian|kuwaiti|lebanese|libyan|moroccan|omani|palestinian|qatari|saudi|somali|sudanese|syrian|tunisian|yemeni) id|"
             r"id ?(?:card )?(?:number|no)|dni|curp|cpf|identity (?:number|no|card)|^id card$|"
             r"carte (?:nationale|d identit[ée]|de s[ée]jour)|(?:pi[èe]ces?|num[ée]ro|n) d identit[ée]|(?:num[ée]ro|n) nationale?|(?:num[ée]ro|n) (?:de )?pi[èe]ce|"
             r"(?:رقم )?(?:ال)?هوية(?: الوطنية)?|الرقم (?:الوطني|القومي|المدني|الشخصي)|(?:رقم )?بطاقة (?:ال)?تعريف(?: الوطنية)?|"
             r"رقم البطاقة|(?:ال)?بطاقة (?:ال)?(?:وطنية|مدنية|شخصية|قومية)|(?:رقم )?(?:ال)?سجل (?:ال)?مدني|رقم (?:ال)?تعريف(?: الوطني)?|رقم (?:ال)?(?:ورقة|كتيب|دفتر) (?:ال)?(?:عائلة|عايلة)|(?:رقم )?(?:بطاقة )?(?:ال)?[إا]قامة|"
             r"titre de s[ée]jour|residen(?:ce|cy|t) (?:permit|card|id|visa|number|no)|(?:رقم )?رخصة (?:ال)?(?:سياقة|قيادة|سواقة|سوق)|"
             r"permis (?:de )?conduire|(?:n(?:um)?|num[ée]ro) (?:de |du )?permis|(?:driving|drivers?(?: s)?) (?:licen[sc]e|permit)|licen[sc]e (?:number|no)",
    "LICENCE": r"رقم (?:ال)?ت[أا]شيرة|(?:n|num[ée]ro) (?:de )?s[ée]jour|(?:permit|visa) (?:number|no)|(?:work|stay) permit|(?:رقم )?(?:ال)?(?:رخصة|ليسن|برمي)|(?:رقم )?[إا]جازة (?:ال)?(?:سوق|سياقة|قيادة)|"
               r"رقم (?:ال)?[إا]جازة|شهادة (?:ال)?(?:سياقة|قيادة)|^permis(?: n)?$|^licen[sc]e$|^dl(?: (?:number|no))?$",
    "PLATE": r"(?:licen[sc]e |number |registration )?plates?(?: (?:number|no))?|(?:n |num[ée]ro )?(?:de |d )?(?:plaque|immatriculation)|(?:رقم )?(?:ال)?لوحة(?: (?:ال)?(?:سيارة|مركبة|عربة|معدنية))?|(?:رقم|نمرة|ترقيم) (?:ال)?(?:سيارة|عربة|عربية|مركبة)|(?:vehicle|car) (?:registration|number|no)|^reg(?:istration)? (?:number|no)$",
    "TAXID": r"matricule fiscale?|identifiant fiscal|tax (?:id|number|no|card)|(?:n|num[ée]ro) (?:de )?tva|tva intra\w*|vat (?:number|no|id)|"
             r"^(?:n )?(?:mf|i ?f)$|n ?i ?f|trn|^tin$|رقم (?:ال)?تسجيل (?:ال)?ضريبي|(?:ال)?(?:معرف|رقم|تعريف) (?:ال)?(?:جبائي|ضريبي)|(?:رقم )?(?:ال)?بطاقة (?:ال)?ضريبية|رقم (?:الضريبة|(?:حساب )?القيمة المضافة)",
    "CLIENTID": r"(?:cust(?:omer)?|client) (?:id|(?:reference )?number|no|n|code)|(?:n|num[ée]ro|code|identifiant|r[ée]f(?:[ée]rence)?) (?:de |du )?client|^cif(?: (?:number|no))?$|(?:رقم|كود|معرف|رمز) (?:ال)?(?:عميل|زبون|حريف)",
    "BALANCE": r"(?:account|bank|savings|available|current|opening|closing) balance|solde (?:du |de )?compte|solde (?:bancaire|disponible|actuel)|رصيد (?:ال)?حساب|(?:ال)?رصيد (?:ال)?(?:متاح|متوفر|حالي|بنكي|مصرفي)",
    "STAFFID": r"matricules?(?: interne)?|mat(?:r(?:icule)?)? ?agent|^mle$|^matr?$|(?:employee|staff|personnel|payroll|badge|student|worker|member(?:ship)?|patient) ?(?:id|number|no|n|code)|^mrn$|medical (?:file|record) ?(?:id|number|no|n)?|(?:insurance )?policy (?:number|no|n)|(?:n|num[ée]ro) (?:de )?(?:police|dossier (?:m[ée]dical|patient))|"
               r"(?:n|num[ée]ro|code) (?:de |du |d )?(?:salari[ée]|employ[ée]|agent|badge|[ée]tudiant|inscription|adh[ée]rent|patient|allocataire)|identifiant (?:interne|salari[ée]|agent)|"
               r"الرقم (?:الوظيفي|الجامعي|الدراسي|الامتحاني|الإداري|الذاتي|الآلي|المالي)|رقم (?:ال)?(?:موظف|أجير|عامل|عون|طالب|طالبة|تلميذ|قيد|تسجيل|جلوس)|المعرف (?:الداخلي|الوحيد)|رقم (?:ال)?(?:ملف (?:ال)?(?:طبي|صحي|مريض)|وثيقة (?:ال)?(?:صحية|طبية|تأمين)|بوليصة)(?: (?:ال)?تأمين)?",
    "EMAIL": r"e ?mails?|courriels?|adresse [ée]lectronique|(?:ال)?[إا]يميل|(?:ال)?بريد(?: الإلكتروني| الالكتروني)?",
    "PHONE": r"(?:tele)?phones?|t[ée]l(?:[ée]phones?)?|mobiles?|^portable$|gsm|^cell$|cell (?:number|no)|whats ?app|fax|contact (?:number|no)|"
             r"joignable(?: au)?|number to call|landline|direct line|ligne directe|رقم (?:ال)?(?:تواصل|اتصال)|(?:ال)?(?:نقال|خلوي)|(?:ال)?واتس ?[اآ]ب|(?:رقم )?(?:ال)?(?:هاتف|جوال|محمول|موبايل)",
    "DOB": r"birth ?da(?:y|te)|date of birth|dob|d o b|ddn|d d n|^born(?: on)?$|date (?:et lieu )?(?:de )?naissance|^naissance$|n[ée] ?e? le|تاريخ (?:(?:و ?)?(?:ال)?مكان )?(?:ال)?(?:ميلاد|ولادة|ازدياد)|المولودة? في",
    "PER": r"(?:full|first|last|family|middle|customer|client|patient|employee|student|contact|user) ?name|surname|pr[ée]noms?|"
           r"nom (?:complet|de famille|de naissance|de jeune fille|d usage|marital|et pr[ée]nom|(?:du |de la |de l )?(?:client|patient|employ|contact)\w*)|"
           r"الاسم(?: الكامل| و ?اللقب)?|اللقب|اسم (?:العميل|الحريف|المريض|الموظف|الزبون|الطالب|التلميذ|المستفيد)",
    "LOC": r"(?<!ip )(?<!mac )(?<!web )address|adresse(?! ip| mac| web)|(?:ال)?عنوان|^(?:القرية|الحي|المسكن)(?: \S+){0,3}$|(?:محل|مكان|مقر|منطقة|مدينة|بلدة?|جهة|حي|قرية) (?:ال)?(?:سكن|[إا]قامة|ميلاد|ولادة|ازدياد)|مسقط (?:ال)?ر[أا]س|"
           r"home ?town|(?:town|city|place|country) of (?:birth|residence)|birth ?place|(?:lieu|ville|commune) de (?:naissance|r[ée]sidence|domicile)",
}
_TITLES = {kind: re.compile(rf"(?<!\w)(?:{rx.translate(_FOLD)})(?!\w)") for kind, rx in _TITLES.items()}
# A home, beside another personal column. "السكن" over an amount is what the employer pays for it, and "Domicile" beside "Extérieur" is a team.
_HOME = re.compile("domicile|(?:ال)?سكن")
_PAID = re.compile(r"[\d.,' \u00a0\u202f]*\d(?: ?[^\W\d_]{1,6}\.?)?")
_AWAY = re.compile("ext[ée]rieur|visiteurs?")
# The rest of an address, only in a table that has a column of addresses: a table of cities is no table of homes.
_TOWNS = re.compile("cp|code postal|postal code|post ?code|zip(?: code)?|ville|commune|city|town|(?:ال)?مدينة|(?:ال)?رمز (?:ال)?بريدي|quartier|district|gouvernorat|governorate|wilaya|(?:ال)?(?:ولاية|محافظة|منطقة)".translate(_FOLD))
# Persons in one table, products in another: these count only next to another personal column, or when the detector
# recognises names in the column.
_MAYBE_NAME = re.compile((r"(?<!\w)(?:names?|noms?|clients?|customers?|patients?|employees?|employ[ée]e?s?|contacts?|agents?|holders?|"
                          r"titulaires?|beneficiar(?:y|ies)|b[ée]n[ée]ficiaires?|recipients?|destinataires?|salari[ée]e?s?|"
                          r"collaborat(?:eur|rice)s?|livreurs?|chauffeurs?|drivers?|invit[ée]e?s?|guests?|participante?s?|attendees?|volunteers?|b[ée]n[ée]voles?|"
                          r"reviewers?|players?|joueu(?:r|se)s?|[ée]l[èe]ves?|[ée]tudiante?s?|students?|teachers?|enseignante?s?|locataires?|tenants?|h[ée]riti(?:er|[èe]re)s?|"
                          r"responsables?|managers?|members?|membres?|candidate?s?|applicants?|"
                          r"اسم|العميل|الحريف|المريض|الموظف|الزبون|الطالب|التلميذ|المستفيد|العضو|الوارث|الضيف|المشارك|السائق|المتطوع|اللاعب|المسؤول|"
                          r"الأستاذ|المعلم|المدرس|الطبيب|المستأجر|المترشح|حامل (?:ال)?بطاقة)(?!\w)").translate(_FOLD))
_NOT_A_PERSON = re.compile(r"(?<!\w)(?:product|item|article|file|folder|host|server|domain|device|app|service|project|table|column|field|"
                           r"event|class|package|function|model|city|country|region|produit|fichier|dossier|serveur|projet|ville|pays)s? "
                           r"names?(?!\w)|(?<!\w)noms? (?:du |de la |de l |de |d )?(?:produit|article|fichier|dossier|serveur|domaine|projet|"
                           r"service|ville|pays|table)s?(?!\w)")
# "Token count" and "email open rate" are figures about a column, not the column itself.
_FIGURES = re.compile(r"(?:number of|nombre de|nb|count of) .*s|total .*|.* (?:counts?|rates?|length|cost|price|support|strength|rotation)|"
                      r"(?:longueur|dur[ée]e|complexit[ée]|robustesse|politique|length|strength|age|expiry|طول) .*|.* (?:policy|policies)(?: .*)?|"
                      r".* (?:managers?|hashing|required|requis|obligatoire|types?|protected|endpoint|scopes?)|gestionnaires? .*|"
                      r".* (?:lifetime|ttl|expir(?:y|es|ed|ation)|last (?!name)\w+|statu[st]|resets?|(?:last )?(?:changed|created|updated|used)|age)|last (?!name).*|derni[èe]re? .*|"
                      r"date (?!et |and |de naissance|of birth|naissance).*|expiration .*|"
                      r"(?!.*(?:pass|pin|cin|secret|key|cl[ée])).* (?:sessions?|limits?|usage|totals?)")
_NO_VALUE = {"n a", "na", "null", "none", "nan", "true", "false", "yes", "no", "oui", "non", "نعم", "لا"}
# A log line, JSON, code or a sentence, not a line of titles: a time, a date, a long number (a year is fine), "key: value",
# = { } [, a comment, a call, or an opened bracket that is not closed in the same cell.
_NOT_TITLES = re.compile(r"\d{4}-\d\d-\d\d|(?<!\d)(?!(?:19|20)\d\d(?!\d))\d{3}|:[ ]*\w|[\"']\s*:|[={}\[]|//|/\*|\*/|"
                         r"\w\([)\"']|\([^)]*\Z")
_LOG_LINE = re.compile(r"[ \t]*+\[?\d{4}-\d\d-\d\d[ T]\d\d:\d\d")
_CODE_LINE = {"\t": re.compile(r"[ \t]*+#[ \t]*+(?:define|undef|include)\b"),
              ",": re.compile(r"[ \t]*+(?:#[ \t]*+(?:define|undef|include)\b|#+ |[-*•+] |\d+[.)] |//|/\*|(?:from|import)[ \t])")}   # "# Passwords, keys" is a heading
_CODE = re.compile(r"[;<>()\[\]={}]|(?:return|case|const|let|var|def|int|char|struct|if|elif|while|for|assert|print)\b.*(?:[:*&]|\.\w)|//|/\*")   # in the title itself
_STATEMENT = re.compile(r";[ \t]*+(?://.*|/\*.*)?\Z|\w\([^)]*+\Z|\w{2,}\(\)|\w{2,}\.\w{2,}\(|=.*=|[{}]|\A[ \t]*+(?:case\b.*:|return\b|\*[ \t/])")
_CALL_ANYWHERE = re.compile(r"\w\([^)]*+(?:,|\Z)|[={}]|[;:]\Z")
_CALL = re.compile(r"\w\([^)]*+(?:,|\Z)|[={}]|;\Z|^[ \t]*+(?:def|return|if|for|while|class)\b")
# Titles that leave no doubt: these kinds, with or without words such as "number" or "client" beside them.
_SURE_KINDS = ("SECRET", "PASSPORT", "NATID", "LICENCE", "PLATE", "CARD", "ACCOUNT", "SOCIALID", "LONGID", "COMPANYID", "TAXID", "STAFFID", "CLIENTID", "BALANCE")
_OFFICE = {"CLIENTID", "BALANCE", "TAXID", "SOCIALID", "COMPANYID", "STAFFID", "ACCOUNT", "RIB", "LONGID"}
_LEAST_DIGITS = {"LONGID": 14, "COMPANYID": 4, "STAFFID": 1, "CLIENTID": 5}   # their titles have other meanings: "ICE", "RC", "badge"
_SURE = "|".join(_TITLES[kind].pattern for kind in _SURE_KINDS)
_SMALL = (r"(?:lists?|listes?|my|mes|mon|n|no|nr|nums?|num[ée]ros?|numbers?|رقم|user|login|client|customer|the|le|la|les|l|de|du|des|d|of|your|votre|ou|or|et|and|/|hash|value|"
          r"new|old|nouveau|ancien|\d+)")
_CERTAIN = re.compile(rf"(?:{_SMALL} ){{0,4}}(?:{_SURE})(?: (?:{_SMALL}|{_SURE})){{0,5}}")
_EVENT = re.compile(r"oubli|perdu|vol[ée]|forg[eo]t|lost|stolen|reset|r[ée]init|chang|expir|bloqu|locked|probl|demande|request|renouvel|renew|"
                    r"نسي|ضياع|ضاع|تجديد|تغيير")
# What stands beside a label and is no value: "password | string" in the manual of a program, or the other titles of a table.
_TYPES = re.compile(r"(?i)(?:string|str|(?:var)?char(?:\(\d+\))?|character varying(?:\(\d+\))?|int|integer|bool|boolean|object|uuid|undefined)[,;]?")
_NOT_BESIDE = re.compile(r"(?i)(?:null|none|text|number|required|optional|requis|obligatoire|facultatif|descriptions?|valu?es?|valeurs?|types?|names?|noms?|notes?|login|"
                         r"user|username|utilisateurs?|url|sites?|web ?site|statut|status|roles?|plan|services?|applications?|villes?|city|folder|title|"
                         r"comments?|commentaires?|remarques?|observations?|id|ref|r[ée]f[ée]rences?|dates?|heure|time|montant|amount|total|prix|price|"
                         r"quota|classe?|niveau|level|groupe?|section|age|sexe|gender|pays|country|agence|gouvernorat|d[ée]partement|department|"
                         r"المدينة|القسم|التاريخ|ملاحظات|المبلغ|الخدمة|المستخدم)")
_ANY = re.compile("|".join(re.sub(r"\(\?<?!(?!\\w)[^)]*\)|[$^]", "", rx.pattern) for rx in (*_TITLES.values(), _MAYBE_NAME)))
_LABEL = re.compile(r"(?m)^[ \t>*\-•]*+([^\W\d_][^\r\n:=\"|;,{}()\[\]<>]{1,60}?)(?:[ \t]*[:：]|[ \t]++-)[ \t]++([^\r\n]{1,60}?)[ \t]*+\r?$")
_JSON_LABEL = re.compile(r'"([^"\r\n]{2,60})"\s*+:\s*+"([^"\r\n]{1,100})"')
# The line under the titles in Markdown, org-mode, psql and MySQL.
_SEPARATOR = re.compile(r"[ \t>]*+[|+]?+(?:[ \t]*+:?[\-=]++:?[ \t]*+[|+])++(?:[ \t]*+:?[\-=]++:?)?+[ \t]*+")
_LINE = re.compile(r"[^\r\n]+")
_BULLET = re.compile(r"[ \t]*+(?:(?:[-*•+]|\d+[.)])[ \t])?+(.*)", re.S)
_SAME = str.maketrans("┃┆║،؛；，｜", "│││,;;,|")   # read as the separator they stand for
# message: columns lined up with spaces; a table inside a string of JSON or in HTML; and what says that a line is source code, not titles
_GAP = re.compile(r"(?:(?<=[^\s.:,;])[ \xa0]{2,}|(?<=[.,;])[ \xa0]{3,})(?=\S)")
_BETWEEN = [re.compile(r"(?<=\S) {2,}(?=\S)"), *(re.compile(rf"(?<=\S) {mark} (?=\S)") for mark in ("/", "[–—]", "-"))]
_SPACES = str.maketrans(dict.fromkeys("\xa0\u2002\u2003\u2007\u2009\u202f\u3000", " "))
_RULE = re.compile(r"[ \t|:+│┼─=\-]*[\-=─]{2}[ \t|:+│┼─=\-]*")          # the line between the titles and the rows
_RULER = re.compile(r"(?m)^[ \t]*[\-=]{2,}(?: +[\-=]{2,})+[ \t]*\r?$")   # "-------- -----": where each column stands, also when one space parts them
_OPTION = re.compile(r"--?[A-Za-z]")
_MORE_TYPES = re.compile(r"(?i)(?:citext|text|(?:n|tiny|medium|long)?text|n?(?:var)?char2?\(\w+\)|jsonb?|timestamp(?:tz)?|datetime|bytea|decimal(?:\(.*\))?|double|float|bigint|smallint|"
                         r"strings?|string(?:array|slice)|encrypted (?:text|string)|texte(?: chiffr[ée]| court| long)?|entier|bool[ée]en|cha[îi]ne|نص(?: مشف\u0651?ر)?|رقمي|عدد صحيح|منطقي|duration|any|\w+\?|\w+\[\]|\w+ \| (?:null|undefined))[,;]?")
_MORE_TITLES = re.compile(r"(?:owners?|propri[ée]taires?|count|counts|meaning|signification|regions?|r[ée]gions?|nombre|number|usage|used by|used|environments?|env|environnement|expires?|expiry|"
                          r"created|updated|last used|cr[ée]{1,2}|scopes?|permissions?|categor(?:y|ies)|cat[ée]gories?|examples?|exemples?|formats?|length|longueur|sources?|pos|ner|lemma|tags?|labels?|"
                          r"rank|score|weight|details?|purpose|vault path|path|chemin|rotation|servers?|serveurs?|hosts?|ports?|durations?|dur[ée]e|functions?|signals?|colou?rs?|couleurs?|"
                          r"المالك|الوصف|العدد|المعنى|المنطقة|الملاحظات|النوع|الحالة)")
_DRAWN = re.compile(r"(?:\A|\s)(?:[|│]|\+[\-=]{2,}\S*)(?=\s|\Z)")
_CODED = re.compile(r"(?i)\\[nrtu\"]|<t[dh]\b|[\[(]\s*[\[(]|\{\s*'|(?m:^[\[(][ \t]*[\x22'])|(?m:^@@ -\d)|\binsert\s|\breplace\s+into\b|(?m:^copy\s.*\sfrom\s+stdin)|(?m:^[ \t]*(?:>|#|\[?\d{4}-\d\d-\d\d[T ]))|&nbsp;")
_HIDDEN = re.compile(r"\[(?:DM_)?[A-Z]+(?:_[A-Z]+)*_\d{1,6}\]")   # the placeholders of the gateway and of the plugins
_RECORD = re.compile(r"""(?:"([^"\r\n]{2,60})"|(?<![\w"'.$\-])([A-Za-z_]\w{1,40}))\s*+:\s*+(?:"((?:[^"\\\r\n]|\\.){1,200})"|'([^'\r\n]{1,200})'|(\d{4,20})(?![\w.]))""")
_LIST = re.compile(r'"([^"\r\n]{2,60})"\s*+:\s*+\[((?:[^\[\]{}":]|"(?:[^"\\\r\n]|\\.)*+")*+)\]')
_IN_LIST = re.compile(r'"((?:[^"\\]|\\.)*)"|([^\s,"][^,"]*)')
_SOURCE = re.compile(r"[;{(\[]\s*\Z|\A\s*+(?:[)}\]]|//|/\*|\*[ /]|#\s*include)|\s(?::=|=>|==|->|&&|\|\||=)\s|"
                     r"\w\((?:\)|[^)\n]*[.,*&\"'=\[(:])|\w\.\w+\(|\s(?:[*&]|\[\d*\])\w[\w.]*(?:\s|\Z)|\A\s*+(['\"])[^'\"]*\1\s*:\s*[(\[{]")
_KEYWORD = re.compile(r"\s*+(?:func|type|var|const|return|if|for|def|class|import|package|case|from|export|public|private)[ (]+\S")
_SOURCE_START = re.compile(r"\s*+(?:\(|\[(?![^\[\]]*\][,;\t])|\{(?![\"'])|(?:#|//|--|\*)\s)")
_SOURCE_CELL = re.compile(r"['`]|(?!\*\*[^*]+\*\*)[*&\[\]]+\w|(?:u?int\d+|u?int|float\d*|double|byte|rune|error|struct)\b|"
                          r"(?:string|str|bool|boolean|object)\s*(?:\Z|//|/\*|`)")
_STATEMENTS = re.compile(r"/\*|//|#\s*(?:define|include|if|endif)\b|\b(?:struct|enum|union|typedef|extern|static|using|import|package|return|void|unsigned|const)\s|[{}()]")
_REMARK = re.compile(r"/\*|//\s?\w")
_BRANCH = re.compile(r"(?:if|while|for|switch|else if)\s*\(")
_SOURCE_TITLE = re.compile(r"\w/[\w.\-]+\.\w{1,4}\b|\A'|'\Z|\w\w\.[a-z]{2}|[=;{}<>@$]|&(?! )|\w\((?:\)|[^)]*[.,*&\"'=\[(])")
_SIGN = re.compile(r"[\d!@#$%^&*+=?~]")
_MEMBER = re.compile(r"[a-z]\w*\.[A-Z]")   # "Pos      token.Pos" in Go
_TABLE_OF = re.compile(r"""\A[\w`"\[\]]+\.(?=[\w`"\[\]]+\Z)""")
_WITH_VALUE = re.compile(r"[^\W\d_]\??\s*[:：]\s*['\"]?[^\W_]|[\"']\s*:\s*\S")   # "Nom : Karim Haddad": this cell holds the value
_COUNTED = re.compile(r"n|(?i:counts?|nb|nombre|total|occurrences|hits|freq(?:uency)?|fr[ée]quence|(?:ال)?عدد|(?:ال)?تكرار)")   # "word;count" above "password;31"
_BESIDE_PASS = re.compile(r"(?<!\w)(?:id|ip|port|phone|t[ée]l(?:[ée]phone)?|mobile|nick ?name|pseudo|ssid|wi ?fi|r[ée]seau|domain|users?|username|login|e ?mail|compte|account|host|server|serveur|url|sites?|service|identifiant|utilisateur|name|nom)(?!\w)")
# message: titles that count or explain, by what stands under them: "API keys" over 1, 10, 100, "Token" over `text.name`, "N° compte" over 411000 and 512000
_MANY = re.compile(r"(?:.* )?(?:keys|tokens|passwords|secrets|credentials|cl[ée]s|jetons|mots de passe)")
_TOKENS, _FIGURE = re.compile(r"(?<!\w)(?:tokens|jetons)(?!\w)"), re.compile(r"\d[\d .,\u00a0\u202f]*[kKmM]?")
_NAME_OF_STYLE = re.compile(r"[`'\"]*(?:--)?[A-Za-z][a-z]*(?:[.-][A-Za-z][A-Za-z]*)+[`'\"]*")
# The balances of an accountant's books, of a stock and of days off stay: an AI adds them up. "CIF" beside "FOB" is a price.
_BOOKS = re.compile(r"(?:d[ée]bits?|cr[ée]dits?(?! (?:limit|score|rating|line|card))|journal|n [ée]critures?|intitul[ée]s?|(?:ال)?(?:مدين|داين|دائن)|stocks?|articles?|produits?|products?|items?|sku|quantity|qty|quantit[ée]|qt[ée]|cong[ée]s?|leaves?|(?:jours|days)(?! (?:de retard|overdue|late|past))|(?:ال)?(?:مخزون|صنف|منتج|كمية|[إا]جاز(?:ة|ات)))(?: .*)?")
_BARE_BALANCE = re.compile(r"soldes?|balances?|(?:ال)?رصيد")
_TRADE = re.compile(r"(?:fob|cfr|exw|incoterms?|ports?|prix|price|valeur|value|produit|product|marchandise|goods|quantity|qty|quantit[ée]|qt[ée])(?: .*)?")
_LEDGER = re.compile(r"(?:d[ée]bit|cr[ée]dit|solde|balance|intitul[ée]|libell[ée]|مدين|داين|الرصيد)s?(?: .*)?")
# message: what a manual writes in the place of a password: <your-token>, ${DB_PASSWORD}, {{ secret }}, ****
_NOT_YET = re.compile(r"[`'\"*_]*(?:<(?i:[a-z_ -]*(?:your|votre|pass|mdp|mot|token|key|cl[ée]|secret|value|valeur|insert|change|here|ici)[\w -]*)>|\$\{\w+\}|\$[A-Z]+(?:_[A-Z\d]+)+|\{\{[^{}]*\}\}|\((?i:none|empty|unset|not set|aucun|vide)\)|"
                      r"(?i:replace[_-]?me|<(?:input|img|select|button|svg|br)\b[^<>]*>)|[xX]{4,}|\*{3,}|•{3,})[`'\"*_]*")
_NO_LABEL = re.compile(r"\A\([^)]*\Z|://|\s.*\w\.[A-Za-z]{2}|\w\.[A-Za-z]{2}.*\s|"
                       r"(?i:[\w/]\.(?:py|jsx?|tsx?|mjs|go|rb|java|kt|php|cs?|cpp|hpp?|rs|swift|sql|md|rst|txt|csv|json|ya?ml|toml|html?|css|scss|sh|vue|xml|[aod]|so|lo))\Z")   # message: "(bnfToken | quotedString": source code; "db.password" can be a label
_ONLY_SIGNS = re.compile(r"[(){}\[\]'\",;:]+")
_VALUE_BESIDE = re.compile(r"\d{3}|=\s*\Z")
_COMMA_BETWEEN = re.compile(r"(?<!\d),|,(?!\d)")
_COUNT, _LEDGER_NUMBER, _SMALL_NUMBER, _PIN_OF_A_CHIP = (re.compile(rf"\d{{1,{n}}}") for n in (3, 6, 4, 2))
_DESCRIBED = re.compile(r"(?i)(?:tr[èe]s |very |too |trop |plut[ôo]t )?(?:faible|moyen(?:ne)?|forte?|[ée]lev[ée]e?|nul(?:le)?|weak|medium|strong(?:est)?|high|low|good|best|better|bad|poor|"
                        r"short|long|court|valide?|invalide?|(?:in)?correcte?|wrong|empty|vide|missing|manquant|required|optional|requis|obligatoire|facultatif|built[- ]in|int[ée]gr[ée]|"
                        r"yes|no|oui|non|none|aucune?|partly|partial|ضعيفة?|متوسطة?|قوية?|مطلوبة?|اختيارية?|[-–—]|"
                        r"[$€£]\s?\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s?[%€$£]|\d+\+? (?:caract[èe]res?|characters?|chars|chiffres|digits|bits|days|jours|أحرف|حرفا?|أرقام)(?: .*)?)")
_LOGIN = re.compile(r"(?:.* )?(?:users?|user ?names?|logins?|e ?mails?|accounts?|utilisateurs?|identifiants?|comptes?|المستخدم|اسم المستخدم|البريد|الحساب)(?: .*)?")
_PASSWORD = re.compile(r"pass|pwd|mdp|pin|مرور|سر|عبور".translate(_FOLD))
_NAME_OF_VARIABLE = re.compile(r"[`'\"*]*[A-Z][A-Z\d]*(?:_[A-Z\d]+)+[`'\"*]*")
_OF_LANGUAGE = re.compile(r"pos|pos tags?|ner|ner tags?|tags|labels?|upos|xpos|counts?|occurrences|meaning|log ?probs?|freq(?:uency)?|fr[ée]quence|probability|embedding|lemma|part of speech|offset")
_STRONG = re.compile(r"(?=.*[^\W\d_])(?=.*(?:\d|[^\w\s.\-/]))(?=.*[^a-z\d_.\-/]).{6,}")   # no word and no name of a file: "Kx9!vb2Q"
_LATER = re.compile(r"(?i)(?<=\w) (?:[àa]|to be|must be|should be) (?:changer|changed|modifier|renouveler|renewed|reset)\b.*")   # "Mot de passe à changer à la première connexion"
_NO_LIST = re.compile(r"[,;|│\t]| [\-–—/] |\A[<\[{(']")
_WORD = re.compile(r"\S+")
_INDEX = re.compile(r"\d{1,7} {2,}(?=\S)")
_ROWS = re.compile(r"\(\d+ (?:rows?|lignes?|filas?|Zeilen?)\)|\d+ rows? in set.*")
_A_WORD = re.compile(r"(?<![^\W_])[^\W\d_]{4,}(?![^\W_])")
_A_NUMBER = re.compile(r"\d(?:[ .\-]?\d){5}")   # "08452196 (Tunis)"
_CODE_NAME = re.compile(r"[^\W\d_]{3}\d")   # "utf8", "col3"
_FILE_NAME = re.compile(r"[a-z][\w@.-]+\.(?:service|socket|timer|target|slice|mount|device|path|scope|py|jsx?|tsx?|go|rb|java|php|cs?|cpp|h|rs|sql|md|txt|csv|json|ya?ml|toml|html?|css|sh)")
_MARKUP = re.compile(r"</|<(?:button|input|form|div|p|h\d|ul|ol|li|section|span|a|img|script|style|body|html)\b")
_PLAIN_VALUE = {"PHONE": re.compile(r"[+(\d][\d\s().+/\-]{6,24}"), "EMAIL": re.compile(r"[^\s@<>\"'|]+@[^\s@<>\"'|]+\.[^\W\d_]{2,}"),
                "DOB": re.compile(r"\d{1,2}[/.\-]\d{1,2}[/.\-]\d{4}|\d{4}[/.\-]\d{1,2}[/.\-]\d{1,2}"),
                "PER": re.compile(r"(?![a-z])[^\W\d_][^\W\d_'’.\-]*(?: [^\W\d_][^\W\d_'’.\-]*){0,3}")}
_AMOUNT = re.compile(r"[-+(]?\d{1,3}(?:(?:[ \u00a0\u202f]?\d{3})*[.,]\d{1,3}|(?:\.\d{3})+,\d{1,3}|(?:,\d{3})+\.\d{1,3})\)?(?: ?(?:€|%|[^\W\d_]{1,3}))?")   # "12.345.678" is a number of identity
_IN_JSON = re.compile(r'[\[{(\s]*"([^"]+)"[\]})\s]*,?')
MAX_WORK = 3_000_000   # columns times lines of titles: above this the text is refused, not checked for minutes


class Row(NamedTuple):
    start: int
    cells: list[tuple[int, int]]   # where the content of each cell starts and ends
    after_blank: bool              # there is an empty line before it
    end: int


@dataclass
class Table:
    kinds: list[str | None]
    widths: set[int]               # how many cells its lines of titles have; more than one when there was a doubt
    ruled: bool                    # it has a line under its titles, as in Markdown
    sure: int                      # see _sure
    loose: bool = False            # a space after every comma
    titles: list[str] = field(default_factory=list)
    rows: list[Row] = field(default_factory=list)


def _plain(title: str) -> str:
    """ "N° CIN", "phoneNumber" and "الهاتـف" as plain lower-case words."""
    title = unicodedata.normalize("NFKC", title).translate(_FOLD)
    title = re.sub(r"(?<=[^\W\d_A-Z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[^\W\d_])(?=\d)", " ", title)
    return re.sub(r"[\W_]+", " ", title).strip().lower()


def _bare(title: str) -> str:
    """Without what stands in brackets: "Password (change it at the first login)", "Tél [bureau". "[password]" and "[password](link)" stay."""
    title = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", re.sub(r"<[^<>]*>", " ", title).strip("*_`~ "))
    return re.sub(r"\([^)]*\)?|\[[^\]]*\]?|\{[^}]*\}*", " ", title) if title[:1] not in "([" else title.strip("()[]")


def _kind(title: str) -> str | None:
    """The type of the values under a title. "?": perhaps names."""
    if _FIGURES.fullmatch(title):
        return None
    kind = next((k for k, rx in _TITLES.items() if rx.search(title)), None)
    return kind or ("?" if _MAYBE_NAME.search(title) and not _NOT_A_PERSON.search(title) else None)


def _score(kinds: list[str | None]) -> int:
    return sum(2 - (k == "?") for k in kinds if k)


def _rows(text: str, start: int, delimiter: str, quotes: bool = True):
    """quotes: a quoted cell may hold the delimiter and line ends, as in a CSV."""
    d = re.escape(delimiter)
    plain_cell = re.compile(rf"()([^{d}\r\n]*)")
    cell = re.compile(rf' *"((?:[^"]|"")*+)" *(?=[{d}\r\n]|\Z)|([^{d}\r\n]*)') if quotes else plain_cell
    line_ends = re.compile(r"(?:\r\n|\r|\n)*")
    begin, cells, after_blank, i = start, [], False, start
    while True:
        m = cell.match(text, i)
        a, b = m.span(1) if quotes and m.group(1) is not None else m.span(2)
        while a < b and text[a].isspace():
            a += 1
        while a < b and text[b - 1].isspace():
            b -= 1
        if not quotes and b - a > 1 and text[a] == '"' == text[b - 1]:
            a, b = a + 1, b - 1
        cells.append((a, b))
        i = m.end()
        if i < len(text) and text[i] == delimiter:
            i += 1
            continue
        yield Row(begin, cells, after_blank, i)
        gap = line_ends.match(text, i)
        if gap.end() >= len(text):
            return
        begin, cells, after_blank, i = gap.end(), [], gap.group() not in ("\n", "\r", "\r\n"), gap.end()


def table_spans(text: str, profile: str, found: list[Span], message: bool = False) -> list[Span]:
    """The cells of every column whose title names personal data or a secret. found: what the detector recognised."""
    text = text.translate(_SAME)   # one character for one: the positions stay
    if message:
        text = text.translate(_SPACES)
    start, first, marked = int(text.startswith("\ufeff")), set(), set()
    lines = 0
    for line in _LINE.finditer(text, start):
        if (lines := lines + 1) <= FIRST_LINES:
            first.add(line.start())
        if _ANY.search(_plain(line.group())):
            marked.add(line.start())
    if not marked:
        return []
    names = sorted(s for kind, s, _ in found if kind == "PER")
    if message:
        spans = _list(text[:start] and "\n" + text[start:] or text, profile == "dev") + _records(text) + _columnar(text) + (_labels(text, True) if profile != "dev" else [])
    else:
        spans = _one_column(text[:start] and " " + text[start:] or text) + (_labels(text) if profile != "dev" else [])

    def read(text: str, delimiter: str, rows: list[Row], first: set[int] = first, marked: set[int] = marked) -> None:
        tables, pairs = _tables(text, rows, delimiter, first, marked, message)
        spans.extend(pairs)
        for table in tables:
            spans.extend(_columns(text, table, profile, names, message))

    if message and _GAP.search(text):   # a tab in the place of the first space keeps every position
        tabbed = _LINE.sub(lambda line: line.group() if _DRAWN.search(line.group()) else _GAP.sub(lambda m: "\t" + m.group()[1:], line.group()), text)
        read(tabbed, "\t", list(_rows(tabbed, start, "\t", quotes=False)))
    if message and _RULER.search(text):
        tabbed, tops = _by_rulers(text, marked)
        if tops:
            read(tabbed, "\t", list(_rows(tabbed, start, "\t", quotes=False)), tops, tops)
    for mark in _BETWEEN if message else ():   # "login / password", when the title is certain and the line below has as many
        if mark.search(text):
            tabbed = mark.sub(lambda m: "\t" + " " * (len(m.group()) - 1), text)
            rows = list(_rows(tabbed, start, "\t", quotes=False))
            tops = {row.start for n, row in enumerate(rows) if row.start in marked and _is_top(tabbed, rows, n)}
            if tops:
                read(tabbed, "\t", rows, set(), tops)
    for delimiter in "\t;│|,":
        if delimiter not in text:
            continue
        rows = list(_rows(text, start, delimiter))
        read(text, delimiter, rows)
        if any(_LINE.match(text, row.start).end() < row.end for row in rows if row.end > row.start):
            # A quoted cell over several lines, or a stray quotation mark that swallowed some rows? Mask for both.
            read(text, delimiter, list(_rows(text, start, delimiter, quotes=False)))
    return [({"LONGID": "COMPANYID", "LICENCE": "NATID"}.get(kind, kind), a, b) for kind, a, b in spans]


def message_spans(text: str, profile: str, found: list[Span]) -> list[Span]:
    """table_spans() for a text that somebody pastes or a command prints, also where the table is written inside a string of JSON
    ("user;password\\nada;..."), as rows of JSON, Python or SQL, as HTML, or behind the marks of a mail, a log or "git diff"."""
    hidden = [m.span() for m in _HIDDEN.finditer(text)]
    text = _HIDDEN.sub(lambda m: "7" * len(m.group()), text)   # a value that is hidden already, and no title that says "secret"
    spans = table_spans(text, profile, found, message=True)
    if _CODED.search(text):
        plain, starts, ends = text, list(range(len(text))), list(range(1, len(text) + 1))
        read = False
        for step in (bare_lines, json_rows, unescape, bare_lines, json_rows, sql_rows, html_rows):   # twice: a table can stand in a string that is in a table
            before = json_strings(plain) if step is html_rows else plain
            plain, starts2, ends2 = step(before)
            if plain != before:
                starts, ends = [starts[i] if i < len(starts) else len(text) for i in starts2], [ends[i - 1] if i else 0 for i in ends2]
            if step is bare_lines and not read:   # before json_rows() takes the brackets away
                read, (letters, starts2, ends2) = True, unescape(plain)
                quoted = python_quotes(letters)
                spans += [(kind, starts[starts2[a]], ends[ends2[b - 1] - 1]) for kind, a, b in _records(quoted) + _columnar(quoted) + (_labels(letters, True) if profile != "dev" else [])]
        spans += [(kind, starts[a], ends[b - 1]) for kind, a, b in table_spans(plain, profile, [], message=True) if starts[a] < ends[b - 1]]   # not a title that sql_rows() wrote
    out, begins = [], [a for a, _ in hidden]
    for kind, a, b in spans:
        if inside := _IN_JSON.fullmatch(text, a, b):   # ["token", "soleil"]: the brackets and the quotation marks stay
            a, b = inside.span(1)
        i = bisect_left(begins, b)
        if not (i and hidden[i - 1][1] > a):
            out.append((kind, a, b))
    return out


def _by_rulers(text: str, marked: set[int]) -> tuple[str, set[int]]:
    """The text with a tab in front of every column of the tables that have a line such as "-------- -----" under their titles, and where the titles start."""
    out, last, tops = [], 0, set()
    for ruler in _RULER.finditer(text):
        top = text.rfind("\n", 0, max(0, ruler.start() - 1)) + 1
        if top < last or top not in marked:
            continue
        columns = [m.start() for m in _WORD.finditer(ruler.group())][1:]
        out.append(text[last:top])
        tops.add(top)
        last = top
        while last < len(text):
            end = text.find("\n", last)
            end = len(text) if end < 0 else end
            line = text[last:end]
            if not line.strip():
                break
            signs = list(line)
            for c in columns:
                if c > len(signs):
                    break
                if signs[c - 1] == " ":
                    signs[c - 1] = "\t"
            out += [*signs, text[end:end + 1]]
            last = min(len(text), end + 1)
    return "".join(out) + text[last:], tops


def _is_short(value: str, words: int) -> bool:
    """A value and not a sentence: a word or two, or a number in groups such as BK 44 55 66."""
    return len(value.split()) <= words or (len(value) <= 40 and 2 * sum(map(str.isdigit, value)) >= len(value) - value.count(" "))


def _labels(text: str, message: bool = False) -> list[Span]:
    """ "Mot de passe wifi : tournesol" and "num_cin": "BK445566", when the detector does not know the label. message: only passwords and keys, the
    detector's own rules know better where a number beside its label begins and ends."""
    spans = []
    for pattern in (_LABEL, _JSON_LABEL):
        for m in pattern.finditer(text):
            label, value = m.groups()
            if _ANY.search(_plain(label)) and _sure_cell(label) and _is_short(value, 2) and not (
                    _TYPES.fullmatch(value) or _like_a_title(value) or _CODE.search(value)):
                kind = _kind(_plain(_bare(label)))
                # "token: x" is known to the detector, and more often than not a line of code
                if _is_value(kind, value) and not (message and kind != "SECRET") and (pattern is _JSON_LABEL or " " in label.strip() or kind != "SECRET"):
                    spans.append((kind, *m.span(2)))
    return spans


def _records(text: str) -> list[Span]:
    """message: [{"login": "ada", "password": "tournesol"}, {"login": "bob", ...}]: a table whose titles are written again in every row. In source
    code one "password": "word" is most often a message or a type; when most of the values of the same label are not such a word, they are passwords."""
    values: dict[tuple[str, str], list[tuple[str, int, int, bool]]] = {}
    for m in _RECORD.finditer(text):
        label = m.group(1) or m.group(2)
        if _sure_cell(label) == 2:
            i = next(i for i in (3, 4, 5) if m.group(i) is not None)
            kind = _kind(_plain(label))
            if (i != 5 or kind != "SECRET" or _PASSWORD.search(_plain(label))) and not (m.group(1) is None and (i == 5 or m.group(i)[0] in "#./$@[")):
                values.setdefault((kind, label), []).append((m.group(i), *m.span(i), i == 5))
    spans: list[Span] = []
    for (kind, _), cells in values.items():
        words = [_no_password(value) for value, *_ in cells]
        if len(cells) > 1 and 2 * sum(words) < len(cells):
            spans += [(kind, a, b) for (value, a, b, _), word in zip(cells, words) if not word and _is_value(kind, value, True)]
    return spans


def _is_word_of_title(value: str) -> bool:
    """message: "Password" and "Mot de passe", but not "Password123!"."""
    return _like_a_title(value) and _SIGN.search(value) is None


def _no_password(value: str) -> bool:
    """What stands beside "password" in a program: a type, the title of a field, a rule or a message."""
    return any(rx.fullmatch(value) for rx in (_TYPES, _MORE_TYPES, _DESCRIBED, _NOT_YET)) or _is_word_of_title(value) or len(value.split()) > 4 or (" " in value and value[-1] in ".!?")


def _columnar(text: str) -> list[Span]:
    """message: {"login": ["ada", "bob"], "password": ["tournesol", "soleil"]}: a table with its columns one after the other."""
    group: list[re.Match] = []
    spans: list[Span] = []

    def read() -> None:
        titles = [_plain(m.group(1)) for m in group]
        columns = [[(a, b) for m in _IN_LIST.finditer(text, *lst.span(2)) for a, b in [m.span(1 if m.group(1) is not None else 2)] if a < b] for lst in group]
        for lst, title, column in zip(group, titles, columns):
            cells, kind = [text[a:b].strip() for a, b in column], _kind(title)
            if len(group) > 1 and _sure_cell(lst.group(1)) and not (kind in ("SECRET", "CARD", "ACCOUNT") and _holds_none(kind, title, titles, cells)):
                spans.extend((kind, a, b) for (a, b), cell in zip(column, cells) if _is_value(kind, cell, True) and not (kind == "SECRET" and _no_password(cell)))

    for m in _LIST.finditer(text):
        if group and text[group[-1].end():m.start()].strip(" \t\r\n,"):
            read()
            group = []
        group.append(m)
    read()
    return spans


def _list(text: str, code: bool) -> list[Span]:
    """message: a title such as "password", and one value on every line below it. code: a command also prints names one below the other, and "tokens"
    can be one of them, so there the title has to end in ":", have a line of dashes under it, or stand over values that are no words."""
    spans: list[Span] = []
    lines = [line.span() for line in _LINE.finditer(text)]
    n = 0
    while n < len(lines):
        start, end = lines[n]
        a, b = _trim(text, *_BULLET.match(text, start, end).span(1))
        n += 1
        title = text[a:b]
        if not title or b - a > 100 or _NO_LIST.search(title.rstrip(' ;,|│\t"')) or (title[0] == '"' and a > start) or _CERTAIN.fullmatch(_plain(_bare(title))) is None or (
                text[a - 1:a] not in ("", "\n", "\r", " ") or _VALUE_BESIDE.search(title) or _is_source(title) or _sure_cell(title) == 0):
            continue
        kind, frame = _kind(_plain(_bare(title))), text[start:a]
        ruled = n < len(lines) and _RULE.fullmatch(text, *lines[n]) is not None
        items: list[tuple[int, int, bool]] = []
        numbered = doubtful = 0
        for i in range(n + ruled, min(len(lines), n + ruled + 5_000)):
            bullet = _BULLET.match(text, *lines[i])
            x, y = _trim(text, *bullet.span(1))
            if index := _INDEX.match(text, x, y) if len(frame) > 1 or ruled else None:   # the number of the row, as pandas writes it
                x, numbered = index.end(), numbered + 1
            if sure := _sure_cell(text[x:y]) == 2:   # the next title, or the password "Password123!"; so many of these are titles
                doubtful += 1
            if (sure and (doubtful > 50 or not _SIGN.search(text, x, y) or " " in text[x:y] or text[y - 1] in ":：")) or text.count("\n", lines[i - 1][1], lines[i][0]) > 1 or (not items and _is_word_of_title(text[x:y])) or text[x:y][:1] in ("<", "") or _ONLY_SIGNS.fullmatch(text, x, y) or y - x > 200 or _ROWS.fullmatch(text, x, y):
                break
            items.append((x, y, bullet.start(1) > lines[i][0] and text[lines[i][0]:bullet.start(1)].strip() != ""))
        words = [text[x:y] for x, y, _ in items]
        if not items or 2 * sum(len(word.split()) > 3 or ": " in word or word[-1:] == ":" for word in words) >= len(words) or all(map(_no_password, words)):
            continue
        if code and not ruled and not numbered and (any(map(_is_source, words)) or any(word[-1:] in ",({[:;" for word in words) or (title[-1] in ":：" and frame.strip(" ") == "" and frame and not all(item[2] for item in items))):
            continue   # "if token:" and the lines below it
        strong = len(words) == sum(" " not in word for word in words) and sum((_STRONG if kind == "SECRET" else _A_NUMBER).search(word) is not None for word in words)
        bulleted = all(item[2] for item in items)
        early = n <= FIRST_LINES
        if ruled or numbered == len(items) or (title[-1] in ":：" and (early or bulleted)) or (title[0] == "#" and bulleted and 2 * sum(" " not in word for word in words) >= len(words)) or 5 * strong >= 3 * len(words) or (early and not code and title[0] != "#"):
            spans += [(kind, x, y) for x, y, _ in items if len(text[x:y].split()) <= 3 and _is_value(kind, text[x:y], True)]
    return spans


def _one_column(text: str) -> list[Span]:
    """A list with a title: "password" among the first lines, then one word on every line."""
    spans: list[Span] = []
    kind, rows = None, 0
    for n, line in enumerate(_LINE.finditer(text)):
        a, b = _trim(text, *_BULLET.match(text, *line.span()).span(1))
        if a == b:
            continue
        words = text[a:min(b, a + 300)].split()
        if kind is None or not rows:
            plain = _plain(_bare(text[a:min(b, a + 200)]))
            certain = not re.search(r"[,;|│\t]", text[a:b].rstrip(' ;,|│\t"')) and (
                text[a] != "#" or re.match(r"[^\r\n]*[\r\n]+[ \t]*(?:[-*•+]|\d+[.)])[ \t]", text[a:a + 400]) is not None) and _CERTAIN.fullmatch(plain) is not None
            if kind and len(words) == 1 and not certain and not _NOT_BESIDE.fullmatch(text[a:b]) and not _kind(plain):
                rows = 1
            else:
                kind = _kind(plain) if certain and n < FIRST_LINES else None
                if n >= FIRST_LINES:
                    return spans
                continue
        if len(words) > 6:   # a text
            return spans
        if len(words) <= 3 and _is_value(kind, text[a:b]):
            spans.append((kind, a, b))
    return spans


def _is_source(line: str) -> bool:
    return _SOURCE.search(line) is not None or _KEYWORD.match(line) is not None


def _short(title: str) -> str:
    """message: "users.password" and "Mot de passe à changer à la première connexion" as "password" and "Mot de passe"."""
    short = _TABLE_OF.sub("", title)   # but "pin.code" is no column of a table "pin"
    return _LATER.sub("", short if short == title or _kind(_plain(_bare(short))) or _MEMBER.match(title) else title)


def _is_top(text: str, rows: list[Row], n: int) -> bool:
    """message: a line with a title such as "Password", and as many cells in the line below it: a table, wherever it stands."""
    row, below = rows[n], next((other for other in rows[n + 1:n + 5] if any(a < b for a, b in other.cells) and not _RULE.fullmatch(text, other.start, other.end)), None)
    if below is None or sum(a < b for a, b in row.cells) < 2 or (   # "struct passwd;" has one
            len(below.cells) != len(row.cells) and not (len(below.cells) == len(row.cells) + 1 and text[row.start:row.start + 1] == " " and text[slice(*below.cells[0])].isdigit())):   # pandas
        return False
    cells = [_short(text[a:min(b, a + 200)]).strip("*_`~ ") for a, b in row.cells]
    return any(_sure_cell(cell) == 2 and (cell.lower() != "pass" or any(_BESIDE_PASS.search(_plain(other)) for other in cells)) for cell in cells)


def _is_top_of_people(text: str, rows: list[Row], n: int) -> bool:
    """message: "nom,tel,né le" over a row of the same width whose phone, address or date of birth has the shape of one."""
    row, below = rows[n], next((other for other in rows[n + 1:n + 5] if any(a < b for a, b in other.cells) and not _RULE.fullmatch(text, other.start, other.end)), None)
    if below is None or len(row.cells) < 2 or len(below.cells) != len(row.cells):
        return False
    titles = [text[a:min(b, a + 60)] for a, b in row.cells]
    kinds = [_kind(_plain(_bare(title))) for title in titles]
    return sum(kind is not None for kind in kinds) > 1 and not any(any(map(str.isdigit, title)) or len(title.split()) > 4 for title in titles) and any(
        kind in ("PHONE", "EMAIL", "DOB") and _PLAIN_VALUE[kind].fullmatch(text[slice(*cell)]) for kind, cell in zip(kinds, below.cells))


def _among_source(text: str, rows: list[Row], n: int, delimiter: str) -> bool:
    """message: people paste programs too, and their indentation, tabs and aligned columns are no table."""
    row, top = rows[n], _is_top(text, rows, n)
    filled = [(text[a:min(b, a + 100)], a) for a, b in row.cells if a < b]
    if any(_BRANCH.match(cell) or _OPTION.match(cell) for cell, _ in filled) or any(_REMARK.match(text, a) for other in rows[n:n + 2 - top] for a, _ in other.cells[1:]):
        return True
    if delimiter == ";" and len(filled) == 1 and any(_STATEMENTS.search(text, other.start, other.end) for other in rows[n:n + 6]):   # "struct passwd;"
        return True
    if top and delimiter in ";|│":   # a file with semicolons, or a drawn table: "case id;password"
        return False
    indented = text[row.start:row.start + 1] in (" ", "\t")

    def line(other: Row) -> str:
        if top and not indented and other is not row and len(other.cells) == len(row.cells):   # without the cells of the table that can be passwords: "ada, x}9&"
            return delimiter.join(text[a:min(b, a + 100)] for kind, (a, b) in zip(kinds, other.cells) if kind is None)
        return text[other.start:min(other.end, other.start + 400)].rstrip(delimiter + " ")
    kinds = [_kind(_plain(_bare(_short(text[a:min(b, a + 200)])))) for a, b in row.cells] if top else []
    block = rows[n + 1:n + 6]
    if top:   # the program below the table is not part of it
        block = block[:next((i for i, other in enumerate(block) if other.after_blank), len(block))]
    near = [line(other) for other in (row, *block) if other.end > other.start and not _RULE.fullmatch(text, other.start, other.end)]
    if _SOURCE.search(near[0]) or _SOURCE_START.match(near[0]):
        return True
    if delimiter == "," and indented and (len(filled) < 2 or ((filled[0][0][0] in "\"'" or text[filled[0][1] - 1] == '"') and text[row.end - 1] == ",")):   # "    password," in a call or a list
        return True
    loose = indented or (delimiter == "," and len(filled) > 1 and all(text[a - 1] == " " for _, a in filled[1:]))
    signs = sum(map(_is_source, near[1:] if top and not indented else near)) + (not top and _KEYWORD.match(near[0]) is not None)   # "case id, password"
    if signs >= (1 if loose and delimiter != "\t" else 2) and (loose or not top):
        return True
    if delimiter == "\t" and 0 < sum(cell[-1:] in ":：" for cell, _ in filled) < len(filled):   # "Token:    FG_DEFAULT,": a label and its value
        return True
    if _lined_up(text, row) and not top and any(_FILE_NAME.fullmatch(cell) for cell, _ in filled):   # "token-refresh.service   loaded   Refresh tokens"
        return True
    if _lined_up(text, row) and len(filled) > 1 and len({_kind(_plain(_bare(cell))) for cell, _ in filled}) == 1 and any(
            len(text[a:b].split()) > 1 for a, b in rows[n + 1].cells[1:]):
        return True   # "pass    Password for the remote host" in a manual
    if top and not loose and any(_kind(_plain(_bare(_short(cell)))) for cell, _ in filled):
        filled = [(_TABLE_OF.sub("", cell), a) for cell, a in filled]   # "users.password" is no attribute of an object
    return any((delimiter == "\t" and _SOURCE_CELL.match(cell)) or (
        (_SOURCE_TITLE.search(cell) if cell[:1] != "[" else _SOURCE_TITLE.search(_bare(cell))) and _kind(_plain(_bare(cell)))) for cell, _ in filled)


def _lined_up(text: str, row: Row) -> bool:
    """message: a row whose columns are lined up with spaces, see table_spans()."""
    return len(row.cells) > 1 and all(text[a - 1] in " \xa0" for a, b in row.cells[1:] if a < b) and "\t" in text[row.start:row.end]


def _trim(text: str, a: int, b: int) -> tuple[int, int]:
    while a < b and text[a].isspace():
        a += 1
    while a < b and text[b - 1].isspace():
        b -= 1
    return a, b


def _tables(text: str, rows: list[Row], delimiter: str, first: set[int], marked: set[int],
            message: bool = False) -> tuple[list[Table], list[Span]]:
    tables: list[Table] = []
    pairs: list[Span] = []
    table, missed, work = None, 0, 0
    under: set[int] = set()   # widths of the lines that look like titles since the last empty line
    apart = False
    empty, lines_before = False, 0   # an empty row (";;;") counts as an empty line; how many "|---|" are right above
    for n, row in enumerate(rows):
        if delimiter == "|" and text.startswith("||", row.start):   # Jira: ||login||password||
            row = rows[n] = row._replace(cells=[row.cells[0], *(c for c in row.cells[1:-1] if c[0] < c[1]), row.cells[-1]])
        width, filled = len(row.cells), [(a, b) for a, b in row.cells if a < b]
        if delimiter == "|" and _SEPARATOR.fullmatch(text, row.start, row.end):
            lines_before += 1
            continue
        if not filled:
            empty = True
            continue
        above, lines_before = lines_before, 0
        after_blank, empty = row.after_blank or empty, False
        under = set() if after_blank else under
        # "a,b" is a line of a CSV; "a, b" can be a sentence, and "| a | 4,5 |" or "a<tab>4,5" is a row of another table
        loose = other = False
        if delimiter == "," and width > 1:
            line = re.sub(r'"[^"]*"', "", text[row.start:row.end])
            others, commas = max(line.count("\t"), line.count(";")), max(1, line.count(","))
            other = line.lstrip(" >")[:1] in ("|", "│") or others > commas
            loose = other or others == commas or any(a < b and text[a - 1] == " " for a, b in row.cells[1:])
        other = other or (delimiter != "|" and text[row.start:row.start + 20].lstrip(" >")[:1] == "|")
        after = rows[n + 1] if n + 1 < len(rows) else None
        ruled = delimiter == "|" and width > 1 and after is not None and _SEPARATOR.fullmatch(text, after.start, after.end) is not None
        in_first = row.start in first or (message and row.start in marked and (_is_top(text, rows, n) or _is_top_of_people(text, rows, n)))
        kinds, sure = None, 0
        # message: "CNSS : 9,18 % de 1 250,000" holds amounts and no cells
        amounts = message and delimiter == "," and _COMMA_BETWEEN.search(text[row.start:row.end]) is None
        if width > 1 and not other and not amounts and (row.start in marked or _LINE.match(text, row.start).end() < row.end):
            kinds, sure = _titles(text, rows, n, delimiter, width in under, ruled, in_first, message)
            titled = message and kinds is not None and not any(_drop_empty(text, kinds, _titles_of(text, row), rows[n + 1:n + 21]))   # and so no "label | value" either
            framed = ruled or above or in_first or (table is not None and table.ruled)
            if (delimiter == "|" and not framed and (sure < 2 or (message and not _is_top(text, rows, n)))) or (delimiter == "," and not in_first and (loose or not sure)):
                kinds, sure = None, 0
            # message: "my-secret   Opaque   2   3d" under "NAME   TYPE   DATA   AGE" is no label with its value
            if not loose and not (message and (_is_source(text[row.start:min(row.end, row.start + 400)]) or (width > 2 and width in under and _lined_up(text, row)))):
                if not (message and (titled or (ruled and len(filled) > 2))):
                    pairs += _pair(text, rows, n, delimiter, header=bool(sure) and width not in under, message=message)
        words = not any(c.isdigit() for a, b in filled for c in text[a:min(b, a + 200)])
        under_before = set(under)
        if words and len(filled) > 1:
            under.add(width)

        # Certainly a new table, sensitive or not: a Markdown title line after an empty line, or the top of a new frame
        if ruled and (table is None or above > 1 or (table.ruled and after_blank)):
            table, missed = Table(kinds or [None] * width, {width}, True, sure, False, _titles_of(text, row)), 0
            tables.append(table)
            continue
        if table and (after_blank or missed or width == 1 or table.ruled):
            # An empty line does not end a table: some files have one after every row. Many rows that do not fit do.
            fits = width > 1 and any(abs(width - w) <= 1 for w in table.widths) and (not loose or table.loose)
            missed = 0 if fits else missed + 1
            table = None if missed > 10 else table
        if table and kinds and not (
                sure and (after_blank or words or in_first or sure > table.sure) or
                after_blank and words or in_first and _score(kinds) > _score(table.kinds)):
            kinds = None   # "email" or "passport" in a cell of an ordinary row
        if kinds and sure and not ruled:
            in_frame = table is not None and table.ruled and not after_blank
            if _is_data(text, rows, n, delimiter, in_frame or width in under_before, in_frame, in_first and (not message or _is_top(text, rows, n)), message) or (
                    message and in_frame and any(len(text[a:b].split()) > 6 for a, b in filled)):   # the manual of a program
                kinds = None
        if table and not (kinds and sure and after_blank and all(kinds)):
            # Some programs leave out the empty cells at the end of a row, so one cell can be a row too.
            a, b = row.cells[0]
            apart = message and width == 1 and (after_blank or apart)   # "Merci" below the table
            if width > 1 or (not apart and table.kinds[0] in _SURE_KINDS and b - a <= 60 and (
                    not re.search(r"\s", text[a:b]) or (table.sure == 2 and missed <= 1 and delimiter in "\t;")) and not (message and _MARKUP.match(text, a))):
                table.rows.append(row)
        if kinds:   # Is it a new line of titles, or a row that looks like one? Mask for both.
            old = table.kinds if table else []
            both = [b or a if a in (None, "?") else a for a, b in zip_longest(kinds, old)]
            missed = 0
            work += len(both)
            if work > MAX_WORK:
                raise ValueError("too many lines of titles")
            if table and both == old:
                table.widths.add(width)
                continue
            table = Table(both, {width} | (table.widths if table else set()), bool(table and table.ruled), max(sure, table.sure if table else 0),
                          loose or bool(table and table.loose), [
                              new if kind not in (None, "?") or not old else old for kind, new, old in zip_longest(kinds, _titles_of(text, row), table.titles if table else [], fillvalue="")])
            tables.append(table)
    return tables, pairs


def _numbers(text: str, row: Row) -> list[bool]:
    """Which cells hold a number, a date or a code such as T12. "2025", "Room 101" and "Tél (+216)" can be titles."""
    cells = [_bare(text[a:min(b, a + 200)]).strip() for a, b in row.cells]
    return [any(map(str.isdigit, cell)) and (cell[0].isdigit() or " " not in cell) and not re.fullmatch("(?:19|20)\\d\\d", cell) for cell in cells]


@lru_cache(maxsize=10_000)
def _like_a_title(cell: str) -> bool:
    plain = _plain(_bare(cell[:200]))
    return len(plain.split()) <= 4 and (_kind(plain) is not None or re.fullmatch("(?:19|20)\\d\\d", plain) is not None or _NOT_BESIDE.fullmatch(cell.strip("*_`~ :")) is not None)


def _is_form(text: str, row: Row) -> bool:
    """ "Login;adm;Mot de passe;tournesol": labels, each with its value beside it."""
    cells = [text[a:b] for a, b in row.cells if a < b]
    return len(cells) > 3 and len(cells) % 2 == 0 and all(map(_like_a_title, cells[::2])) and not any(
        _like_a_title(cell) or _sure_cell(cell) for cell in cells[1::2])


def _is_data(text: str, rows: list[Row], n: int, delimiter: str, titles_above: bool, ruled: bool, first: bool, message: bool = False) -> bool:
    """A row that speaks of a password and is no line of titles. titles_above: the lines above already look like titles."""
    row = rows[n]
    cells = [text[a:b].strip("*_`~ ") for a, b in row.cells if a < b]
    label = _sure_cell(cells[0]) and not any(map(_sure_cell, cells[1:]))
    if label and delimiter in "|\t" and any(_TYPES.fullmatch(cell) or (message and _MORE_TYPES.fullmatch(cell)) for cell in cells[1:]):   # the manual of a program, or a Go struct
        return True
    if _is_form(text, row) and n + 1 < len(rows) and _is_form(text, rows[n + 1]):
        return True
    if message and len(cells) > 1 and len({_kind(_plain(_bare(cell))) for cell in cells}) == 1 and all(map(_sure_cell, cells)) and n + 1 < len(rows) and all(
            _like_a_title(text[a:b]) for a, b in rows[n + 1].cells if a < b):   # ["password", "Mot de passe"], ["token", "Jeton"]: a dictionary
        return True
    if not titles_above:
        return False
    if message:   # "token" under "Auth", again in a row below, is no title
        own = [text[a:b] for a, b in row.cells]
        below = [other for other in ([text[a:b] for a, b in other.cells] for other in rows[n + 1:n + 11]) if other != own]
        if any(any(i < len(other) and other[i] == cell for other in below) and _sure_cell(cell.strip("*_`~ ")) for i, cell in enumerate(own)):
            return True
    others = [cell for cell in cells if not _sure_cell(cell)]
    if not others:   # "password;Mot de passe" in a dictionary
        return len(cells) > 1 and len({_kind(_plain(_bare(cell))) for cell in cells}) == 1
    if any(cell[0].isalpha() for cell in others) and all(_like_a_title(cell) for cell in others if cell[0].isalpha()):
        return False   # "1;Login;Mot de passe" has a line number
    numbers = _numbers(text, row)
    if any(numbers) and any(numbers == _numbers(text, other) for other in (*rows[max(0, n - 1):n], *rows[n + 1:n + 2])):
        return True   # "2;Porte passeport;80", like the row above or below it
    if all(map(_like_a_title, others)):
        return False
    if ruled or not first:
        return True
    below = next((text[a:b] for a, b in rows[n + 1].cells if a < b), "") if n + 1 < len(rows) else ""
    return label and _like_a_title(below)   # "Passeport;Oui" above "Photo;Non": labels one under the other


@lru_cache(maxsize=10_000)
def _sure_cell(cell: str) -> int:
    title = _bare(cell[:300]).strip()
    plain = _plain(title)
    return 0 if len(plain.split()) > 12 or _EVENT.search(plain) else _sure(title, plain, _kind(plain))


def _sure(title: str, plain: str, kind: str | None) -> int:
    """How sure a title is: 2 when it says "password" or "CIN" and nothing else, 1 when it says so among other words, else 0."""
    if kind not in _SURE_KINDS or _CODE.match(title) or _CODE.search(title.rstrip(" ?")) or title[-1:] == "," or (
            " " in title and _TYPES.fullmatch(title.split()[-1])):   # "password VARCHAR(255)"
        return 0
    return 2 if _CERTAIN.fullmatch(plain) else 1


def _under_count(text: str, rows: list[Row], n: int) -> bool:
    """message: "password;312" in a table with the titles "word;count"."""
    top = n
    while top > max(0, n - 30) and len(rows[top - 1].cells) == len(rows[n].cells) and not rows[top].after_blank:
        top -= 1
    last = [text[slice(*other.cells[-1])].strip("*_`~ ") for other in rows[top:n]]
    return bool(last) and _COUNTED.fullmatch(last[0]) is not None and all(cell.isdigit() or _RULE.fullmatch(text, other.start, other.end) for cell, other in zip(last[1:], rows[top + 1:n]))


def _pair(text: str, rows: list[Row], n: int, delimiter: str, header: bool, message: bool = False) -> list[Span]:
    """ "Mot de passe | tournesol": a label with its values beside it, as in a table on its side or in a form."""
    row = rows[n]
    filled = [(a, b, text[a:min(b, a + 200)].strip("*_`~ ,;")) for a, b in row.cells if a < b]
    if len(filled) < 2 or any(_TYPES.fullmatch(cell) or (message and (_MORE_TYPES.fullmatch(cell) or _OPTION.match(cell))) for _, _, cell in filled) or (
            delimiter in _CODE_LINE and _CODE_LINE[delimiter].match(text, row.start)):
        return []
    if message and _NO_LABEL.search(text[filled[0][0]:min(filled[0][1], filled[0][0] + 200)]) or (message and delimiter == "," and text[filled[0][0] - 1:filled[0][0]] == '"' and text[row.start] in " \t"):
        return []
    if message and text[row.start] in " \t" and text[row.end - 1] in ",;":   # "    Token:   FG_DEFAULT,"
        return []
    if message and len(filled) == 2 and filled[1][2].isdigit() and (len(filled[1][2]) < 3 or _under_count(text, rows, n)):
        return []
    form = _is_form(text, row)
    spans: list[Span] = []
    if message and len(filled) == 2 and not header:   # "Portable | 0655 31 92 47", one line of a form
        kind = _plain_pair(filled)
        if kind and (kind != "PER" or any(_plain_pair([(a, b, text[a:min(b, a + 200)].strip("*_`~ ,;")) for a, b in other.cells if a < b]) not in (None, "PER")
                                          for other in rows[max(0, n - 4):n + 5])):
            return [(kind, *filled[1][:2])]
    for i, (a, b, cell) in enumerate(filled[:-1]):
        sure = _sure_cell(cell) if b - a <= 60 and (i == 0 or (form and i % 2 == 0)) and not (message and (_WITH_VALUE.search(cell) or (cell.lower() == "pass" and (len(filled) > 2 or filled[1][2][:1] == "#")))) else 0
        kind = _kind(_plain(_bare(cell)))
        if not sure or ((message or (delimiter == "," and kind in _OFFICE)) and sum(map(str.isdigit, cell)) > 2):   # "Matricule 4512 net 950,500 DT"
            continue
        values = filled[i + 1:i + 2] if form else filled[i + 1:]
        if message and (_NOT_YET.fullmatch(values[0][2]) or len(filled) > 2):   # "| API_TOKEN | <your-token> | create one |", "| Pass token | 3rd c. | 6 |", "Matricule;01;02"
            values = [value for value in values if not _NOT_YET.fullmatch(values[0][2]) and not _COUNT.fullmatch(value[2])]
        others = [(_is_word_of_title(value) if message else _like_a_title(value)) or (message and header and _MORE_TITLES.fullmatch(_plain(value)) is not None) for _, _, value in values]
        if message and header and len(filled) == len(row.cells) and not any(others):   # "| Password | Kept by |" over values that are plainly passwords
            below = [text[slice(*other.cells[i])] for other in rows[n + 1:n + 11] if len(other.cells) == len(row.cells) and not _RULE.fullmatch(text, other.start, other.end)]
            if below and not any(map(_like_a_title, below)) and 2 * sum(_STRONG.search(cell) is not None for cell in below) >= len(below):
                continue
        if header and any(others):
            continue
        most = 2 if sure == 2 and delimiter != "," else 1
        spans += [(kind, a, b) for (a, b, value), other in zip(values, others)
                  if not other and _is_short(value, most) and _is_value(kind, value, message) and not (
                      message and (_ONLY_SIGNS.fullmatch(value) or (kind == "SECRET" and _DESCRIBED.fullmatch(value))))]
    return spans


@lru_cache(maxsize=10_000)
def _is_login(title: str) -> bool:
    return _LOGIN.fullmatch(title) is not None


def _holds_none(kind: str, title: str, titles: list[str], column: list[str]) -> bool:
    """message: a column whose title says "password", "card" or "account", over cells that count, describe or name something else, every one of them."""
    def every(*patterns: re.Pattern) -> bool:
        return all(any(rx.fullmatch(cell) for rx in patterns) for cell in column)
    if kind == "CARD":
        return "cv" not in title and every(_COUNT)
    if kind == "ACCOUNT":   # 1010 Cash, 411000 Clients
        return every(_LEDGER_NUMBER if any(map(_LEDGER.fullmatch, titles)) else _SMALL_NUMBER)
    if (_MANY.fullmatch(title) and every(_COUNT)) or (_TOKENS.search(title) and every(_FIGURE)):
        return True
    if any(map(_is_login, titles)):   # "Strong" and "Best" beside a login are passwords, however plain
        return every(_NOT_YET)
    return every(_PIN_OF_A_CHIP) or every(_DESCRIBED, _NOT_YET) or (every(_NAME_OF_VARIABLE) and not _PASSWORD.search(title)) or (
        title in ("token", "tokens", "key", "keys") and (every(_NAME_OF_STYLE) or any(map(_OF_LANGUAGE.fullmatch, titles))))


def _drop_empty(text: str, kinds: list[str | None], titles: list[str], rows: list[Row]) -> list[str | None]:
    """message: the kinds, without those of the columns that hold none, see _holds_none()."""
    out = list(kinds)
    beside = titles[:200]   # looked at once for every column
    columns: dict[int, list[str]] = {i: [] for i, kind in enumerate(kinds) if kind in ("SECRET", "CARD", "ACCOUNT")}
    for row in rows if columns else ():
        if len(row.cells) > 1:
            for i, (a, b) in enumerate(row.cells[:len(kinds)]):
                if a < b and i in columns:
                    columns[i].append(text[a:b])
    for i, column in columns.items():
        if len(column) > 1 and _holds_none(kinds[i], titles[i] if i < len(titles) else "", beside, column):
            out[i] = None
    return out


def _of_a_customer(kinds: list[str | None], titles: list[str]) -> list[str | None]:
    """A bare "Solde" beside the number of a customer is what that customer has; see _BOOKS and _TRADE for what is none."""
    if "CLIENTID" in kinds and any(map(_TRADE.fullmatch, titles)):
        kinds = [None if title == "cif" else k for k, title in zip(kinds, titles)]
    if "BALANCE" not in kinds and "CLIENTID" not in kinds:
        return kinds
    books = any(map(_BOOKS.fullmatch, titles)) or ("compte" in titles and ("libellé" in titles or "libelle" in titles))
    return [(None if books else k) if k == "BALANCE" else "BALANCE" if k is None and not books and "CLIENTID" in kinds and _BARE_BALANCE.fullmatch(title) else k
            for k, title in zip(kinds, titles)]


def _titles_of(text: str, row: Row) -> list[str]:
    return [_plain(_bare(_short(text[a:min(b, a + 300)])).strip()) for a, b in row.cells]


def _plain_pair(cells: list[tuple[int, int, str]]) -> str | None:
    """message: the kind of a label with its value beside it, when the value has the shape of one: a phone, an address, a date of birth, a name."""
    if len(cells) != 2 or not _like_a_title(cells[0][2]) or _like_a_title(cells[1][2]):
        return None
    kind = _kind(_plain(_bare(cells[0][2])))
    kind = "PER" if kind == "?" else kind
    if kind in _SURE_KINDS:
        return kind if kind != "SECRET" and _is_value(kind, cells[1][2], True) else None
    return kind if kind in _PLAIN_VALUE and _PLAIN_VALUE[kind].fullmatch(cells[1][2]) else None


def _titles(text: str, rows: list[Row], n: int, delimiter: str, under_titles: bool, ruled: bool,
            first: bool, message: bool = False) -> tuple[list[str | None] | None, int]:
    """The kind of each column (None: this is not the title line of a table to mask), and how sure the surest title is (see _sure)."""
    row = rows[n]
    line = text[row.start:min(row.end, row.start + 2_000)]
    if n + 1 == len(rows) or _LOG_LINE.match(line) or (delimiter in _CODE_LINE and _CODE_LINE[delimiter].match(line)):
        return None, 0
    spaced = delimiter == "," and {text[a - 1] for a, b in row.cells[1:] if a < b} == {" "}   # a space after every comma
    if (spaced and (_CALL.search(line) if not message or line[0] in " \t" or not _is_top(text, rows, n) else _CALL_ANYWHERE.search(line))) or (delimiter == "\t" and line[0] in "\t " and re.search(r"[{;]\Z|\t= ", line)):
        return None, 0
    raw = [text[a:min(b, a + 300)] for a, b in row.cells]
    if message:
        raw = [_short(title) for title in raw]
    titles = [_bare(title).strip() for title in raw]
    plain = [_plain(title) for title in titles]
    kinds = _of_a_customer([_kind(p) or _kind(_plain(title)) for p, title in zip(plain, raw)], plain)
    if delimiter == ",":   # "Mr Ellis, employee no 4471" has its number: the "1,987.63" of the next line is not a column of numbers
        plain = ["" if k in _OFFICE and sum(map(str.isdigit, title)) > 2 else p for k, p, title in zip(kinds, plain, titles)]
        kinds = [k if p else None for k, p in zip(kinds, plain)]
    if message:
        most = 5 if _lined_up(text, row) else 30
        kinds = [None if _WITH_VALUE.search(title) or len(p.split()) > (most if k in _SURE_KINDS else 5) or (
            p == "pass" and not any(map(_BESIDE_PASS.search, plain))) else k for k, p, title in zip(kinds, plain, titles)]
        if delimiter in ";|" and not ruled and max(len(p.split()) for p in plain) > 12 and not _is_top(text, rows, n):   # a long sentence
            return None, 0
    if not any(kinds) or (message and _among_source(text, rows, n, delimiter)):
        return None, 0
    if message and kinds[0] in _SURE_KINDS and sum(map(bool, raw)) == 2 and all(number or not title for number, title in zip(_numbers(text, row)[1:], raw[1:])):
        return None, 0   # "CB   0043 030C" in a list of codes: a label with a number beside it; "Matricule;01;02;03" has the days of a month
    below = [other for other in rows[n + 1:n + 21] if any(a < b for a, b in other.cells) and not (
        (delimiter == "|" and _SEPARATOR.fullmatch(text, other.start, other.end)) or (message and _RULE.fullmatch(text, other.start, other.end)))]
    if not below:
        return None, 0
    if not any(map(_AWAY.fullmatch, plain)):
        paid = [any(_PAID.fullmatch(text, *other.cells[i]) for other in below if i < len(other.cells)) for i in range(len(kinds))]
        kinds = ["LOC" if k is None and not amount and _HOME.fullmatch(p) else k for k, amount, p in zip(kinds, paid, plain)]
    if "LOC" in kinds:
        kinds = ["LOC" if k is None and _TOWNS.fullmatch(p) else k for k, p in zip(kinds, plain)]
    if "pass" in plain and any(re.fullmatch("(?:fail|skip)(?:ed|s)?", p) for p in plain):   # test results
        i = plain.index("pass")
        if not any(c.isalpha() for other in below for a, b in other.cells[i:i + 1] for c in text[a:min(b, a + 200)]):
            kinds[i] = None

    sures = [_sure(title, p, _kind(p)) if k or not message else 0 for p, title, k in zip(plain, titles, kinds)]
    if spaced:   # a sentence with commas?
        following = text[below[0].start:below[0].end].rstrip()
        if re.search(r"\w{5}[.:;!?]\Z", line) or re.search(r"[.:;!?,](?: |\Z)", line.replace(", ", " ")) or re.search(
                r", (?:or|and|ou|et|و) ", line) or (re.search(r"\w{4}[.!?]\Z", following) and not (
                    message and max(sures) == 2 and len(below[0].cells) == len(titles))):   # message: a password may end in "!"
            return None, 0
        if max(len(p.split()) for p in plain) > 4 and not (max(sures) == 2 and len(titles) > 2 and len(below[0].cells) == len(titles)):
            sures = [0] * len(sures)
    for i, (title, p) in enumerate(zip(titles, plain)):   # a row such as "Ada;Sfax;mot de passe oublié"
        if sures[i] == 1 and (_EVENT.search(p) or re.search(r"[.!?:] \w", title) or len(p.split()) > (
                4 if under_titles and not first else 30 if raw[i].rstrip("* ")[-1:] in ("?", "؟", ":") else 12)):
            sures[i] = 0
    sure = max(sures)
    filled = [i for i, title in enumerate(raw) if title]
    if message and delimiter == "\t" and len(filled) < 2 and not raw[0] and below[0].cells[0][0] == below[0].cells[0][1]:   # an indented line
        return None, 0
    if len(filled) < 2:   # one title only: fine when the column beside it, numbers perhaps, just has no name
        beside = [other for other in below[:3] if any(a < b for i, (a, b) in enumerate(other.cells) if i not in filled)]
        if delimiter == ",":   # not the "'--token'," of a program
            beside = beside if first and raw[filled[0]][0].isalnum() else beside[:1] == below[:1] and (
                abs(len(below[0].cells) - len(titles)) <= 1 and (sure == 2 or (raw[filled[0]][0].isalnum() and " " in raw[filled[0]])))
        if not sure or not (ruled or (row.cells[0] == (row.start, row.start) and delimiter != "\t") or beside):
            return None, 0
    widths = [len(other.cells) for other in below if len(other.cells) > 1]
    if sure:
        alone = kinds[0] in _SURE_KINDS and len(below[0].cells) == 1 and len(text[slice(*below[0].cells[0])].split()) == 1
        if not (alone or (sure == 2 and (ruled or first) and delimiter != ",") or any(
                (len(titles) - 1 if delimiter == "," else 2) <= max(2, len(other.cells)) <= len(titles) + 1 and len(other.cells) > 1
                for other in below[:3])):
            return None, 0
        for i in range(1, len(kinds)):   # one title over two columns
            if not raw[i] and kinds[i - 1] in _SURE_KINDS:
                kinds[i] = kinds[i - 1]
        return kinds, sure
    kinds = [k if len(title) <= 40 else None for k, title in zip(kinds, titles)]
    # "1,email" under "id,channel" is a row of that table.
    if not widths or not any(kinds) or max(map(len, titles)) > 40 or any(map(_NOT_TITLES.search, titles)) or any(
            map(_STATEMENT.search, [line, *raw])) or (under_titles and not all(k for k, title in zip(kinds, titles) if title)):
        return None, 0
    # Sentences with commas have lines of every width. A table has few, such as a last line with a total.
    usual, count = Counter(widths).most_common(1)[0]
    fits = (usual == len(titles) or (abs(usual - len(titles)) == 1 and count >= 3)) and len(widths) - count <= max(1, .2 * len(widths))
    return (kinds if fits else None), 0


def _columns(text: str, table: Table, profile: str, names: list[int], message: bool = False) -> list[Span]:
    kinds = table.kinds
    if message:
        kinds = _drop_empty(text, kinds, table.titles, table.rows)
    if any(k not in (None, "?") for k in kinds):
        kinds = ["PER" if k == "?" else k for k in kinds]
    else:
        filled, hits = Counter(), Counter()
        for row in table.rows:
            for i, (a, b) in enumerate(row.cells[:len(kinds)]):
                if kinds[i] and a < b:
                    filled[i] += 1
                    n = bisect_left(names, a)
                    hits[i] += n < len(names) and names[n] < b
        kinds = ["PER" if k and hits[i] >= max(1, .3 * filled[i]) else None for i, k in enumerate(kinds)]
    if message:   # "Contact" and "Joindre" over addresses or phones
        for i, title in enumerate(table.kinds):
            column = [text[slice(*row.cells[i])] for row in table.rows[:50] if len(row.cells) > 1 and i < len(row.cells) and row.cells[i][0] < row.cells[i][1]] if title == "?" else []
            for kind in ("EMAIL", "PHONE"):
                if column and 2 * sum(_PLAIN_VALUE[kind].fullmatch(cell) is not None for cell in column) > len(column):
                    kinds[i] = kind
    if profile == "dev":
        kinds = [None if k == "LOC" else k for k in kinds]
    where: dict[str, list[int]] = {}   # the columns to mask, by kind
    for i, kind in enumerate(kinds):
        if kind:
            where.setdefault(kind, []).append(i)

    spans = []
    for row in table.rows:
        for i, (a, b) in enumerate(row.cells):
            # In a row with a cell too many or too few, nobody knows where it went wrong: every column it could be counts.
            shifts = [i, i - len(row.cells) + min(table.widths), i - len(row.cells) + max(table.widths)] if len(row.cells) > 1 else [i]
            low, high = max(0, min(shifts)), max(shifts)
            nearest = sorted((columns[k], kind) for kind, columns in where.items() if (k := bisect_left(columns, low)) < len(columns) and columns[k] <= high)
            for _, kind in nearest if message else nearest[:1]:   # message: no phone number, but perhaps the password of the next column
                if _is_value(kind, text[a:b], message):
                    spans.append((kind, a, b))
                    break
    return spans


_ORDINARY = re.compile(r"(?:19|20|١٩|٢٠|۱۹|۲۰)\d\d|\d{1,3}|\d{1,3}[ .,]?(?:000|٠٠٠|۰۰۰)")


def _is_value(kind: str, cell: str, message: bool = False) -> bool:
    if kind == "BALANCE":
        return _PAID.fullmatch(cell.strip(" -+()€$£")) is not None
    if message and kind != "SECRET":   # "Sécurité sociale  3 400,00" is what was paid, and "CIN: oui" a remark
        digits = sum(map(str.isdigit, cell))
        if kind in _SURE_KINDS and (digits < (1 if kind in ("STAFFID", "CARD") else 3 if kind == "PLATE" else 4) or _AMOUNT.fullmatch(cell)):
            return False
        if kind in ("LICENCE", "PLATE") and _ORDINARY.fullmatch(cell):   # "Licence;2025" is a degree, "Licence;10000" a price, "Plaque;120" a size
            return False
        if (kind in ("NATID", "LICENCE", "TAXID") and _A_WORD.search(cell) and not _A_NUMBER.search(cell)) or (
                kind == "CARD" and 4 < digits < 12 and not any(map(str.isalpha, cell))):
            return False
        if (kind == "PHONE" and (digits < 5 or _CODE_NAME.search(cell))) or (kind == "EMAIL" and "@" not in cell):
            return False
        if kind == "LOC" and cell[:2].lower() == "0x":
            return False
        if (kind == "PER" and not any(map(str.isalpha, cell))) or (kind == "DOB" and not digits):
            return False
    if message and kind == "SECRET" and _NOT_YET.fullmatch(cell):
        return False
    if len(cell) <= 9 and re.sub(r"[\W_]+", " ", cell).strip().lower() in _NO_VALUE:
        return False
    if sum(map(str.isdigit, cell)) < _LEAST_DIGITS.get(kind, 0):
        return False
    return any(c.isalnum() for c in cell) or (kind == "SECRET" and any(c not in " -–—_." for c in cell))   # "!!??" is a password
