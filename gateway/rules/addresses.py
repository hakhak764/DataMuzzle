# SPDX-License-Identifier: MIT
"""Postal addresses and the places where people live: "12 rue Ibn Khaldoun, 8000 Nabeul", "حولي، قطعة 1، شارع بيروت، منزل 41".

An address is a row of parts, and few of them mean anything alone. So the code first looks for the parts (a street, a house number, a
floor, a PO box, "next to the post office"), then joins those that stand side by side, then takes the names of the quarter and the city around
them. A street alone is a place in the news; a street with its number, or two parts and more, is where somebody lives. After words such as
"I live in" or "محل الإقامة" the name of a town is enough. Shapes and sources: docs/26. The text comes in with ASCII digits.
"""
import re

_ARABIC = "ء-ٰٟ-ۓـ"
_TOKEN = re.compile(rf"""(?P<po>(?i:(?<!\w)(?:p ?\. ?o ?\.(?: ?box)?|p ?o ?box|b ?\. ?p ?\.|bo[iî]te (?:postale|priv[ée]e)))|(?<!\w)(?:BP|PO)(?= ?\d)|(?<![{_ARABIC}])ص ?[.\-]? ?ب(?![{_ARABIC}])\.?|صندوق (?:ال)?بريدي?)"""
                    rf"""|(?P<zip>(?i:(?<!\w)(?:postal code|post ?code|zip(?: code)?|code postal)(?!\w))|(?:ال)?رمز (?:ال)?بريدي)"""
                    rf"""|(?P<no>(?i:(?<!\w)n ?[°º]\.?|(?<!\w)(?:no|nr|num[ée]ro|number)(?:\.|(?= ?\d)))|(?<![{_ARABIC}])(?:رقم|عدد)(?![{_ARABIC}]))"""
                    rf"""|(?P<zi>(?i:(?<!\w)(?:[sc]h?h?ar[eiy]?3|3[aio]?mm?ara|[sc]h[ao]?[29]{{1,2}}a|7[ae]y)(?!\w)))"""
                    rf"""|(?P<nth>\d\d?(?i: ?[eè]me|er|[eè]re|e|st|nd|rd|th)(?!\w))"""
                    rf"""|(?P<num>\d+(?: ?(?:bis|ter|مكرر)(?!\w)|[A-Za-zء-ي](?!\w))?)"""
                    rf"""|(?P<pre>(?<![{_ARABIC}])[بلفك](?:ـ+(?=[{_ARABIC}\d])|(?=\d{{4}})))|(?P<ar>[{_ARABIC}]+)|(?P<la>[A-Za-zÀ-ÖØ-öø-ÿ]+(?:['’\-][A-Za-zÀ-ÖØ-öø-ÿ]+)*(?:(?<=s)['’](?= \w))?)"""
                    rf"""|(?P<sep>[،,/]|[\-–—])|(?P<end>\S|\n|\t)""")

# What a word opens. road: a name or a number follows; suffix: the name stands before ("Palestine Street"); house: only with a number, a
# letter or an ordinal; named: a building that can have a name; quarter; near.
_KEYS = {}
for _kind, _words in {
    "road": "شارع ش نهج زنقة زنقه درب جادة جاده سكة سكه طريق كورنيش زقاق ممر ميدان rue avenue ave av boulevard blvd bld bvd bd impasse allée allee route chemin quai "
            "place square passage cours derb zankat zanqat nahj charia charii sharia chareh share3 shari3 shar3 chare3 chari3 ruelle",
    "suffix": "street str st road rd lane ln highway hwy way drive alley corniche",
    "home": "منزل بيت دار شقة شقه فيلا ڤيلا house maison flat apartment apt appartement appt app villa sha2a sha22a cha2a sho2a cho9a cha9a sha9a shaqqa",   # where one person or one family lives
    "house": "وحدة وحده طابق دور مكتب بلوك قطعة قطعه قسيمة مربع محلة محله باب مبنى مدخل مجاورة لوت block blk bloc unit office suite room bureau plot parcelle entrée entree entrance "
             "escalier gate zone porte floor étage etage h bât bat bt bâtiment batiment secteur sector îlot ilot mahalla mahallah zuqaq zukak dor",
    "named": "lieu-dit بناء عمارة عماره بناية بنايه برج إقامة اقامة اقامه مجمع ملك immeuble imm résidence residence rés building bldg tower tour compound lot 3omara 3mara 3amara 3imara bnaya binaya",
    "quarter": "حي ضاحية مخيم قرية حارة منطقة مدينة بلدة ناحية فريج تجزئة مساكن كمباوند ولاية محافظة معتمدية بلدية عمالة قضاء gouvernorat governorate wilaya délégation quartier cité cite hay 7ay lotissement douar district dist village neighborhood neighbourhood area suburb",
    "near": "قرب بالقرب بجوار جوار بجانب مقابل جنب خلف أمام امام قبالة وراء بمحاذاة near opposite behind beside derrière devant",
}.items():
    for _word in _words.split():
        _KEYS[_word] = _kind
