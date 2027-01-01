"""Identity cards, residence permits, passports, driving licences and plates next to their label. Every number here is invented."""
import random
import re
import time

import pytest

from gateway.pii import detect, redact
from gateway.rules.bank import A_BANK, BANK_DATA
from gateway.rules.documents import A_PAPER_OR_A_CAR, DOCUMENTS, PLATES
from gateway.rules.tables import table_spans


@pytest.mark.parametrize("text, kind, value", [
    # identity cards
    ("رقم هويتي 318495820 أريد معرفة حالة الطلب", "NATID", "318495820"),
    ("رقم هوية المواطن: ٨٦١٤٧٩٣٢٧", "NATID", "٨٦١٤٧٩٣٢٧"),
    ("رقم البطاقة القومية هو 17374397808 والاسم", "NATID", "17374397808"),
    ("الرقم السكاني: 970723654", "NATID", "970723654"),
    ("رقم سجل القيد هو 866 والاسم طوني", "NATID", "866"),
    ("الـ ID حقي 7007131 والحساب", "NATID", "7007131"),
    ("n° CNI FB334971, donne pouvoir", "NATID", "FB334971"),
    ("cin GB94067 delivree a Safi", "NATID", "GB94067"),
    ("voici ma NIN 109840601681992899 merci", "NATID", "109840601681992899"),
    ("Civil number: 7836974", "NATID", "7836974"),
    ("https://services.example.org/inquiry?nid=19575592086", "NATID", "19575592086"),
    # residence
    ("The residency no. is 48557/2023 and it runs out", "NATID", "48557/2023"),
    ("رقم بطاقة إقامتي WE36953 والاسم", "NATID", "WE36953"),
    ("M806697F هو رقم بطاقة الإقامة الخاص بالعامل", "NATID", "M806697F"),
    ("carte de séjour n° 7512345678 valable jusqu'au 12/03/2027", "NATID", "7512345678"),
    ("https://immigration.example/status?permit=101%2F2015%2F2798664", "NATID", "101%2F2015%2F2798664"),
    # driving licences
    ("السائق رشيد زروقي رخصته 676556841 من الفئة", "NATID", "676556841"),
    ("numéro de permis de conduire 49072/48, catégorie B", "NATID", "49072/48"),
    ("driving licence number shown at the desk was DL586457.", "NATID", "DL586457"),
    ("رقم إجازة السوق 5452917 وتنتهي", "NATID", "5452917"),
    # passports
    ("pasport no B05368272 exp 18/04/2027", "PASSPORT", "B05368272"),
    ("رقم الجواز مالي B6480120 احجزلي", "PASSPORT", "B6480120"),
    ("ج.س رقم ZS5792839 صادر من المنامة", "PASSPORT", "ZS5792839"),
    ("The visa was printed with LR1830714, which is the old document.", "NATID", "LR1830714"),
    ("Adnan Al-Halabi EGD953595", "PASSPORT", "EGD953595"),
    # plates
    ("رقم لوحة السيارة: 4704 CF 11", "PLATE", "4704 CF 11"),
    ("تحمل اللوحة ن ف ف 9854 بأخرى متوقفة", "PLATE", "ن ف ف 9854"),
    ("لوحتها 409 ب م. لم تقع إصابات", "PLATE", "409 ب م"),
    ("رقم لوحة السيارة: 9-2277-H", "PLATE", "9-2277-H"),
    ("ذات اللوحة 13820 118 26 تسد", "PLATE", "13820 118 26"),
    ("تحمل اللوحة 19 F 73144 بأخرى", "PLATE", "19 F 73144"),
    ("رقم التسجيل: 68771 | أ | 10", "PLATE", "68771 | أ | 10"),
    ("رقم لوحة السيارة: Dubai Z 95585", "PLATE", "Dubai Z 95585"),
    ("La voiture immatriculée 5742 DA 10 bloque l'entrée", "PLATE", "5742 DA 10"),
    ("سيارتي 20/72421 انسرقت", "PLATE", "20/72421"),
    ("https://traffic.example/fines?plate=78%2F54512", "PLATE", "78%2F54512"),
    ("Véhicule : BB-849-JC, 4 CV", "PLATE", "BB-849-JC"),
    ("Véhicule : PP 581 SK, 6 CV", "PLATE", "PP 581 SK"),
    ("استطعت أن أقرأ رقم السيارة 7868 AK 02 فقط", "PLATE", "7868 AK 02"),
    # further away in the sentence, or in a link
    ("He left his passport on the desk, the one with B05368272 on it", "NATID", "B05368272"),
    ("26463445546 is what is printed on the residence card", "NATID", "26463445546"),
    ("89732/2022, valid until 28 January 2027.", "NATID", "89732/2022"),
    ("بطاقة الإقامة لزوجتي كان مكتوبا عليها M806697, انتهت", "NATID", "M806697"),
    ("A grey pickup, BA 6585, hit my car", "PLATE", "BA 6585"),
    ("صدمتني سيارة وهربت، استطعت أن أقرأ أبوظبي 2 83839 فقط.", "PLATE", "أبوظبي 2 83839"),
    ("https://visa.example/a?passportNo=B05368272&lang=fr", "PASSPORT", "B05368272"),
    ("https://visa.example/passport/B05368272", "PASSPORT", "B05368272"),
    ("https://visa.example/a?pp=B05368272", "PASSPORT", "B05368272"),
    ("https://id.example/a?national_id=19575592086", "NATID", "19575592086"),
    ("https://id.example/a?driving_licence=49072%2F48", "NATID", "49072%2F48"),
    ("https://id.example/a?vehicle=4704+CF+11&x=1", "PLATE", "4704+CF+11"),
    # looser words, right before the number
    ("My driving licence (5452917) expired", "NATID", "5452917"),
    ("driver Ahmed Ali, licence 5452917", "NATID", "5452917"),
    ("Permis B n° 5452917", "NATID", "5452917"),
    ("السائق أحمد، رخصة 5452917", "NATID", "5452917"),
    ("سحبوا رخصتي 5452917 لمدة شهر", "NATID", "5452917"),
    ("my ID is 8574123", "NATID", "8574123"),
    ("carte de résident n° 8574123", "NATID", "8574123"),
    ("numéro d'identification national 8574123", "NATID", "8574123"),
    ("PP B0536827", "PASSPORT", "B0536827"),
    ("la plaque c'est 619517", "PLATE", "619517"),
    ("taxi number 619517", "PLATE", "619517"),
    ("رقم لوحة سيارتي 619517", "PLATE", "619517"),
    ("نمرة العربية 619517", "PLATE", "619517"),
    ("My Toyota Camry, 21-30000, was stolen", "PLATE", "21-30000"),
    ("Vehicle: Toyota Hilux 2019, 4704 CF 11, driver", "PLATE", "4704 CF 11"),
    ("تويوتا كامري، لوحة رقم 21-30000", "PLATE", "21-30000"),
    ("carte grise n° 4704 CF 11", "PLATE", "4704 CF 11"),
    ("السيارة ذات الرقم 3 | 12345", "PLATE", "3 | 12345"),
    # found by a reviewer who had not seen the rules
    ("CNI D4K72L9M1", "NATID", "D4K72L9M1"),
    ("Permis B n° 14AK29381", "NATID", "14AK29381"),
    ("passeport 12AB34567", "PASSPORT", "12AB34567"),
    ("Pièce d'identité : 0070193YBM000", "NATID", "0070193YBM000"),
    ("رقم الحدود 4018273649", "NATID", "4018273649"),
    ("رقم كتيب العائلة 482917", "NATID", "482917"),
    ("Numéro étranger : 7503918274", "NATID", "7503918274"),
    ("ب.ت.و رقم EE739104 صالحة", "NATID", "EE739104"),
    ("لوحة السيارة 7-4829-95", "PLATE", "7-4829-95"),
    ("plaque: 443 061 841", "PLATE", "443 061 841"),
    ("Plate: 482 913 KL", "PLATE", "482 913 KL"),
    ("Plate RLD 7392 is mine", "PLATE", "RLD 7392"),
    ("Immatriculation Comores 482 A 73", "PLATE", "482 A 73"),
    ("رقم اللوحة في قطر 482917", "PLATE", "482917"),
    ("رقم لوحة الباص 48213/2", "PLATE", "48213/2"),
    ("Matricule du véhicule : 04821 118 16", "PLATE", "04821 118 16"),
    ("مركبة رقم 187 تن 4523", "PLATE", "187 تن 4523"),
    ("لوحة رقم 187 ت ن 4523", "PLATE", "187 ت ن 4523"),
    ("immatriculation 187 Tunisie 4523", "PLATE", "187 Tunisie 4523"),
    ("Visa n° 302918475 pour la France", "NATID", "302918475"),
    ("The vehicle bearing registration GR 48213 belongs", "PLATE", "GR 48213"),
    ("لوحة 4821 أ ب ح و 7392 د ر س", "PLATE", "4821 أ ب ح و"),
    ("contravention au 85016-و-41 hier", "PLATE", "85016-و-41"),
    ("سيارة 68771 | أ | 10 واقفة", "PLATE", "68771 | أ | 10"),
    ("voitures FT 739 BX et autres", "PLATE", "FT 739 BX"),
    ("https://id.example/national_id/19575592086", "NATID", "19575592086"),
    ("https://id.example/a?personal_id=85265471", "NATID", "85265471"),
    ("https://id.example/a?hawiya_no=85265471", "NATID", "85265471"),
    ("facture pour AB-123-CD, merci", "PLATE", "AB-123-CD"),
    ("B0536827 est le passeport de mon fils", "PASSPORT", "B0536827"),
    ("B05368272 was the number on her passport", "NATID", "B05368272"),
    ("5452917 is my driving licence", "NATID", "5452917"),
    ("4704 CF 11 hit my car", "PLATE", "4704 CF 11"),
    ("reg no 4704 CF 11", "PLATE", "4704 CF 11"),
])
def test_the_number_goes_and_its_label_stays(text, kind, value):
    assert (kind, value) in [(e.type, e.value) for e in detect(text)], detect(text)


