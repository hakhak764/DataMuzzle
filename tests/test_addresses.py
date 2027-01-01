"""Addresses and the places where people live (gateway/rules/addresses.py). All of them are invented; the shapes are in docs/26."""
import random
import time

import pytest

from gateway.pii import detect, redact
from gateway.rules import addresses
from gateway.rules.addresses import find_addresses
from gateway.rules.tables import table_spans
from integrations import agent_core
from integrations.mcp_server import worker

from .test_documents import _made_from


@pytest.mark.parametrize("text, address", [
    # French
    ("J'habite au 12 rue Ibn Khaldoun, 8000 Nabeul, vous pouvez passer.", "12 rue Ibn Khaldoun, 8000 Nabeul"),
    ("Mme Salma Trabelsi demeurant 5 bis avenue Farhat Hached, Sousse 4000", "5 bis avenue Farhat Hached, Sousse 4000"),
    ("Le siège est situé au 23, rue de Marseille, 1000 Tunis", "23, rue de Marseille, 1000 Tunis"),
    ("Adresse : Cité El Khadra, Bloc 4, Appt 12, Tunis", "Cité El Khadra, Bloc 4, Appt 12, Tunis"),
    ("livrer à : Résidence Les Pins, apt 14, Gammarth", "Résidence Les Pins, apt 14, Gammarth"),
    ("M. Karim, 18 lotissement El Amal, Hammam Sousse", "18 lotissement El Amal, Hammam Sousse"),
    ("Hay Riad, secteur 10, villa 25, Rabat", "Hay Riad, secteur 10, villa 25, Rabat"),
    ("Cité 500 logements, Bt 12 N° 5, Bab Ezzouar, Alger", "Cité 500 logements, Bt 12 N° 5, Bab Ezzouar, Alger"),
    ("BP 154, Moroni, Comores", "BP 154, Moroni, Comores"),
    ("Quartier 2, rue 14, maison 7, Djibouti", "Quartier 2, rue 14, maison 7, Djibouti"),
    ("Ilot K, Lot 123, Tevragh Zeina, Nouakchott", "Ilot K, Lot 123, Tevragh Zeina, Nouakchott"),
    ("le bien se situe 119 bis allée des Tilleuls 31000 Toulouse et appartient à Mme X", "119 bis allée des Tilleuls 31000 Toulouse"),
    ("Rendez-vous à 9 h, 8 place Pasteur, Sfax", "8 place Pasteur, Sfax"),
    ("Merci de me livrer à la Cité Ennasr 2, immeuble Yasmine, 3ème étage, porte 12", "Cité Ennasr 2, immeuble Yasmine, 3ème étage, porte 12"),
    # English
    ("Flat 12, Building 1056, Road 3621, Block 436, Seef", "Flat 12, Building 1056, Road 3621, Block 436, Seef"),
    ("Villa 24, Street 850, Zone 55, Doha", "Villa 24, Street 850, Zone 55, Doha"),
    ("House 17, Way 3021, Al Khuwair, Muscat", "House 17, Way 3021, Al Khuwair, Muscat"),
    ("Apartment 304, Al Noor Tower, Al Majaz 2, Sharjah", "Apartment 304, Al Noor Tower, Al Majaz 2, Sharjah"),
    ("2929 Rayhanah Bint Zaid, 8118 Al Arid District, Riyadh 13337", "2929 Rayhanah Bint Zaid, 8118 Al Arid District, Riyadh 13337"),
    ("4th floor, Haffar Bldg, Rachid Karame Street, Tripoli", "4th floor, Haffar Bldg, Rachid Karame Street, Tripoli"),
    ("Mahalla 712, Zuqaq 14, House 9, Baghdad", "Mahalla 712, Zuqaq 14, House 9, Baghdad"),
    ("The tenant at Palestine Street, near the grand mosque, Hay Al Zuhoor, Mosul has not paid since March.", "Palestine Street, near the grand mosque, Hay Al Zuhoor, Mosul"),
    ("Come to 5 Al Quds St., Ramallah at 7pm", "5 Al Quds St., Ramallah"),
    ("Our tenant moved to 9 Palm Street in Amman, last week", "9 Palm Street in Amman"),
    ("P.O. Box 1123, PC 111, Seeb", "P.O. Box 1123, PC 111, Seeb"),
    ("el 3enwan: salmiya blk 8 st 14 ln 2 h 32, call me", "salmiya blk 8 st 14 ln 2 h 32"),
    # Arabic
    ("العنوان: شارع الحبيب بورقيبة عدد 15، الحمامات 8050", "شارع الحبيب بورقيبة عدد 15، الحمامات 8050"),
    ("السيد خالد القاطن بنهج مرسيليا، رقم 12، تونس", "نهج مرسيليا، رقم 12، تونس"),
    ("حي السلام، زنقة 14، رقم 23، الدار البيضاء", "حي السلام، زنقة 14، رقم 23، الدار البيضاء"),
    ("حي 720 مسكن، عمارة 14، رقم 3، باتنة", "حي 720 مسكن، عمارة 14، رقم 3، باتنة"),
    ("الرياض، حي العليا، شارع التحلية، مبنى 2345، الرمز البريدي 12211", "الرياض، حي العليا، شارع التحلية، مبنى 2345، الرمز البريدي 12211"),
    ("منطقة السالمية قطعة ٥ شارع ١٢ منزل ٣٣", "منطقة السالمية قطعة ٥ شارع ١٢ منزل ٣٣"),
    ("بغداد، حي المنصور، محلة 605، زقاق 12، دار 8", "بغداد، حي المنصور، محلة 605، زقاق 12، دار 8"),
    ("اكتب له حولي، قطعه ١، شارع بيروت، عماره ٤١، دور ٥، شقه ٢٣", "حولي، قطعه ١، شارع بيروت، عماره ٤١، دور ٥، شقه ٢٣"),
    ("دمشق، المزة فيلات غربية، بناء 14، ط 3", "دمشق، المزة فيلات غربية، بناء 14، ط 3"),
    ("الخرطوم بحري، الصافية، مربع 4، منزل 211", "الخرطوم بحري، الصافية، مربع 4، منزل 211"),
    ("القاهرة، مدينة نصر، 15 ش عباس العقاد، الدور 3 شقة 7", "القاهرة، مدينة نصر، 15 ش عباس العقاد، الدور 3 شقة 7"),
    ("رام الله، الماصيون، عمارة الزيتونة، الطابق الرابع", "رام الله، الماصيون، عمارة الزيتونة، الطابق الرابع"),
    ("الشقة موجودة في 86 نهج أول نوفمبر عين البنيان 16000 وعداد الكهرباء باسمي", "86 نهج أول نوفمبر عين البنيان 16000"),
    ("عينكاوا، م٤٣٦، ز٤٠، د٣١، أربيل ٤٤٠٥٨", "عينكاوا، م٤٣٦، ز٤٠، د٣١، أربيل ٤٤٠٥٨"),
    ("ابعث الطرد إلى 8 شارع قرطاج بنابل", "8 شارع قرطاج بنابل"),
    ("شهادة إقامة بـ2036 سكرة، شارع الحبيب ثامر رقم 70، وكشف", "2036 سكرة، شارع الحبيب ثامر رقم 70"),
    ("الكائن في ص.ب 10320 عمان 11726 الأردن.", "ص.ب 10320 عمان 11726 الأردن"),
    # over two lines, as on an envelope
    ("Mme X\n15 AVENUE BOURGUIBA\n8170 BOU SALEM", "15 AVENUE BOURGUIBA\n8170 BOU SALEM"),
])
def test_addresses(text, address):
    assert address in [e.value for e in detect(text) if e.type == "LOC"]


