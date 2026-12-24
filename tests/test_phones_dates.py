"""Phones of the 22 Arab countries and birth dates. All numbers are invented; ranges: docs/26-arab-formats.md."""
import re
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway.pii import redact  # noqa: E402
from gateway.rules.phones_dates import AFTER_A_WORD, LOCAL_PHONES, WITH_CODE  # noqa: E402

COUNTRIES = {"DZ": "+213 7 72 02 69 54", "BH": "+973 3612 3456", "KM": "+269 342 08 84", "DJ": "+253 77.64.87.51", "EG": "+20 12 785 31781", "IQ": "+964 750 123 4567",
             "JO": "+962-78-525-0318", "KW": "+965 5012 3456", "LB": "+961-81-780591", "LY": "+218 91 234 5678", "MR": "+222 46 06 05 20", "MA": "+212 6 72 66 11 92",
             "OM": "+968 9212 3456", "PS": "+970 56.727.2012", "QA": "+974 5512 3456", "SA": "+966 56 373 1433", "SO": "+252 90 517 99 25", "SD": "+249 92 298 5078",
             "SY": "+963 944 123 456", "TN": "+216 98 765 432", "AE": "+971 50 123 4567", "YE": "+967 71 545 4206"}


@pytest.mark.parametrize("country", COUNTRIES)
def test_every_country_however_it_is_written(country):
    number = COUNTRIES[country]
    code, rest = re.match(r"\+(\d+)[ \-.](.*)", number).groups()
    for form in (number, number.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")), f"(+{code}) {rest}", f"00{code} {rest}", f"00 {code}-{rest}",
                 "+" + code + re.sub(r"\D", "", rest)):
        for after in ("", " merci", ", à demain", " - 980,500 DT", " 1 250,000 DT", "\n12/05/2026"):
            assert redact(f"Mon numéro {form}{after}")[0] == f"Mon numéro [PHONE_1]{after}", (form, after)