@pytest.mark.parametrize("text", [
    "permis de construire n° 2025/118 délivré le 3 mars", "Apportez la carte d'identité, 4 photos et 15000 DA", "جواز السفر صالح إلى 2031", "Passeport délivré en 2023, 12000 demandes",
    "voiture 4 X 4 2019 à vendre, 45000 DT", "voiture C 180 essence, camion R 450", "plaque de cuisson 2000 W, plaques BA13 1200 x 2500", "plates 1200 pcs, plate 45", "CPR 2025 guidelines",
    "السيارة 2020 فل كامل", "المادة 12-أ-3 من القانون", "| 1 | أ | 2 |\n| 12 | ب | 5 |", "الرقم الوطني للطوارئ 1055", "la voiture roule à 120 km/h", "car park B 1200 places",
    "رخصة البناء رقم 4512 لسنة 2026", "السيارة رقم 12 في السباق", "Trucks 2 T 3500 kg", "National ID cards: 25000 printed", "استعادة اللوحة عام 1997", "ABD'nin 2014 birlikleri",
    "سيارة ب 1200 دينار شهريا", "Visas issued 45123 in 2025", "passport size 35 x 45 mm", "fishing permit no. 20251 for the lake", "visa numbers rose to 45123 this year",
    "Peugeot 208, voiture 5008 GT", "السيارة ب 45000", "permis de conduire 25000 candidats", "passport renewals: 45000 in March", "بطاقة الهوية: 25000 نسخة",
    "https://x.example/a?license=MIT&licence=AGPL-3.0", "https://x.example/visa/2026/12/apply", "https://x.example/a?passport_date=2026-01-01&visa_type=12345", "https://x.example/residence/2025-2026/list",
    "Devis 1234567 valable jusqu'au 28/01/2027", "The visa fees total 150000000", "VW 1303 cars and MAN 1840 trucks", "moto CB 1000 et voiture DS 4000", "camion MAN TGX 18440", "الموسوعة العربية 2001 - CD",
    "تنتهي المباراة 12345 بخسارة", "taxi fare 12000 LBP, van 3500 kg",
    "My licence 2025 expired", "MIT license 2024 Copyright", "licence 12345 seats", "Permis A2 350 cm3, permis B 1500 DT", "رخصة 5000 دينار", "رسوم الرخصة 150000 دينار", "رؤية 2030 الهوية 123456 زائر",
    "الإقامة 120000 ل.ل لليلة", "corporate identity 123456 units", "Toyota Corolla 2018, 85000 km, 45500 DT", "Kia Rio 12-2024", "Mercedes E 350 4500 EUR", "Peugeot 3008 GT 2021, prix 85500 DT",
    "تويوتا كامري 2020 بـ 65500 درهم", "bus no 45 stops here, 120500 passengers", "plaque chauffante 2000 W 220 V", "plate 45 with 120500 bolts", "plate heat exchanger 120500 kcal", "لوحة الشرف 120500 طالب",
    "Code | Classe | Note\n12045 | ب | 14 | admis", "12045 | ب | 14", "voiture de service, facture FA 1284", "voiture de service, facture F 12845", "camion chargé, bon de livraison BL 48213", "Dépense voiture | BC 4829 | 120,500",
    "truck loaded with PO 4829", "Toyota Corolla, warranty 3/100000 km", "vidange tous les 10-15000 km, voiture", "Invoice 4829173 was paid by Visa card", "cin >> x; if (x > 1234567) return;",
    "Commande 4819203 : porte-passeport en cuir", "ref 7718293046, lecteur de carte d'identité USB", "In 2024, 1284750 passports were issued", "Passports 45123 issued", "Cartes d'identité : 45123 délivrées",
    "SELECT id, plate FROM cars WHERE id > 10482 LIMIT 500;", "vehicle registration fee 15500 LBP",
    "plaque : 25000 exemplaires", "رقم اللوحة: 25000", "carte grise 300 DT",
    "la carte grise coûte 150500 millimes", "camion 19 T 25000 km", "a seat in row 12-1450", "ford the river 3 A 1200", "PP 120 g, PP-R 25 mm", "DL envelope 110 x 220 mm", "العدد 12 - 45000 نسخة سيارة",
])
def test_ordinary_text_stays(text):
    assert redact(text)[0] == text