_SHORT = {"م", "ز", "د", "ط", "ق"}   # Iraq: "م436، ز40، د31"; "ط8" is the eighth floor
_ORDINALS = set("أول اول أولى اولى ثاني ثانية ثالث ثالثة رابع رابعة خامس خامسة سادس سادسة سابع سابعة ثامن ثامنة تاسع تاسعة عاشر عاشرة تاني تانية تالت تالتة أرضي ارضي أخير اخير".split())
_NTH = set("first second third fourth fifth sixth seventh eighth ninth tenth ground premier deuxième troisième quatrième cinquième".split())
_SMALL = set("de la le les du des d l el al ad ar as ash at an az es ez ed en ibn ben bin bou abou abu of the sidi".split())
_NUMBERED = {"résidence", "residence", "immeuble", "villa", "cité"}
_NO_STREET = {"quai", "allée", "allee", "route", "chemin", "square", "طريق", "ممر", "ميدان", "كورنيش"}   # with a number alone
_TITLES = set("m mr mrs ms mme mlle me dr tel tél fax gsm et and nom prénom name adresse address email phone i'm".split())
_STOP = set("""له لها لهم لي لك لنا بسبب بدون بكل بها به بهم باسم باسمي بهدف بشكل بعدما بينما برقم بثمن بمبلغ بسعر بمساحة بقيمة بكراء بإيجار بخصوص بواسطة بالسيارة بالهاتف في على من إلى الى عن مع أو او كما لكن ثم حيث التي الذي الذين هو هي هذا هذه ذلك كان كانت قد لم لن لا ما إن أن ان إذا اذا بعد قبل عند منذ حتى لأن كي
باش بس لو يوم غدا اليوم الآن هل كل غير بين حول خلال لدى مغلق مفتوح بتاريخ بهاتف هاتف الهاتف هاتفه تليفون جوال رقم السيد السيدة وقد وهو وهي كلمني اتصل
مما متى كيف أين اين لماذا كم وين والد ولد يوجد توجد يقع تقع عنده عندي معه تم يتم سوف كذلك أيضا أيضًا فقط جدا""".split())
_LATIN_STOP = set("and or so but if when for is are was has have had will can pls please rn thanks tomorrow today call et ou est sont a ont pour avec qui que svp merci demain appelle".split())
_AND_PLACES = set("وادي واد وهران وجدة وجده ورقلة ودان واسط ورزازات وزان وسط واحة والي".split())   # words in و that are no "and ..."
_NOT_A_TOWN = set("""january february march april may june july august september october november december monday tuesday wednesday thursday friday saturday sunday phase step version stage class
python java javascript linux windows mac macos excel word github gitlab docker google android chrome firefox slack teams zoom notion aws azure postgres mysql react vue rust
marketing accounting sales finance engineering support legal operations hr beta alpha production staging preview head trouble danger constant kubernetes terraform jira trello figma git safari edge redis mongodb node npm next css html sql cto ceo cfo love total full""".split())
_NOT_A_PLACE = set("""الصيفي الشتوي الحالي الدائم الرسمي الأصلي المؤقت السهول جميع كافة كل المدن الدول البلدان الباب باب طين تراب القرن عصر زمن البنك بنك بعض أرض مركز بيت البيت شقة الشقة منزل المنزل فندق الفندق نفس مكان المكان مدينة المدينة قرية القرية هدوء سلام أمان خطر الخارج الداخل المستشفى المدرسة العمل المكتب
الطابق الدور الشارع الحي الجنة النار راحة عائلة عائلتي أهلي بلد بلدي بلدنا هنا هناك ليلة فقر شقتي منزلي بيتي عالم العالم الصيف الشتاء حالة ظروف وضع أسرة ملاحظة الموعد الوقت
وهم أوهام حلم أحلام دوامة قلق رعب ضغط كابوس حزن عزلة صمت نعيم رفاهية خوف خطرة آمنة ميت ميتة""".split())
_INDOORS = {"الطابق", "الدور", "الشقة", "العمارة", "البناية"}   # "بناية رزق الطابق الخامس": the next part

_IN = rf"(?:في |بـ|ب(?!القرب|جوار|جانب)(?=[{_ARABIC}]{{4}}))"
_DATE = r"(?:[\d/.\- \ue000]{6,17}|\d\d?(?:er)? \w{3,9} \d{4}|\w{3,9} \d\d?,? \d{4})"
_NOW = r"(?:(?:حاليا|حاليًا|الآن|الان|الحين|دلوقتي|هلق|هلأ|توا) )?"
_STILL = r"(?: (?:actuellement|maintenant|toujours|encore))?"
# After these words the name of a town is enough.
_AT_HOME = "|".join((
    rf"(?:[أاني]|ت)?سكن(?:ون|و|ين|ت|وا|نا)? {_NOW}{_IN}", rf"(?:[أاني]|ت)?قطن(?:ون|ت)? {_NOW}{_IN}", rf"[يتن]قيم {_NOW}{_IN}", rf"(?:[أا]ع|عا)يش(?:ة|ه|ين)? {_NOW}{_IN}",
    rf"(?:ال)?(?:مقيم(?:ة|ه)?|(?<!ال)ساكنين|ساكن(?:ة|ه)?|قاطن(?:ة|ه)?) {_NOW}{_IN}", rf"(?:بيت|منزل|شقت|دار|سكن)(?:ي|نا|ه|ها|هم) {_IN}",
    r"انتقل(?:ت|نا|وا)? (?:للعيش|للسكن|للإقامة) (?:إلى|الى|في) ", r"(?:[أا]هل|عائلت)(?:ي|نا) في ", r"[أا]صل(?:ي|نا|ه|ها) من ", r"(?:[أا]نا|نحن) من (?:سكان|متساكني) ", r"(?:ال)?توصيل (?:إلى|الى) ",
    r"(?:محل|مكان|مقر) (?:ال)?(?:[إا]قامت?ة?|سكن|سكنى|ميلاد|ولادة|ازدياد)(?:ه|ها|ي)? ?:? ?", r"مسقط (?:ر[أا]سي|(?:ال)?ر[أا]س ?:) ?",
    rf"(?:ال)?(?:مولود|ولد)(?:ة|ت)? (?:(?:في|بتاريخ|يوم) )?[\d\ue000][^\n،,]{{5,24}}? (?:بمدينة |في مدينة |بـ|في (?!\d))", rf"صادرة? (?:من |{_IN})(?=\S+(?: \S+)? بتاريخ)"))