@pytest.mark.parametrize("text, place", [
    ("I live in Sitra, about twenty minutes from the office.", "Sitra"), ("im in Barka rn can u pick me up", "Barka"), ("My parents live in Zarqa.", "Zarqa"), ("We moved to Port Said", "Port Said"),
    ("Je vis à Lyon depuis deux ans", "Lyon"), ("né le 12/04/1990 à Safi", "Safi"), ("Née à Sfax le 25/11/1985", "Sfax"), ("lieu de naissance : Kairouan", "Kairouan"), ("alors que ma mère habite Oujda.", "Oujda"),
    ("بيتي في المكلا والطريق طويل", "المكلا"), ("طريق العودة إلى بيتنا بالبريمي مقطوع", "البريمي"), ("مكان الميلاد: أم صلال محمد\nالحالة: أعزب", "أم صلال محمد"), ("محل الإقامة: بريدة", "بريدة"),
    ("أسكن في جوهر، متى يصل المندوب؟", "جوهر"), ("صاحب الطلب يقطن بالقصرين", "القصرين"), ("المولود في 1 يوليو 2012 بمدينة طنجة قد تابع", "مدينة طنجة"), ("ساكن في سوق الجمعة، تقدروا توصلوا", "سوق الجمعة"),
    ("جواز صادر من هرجيسا بتاريخ 9 يونيو 2026", "هرجيسا"),
    ("https://maps.example/search?q=Al+Thakhira&zoom=15", "Al+Thakhira"), ("https://plan.example/route?dest=R%C3%A9sidence+Essalem%2C+Appt+43", "R%C3%A9sidence+Essalem%2C+Appt+43"),
    ("https://www.google.com/maps/place/12+Rue+Ibn+Khaldoun,+Nabeul/@36.45,10.73,17z", "12+Rue+Ibn+Khaldoun,+Nabeul/@36.45,10.73,17z"), ("https://maps.app.goo.gl/AbCdEf123", "AbCdEf123"),
    ("موقعي 36.45131, 10.73572", "36.45131, 10.73572"),
    # the fields of a form
    ("Nom : Ali Ben Salah / Ville : Kélibia / Quartier : El Bassatine", "Kélibia"), ("City: Al Khobar", "Al Khobar"), ("الولاية: سليانة / المعتمدية: مكثر", "مكثر"), ("الحي: النزهة", "النزهة"),
    ("Bloc : 4, Appt : 12", "Bloc : 4, Appt : 12"), ("ولاية نابل، معتمدية قليبية، نهج 12", "ولاية نابل، معتمدية قليبية، نهج 12"),
    ("saken fi sousse, 3ayet li", "sousse"), ("nesken fi hay ennour", "hay ennour"), ("n3ich f tetouan", "tetouan"),
    ("https://shop.example/checkout?name=x&address=12+rue+X%2C+Sousse&pay=1", "12+rue+X%2C+Sousse"), ("https://www.openstreetmap.org/#map=17/36.45612/10.73511", "36.45612/10.73511"),
    ("///maison.jardin.soleil", "maison.jardin.soleil"), ("RDV 8F9W+2C Nabeul", "8F9W+2C"), ("العنوان الوطني: RAGI2929", "RAGI2929"),
])
def test_places_where_someone_lives(text, place):
    assert any(place in e.value and (e.type == "LOC" or e.value == place) for e in detect(text))   # a town that is a first name too ("Safi") keeps the tag of a name