@pytest.mark.parametrize("text, shown", [
    ("N° CIN : 0070193 Y/B/M/000", "N° CIN : [TAXID_1]"),                        # a tax number under the wrong label
    ("passport RIB 0070193 Y/B/M/000", "passport RIB [TAXID_1]"),
    ("plaque n° 0070193 Y/B/M/000", "plaque n° [TAXID_1]"),
    ("national id: 12345678 90", "national id: [NATID_1]"),
    ("Emirates ID 784 1988 1234567 1", "Emirates ID [NATID_1]"),   # one number in groups
    ("CIN BK 482913 1234567/A/M/000", "CIN [NATID_1] [TAXID_1]"),
    ("CIN 884475 4811349/A/M/000", "CIN [NATID_1] [TAXID_1]"),
    ("CIN n° BK 482913, JE 307418 et AB 118273", "CIN n° [NATID_1], [NATID_2] et [NATID_3]"),
    ("permis n° 14AK58392 et 15CD48291", "permis n° [NATID_1] et [NATID_2]"),
    ("Cartes d'identité : BK 482913, JE 307418", "Cartes d'identité : [NATID_1], [NATID_2]"),
    ("Driving licences 5452917, 5452918 and 5453001", "Driving licences [NATID_1], [NATID_2] and [NATID_3]"),
    ("permis n° 48213 et 52000 km au compteur", "permis n° [NATID_1] et 52000 km au compteur"),
    ("ID number 48213 and 52340 miles", "ID number [NATID_1] and 52340 miles"),
    ("Ville;رقم الهوية\nx;601000\ny;1995", "Ville;رقم الهوية\nx;[NATID_1]\ny;[NATID_2]"),   # under a certain title every number goes
    ("national id 1098 4060 1681 9928 99", "national id [NATID_1]"),
    ("permis 5452917 12/03/2027", "permis [NATID_1] 12/03/2027"),
    ("residence permit 48557 12/03/2027", "residence permit [NATID_1] 12/03/2027"),
    ("رقم السجل 4791/2010", "رقم السجل [NATID_1]"),
    ("CIN 08123456 98452117", "CIN [NATID_1] [PHONE_1]"),                        # two numbers, two tags
    ("CIN 08123456/08123457", "CIN [NATID_1]/[NATID_2]"),
    ("passeports X123456, X123457 et X123458", "passeports [PASSPORT_1], [PASSPORT_2] et [PASSPORT_3]"),
    ("هوية بنكية TN596902 1179 6902 7763 2593 4422", "هوية بنكية [IBAN_1]"),
    ("رقم الطالب | الفوج | العدد\n12045 | ب | 14", "رقم الطالب | الفوج | العدد\n[STAFFID_1] | ب | 14"),
    ("Sami Trabelsi N04214411", "[PER_1] [NATID_1]"),                            # behind a name, without a word
    ("Ahmed Ben Salah 123456789", "[PER_1] [NATID_1]"),
    ("Ahmed Ben Salah 123456789 DT", "[PER_1] 123456789 DT"),
    ("Sami Trabelsi FA2024048", "[PER_1] FA2024048"),
    ("TEL98452117", "TEL[PHONE_1]"),
])
def test_beside_other_things(text, shown):
    assert redact(text)[0] == shown