_AT_HOME_LATIN = "|".join((
    rf"(?:habit(?:e|es|ons|ez|ent|ant)|demeurant|domicili[ée]e?s?){_STILL}(?: [àa]| au| aux| en)?", rf"(?:demeure(?:nt)?|r[ée]sid(?:e|ons|ent|ant)){_STILL} (?:[àa]|au|aux|en)",
    rf"(?:je vis|nous vivons|(?:il|elle) vit|ils vivent|elles vivent){_STILL} [àa]", r"(?:d[ée]|em)m[ée]nag[ée]e?s? [àa]", rf"(?:mes parents|ma famille|ma m[èe]re|mon p[èe]re|ma s[œo]e?ur|mon fr[èe]re) (?:vit|vivent|est|sont){_STILL} [àa]",
    rf"n[ée]e? (?:le {_DATE} )[àa]", r"n[ée]e? [àa](?= \w[\w'’\- ]{2,30},? le \d)", r"(?:lieu|ville) de (?:naissance|r[ée]sidence)(?: actuelle?)? ?:?", r"originaire de", r"d[ée]livr[ée]e? (?:le [\d/.\- ]{6,10} )?[àa]",
    r"(?:(?:i|we|they|who) (?:currently |now |still |also )?(?:live|reside)|lives|resides) (?:in|at)", r"(?:living|residing) at", r"residing in", r"(?:i['’]?m|i am|we['’]re|we are) in", r"(?:i|we|he|she|they) (?:just |recently |have |has )?moved to",
    r"(?:my|our|his|her|their) (?:house|flat|apartment|home|family|parents|mother|father|sister|brother) (?:is|are|lives?) (?:in|at)", rf"born on {_DATE} in", r"(?:place of birth|home ?town|place of residence) ?:?"))
# The labels of a form, with their colon.
_FORM = r"(?:ال)?(?:مدينة|ولاية|محافظة|حي|منطقة|قرية|بلدية|معتمدية|عمالة|إقليم|إمارة|شارع|نهج)(?: (?:السكن|الإقامة|الولادة))? ?: ?"
_FORM_LATIN = r"(?:ville|city|town|quartier|commune|gouvernorat|governorate|wilaya|d[ée]l[ée]gation|district|neighbou?rhood|street|rue|village)(?: (?:de r[ée]sidence|of residence|name))? ?:(?=[ \t]*[^\s\d\W])"
_ARABIZI = r"(?:bayt(?:i|na)|sak(?:en|in|na|nin|nine)|n[eo]sk[eo]n|n?3[ai][yi]?e?(?:ch|sh)a?) (?:fi|f|b|bi)"
# After these a part of an address must follow: "address" has other meanings.
_ADDRESS = "|".join((
    r"(?:ال)?عنوان(?:ي|نا|ه|ها|هم|ك|كم)?(?: (?:الكامل|الحالي|الجديد|الصحيح|البريدي|الشخصي|الوطني|السكن|المنزل|الإقامة|البيت|الدائم|المؤقت|القديم|السابق|المختصر|الخاص بي|المستلم|المرسل|المريض|الموظف|المتهم|المدعي|الشركة|الشحن|التسليم|التوصيل|المراسلة|الزبون|العميل|الحريف)){0,2}(?: (?:هو|هي|صار|أصبح))? ?[:=\-]? ?",
    rf"(?:ال)?كائن(?:ة|ه|ين|ون)? {_IN}", r"اللوكيشن ?:? ?"))
_ADDRESS_LATIN = "|".join((
    r"(?:adresse|address)(?: (?:compl[èe]te|actuelle|postale|personnelle|du domicile|de livraison|exacte|(?:du|de la) \w+|de l['’]\w+))?(?: (?:est|is))? ?[:=]?", r"tenant at", r"(?:el )?3e?nwani? ?:?"))