@pytest.mark.parametrize("text", [
    "Le bureau 12 est au 2ème étage.", "Réunion salle 4, bâtiment B", "Bloc 3 : paiement et livraison", "Unit 5 covers grammar and unit 6 covers reading", "Flight boards at gate B12", "They are the only place I know",
    "We drove 10 miles", "I give this place 11/10", "Tour 3 : Nadal mène 6-4", "adresse e-mail obligatoire", "IP address 10.0.0.1", "L'Empire romain, 49 av. J.-C.", "Look at him in Bush's unit", "Enron's Way 2000",
    "Certificat délivré à l'intéressé pour servir", "BP 120/80 ce matin", "Address the issue later", "I live in a small flat",
    "يقع المقر في الطابق الثاني", "الدور الأول من البطولة ينتهي غدا", "الباب 5 من القانون، الفصل 12", "الوحدة 3، الدرس 2، صفحة 14", "العنوان: تقرير المبيعات السنوي", "بيت الشعر الثاني جميل", "دور 8 في كأس العالم",
    "نسكن في بيت كبير", "نعيش في القرن الحادي والعشرين", "هذا حساب والدي في البنك", "كان ثورانه الأكبر عام 1814 حين دفنت الحمم بلدة", "الإحداثيات 23.3197، 22.7200 تشير إلى موقع أثري", "كتاب نهج البلاغة، الفقه، الكلام",
    "قرية عائمة، قرية جبلية", "Le train part à 14h32 quai 7", "Rayon 5, allée 3, à côté des biscuits", "Lot 4 : plomberie, lot 5 : électricité", "Gate 5, seat 12A, flight TU 712", "Wall Street a fini en hausse",
    "I'm in Excel, column B", "We are in January", "I moved to Python 3.12 last week", "He lives in fear", "the button is located in the Settings menu", "Livrez à Karim demain", "La réunion est située en salle B",
    "د 5، م 3، ط 2", "ق1، ق2، ق3 من السنة", "توصيل إلى جميع المدن", "انتقلت إلى الصفحة التالية", "أصلي من طين", "يقع الخطأ في السطر 45", "نحن في شهر رمضان", "أرسل إلى المدير التقرير", "city: string", "ville: null", "C++ 11", "2222+22",
    "a/b///c.d.e", "السؤال رقم 3، الصفحة رقم 12، السطر رقم 4",
])
def test_ordinary_text(text):
    assert find_addresses(text) == []