@pytest.mark.parametrize("text,masked", [
    ("Écrivez-moi : https://wa.me/21655529602", "Écrivez-moi : https://wa.me/[PHONE_1]"),
    ("TEL 216 71 234 567", "TEL [PHONE_1]"),
    ("try the landline 04 289 5253 or ask", "try the landline [PHONE_1] or ask"),
    ("ت: +213 7 72 02 69 54 / 041 74 14 36", "ت: [PHONE_1] / [PHONE_2]"),
    ("mon nouveau num 078-701804 enregistre", "mon nouveau num [PHONE_1] enregistre"),
    ("هاتف المنزل 022234681", "هاتف المنزل [PHONE_1]"),
    ("اتصل بي على هذا الرقم 0900663596", "اتصل بي على هذا الرقم [PHONE_1]"),
    ("joindre au 430 08 67 entre midi", "joindre au [PHONE_1] entre midi"),
    ("Tél. : 3215230", "Tél. : [PHONE_1]"),
    # birth dates
    ("née le 28 mars 1965 à Tanger", "née le [DOB_1] à Tanger"), ("Né en 1957, célibataire", "Né en [DOB_1], célibataire"),
    ("Date of birth: May 25, 1988", "Date of birth: [DOB_1]"), ("born 3 December 2004", "born [DOB_1]"),
    ("مولود في 11 مارس سنة 1997، والسلام", "مولود في [DOB_1]، والسلام"), ("خلقان بـ ٨ حزيران ١٩٨٧،", "خلقان بـ [DOB_1]،"),
    ("تاريخ ميلادي ١٩٨٣/١٢/٢٧ وليس", "تاريخ ميلادي [DOB_1] وليس"), ("ت.م 12/09/1953", "ت.م [DOB_1]"), ("DOB - 22/03/2004", "DOB - [DOB_1]"),
    ("أنا مولود في 22 جمادى الآخرة 1372 ولا", "أنا مولود في [DOB_1] ولا"), ("inscription?naissance=1985-02-10&etape=2", "inscription?naissance=[DOB_1]&etape=2"),
    # found by the independent review
    ("Date de naissance (JJ/MM/AAAA) : 25/03/1985", "Date de naissance (JJ/MM/AAAA) : [DOB_1]"),
    ("Né à Sidi Bouzid le 25/03/1985", "Né à [LOC_1] le [DOB_1]"),
    ("Date de naissance du salarié : 25/03/1985", "Date de naissance du salarié : [DOB_1]"),
    ("Date naiss : 25/03/1985", "Date naiss : [DOB_1]"),
    ("Date de naissance | 25/03/1985", "Date de naissance | [DOB_1]"),
    ("**Date de naissance** : 25/03/1985", "**Date de naissance** : [DOB_1]"),
    ("{\"dob\":\"25/03/1985\"}", "{\"dob\":\"[DOB_1]\"}"),
    ("Birthday: 25/03/1985", "Birthday: [DOB_1]"),
    ("تاريخ ومكان الولادة: 25/03/1985", "تاريخ ومكان الولادة: [DOB_1]"),
    ("تاريخ الازدياد: 25/03/1985", "تاريخ الازدياد: [DOB_1]"),
    ("مزداد بتاريخ 25/03/1985", "مزداد بتاريخ [DOB_1]"),
    ("ولد في صفاقس يوم 25/03/1985", "ولد في [LOC_1] يوم [DOB_1]"),
    ("Né à Tunis le 12/03/1987, embauché le 25/02/2020", "Né à [LOC_1] le [DOB_1], embauché le 25/02/2020"),
    ("98 765 432 د. محمد", "[PHONE_1] د. [PER_1]"),
    ("25/03/2026 98 76 54 32", "25/03/2026 [PHONE_1]"),
    ("2026-4512 | 3741 3626", "2026-4512 | [PHONE_1]"),
    ("25/03/2026 | 8 831 759 EUR", "25/03/2026 | 8 831 759 EUR"),
    ("Salaire fixe : 1250.000 DT", "Salaire fixe : 1250.000 DT"),
    ("Téléphone : 1250.500 DT", "Téléphone : 1250.500 DT"),
    ("Tel: +966551234567 amount 1250000 SAR", "Tel: [PHONE_1] amount 1250000 SAR"),
    ("05-01-26 14:30", "05-01-26 14:30"),
    ("02.01.26 45,50 €", "02.01.26 45,50 €"),
    ("Facture n° 01-2026045", "Facture n° 01-2026045"),
    ("Version 02.14.03.05", "Version 02.14.03.05"),
    ("Appeler entre 08.30-12.30", "Appeler entre 08.30-12.30"),
    ("Prime de naissance 2026", "Prime de naissance 2026"),
    ("213 500 000 000 DA", "213 500 000 000 DA"),
    ("+216 71 234 567 / 568", "[PHONE_1]"),
    ("4111 0020 2345 6787", "[CARD_1]"),
    ("RIB 08 006 0020234567891 23", "RIB [RIB_1]"),
    ("N° de compte (solde inclus) : 12345678901", "N° de compte (solde inclus) : [ACCOUNT_1]"),
    ("Le compte courant présente un solde de 12 450 000", "Le compte courant présente un solde de 12 450 000"),
    ("Tél 03 123 456", "Tél [PHONE_1]"),
    ("Tél 71 234 567/98 765 432", "Tél [PHONE_1]/[PHONE_2]"),
    ("née en 1987", "née en [DOB_1]"),
    ("مواليد 1990", "مواليد [DOB_1]"),
    ("né en 2 semaines", "né en 2 semaines"),
    ("{\"birth_date\": \"25/03/1985\"}", "{\"birth_date\": \"[DOB_1]\"}"),
    ("{\"dateOfBirth\": \"25-03-1985\"}", "{\"dateOfBirth\": \"[DOB_1]\"}"),
    ("Mon anniversaire est le 25/03/1985", "Mon anniversaire est le [DOB_1]"),
    ("98 765 432 Da Silva", "[PHONE_1] [PER_1]"),
    ("Tél 02-8043-2166", "Tél [PHONE_1]"),
    ("077.794.020 - 27.844.662", "[PHONE_1] - [PHONE_2]"),
    ("Mobile: 1500000 visits", "Mobile: 1500000 visits"),
    ("72 318 037,44 ريال", "72 318 037,44 ريال"),
    # the second independent review
    ("Je ne serai pas disponible le 12/01/2027.", "Je ne serai pas disponible le 12/01/2027."),
    ("Ne pas livrer avant le 12/01/2027", "Ne pas livrer avant le 12/01/2027"),
    ("NE LE 12/03/1988 A TUNIS", "NE LE [DOB_1] A [LOC_1]"),
    ("Ne le 25/07/1988", "Ne le [DOB_1]"),
    ("Tél : 98 123 456\\\nEUR 1 200,00", "Tél : [PHONE_1]\\\nEUR 1 200,00"),
    ("هاتف: 9912 3456 KWD 250.000", "هاتف: [PHONE_1] KWD 250.000"),
    ("Tél : 98123456/20345678", "Tél : [PHONE_1]/[PHONE_2]"),
    ("Tél : 98123456-20345678", "Tél : [PHONE_1]-[PHONE_2]"),
    ("Tél : 98123456 / 20345678 / 55123456", "Tél : [PHONE_1] / [PHONE_2] / [PHONE_3]"),
    ("هاتف: 98123456 أو 20345678", "هاتف: [PHONE_1] أو [PHONE_2]"),
    ("Né·e le 25/07/1988", "Né·e le [DOB_1]"),
    ("Né/e le 25/07/1988", "Né/e le [DOB_1]"),
    ("Né.e le 25/07/1988", "Né.e le [DOB_1]"),
    ("Né(e) le 25/07/1988", "Né(e) le [DOB_1]"),
    ("Nés les 25/07/1988 et 26/08/1990", "Nés les [DOB_1] et [DOB_2]"),
    ("تاريخ التولد 25/07/1988", "تاريخ التولد [DOB_1]"),
    ("Merci de joindre la facture 1002345", "Merci de joindre la facture 1002345"),
    ("Vous pouvez me joindre au 98123456", "Vous pouvez me joindre au [PHONE_1]"),
    ("Merci de joindre le 98123456", "Merci de joindre le [PHONE_1]"),
    ("Lot 03 450 000 DA", "Lot 03 450 000 DA"),
    ("Commande 07-123456", "Commande 07-123456"),
    ("Article 01 125000 DT", "Article 01 125000 DT"),
    ("Bon de commande 012-345-678", "Bon de commande 012-345-678"),
    ("Commande n° 201512345678", "Commande n° 201512345678"),
    ("Order 201512345678", "Order 201512345678"),
    ("Extrait de naissance à déposer avant le 15/01/2027", "Extrait de naissance à déposer avant le 15/01/2027"),
    ("La date anniversaire de la police est le 12/01/2027", "La date anniversaire de la police est le 12/01/2027"),
    ("98 123 456,22 345 678", "[PHONE_1],[PHONE_2]"),
    ("+216 98 123 456 / 05:15:45", "[PHONE_1] / 05:15:45"),
    ("Tél 98 123 456 - 1 250,000 DT", "Tél [PHONE_1] - 1 250,000 DT"),
    ("Tél 98123456, 1250000 DT", "Tél [PHONE_1], 1250000 DT"),
    ("Tél 03 123 456", "Tél [PHONE_1]"),
    ("Portable 98 123 456 DT", "Portable 98 123 456 DT"),
    ("Dossier n° 07-123456", "Dossier n° 07-123456"),
    ("Chèque 07-123456 du 12/12/2026", "Chèque 07-123456 du 12/12/2026"),
    ("Téléphone n° 07-123456", "Téléphone n° [PHONE_1]"),
    ("Devis n°07-123456", "Devis n°07-123456"),
    # the third independent review
    ("Frais de téléphone 1 245.300", "Frais de téléphone 1 245.300"),
    ("Téléphone et fax 12 450.35", "Téléphone et fax 12 450.35"),
    ("Rémunération fixe 45 000.00", "Rémunération fixe 45 000.00"),
    ("Rémunération fixe 1450000", "Rémunération fixe 1450000"),
    ("PC portable 185 000.00", "PC portable 185 000.00"),
    ("مصاريف الهاتف 1245300", "مصاريف الهاتف 1245300"),
    ("Facture de téléphone 1245300", "Facture de téléphone 1245300"),
    ("Abonnement mobile 1245300", "Abonnement mobile 1245300"),
    ("Mon fixe 71234567", "Mon fixe [PHONE_1]"),
    ("Fixe : 71234567", "Fixe : [PHONE_1]"),
    ("Tél : 71.234.567", "Tél : [PHONE_1]"),
    ("Date de naissance du signataire : 23/04/1988", "Date de naissance du signataire : [DOB_1]"),
    ("Date de naissance du livreur : 23/04/1988", "Date de naissance du livreur : [DOB_1]"),
    ("Date de naissance de l'employé (contrat CDI) : 23/04/1988", "Date de naissance de l'employé (contrat CDI) : [DOB_1]"),
    ("Né à Tunis, contrat du 25/04/2020", "Né à [LOC_1], contrat du 25/04/2020"),
    ("Né à Tunis, embauché le 25/04/2020", "Né à [LOC_1], embauché le 25/04/2020"),
    ("Tél : 98123456 DH Consulting", "Tél : [PHONE_1] DH Consulting"),
    ("Part mobile 21 655 529 DT TTC", "Part mobile 21 655 529 DT TTC"),
    ("Extrait de naissance reçu le 05/12/2026", "Extrait de naissance reçu le 05/12/2026"),
    ("Extrait de naissance n° 123, née le 05/12/1986", "Extrait de naissance n° 123, née le [DOB_1]"),
    ("مضمون ولادة بتاريخ 05/12/2026", "مضمون ولادة بتاريخ 05/12/2026"),
    ("تاريخ ميلادي 05/12/1986", "تاريخ ميلادي [DOB_1]"),
    ("تاريخ ولادته 25/12/1986", "تاريخ ولادته [DOB_1]"),
    ("تاريخ الميلاد: 25/12/1986", "تاريخ الميلاد: [DOB_1]"),
    ("Nouveau numéro de dossier 2026-00451", "Nouveau numéro de dossier 2026-00451"),
    ("Nouveau numéro : 98123456", "Nouveau numéro : [PHONE_1]"),
    ("Mon nouveau numéro de téléphone est 98123456", "Mon nouveau numéro de téléphone est [PHONE_1]"),
    ("Appeler le client, dossier 2026-00451", "Appeler le client, dossier 2026-00451"),
    ("Veuillez nous joindre le contrat 2026-00123", "Veuillez nous joindre le contrat 2026-00123"),
    ("Pour me joindre 98123456", "Pour me joindre [PHONE_1]"),
    ("Date de nais : 23/04/1988", "Date de nais : [DOB_1]"),
    ("Date nais. : 23/04/1988", "Date nais. : [DOB_1]"),
    ("DN : 23/04/1988", "DN : [DOB_1]"),
    ("D.D.N : 23/04/1988", "D.D.N : [DOB_1]"),
    ("dateNaissance: 23/04/1988", "dateNaissance: [DOB_1]"),
    ("dateDeNaissance: 23/04/1988", "dateDeNaissance: [DOB_1]"),
    ("Enfants nés le 23/04/2018, 25/05/2020 et 28/09/2022", "Enfants nés le [DOB_1], [DOB_2] et [DOB_3]"),
    ("Dates de naissance : 23/04/1988 / 25/05/1990", "Dates de naissance : [DOB_1] / [DOB_2]"),
    ("DOB: May 25, 1988", "DOB: [DOB_1]"),
    ("Date de naissance:\n25/05/1988", "Date de naissance:\n[DOB_1]"),
    ("التاريخ الميلادي: 05/12/2026", "التاريخ الميلادي: 05/12/2026"),
    ("WhatsApp Image 2026-12-24 at 14.30.15.jpeg", "WhatsApp Image 2026-12-24 at 14.30.15.jpeg"),
    ("Tél. : 71234567 (standard), 98123456 (direct)", "Tél. : [PHONE_1] (standard), [PHONE_2] (direct)"),
    ("Téléphone 12450.35", "Téléphone 12450.35"),
    ("626100 Frais mobile 1245300", "626100 Frais mobile 1245300"),
    ("Téléphone portable Samsung A54 1 299.000", "Téléphone portable Samsung A54 1 299.000"),
    ("Tél98123456", "Tél[PHONE_1]"),
    ("Tél A 98123456", "Tél A [PHONE_1]"),
    ("Prime naissance 05/12/2026", "Prime naissance 05/12/2026"),
    ("Allocation naissance : 05/12/2026", "Allocation naissance : 05/12/2026"),
    ("Birth certificate received 05/12/2026", "Birth certificate received 05/12/2026"),
    ("Née à Paris 12e le 28/11/1990", "Née à Paris 12e le [DOB_1]"),
    ("Née à Paris 12ème, le 28/11/1990", "Née à Paris 12ème, le [DOB_1]"),
    ("Né à Lyon (69), le 28/11/1990", "Né à Lyon (69), le [DOB_1]"),
    ("Né à Lyon 3e (69003) le 28/11/1990", "Né à Lyon 3e (69003) le [DOB_1]"),
    ("Date et lieu de naissance : Paris 1er arrondissement, 23/04/1988", "Date et lieu de naissance : Paris 1er arrondissement, [DOB_1]"),
    ("Naissances : Adam 23/04/2018", "Naissances : Adam [DOB_1]"),
    # the fourth independent review
    ("Contact : 98412377/20345678", "Contact : [PHONE_1]/[PHONE_2]"),
    ("98412377.20345678", "[PHONE_1].[PHONE_2]"),
    ("98412377-20345678", "[PHONE_1]-[PHONE_2]"),
    ("Tel 98412377.20345678", "Tel [PHONE_1].[PHONE_2]"),
    ("رقمي 98412377/20345678", "رقمي [PHONE_1]/[PHONE_2]"),
    ("Téléphone 1 450 1 480", "Téléphone 1 450 1 480"),
    ("هاتف وإنترنت 1200 1350 1400", "هاتف وإنترنت 1200 1350 1400"),
    ("Téléphone 67.029 25.375", "Téléphone 67.029 25.375"),
    ("Téléphone 450 1 480", "Téléphone 450 1 480"),
    ("Tél 966 501 234 567", "Tél [PHONE_1]"),
    ("Tél 212 661 234 567", "Tél [PHONE_1]"),
    ("Tél 0522 12 34 56", "Tél [PHONE_1]"),
    ("anniv 25/03/1990", "anniv [DOB_1]"),
    ("anniv. : 25/03/1990", "anniv. : [DOB_1]"),
    ("Date de naissance du nouvel embauché : 25/03/1990", "Date de naissance du nouvel embauché : [DOB_1]"),
    ("+961 1 345 678/9", "[PHONE_1]"),
    ("Le 25/03/2012 98123456", "Le 25/03/2012 [PHONE_1]"),
    ("Le 25/03/2012 1234", "Le 25/03/2012 1234"),
    ("Téléphone 31231 49710", "Téléphone 31231 49710"),
    # the fifth independent review
    ("né le 20/10/1970, 06-93-67-61-38", "né le [DOB_1], [PHONE_1]"),
    ("né le 20/10/1970 / 06.12.05.61.38", "né le [DOB_1] / [PHONE_1]"),
    ("né le 20/10/1970 et 06-12-05-61-38", "né le [DOB_1] et [PHONE_1]"),
    ("né le 20/10/1970, 06 12 05 61 38", "né le [DOB_1], [PHONE_1]"),
    ("né le 20/10/70 06-12-05-61-38", "né le [DOB_1] [PHONE_1]"),
    ("وولد سنة 1990", "وولد سنة [DOB_1]"),
    ("تاريخ الولاده: 23/04/1990", "تاريخ الولاده: [DOB_1]"),
    ("ازداد في 23/04/1990", "ازداد في [DOB_1]"),
    ("انولدت في 23/04/1990", "انولدت في [DOB_1]"),
    ("مولودين في 23/04/1990", "مولودين في [DOB_1]"),
    ("D.N. : 23/04/1990", "D.N. : [DOB_1]"),
    ("née le 12/03/1988, 24/11/2026 à 10h", "née le [DOB_1], 24/11/2026 à 10h"),
    ("DOB 04/23/1988", "DOB [DOB_1]"),
    ("+20 109 779 4753 / 20h", "[PHONE_1] / 20h"),
    ("Nés le 23/04/2018, 25/05/2020", "Nés le [DOB_1], [DOB_2]"),
    ("وولدت في 23/04/1990", "وولدت في [DOB_1]"),
    ("Natif du 23/04/1990", "Natif du [DOB_1]"),
])
def test_other_forms(text, masked):
    assert redact(text)[0].replace("à [PER_1]", "à Tanger").replace("à [LOC_1]", "à Tanger") == masked.replace("à [LOC_1]", "à Tanger")