# After these a street or a number must follow: a shop, a museum or a parcel can be anywhere.
_PLACED = "|".join((rf"(?:ال)?(?:واقع|موجود)(?:ة|ه|ين|ون)? {_IN}", rf"[يت]قع {_IN}", r"(?:[إا]?بعث|[أا]?رسل|انتقل)\w{0,4} (?:إلى |الى |ل)", r"(?:نحن|[إا]حنا|[أا]نا) في "))
_PLACED_LATIN = r"(?:sise?|situ[ée]e?) (?:[àa]|au)|(?:located|office|house|shop) (?:at|in|on)|(?:deliver(?: it)?|send(?: it)?|ship(?: it)?|livre[rz]?|envoye[rz]) (?:to|[àa]|au)"
_AFTER = re.compile(rf"(?<![{_ARABIC}])و?(?:(?P<s1>{_AT_HOME}|{_FORM})|(?P<t1>{_ADDRESS})|{_PLACED})|(?<!\w)(?i:(?P<s2>{_AT_HOME_LATIN}|{_FORM_LATIN}|(?P<low>{_ARABIZI}))|(?P<t2>{_ADDRESS_LATIN})|{_PLACED_LATIN})(?!\w)")
# Links to a map, and the coordinates of a place.
_LINKS = [re.compile(rx) for rx in (
    r"(?i)https?://[^\s?]{0,80}?(?:map|plan|route|waze|direction|itinera)[^\s?]{0,120}\?(?:[^\s&]{0,300}&){0,9}?(?:q|query|dest|destination|origin|daddr|saddr|addr|address|adresse|near|place|ll|to|from)="
    r"(?P<v>[^&\s#\"'<>)]+)",
    r"(?i)https?://[^\s?]{0,80}?maps[^\s?]{0,40}?/(?:place|search|dir)/(?P<v>[^\s?#\"'<>)]+)", r"(?i)https?://(?P<v>(?:maps\.app\.goo\.gl|goo\.gl/maps|(?:www\.)?waze\.com/ul)/[^\s\"'<>)]+)",
    r"(?i)https?://[^\s?]{1,200}\?(?:[^\s&]{0,300}&){0,9}?(?:\w{0,12}_)?(?:addr|address|adresse|street|rue|city|ville|quartier|district|عنوان)=(?P<v>[^&\s#\"'<>)]+)",
    r"(?i)https?://[^\s#]{0,80}?map[^\s#]{0,80}#map=\d+/(?P<v>-?[\d.]+/-?[\d.]+)", r"(?<![\w/:])///(?P<v>[^\W\d_]{3,}\.[^\W\d_]{3,}\.[^\W\d_]{3,})(?!\w)",   # openstreetmap, what3words
    r"(?<![\w+])(?=[\d+]*[A-Z])(?P<v>[2-9CFGHJMPQRVWX]{4}(?:[2-9CFGHJMPQRVWX]{4})?\+[2-9CFGHJMPQRVWX]{2,3})(?![\w+])",   # a plus code: "8F9W+2C"
    r"(?i:short address|national address|العنوان (?:الوطني|المختصر)) ?:? ?(?P<v>[A-Z]{4}\d{4})(?!\w)",   # Saudi Arabia
    r"(?i)(?:موقعي|موقع (?:ال)?(?:بيت|منزل|دار)\w{0,2}|my (?:location|house|home)|ma (?:position|maison)|chez moi)(?: (?:is|هو|est))? ?[:=]? ?\(?(?P<v>-?\d{1,2}\.\d{4,9} ?[,;،] ?-?\d{1,3}\.\d{4,9})(?![\d.])")]


_DIGITS = re.compile(r"\d+")
_NAMES = ("ar", "la", "zi", "sep", "end", "num", "nth", "no", "pre", "po", "zip")


def _tokens(text, cuts=()):
    """(kind, start, end, word). "بشارع" is two words, and so is what a cue ends inside of: "بيتنا بالبريمي". Behind "share3" a name
    needs no capital."""
    out, small = [], 0
    for m in _TOKEN.finditer(text):
        s, e, w, kind = m.start(), m.end(), m.group(), ""
        for name in _NAMES:
            if m.group(name) is not None:
                kind = name
                break
        if kind == "ar" and w not in _STOP and (len(w) > 3 and s + 1 in cuts or len(w) > 2 and (w[0] in "بلف" and w not in _KEYS and (w[1:] in _KEYS or w[1:3] == "ال" and w[3:] in _KEYS))):
            out.append(("pre", s, s + 1, w[0]))
            s, w = s + 1, w[1:]
        if kind == "num":   # "12 bis" counts as 12
            w = _DIGITS.match(w).group()
        if kind == "zi":
            kind, small = "la", 3 if _KEYS.get(w.lower()) in ("road", "quarter") else 0
        elif kind != "la" or w.lower() in _KEYS:
            small = 0
        elif len(w) == 1:   # "share3 bourguiba w nheb": and I want
            small = 0
        elif small > 0 and w.lower() not in _SMALL and w.lower() not in _LATIN_STOP:
            w, small = w[:1].upper() + w[1:], small - 1
        out.append((kind, s, e, w))
    return out


def _is_word(token):
    """A word that can stand in the name of a street, a quarter or a town."""
    kind, _, _, w = token
    if kind == "ar":
        return len(w) > 1 and w not in _STOP and w not in _KEYS and w not in _INDOORS and not (w[0] == "و" and len(w) > 3 and w not in _AND_PLACES)
    low = w.lower()
    return kind == "la" and (w[0].isupper() or low in _SMALL or low[:3] in ("al-", "el-") or low[:2] in ("l'", "d'", "l’", "d’")) and low not in _KEYS and low not in _TITLES and low not in _LATIN_STOP and low not in _BEFORE


def _name(tokens, i, most, first=False):
    """The end of the name that begins at tokens[i]: at most `most` words, small ones ("de la") not counted. first: the first one
    can be a word such as "corniche" ("شارع الكورنيش")."""
    last, words, end = i, 0, i + most + 4
    script = tokens[i][0] if i < len(tokens) else ""   # a name is written in one alphabet
    while i < len(tokens) and i < end and words < most and tokens[i][0] == script and (_is_word(tokens[i]) or (words == 0 and first and tokens[i][0] in ("ar", "la") and tokens[i][3] not in _STOP and (
            tokens[i][0] == "ar" or tokens[i][3][0].isupper()))):
        w = tokens[i][3]
        i += 1
        if tokens[i - 1][0] == "ar" or w.lower() not in _SMALL:
            last, words = i, words + 1
    return last