def test_what_an_older_rule_hid_stays_hidden():
    """The label is readable now, the number is not."""
    assert redact("CIN: 08452196, passeport X123456, permis n° 12/345678")[0] == "CIN: [NATID_1], passeport [PASSPORT_1], permis n° [NATID_2]"
    assert redact("P35045207")[0] == "[PHONE_1]"   # no phone after a P: all of it goes


def test_titles_of_a_table():
    for title, value, kind in [("رقم اللوحة", "3303 GG 03", "PLATE"), ("ترقيم السيارة", "15902.106.20", "PLATE"), ("Immatriculation", "ع ط 936", "PLATE"), ("Civil number", "4634556", "NATID"), ("Palestinian ID", "412560146", "NATID"), ("الإقامة", "21365/21", "NATID")]:
        text = f"الاسم\t{title}\tالموقف\nA B\t{value}\tb16\nC D\t{value}\tb17"
        assert (kind, value) in [(k, text[a:b]) for k, a, b in table_spans(text, "full", [])], title


@pytest.mark.parametrize("title, value", [
    ("Permis n°", "49072/48"), ("Driver license", "DL586457"), ("Licence", "5452917"), ("DL No", "676556841"), ("الرخصة", "5452917"), ("رقم إجازة السوق", "5452917"), ("شهادة السياقة", "M806697"),
    ("Residence permit No", "101/2015/2798664"), ("N° séjour", "7512345678"), ("Visa No", "4711209385"), ("NNI", "1098406016"), ("ID card", "WE369531"), ("البطاقة المدنية", "287041512345"), ("السجل المدني", "866142"),
    ("PP No", "B0536827"), ("باسبور", "B0536827"), ("Vehicle No", "4704 CF 11"), ("Car number", "B 482130"), ("نمرة العربية", "ع ط 936"),
])
def test_more_titles(title, value):
    text = f"Ville\t{title}\tCode\nSfax\t{value}\tb16\nSousse\t{value}\tb17"
    assert value not in redact(text)[0]