@pytest.mark.parametrize("text, masked", [
    ("73, boulevard Zerktouni, 30000 Fès, et Mme Samia Mernissi, de nationalité", "[LOC_1], et [PER_1], de nationalité"),   # the person beside it keeps a tag of their own
    ("محمد العياري، حي النصر، شارع 5، عمارة 3", "[PER_1]، [LOC_1]"), ("التسليم: سارة المنصوري - حي الورود - شارع 9 - شقة 2", "التسليم: [PER_1] - [LOC_1]"),
    ("حي النصر، شارع 5، عمارة 3، تونس، محمد العياري", "[LOC_1]، [PER_1]"), ("الرياض، حي العليا، شارع التحلية، مبنى 2345", "[LOC_1]"), ("في هذا البيت يسكن بلال العياري", "في هذا البيت يسكن [PER_1]"),
    ("| محمد العياري | شارع الجامعة 12، سوسة |", "| [PER_1] | [LOC_1] |"),
    ("15 rue Habib Thameur, Tunis, tél 98 123 456", "[LOC_1], tél [PHONE_1]"),
    ("هاتف 0551 234 567 شارع الجامعة، مبنى 3", "هاتف [PHONE_1] [LOC_1]"), ("GSM 98 123 456, Residence Yasmine", "GSM [PHONE_1], [LOC_1]"),   # what a phone took is no house number
    ("التوصيل إلى سارة المنصوري حي الورود شارع 9", "التوصيل إلى [PER_1] [LOC_1]"),
    ("12 rue Ali, Tunis\nMme Rim Trabelsi, 14 rue Omar, Sousse", "[LOC_1]\n[PER_1], [LOC_2]"),
    ("National Address: RAGI2929, 2929 Palm Street, Riyadh 12836-7421.", "National Address: [LOC_1], [LOC_2]."), ("https://maps.app.goo.gl/AbCdEf1 12 rue Ali, Tunis", "https://[LOC_1] [LOC_2]"),
    ("Adresse complète : Imm. Al Waha, 8ème étage, rue Habib Thameur, Ennasr - tél : 25 18 18 16", "Adresse complète : [LOC_1] - tél : [PHONE_1]"),
])
def test_beside_other_things(text, masked):
    assert redact(text)[0] == masked