def _number(tokens, i, house=True):
    """The end of "5", "n° 5", "رقم 5" at tokens[i], and of a house "B" or "الثاني", or i."""
    j = i + 1 if i < len(tokens) and tokens[i][0] == "no" else i
    if j > i and j < len(tokens) and tokens[j][3] == ":":
        j += 1
    if j < len(tokens):
        kind, _, _, w = tokens[j]
        if kind == "num" and len(w) <= 6 or house and kind in ("ar", "la") and len(w) == 1 and (w.isupper() or kind == "ar" and w != "و"):
            return j + 2 if kind != "num" and j + 1 < len(tokens) and tokens[j + 1][0] == "num" and len(tokens[j + 1][3]) < 4 else j + 1
        if house and kind == "ar" and (w in _ORDINALS or w[:2] == "ال" and w[2:] in _ORDINALS):
            return j + 1
    return i


def _key(tokens, i):
    """What the word at tokens[i] opens. "الطابق" too, but not "الطريق": with its article a road is any road, but for the label of a form."""
    if i >= len(tokens):
        return None
    w = tokens[i][3].lower()
    if w[:2] == "ال" and w not in _KEYS:
        return _KEYS.get(w[2:]) if _KEYS.get(w[2:]) != "road" or i + 1 < len(tokens) and tokens[i + 1][3] == ":" else None
    return _KEYS.get(w)


def _part(tokens, i):
    """The part of an address that begins at tokens[i]: (kind, end), or None. n: a street with its number, r: a street, H: a house or a flat with
    its number, h: a floor, a block or a number alone, b: a building with a name, q: a quarter, p: a PO box or a postcode, c: a postcode and
    its town, y: the same, or a year ("2036 La Soukra"), w: beside something."""
    kind, start, _, w = tokens[i]
    low, key, n = w.lower(), _key(tokens, i), len(tokens)
    if kind in ("po", "zip"):
        j = i + 1
        while j < n and tokens[j][3] in (":", "."):
            j += 1
        j = _number(tokens, j)
        return ("p", j) if tokens[j - 1][0] == "num" and (j == n or tokens[j][3] != "/") else None
    if kind == "no":
        end = _number(tokens, i, False)
        return ("h", end) if end > i else None
    if kind == "num":
        return _after_a_number(tokens, i)
    if kind == "nth" and _key(tokens, i + 1) in ("house", "home") or low in _NTH and i + 1 < n and tokens[i + 1][3].lower() in ("floor", "étage"):
        return "h", i + 2
    if low in _SHORT and i + 1 < n and tokens[i + 1][0] == "num" and tokens[i + 1][1] - start <= 2:
        return "h", i + 2
    part = None
    if key in ("home", "house", "named", "road", "suffix") and i + 1 < n and low not in ("drive", "highway", "hwy", "alley"):
        part = _house(tokens, i, key) or (_street(tokens, i, key) if key in ("road", "named") or low in ("فيلا", "villa") else None)
    elif key == "quarter":
        part = _quarter(tokens, i)
    elif key == "near" or low in ("next", "près", "pres") and i + 2 < n and tokens[i + 1][3] in ("to", "de", "du", "des"):
        return _beside(tokens, i)
    elif low == "à" and i + 3 < n and tokens[i + 1][3] == "côté" and tokens[i + 2][3] in ("de", "du", "des"):
        return _beside(tokens, i + 1)
    if part is None and kind == "la" and w[0].isupper():   # "Palestine Street"
        j = _name(tokens, i, 3)
        after = _key(tokens, j) if j > i else None
        if after == "suffix":
            end = _number(tokens, j + 1, False) if tokens[j][3].lower() not in ("way", "drive") else j + 1
            return ("n", end) if end > j + 1 and tokens[end - 1][3][:2] not in ("19", "20") else ("r", j + 1)
        if after in ("named", "quarter"):
            return ("b" if after == "named" else "q"), j + 1
    return part


def _after_a_number(tokens, i):
    """"12 rue X", "118, Bd X", "15 ش X", "18 lotissement X", "25 Tahrir Street", "8000 Nabeul"."""
    w, n = tokens[i][3], len(tokens)
    j = i + 2 if i + 1 < n and tokens[i + 1][3] in (",", "،") else i + 1
    if _key(tokens, j) == "road":
        road = _part(tokens, j)
        if road is not None and road[0] != "h":
            return "n", road[1]
    if j < n and (tokens[j][3] == "ش" or tokens[j][3] == "r" and j + 1 < n and tokens[j + 1][3] == "." or tokens[j][0] == "la" and (_key(tokens, j) == "quarter" or tokens[j][3].lower() in _NUMBERED)):
        first = j + 2 if j + 1 < n and tokens[j + 1][3] == "." else j + 1
        end = _name(tokens, first, 3)
        if end > first:
            return "n", end
    j = _name(tokens, i + 1, 4)
    if j == i + 1:
        return None
    if j < n and tokens[j][0] == "la" and _key(tokens, j) in ("suffix", "road", "quarter") and tokens[j][3].lower() not in ("route", "place", "passage", "cours", "square") and not (
            len(w) == 4 and w[:2] in ("19", "20") and tokens[j][3].lower() in ("drive", "way", "village", "area", "district")):   # "2024 Honda Civic Drive"
        return "n", j + 1
    alone = tokens[i + 1][0] == "la" or i == 0 or tokens[i - 1][0] != "ar" or len(tokens[i - 1][3]) == 1   # "عام 1814 دفنت": a sentence
    if 4 <= len(w) <= 5 and len(tokens[j - 1][3]) > 2 and alone:
        return ("y" if len(w) == 4 and w[:2] in ("19", "20") else "c"), _name(tokens, i + 1, 3)
    return None


