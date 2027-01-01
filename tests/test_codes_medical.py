"""Passwords, PINs and codes said in passing, and the numbers of medical files and health policies. Every value here is invented."""
import random
import time

import pytest

from gateway.pii import codes, detect


def _hidden(text: str) -> set[int]:
    return {i for e in detect(text) for i in range(e.start, e.end)}


def _shows(text: str, value: str) -> bool:
    at = text.index(value)
    seen = _hidden(text)
    return any(c.isalnum() and at + i not in seen for i, c in enumerate(value))


@pytest.mark.parametrize("text, value", [
    # the word, a space, the password
    ("mot de passe provisoire : Bienvenue2027", "Bienvenue2027"),
    ("le mdp Jasmin#2027 marche encore", "Jasmin#2027"),
    ("password's sunflower9", "sunflower9"),
    ("the wifi pw sunflower9 is new", "sunflower9"),
    ("كلمة العبور qamar9527", "qamar9527"),
    ("كلمة المرور للجهاز qamar9527", "qamar9527"),
    ("القن السري: qamar9527", "qamar9527"),
    ("المو دو باس qamar9527", "qamar9527"),
    ("الباس: qahwa55", "qahwa55"),
    ("كلمة السر متاع الويفي maison2024", "maison2024"),
    ("kelmet el ser maison2024", "maison2024"),
    ("el mdp mta3 el wifi maison2024", "maison2024"),
    ("login paie01 pass olive_22", "olive_22"),
    ("admin / P@ssw0rd!", "P@ssw0rd!"),
    ("the password is still sunflower9", "sunflower9"),
    ("ton mot de passe est maintenant tournesol9", "tournesol9"),
    ("mot de passe Netflix c'est soleil2019!", "soleil2019!"),
    ("j'ai changé le mot de passe de la compta, maintenant c'est Facture#Mars26", "Facture#Mars26"),
    ("mot de passe temporaire Kiwi$2041", "Kiwi$2041"),
    ("باسوورد الواي فاي تبعنا zaatar_12", "zaatar_12"),
    ("كلمة السر ديال الويفي maison2024", "maison2024"),
    ("mot2passe olive22", "olive22"),
    ("passe: olive22", "olive22"),
    ("mdp hunter2/backup", "hunter2/backup"),            # all of it, not up to the sign
    ("password Abc123/xyz=9kk", "Abc123/xyz=9kk"),
    # said in another way
    ("Pour ouvrir le fichier, tapez qamar9527", "qamar9527"),
    ("To unlock the zip, type qamar9527", "qamar9527"),
    ("Pour ouvrir, saisissez qamar9527", "qamar9527"),
    ("افتح الملف بـ qamar9527", "qamar9527"),
    ("I reset it to CU16!amal", "CU16!amal"),
])
def test_a_password_said_in_passing_is_hidden(text, value):
    assert not _shows(text, value)


@pytest.mark.parametrize("text, value", [
    ("Mon code PIN est le 4471", "4471"),
    ("PIN : 4471", "4471"),
    ("PUK: 12345678", "12345678"),
    ("الرقم السري لبطاقة أمي هو 4471", "4471"),
    ("الرقم السري ٤٤٧١", "٤٤٧١"),
    ("بين كود 4471", "4471"),
    ("le code de la carte c'est 4471", "4471"),
    ("el code mta3 el carte 4471", "4471"),
    ("digicode 4471B", "4471B"),
    ("Le digicode est 27A45", "27A45"),
    ("code du portail : 4471", "4471"),
    ("the code to the safe is 44-10-27", "44-10-27"),
    ("gate code 4471", "4471"),
    ("رمز الدخول إلى المبنى 4471", "4471"),
    ("الكود متاع الباب 2290", "2290"),
    ("CVV: 312", "312"),
    ("le cryptogramme est 312", "312"),
    ("رمز الأمان 312", "312"),
    ("mot de passe tournesol, code 4471", "4471"),
    ("كلمة السر tournesol، الرمز 4471", "4471"),
    ("OTP 552817", "552817"),
    ("552817 is your WhatsApp code", "552817"),
    ("552817 est votre code de confirmation", "552817"),
    ("Votre code est : 552817", "552817"),
    ("رمز التحقق الخاص بك هو 552817", "552817"),
    ("وصلني رمز 552817 على الجوال", "552817"),
    ("وصلني كود من البنك 552817", "552817"),
    ("جاني رمز 552817", "552817"),
    ("Your Uber code is 5521", "5521"),
    ("Use 902744 to log in", "902744"),
    ("G-385102 is your Google verification code", "385102"),
    ("votre code de vérification est 604 118", "604 118"),
    ("Votre code est 6041 1823", "6041 1823"),            # this one was a phone number before
    # other words between the name and the code
    ("Le PIN de la carte de maman est 5093", "5093"),
    ("The alarm code for the shop is 3391", "3391"),
    ("The security code on the back is 518", "518"),
    ("Le code du cadenas de la cave, c'est 2-7-0-4", "2-7-0-4"),
    ("the safe combination is 14-32-7", "14-32-7"),
    ("Digicode : A1974", "A1974"),
    ("PIN 4471-22", "4471"),
    ("رمز الباب الرئيسي ٤٧٣١", "٤٧٣١"),
    ("الرقم السري بتاع الفيزا ٣٣٠٩", "٣٣٠٩"),
    ("الرمز السري مال الصراف 2468", "2468"),
    ("القن السري ديال لاكارط هو 6215", "6215"),
    ("كود البناية ٧٧٤٠", "٧٧٤٠"),
    ("شفرة الخزنة 88-21-64", "88-21-64"),
    # every word of the lists
    ("passcode 4471", "4471"), ("security code 44712", "44712"), ("unlock code 884213", "884213"), ("whatsapp code 552817", "552817"),
    ("رمز التفعيل 884213", "884213"), ("رمز الفتح 884213", "884213"), ("رمز التأكيد 884213", "884213"),
    ("code du coffre 4471", "4471"), ("code de l'alarme 4471", "4471"), ("code du garage 4471", "4471"), ("code du téléphone 4471", "4471"), ("code de la résidence 4471", "4471"),
])
def test_a_pin_or_a_code_is_hidden(text, value):
    assert not _shows(text, value)
    assert value in "".join(e.value for e in codes(text))   # what the browser extension asks for