@pytest.mark.parametrize("text", ["Package\tLicense\tVersion\nnumpy\tBSD-3\t2.1\nrequests\tApache-2.0\t2.32", "Diplôme;Année\nLicence;2025\nMaster;2026", "Poste | Permis\nChauffeur | B depuis 2019\nCoursier | A1",
                                  "القسم\tرقم الإجازة\tالأيام\nx\t12\t5\ny\t13\t4", "الدولة,تصريح العمل,ID card\nx,نعم,yes\ny,لا,no",
                                  "Logiciel\tLicence\tPrix\nOffice\t10000\t45\nWord\t12000\t50", "Article;Plaque;Quantité\nCuisine;12;4\nSalon;14;4", "Objet,الرخصة\nx,٢٠٢٥\ny,٢٠٢٦"])
def test_titles_over_ordinary_cells(text):
    assert redact(text)[0] == text


def _made_from(tree, rnd) -> str:
    """A text that a pattern may match, put together from its own parts."""
    out = ""
    for op, arg in tree:
        name = str(op)
        if name == "LITERAL":
            out += chr(arg)
        elif name in ("NOT_LITERAL", "ANY"):
            out += " "
        elif name == "IN":
            kind, x = (" ", None) if str(arg[0][0]) == "NEGATE" else rnd.choice(arg)
            out += {"LITERAL": lambda: chr(x), "RANGE": lambda: chr(rnd.randint(*x)), "CATEGORY": lambda: rnd.choice("0123456789") if str(x) == "CATEGORY_DIGIT" else " " if str(x) == "CATEGORY_SPACE" else "a"}.get(str(kind), lambda: " ")()
        elif name == "BRANCH":
            out += _made_from(rnd.choice(arg[1]), rnd)
        elif name == "SUBPATTERN":
            out += _made_from(arg[3], rnd)
        elif name in ("MAX_REPEAT", "MIN_REPEAT"):
            out += "".join(_made_from(arg[2], rnd) for _ in range(rnd.randint(arg[0], min(arg[1], arg[0] + 2))))
    return out