def _house(tokens, i, key):
    """"شقة رقم 34", "Bloc B", "الطابق الثاني", "rue 14"."""
    w, j, street = tokens[i][3], i + 2 if tokens[i + 1][3] in (".", ":") else i + 1, key in ("road", "suffix")
    if w.lower() in ("place", "cours", "passage") or w == "way":   # "this place 11/10"
        return None
    if key == "home" and j < len(tokens) and tokens[j][3] in ("T", "F", "S"):   # "Appartement T3": its size
        return None
    end = _number(tokens, j, not street)
    if end == j or key == "road" and tokens[end - 1][0] == "num" and end < len(tokens) and _is_word(tokens[end]):   # "شارع 26 يوليو"
        return None
    return ("n" if street and (len(w) > 3 or w.lower() == "rue") and w.lower() not in _NO_STREET else "H" if key == "home" and w != "البيت" else "h"), end   # "BD 7428" can be a plate, "quai 7" is in a station


def _street(tokens, i, key):
    """A street or a building and its name, with the number behind it: "شارع البيئة عدد 100"."""
    n, j = len(tokens), i + 2 if tokens[i + 1][3] in (".", ":") else i + 1
    first = j
    if j < n and tokens[j][0] == "num":
        j += 1
    end = _name(tokens, j, 2 if key != "road" else 3 if tokens[i][0] == "ar" else 4, key == "road")
    if end == j or len(tokens[end - 1][3]) < 2 or key != "road" and _key(tokens, j) is not None:   # "بناء المنزل": building a house
        return None
    if key != "road":
        return "b", end
    if tokens[i][3].lower() == "place" and tokens[first][3].lower() not in ("de", "du", "des", "d") and (i == 0 or tokens[i - 1][0] != "num"):   # "the only place I know"
        return None
    k = _name(tokens, j, 5, True)
    if k < n and tokens[k][0] == "num" and 4 <= len(tokens[k][3]) <= 6 and (len(tokens[k][3]) > 4 or tokens[k][3][:2] not in ("19", "20")):   # "نهج أول نوفمبر عين البنيان 16000"
        return "n", k if k + 1 < n and _is_word(tokens[k + 1]) else k + 1
    k = end + 1 if end < n and tokens[end][3] in (",", "،") else end
    if k < n and tokens[k][0] == "no" and _number(tokens, k) > k:
        return "n", _number(tokens, k)
    return "r", end


def _quarter(tokens, i):
    """"حي النصر 2", "Cité 500 logements"."""
    low, n = tokens[i][3].lower(), len(tokens)
    if i + 1 < n and tokens[i + 1][0] == "num" and (tokens[i][0] == "ar" and low not in ("مدينة", "بلدة", "قرية") or low in ("cité", "cite", "quartier")):
        return "q", i + 3 if i + 2 < n and tokens[i + 2][3].lower() in ("logements", "logts", "log", "مسكن", "مسكنا", "سكن") else i + 2
    if low in ("area", "suburb", "dist", "neighborhood", "neighbourhood"):
        return None
    end = _name(tokens, i + 1, 2)
    if end == i + 1:
        return None
    return "q", end + 1 if end < n and tokens[end][0] == "num" and len(tokens[end][3]) < 3 else end


def _beside(tokens, i):
    """"بالقرب من سوق الخضار", "next to the petrol station"."""
    j, n = i + 1, len(tokens)
    while j < n and j < i + 3 and tokens[j][3].lower() in ("من", "to", "de", "du", "the", "des", "la", "le"):
        j += 1
    end = j
    while end < n and end < j + 3 and (_is_word(tokens[end]) or tokens[end][0] == "la" and tokens[end][3].lower() not in _LATIN_STOP or _KEYS.get(tokens[end][3]) is not None):
        end += 1
    return ("w", end) if end > j else None


def _before(tokens, i):
    """The names of quarters and towns that stand before an address, set apart by commas or dashes: where they begin, and how many."""
    begin, groups = i, 0
    while groups < 3:
        last = begin
        while last > 0 and tokens[last - 1][0] == "sep" and begin - last < 2:
            last -= 1
        j = last
        while j > 0 and last - j < 5 and _is_word(tokens[j - 1]):
            j -= 1
        while j < last and tokens[j][3].lower() in _SMALL and not tokens[j][3][0].isupper():   # "à la Cité Ennasr"
            j += 1
        if j == last or tokens[i][0] == "num" and (last == begin or tokens[last - 1][0] == "la"):   # "Karim, 12 rue X"
            break
        closed = j == 0 or tokens[j - 1][0] in ("sep", "end")
        if last - j > 4 or not closed and tokens[j - 1][3].lower() not in _BEFORE:
            if last < begin and tokens[last - 1][0] == "ar":   # "اكتب له حولي، قطعة 1"
                two = last - j > 1 and tokens[last - 1][3][:2] == "ال" and tokens[last - 2][3][:2] != "ال"
                begin, groups = last - 2 if two else last - 1, groups + 1
            break
        begin, groups = j, groups + 1
        if not closed or j == 0 or tokens[j - 1][0] != "sep":
            break
    return begin, groups