@pytest.mark.parametrize("text", [
    "code postal 8000", "الرمز البريدي 8000", "code promo NOEL2027", "كود الخصم SALE2027", "Error code 50012: connection refused",
    "code erreur 4471 sur la machine", "Article 1807 du code de commerce", "Le code de la route 2027 change en janvier", "رمز المنتج 451277",
    "the PIN has 4 digits", "Your PIN must have 4 to 6 digits", "pin 13 is connected to the LED", "la porte 4471 du stade", "garage 2027 places",
    "La carte 2027 du restaurant", "قفل الباب 45 يوما", "رئيس بيت الشعر في الفترة بين 1996 و2003", "the code is 12345 lines long", "code 4471",
    "code de la carte 4471 dinars", "code PIN 4471 DT",
    "le mot de passe doit contenir 8 caractères", "password must be at least 12 characters", "mot de passe Windows11 oublié", "password reset for user admin",
    "The password for the wifi is on the fridge", "كلمة السر في النجاح هي الصبر", "كلمة السر يجب أن تكون من 8 أحرف", "password SHA-256 hashing", "admin / editor",
    # found by a reviewer
    "GET /admin/users?page=2 HTTP/1.1", "/wp-admin/admin-ajax.php?action=x", "https://shop.example/admin/products?page=3", "Impasse : négociations bloquées", "Ce qui se passe : plusieurs clients2027",
    "75011 est mon code postal", "99210 is my product code", "my zip code is 90210", "votre code postal est 75011", "votre code NAF est 6201Z", "my code is 2000 lines long",
    "Use pin 10-13 for SPI", "code alarme 230V", "porte ouverte, code 12H30", "The password is now available", "The API key is now mandatory", "password CVE-2024-3094", "password PBKDF2-HMAC",
    "password $DB_PASSWORD", "To open the file type report2024.pdf", "changed it to v2.0_beta",
    "pour ouvrir le fichier, tapez Entrée", "we changed it to blue",
])
def test_other_words_and_numbers_are_no_code(text):
    assert not [e for e in detect(text) if e.type in ("SECRET", "STAFFID")] and not codes(text)