@pytest.mark.parametrize("rules, word, least", [(DOCUMENTS, A_PAPER_OR_A_CAR, 20000), (BANK_DATA, A_BANK, 1500)])
def test_the_shortcut_never_skips_a_rule(rules, word, least):
    """Without a word of A_PAPER_OR_A_CAR or A_BANK the rules are not tried, so whatever a rule finds must hold one."""
    parser = pytest.importorskip("re._parser")
    rnd, found, skipped = random.Random(26), 0, set()
    for n, (_, rx, _) in enumerate(rules):
        tree = parser.parse(rx.pattern)
        for _ in range(2500):
            text = f" {_made_from(tree, rnd)} "
            m = rx.search(text)
            if m:
                found += 1
                skipped |= set() if word.search(m.group() if word is A_PAPER_OR_A_CAR else text) else {(n, m.group())}
    assert found > least and not skipped


def test_long_texts_take_no_time():
    for text in ("voiture " * 12000, "CIN " + "1 " * 50000, "رقم الهوية " * 9000, "plaque " + "AA-" * 30000, "1/" * 50000, "passeport" + " " * 100000 + "x", "car " + "A " * 50000, "1234 | ب " * 11000, "visa " * 20000 + "A1"):
        for _, rx, _ in PLATES + DOCUMENTS:
            start = time.perf_counter()
            sum(1 for _ in re.finditer(rx, text))
            assert time.perf_counter() - start < 3, (rx.pattern[:60], text[:20])