@pytest.mark.parametrize("text, address", [
    ("المنطقة: السالمية\nالقطعة: 4\nالشارع: 112\nالمنزل: 36", "القطعة: 4\nالشارع: 112\nالمنزل: 36"),   # the fields of a form
    ("حي النصر عمارة ب 7، سطيف", "حي النصر عمارة ب 7، سطيف"), ("يقطن بحي 500 مسكن عمارة 12 رقم 4 باتنة", "حي 500 مسكن عمارة 12 رقم 4 باتنة"),
    ("شقة 702 ش الجمهورية المنصورة", "شقة 702 ش الجمهورية المنصورة"), ("شارع الورد بناية رزق الطابق الخامس", "شارع الورد بناية رزق الطابق الخامس"),
    ("7 rue Basse, Moroni, à côté de la mosquée", "7 rue Basse, Moroni, à côté de la mosquée"), ("Adresse du salarié : Lieu-dit Les Pins, 40210 Escource", "Lieu-dit Les Pins, 40210 Escource"),
    ("Rue Ali, third floor, Tunis", "Rue Ali, third floor, Tunis"), ("شارع الربيع، النجمة، الريان", "شارع الربيع، النجمة، الريان"), ("شارع 5، حي وهران، وجدة", "شارع 5، حي وهران، وجدة"),
    ("23 share3 el haram, 3omara 5, sha2a 11", "23 share3 el haram, 3omara 5, sha2a 11"), ("ana saken b hawally block 7 share3 tunis bnaya 12", "hawally block 7 share3 tunis bnaya 12"),   # Arabic in Latin letters
    ("العنوان: شقة 12 مكرر، نواكشوط", "شقة 12 مكرر، نواكشوط"), ("Appt 215 bis, Hydra", "Appt 215 bis, Hydra"), ("42 r. de la Paix 93100 Montreuil", "42 r. de la Paix 93100 Montreuil"),
    ("Résidence Les Pins, Appt. 6, Agdal\n10090 Rabat\nTél", "Résidence Les Pins, Appt. 6, Agdal\n10090 Rabat"), ("Palm Tower, Unit 11\nRiyadh 12214-6677", "Palm Tower, Unit 11\nRiyadh 12214-6677"),   # the postcode on its own line
    ("quartier Les Palmes, derrière la pharmacie, Moroni", "quartier Les Palmes, derrière la pharmacie, Moroni"), ("بناء الياسمين - طابق أرضي", "بناء الياسمين - طابق أرضي"), ("Rim lives in Taleh district", "Taleh district"),
    ("Delegation: El Mourouj", "El Mourouj"), ("عايش حاليا في شبرا الخيمة", "شبرا الخيمة"), ("Mon père vit toujours à Saint-Aubin", "Saint-Aubin"),
])
def test_shapes_that_the_review_found(text, address):
    assert address in [text[a:b] for a, b in find_addresses(text)]


@pytest.mark.parametrize("text", ["I'm in Marketing", "We moved to Kubernetes", "2024 Honda Civic Drive", "Republic Street 2019 plan", "عايش في وهم كبير", "المنطقة: خطرة", "الفقرة ش 3", "بش نخلص 5000 دينار", "بش تجي غدوة، الطابق الثاني",
                                  "she lives at Nadia's", "Appartement T3 de 68 m²", "مكسور الوزن، راجع البيت 7", "إعادة بناء المنزل رقم 5", "we are in Safari", "share3 w nheb nerja3"])
def test_what_the_review_found_is_no_address(text):
    assert find_addresses(text) == []


@pytest.mark.parametrize("text, name", [("Ville : Karim Haddad", "Karim Haddad"), ("Salma, Hay Riad, Imm. Atlas, Rabat", "Salma"), ("Yousef Al Harbi Villa 7, Gargaresh Road, Tripoli", "Yousef Al Harbi")])
def test_where_places_stay_readable_the_names_do_not(text, name):
    """The coding tools leave places alone, so there an address must not take the name of a person with it."""
    assert any(name in e.value for e in agent_core.find(text, "dev") if e.type == "PER")
    assert any(name in text[a:b] for _, a, b in worker.find(text, "dev", []))


def test_an_address_behind_a_name_that_took_its_number(monkeypatch):
    monkeypatch.setattr("gateway.pii.llm_entities", lambda text: [("PER", 0, 16)])
    assert redact("Sami Ben Amor 12 rue Ibn Khaldoun, Cité Ennour, 8000 Nabeul", use_llm=True)[0] == "[PER_1] [LOC_1]"


@pytest.mark.parametrize("title, value", [("محل السكن", "تلاع العلي، عمان"), ("القرية أو الحي", "بوتلميت"), ("Home town", "Garowe"), ("Lieu de naissance", "Mahdia"), ("Commune de domicile", "Msaken"), ("Domicile", "Sahloul 3"), ("السكن", "تلاع العلي")])
def test_titles_of_a_table(title, value):
    text = f"Nom\t{title}\tDate\nA B\t{value}\t01/02/2027\nC D\t{value}\t03/02/2027"
    assert ("LOC", value) in [(k, text[a:b]) for k, a, b in table_spans(text, "full", [])]


def test_the_rest_of_an_address_in_its_own_columns():
    """"Ville" beside "Adresse" is where somebody lives. A table of cities is none."""
    rows = "Nom;Adresse;CP;Ville\nMorel;8 impasse du Moulin;35200;Rennes\nDuval;3 rue Basse;44000;Nantes"
    assert {"35200", "Rennes", "44000", "Nantes"} <= {rows[a:b] for k, a, b in table_spans(rows, "full", []) if k == "LOC"}
    assert table_spans("Ville;CP;Habitants\nRennes;35200;220000\nNantes;44000;320000", "full", []) == []