@pytest.mark.parametrize("text, value", [
    ("MRN-194077", "MRN-194077"),
    ("MRN 194077", "194077"),
    ("medical record #386704", "386704"),
    ("my chart number is 386704", "386704"),
    ("Patient ID: PT-22817", "PT-22817"),
    ("hospital number RX22817", "RX22817"),
    ("health insurance ID: XQ7712034", "XQ7712034"),
    ("member ID XQ7712034", "XQ7712034"),
    ("policy no. HLT-2026-88120", "HLT-2026-88120"),
    ("dossier médical n° 386704", "386704"),
    ("N° dossier patient : 386704", "386704"),
    ("IPP 800123456", "800123456"),
    ("police d'assurance santé n° HLT-2026-88120", "HLT-2026-88120"),
    ("la mutuelle refuse, police HLT-88120", "HLT-88120"),
    ("رقم الملف الطبي للمريض 386704", "386704"),
    ("ملف المريض رقم 386704", "386704"),
    ("رقم المريض ٣٨٦٧٠٤", "٣٨٦٧٠٤"),
    ("رقم ملفها في العيادة H-22817", "H-22817"),
    ("رقم وثيقة التأمين الصحي: HLT-2026-88120", "HLT-2026-88120"),
    ("بوليصة رقم 88120334 لدى شركة التأمين", "88120334"),
    ("شركة التأمين تطلب الوثيقة رقم HLT-88120", "HLT-88120"),
    ("386704 هو رقم الملف الطبي", "386704"),
    ("386704 is my medical file number", "386704"),
    # a file number that only the rest of the line makes medical
    ("الملف رقم 386704 في مستشفى الرازي", "386704"),
    ("Numéro de dossier : 386704, service cardiologie", "386704"),
    ("MRN 1234 5678", "1234 5678"),            # all the groups
    ("N° de police 4521 778 900", "4521 778 900"),
    ("Policy number AB-1234-CD-567", "AB-1234-CD-567"),
    ("MRN 4471-882-K", "4471-882-K"),
    ("MRN 4471A", "4471A"),
    ("Member ID: XJK 884 120 993", "XJK 884 120 993"),
    ("Contrat santé n° MGS-7781240", "MGS-7781240"),
    ("Police d'assurance maladie numéro 55/2023/900871", "55/2023/900871"),
    ("رقم العضوية في التأمين الطبي 5501928374", "5501928374"),
    ("https://lab.example.org/r?file=P-3204-56836", "P-3204-56836"),
    ("https://resultats.labo-exemple.tn/pdf?lang=fr&dossier=386704", "386704"),
])
def test_the_number_of_a_medical_file_or_of_a_health_policy_is_hidden(text, value):
    assert not _shows(text, value)


@pytest.mark.parametrize("text", [
    "الملف رقم 2027 عن المياه", "ملف رقم 12 في جدول الأعمال", "dossier 2027 du magazine", "Numéro de dossier CAF", "police 12 points Arial", "numéro de la police 197",
    "patient de 45 ans", "patient 1 a reçu 500 mg", "contrat 4512 signé", "the hospital has 1200 beds", "l'assurance a payé 45000 dinars", "le dossier 45127 de la mairie", "l'assurance maladie change le contrat 2027", "شركة التأمين تراجع وثيقة 2027",
    "https://shop.example.com/item?file=386704", "https://labs.google.com/x?file=123456",
    "patient records grew to 2500", "The hospital records 1200 births", "الملف الطبي سنة 2023", "Dossier patient 2023", "Le dossier médical partagé a été lancé en 2018",
    "Medical records from 1998 were digitised",
])
def test_other_files_and_policies_stay(text):
    assert not [e for e in detect(text) if e.type in ("SECRET", "STAFFID")]


def test_health_is_no_quarter_of_a_town():
    """"حي" is a quarter, but not at the end of "الصحي"."""
    assert not detect("ارتفعت أقساط التأمين الصحي بنسبة 12 في المئة")
    assert [e.type for e in detect("نسكن في الحي 12")] == ["LOC"]


@pytest.mark.parametrize("title", ["MRN", "Medical record number", "Policy no", "N° de police", "N° dossier médical", "رقم الملف الطبي", "رقم وثيقة التأمين", "رقم البوليصة"])
def test_a_column_of_medical_files_is_hidden(title):
    text = f"Ville\t{title}\tEtat\nSfax\t386704\tok\nTunis\t386711\tok"
    assert not _shows(text, "386704") and not _shows(text, "386711")


def test_any_row_of_these_words_is_read_to_the_end():
    words = ("code pin PIN mot de passe password كلمة السر رمز الدخول الرقم السري de la carte est is : = , / - هو 4471 552817 qamar9527 P@ss1! admin login pass pour ouvrir tapez dossier "
             "médical patient رقم الملف الطبي في مستشفى policy no. mutuelle police 386704 HLT-2026-88120 is your \n").split(" ")
    rnd = random.Random(3)
    for _ in range(1500):
        text = " ".join(rnd.choice(words) for _ in range(rnd.randint(2, 14)))
        for e in detect(text) + codes(text):
            assert 0 <= e.start < e.end <= len(text) and text[e.start:e.end] == e.value


@pytest.mark.parametrize("part", ["code de la ", "mot de passe de la ", "كلمة السر متاع ", "login aaaaaaaaaaaaaaaaaaaa ", "password a, ", "dossier 386704 ", "mutuelle ", "4471 is your ", "pour ouvrir le ", "1234-", "code ",
                                  "pin" + " " * 40_000, "cvv" + "\t" * 40_000, "my code" + " " * 40_000, "admin/", "password " + "a" * 40_000, "كلمة السر " + "ا " * 20_000, "رمز الباب الرئيسي ",
                                  "votre code Uber ", "pin a b c d e ", "MRN 1234-"])
def test_a_long_text_takes_no_long_time(part):
    text = part * max(1, 40_000 // len(part))
    t = time.process_time()
    detect(text)
    assert time.process_time() - t < 4