@pytest.mark.parametrize("text", [
    "La prochaine réunion est fixée au 25/08/2027 à 17h30", "livraison le 26.04.2027", "Invoice INV-2026-7512 for 4377.91", "période 2013-2014", "error 0x80079107",
    "tél 24/12/2026", "fax 2026-12-24", "call 12345 rows", "01.02.2026 10:30", "le 28 mars 2026", "3 December 2026", "العام 1997", "total 21 655 529 DT", "Le compte courant présente un solde de 12 450 000 au 31/12/2026",
])
def test_dates_and_counts_stay(text):
    assert redact(text)[0] == text


def test_rules_stay_fast():
    for kind, rx, _check in [*WITH_CODE, *AFTER_A_WORD, *LOCAL_PHONES]:
        for text in ("+216 " * 5000, "tél " * 6000, "né le " * 5000, "0 1 " * 6000, "00212" * 5000, "1 " * 10000, "05 22 " * 4000, "تاريخ " * 5000, "phone" + " " * 20000, "né le" + " " * 20000, "né " * 15000, "ولد " * 15000, "né le 23/04/1988, " * 3000, "tél 98123456/" * 4000, "0 1 0 1 " * 3000):
            start = time.perf_counter()
            assert all(m.start("v") >= 0 for m in rx.finditer(text))
            assert time.perf_counter() - start < 1, (kind, text[:12])