@pytest.mark.parametrize("table", [
    "الموظف;الأساسي;بدل السكن\nأ;5000;1500\nب;4000;1200", "الموظف;الأساسي;السكن;النقل\nأ;5000;1500;300\nب;4000;1200;300",   # housing allowance: an amount
    "الموظف;السكن;الراتب\nأ;500 دينار;900\nب;لا يوجد;800\nج;1500;700", "Stade;Domicile;Extérieur;Ville\nPalm;Lens;Nantes;Lens\nOasis;Brest;Metz;Brest",
    "العقار;نوع السكن\n1;مؤجر\n2;ملك", "Match;Domicile;Extérieur\n1;Lens;Nantes\n2;Brest;Metz", "Poste;Travail à domicile\nA;partiel\nB;total",
])
def test_titles_that_are_no_address(table):
    assert table_spans(table, "full", []) == []


def test_any_row_of_its_words_is_read_to_the_end():
    """A text can stop after any word: "the villa." must not end in an error. The places come in order and never overlap."""
    rnd, words = random.Random(3), [*addresses._KEYS, *addresses._SHORT, *". : , ، / - \n T F ب à r 7 12 2024 8000 12214 6677 3rd n° رقم bis مكرر".split(" "), "p.o. box", "ص.ب", "zip", "côté de", "next to", "Rim", "Al Noor", "النصر", "الطابق",
                                      "I live in", "أسكن في", "address:", "العنوان:", "Ville :", "saken fi", "located at", "share3", "https://maps.app.goo.gl/Ab", "RAGI2929", "Nadia's"]
    for _ in range(30000):
        text = rnd.choice((" ", " ", "")).join(rnd.choice(words) for _ in range(rnd.randint(1, 7)))
        found = find_addresses(text)
        assert all(0 <= a < b <= len(text) for a, b in found) and all(x[1] <= y[0] for x, y in zip(found, found[1:])), text


def test_the_first_look_never_hides_a_rule():
    """Without one of the words of _HINT a text is not read, so whatever a rule finds must hold one."""
    parser = pytest.importorskip("re._parser")
    rnd, found, skipped = random.Random(1), 0, set()
    for rx in (addresses._AFTER, addresses._TOKEN, *addresses._LINKS):
        tree = parser.parse(rx.pattern)
        for _ in range(12000):
            m = rx.search(f" {_made_from(tree, rnd)} ")
            if m and (rx is not addresses._TOKEN or m.group("po") or m.group("zip")):
                found += 1
                skipped |= set() if addresses._HINT.search(f" {m.group()} ") else {m.group()}
    assert found > 20000 and not skipped
    for word in addresses._KEYS:
        assert addresses._HINT.search(f"x {word} x") and (word[0] < "ء" or addresses._HINT.search(f"x بال{word} x")), word


def test_long_texts_take_no_time():
    """Twice the text, about twice the time. Each text passes the first look, so that the rules really read it."""
    for unit in ("شارع ", "rue A, ", "12 rue X, ", "8000 Nabeul ", "حي النصر 2، ", "العنوان ", "J'habite à Sfax. ", "12 rue Ali, Tunis.\n", "Mr Karim Haddad, 12 rue Ali, Tunis.\n", "https://maps.app.goo.gl/AbCdEf1 12 rue Ali, Tunis.\n",
                 "12 rue X Sidi" + " Sidi" * 9 + " ", "12 El rue "):
        times = []
        for size in (10000, 30000):
            text = "12 rue " + unit * (size // len(unit))
            assert addresses._HINT.search(text)
            start = time.perf_counter()
            detect(text)
            times.append(time.perf_counter() - start)
        assert times[1] < 6 * times[0] + 0.5, unit
    for text in ("12 rue X " + "Sidi " * 12000, "12 rue " + "la " * 20000, "https://" + "map" * 30000, "https://x/map?" + "&" * 100000, "rue " + "ص" + " " * 100000, "né à " + "a " * 50000, "12 rue " + "El " * 30000):
        start = time.perf_counter()
        find_addresses(text)
        assert time.perf_counter() - start < 3, text[:20]