def _behind(tokens, i):
    """The names of quarters and towns after an address: where they end, and how many. Without a comma only right behind a number."""
    end, groups, n = i, 0, len(tokens)
    while groups < 3:
        first = end + 1 if end + 1 < n and tokens[end][3] == "." and tokens[end + 1][0] == "sep" else end   # "5 Al Quds St., Ramallah"
        while first < n and tokens[first][0] == "sep" and first - end < 3:
            first += 1
        if first == end and end < n and tokens[end][3] == "\n":   # "Unit 11", and on the next line "Riyadh 12214"
            j = _name(tokens, end + 1, 3)
            if j > end + 1 and j < n and tokens[j][0] == "num" and (len(tokens[j][3]) == 5 or len(tokens[j][3]) == 4 and tokens[j][3][:2] not in ("19", "20")):
                first = end + 1
        j = first
        while j < n and j - first < 5 and (_is_word(tokens[j]) or j > first and tokens[j][0] == "num" and (3 <= len(tokens[j][3]) <= 6 or j + 1 == n or tokens[j + 1][0] in ("sep", "end"))):
            j += 1
        if j > first and j + 1 < n and tokens[j - 1][0] == "num" and len(tokens[j - 1][3]) == 5 and tokens[j][3] == "-" and tokens[j + 1][0] == "num" and len(tokens[j + 1][3]) == 4:
            j += 2   # "Riyadh 12836-7421"
        words = j - first
        names = sum(t[0] != "num" for t in tokens[first:j])
        if first == end and end + 1 < n and tokens[end][3].lower() in ("في", "ب", "à", "in"):   # "12 نهج قرطاج في صفاقس", "9 Palm Street in Amman"
            part = _part(tokens, end + 1)
            j = part[1] if part is not None and part[0] in "rqbc" else _town(tokens, end + 1)
            if j == end + 1:
                break
            end, groups = j, groups + 1
            continue
        if words == 0 or first == end and (tokens[end - 1][0] != "num" or names > 2 or names == 2 and words == 2 and j < n and tokens[j][0] not in ("sep", "end")):
            break
        end, groups = first + 2 if words > 4 else j, groups + 1
        if words > 4 or j == n or tokens[j][0] != "sep":
            break
    return end, groups


def _is_address(kinds, names, first):
    """Whether parts of these kinds, with so many quarters and towns around them, are an address, and no street in the news or room in a building."""
    count = len(re.sub("[wy]", "", kinds))
    if count > 1 and re.fullmatch(r"[wyr]+|[wyq]+|[wyb]+|[wyp]+|[wyc]+", kinds):   # "قرية ... ، قرية ...": a list of places
        count = 1
    if "n" in kinds or (count > 2 and (names > 0 or re.search("[^wyh]", kinds))) or (count > 1 and (names > 1 or re.search("[rqpcbH]", kinds))):
        return True
    return names > 0 and ("H" in kinds or "p" in kinds or ("w" in kinds and re.search("[rqb]", kinds) is not None) or (
        "r" in kinds and names > 1 and first not in ("نهج", "طريق", "درب", "ميدان", "ممر")))   # these also mean a method, a way, a field


def find_addresses(text: str) -> list[tuple[int, int]]:
    """Where the addresses stand, and the towns after words such as "I live in"."""
    if _HINT.search(text) is None:
        return []
    links = [m.span("v") for rx in _LINKS for m in rx.finditer(text)]
    after = [(m.end(), 4 if m.group("low") is not None else 3 if m.group("s1") is not None or m.group("s2") is not None else 2 if m.group("t1") is not None or m.group("t2") is not None else 1)
             for m in _AFTER.finditer(text)]
    tokens = _tokens(text, {e for e, _ in after})
    at, cues = [-1] * (len(text) + 1), [0] * (len(tokens) + 1)
    for n, t in enumerate(tokens):
        at[t[1]] = n
    for e, sure in after:   # the first token after "saken fi" (4), "I live in" (3), "address:" (2) or "located at" (1)
        while e < len(text) and text[e] in " :=\"«'":
            e += 1
        if at[e] >= 0:
            cues[at[e]] = sure
    parts, i = [], 0
    while i < len(tokens):
        part = _part(tokens, i)
        if part is None:
            i += 1
        else:
            parts.append((part[0], i, part[1]))
            i = part[1]
    spans, used, k, inside = [], 0, 0, [False] * len(tokens)
    while k < len(parts):
        first, last, kinds = k, k, parts[k][0]
        while last + 1 < len(parts) and _joined(tokens, parts[last][2], parts[last + 1][1]):
            last += 1
            kinds += parts[last][0]
        a, before = _before(tokens, parts[first][1])
        c = parts[first][1]
        while c > 0 and not cues[c] and c > parts[first][1] - 5 and tokens[c - 1][0] in ("la", "ar", "sep", "num"):
            c -= 1
        cue = cues[c]
        if cue:   # "address: hawalli blk 8 st 184"
            a = c
            while a < parts[first][1] and tokens[a][3] in ("la", "le", "les"):   # "livrer à la Cité Ennasr"
                a += 1
        b, behind = _behind(tokens, parts[last][2])
        a = a if a > used else used   # the words before can belong to the address before
        if b > a and (cue > 1 or cue == 1 and re.search("[nrhHbpc]", kinds) or _is_address(kinds, before + behind, tokens[parts[first][1]][3])):
            while b > a and tokens[b - 1][0] in ("sep", "end"):
                b -= 1
            spans.append((tokens[a][1], tokens[b - 1][2]))
            used = b
            for i in range(a, b):
                inside[i] = True
        k = last + 1
    for i in range(len(tokens)):   # "I live in Sitra"
        if cues[i] > 2 and not inside[i]:
            b = _town(tokens, i)
            if cues[i] == 4 and tokens[i][0] == "la" and tokens[i][3].islower():   # "saken fi sousse", "nesken fi hay ennour"
                b = i + 2 if i + 1 < len(tokens) and _key(tokens, i) == "quarter" else i + 1 if len(tokens[i][3]) > 3 else i
            if b > i and not any(t[3][-2:] in ("'s", "’s") for t in tokens[i:b]) and tokens[i][3] not in _NOT_A_PLACE and tokens[i][3].lower() not in _NOT_A_TOWN and (tokens[i][0] == "ar" or cues[i] == 4 or any(t[3][0].isupper() for t in tokens[i:b])):
                spans.append((tokens[i][1], tokens[b - 1][2]))
    linked = [False] * len(text)
    for s, e in links:
        for i in range(s, e):
            linked[i] = True
    out = links
    for s, e in spans:   # "National address: RHMA3184, 3184 Al Amir Street": what stands beside the link or the code
        while s < e:
            i = s
            while i < e and not linked[i]:
                i += 1
            if i > s:
                out.append((s, i))
            s = i + 1
    return sorted(out)


def _town(tokens, i):
    """The end of the name of a town: up to three words when a comma or the end of the line closes it, else what belongs to the first word."""
    b = _name(tokens, i, 3)
    if b <= i + 1 or tokens[i][0] == "la" or b == len(tokens) or tokens[b][0] in ("sep", "end"):
        return b
    w, following = tokens[i][3], tokens[i + 1][3]
    return i + 2 if w in _HEADS or following[:2] == "ال" and (w[:2] == "ال" or len(w) < 5) else i + 1


def _joined(tokens, a, b):
    """Two parts of one address: nothing between them but commas, a line end, or the name of a quarter between two commas."""
    words = lines = 0
    for t in tokens[a:b]:
        if t[0] == "sep":
            words = 0
        elif t[3] == "\n":
            lines += 1
        elif t[3] == ".":
            continue
        elif _is_word(t):
            words += 1
        elif not (t[0] == "num" and words):
            return False
        if words > 4 or lines > 1:
            return False
    return b - a <= 12 and (words == 0 or lines == 0 or tokens[b][0] == "num" and len(tokens[b][3]) > 3)   # the postcode and the town on their own line


_HEADS = set("أم ام أبو ابو أبي بني بن بنت سيدي سيد عين خان دير رأس راس وادي واد سوق دار باب حمام منزل قصر برج حي مدينة بلدة ولاية محافظة تل جبل بئر بير كفر شرم مرسى ميت دوار آيت أولاد اولاد حارة ضاحية جزيرة".split())
_BEFORE = {"بـ", "لـ", "ب", "ل", "ف", "في", "إلى", "الى", "على", "à", "at", "in", "au", "to", "chez"}
# Only a text with one of these is read token by token: a prompt without an address costs one search. tests/test_addresses.py checks that
# nothing above can match without one.
_HINT = re.compile("|".join((
    rf"(?<![{_ARABIC}])و?[بلف]?(?:ال)?(?:{'|'.join(w for w in _KEYS if w[0] >= 'ء')}|إقليم|إمارة|ش)(?![{_ARABIC}])", rf"(?<!\w)(?:{'|'.join(w for w in _KEYS if w[0] < 'ء')})(?!\w)",
    rf"(?<![{_ARABIC}])[{''.join(sorted(_SHORT))}] ?\d", r"سكن|ساكن|قطن|قيم|قاطن|[أا]عيش|عايش|انتقل|مولود|[أا]هل|عائلت|[أا]صل|توصيل|بيت|منزل|شقت|دار|[إا]قام|ميلاد|ولاد|ازدياد|مسقط|ولد|صادر|عنوان|كائن|لوكيشن|واقع|موجود|[يت]قع|بعث|رسل|نحن|حنا|[أا]نا |ص ?[.\-]? ?ب|بريد",
    r"habit|demeur|domicil|r[ée]sid|vi(?:s|t|vent) |vivons|m[ée]nag|parents|fam|m[èe]re|fr[èe]re|p[èe]re|s[œo]e?ur|n[ée]e? |naissance|originaire|livr|liv(?:e|ing)|moved|(?:i['’]?m|am|we['’]re|are) in|house|flat|apartment|home|mother|father|sister|brother|"
    r"born|birth|adresse|address|tenant|3e?nwan|sise? |situ|located|office|shop|send|ship|envoye|post|bo[iî]te|zip|d[ée]l[ée]gation|\d ?,? ?r\. |b ?\. ?p|p ?\. ?o|p ?o ?box|(?<!\w)(?:bp|po) ?\d|sak[ein]|n[eo]sk|3[ai]|bayt|ville|city|town|commune|///|\w\+[2-9a-z]{2}|floor|[ée]tage|https?://|موقع|my |ma (?:position|maison)|chez moi")), re.I)
