"""Company, tax, social security, employee and account numbers next to their label. Every number here is invented."""
import random
import re
import sys
import time
from pathlib import Path

import pytest

from gateway.pii import detect, redact
from gateway.rules.labelled_numbers import LABELLED_NUMBERS

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "integrations" / "mcp_server"))
from integrations.agent_core import find  # noqa: E402
from tables import table_spans  # noqa: E402


@pytest.mark.parametrize("text, kind, value", [
    # Tunisia
    ("Matricule fiscal : 1234567/A/B/M/000", "TAXID", "1234567/A/B/M/000"),
    ("MF : 1234567 A B M 000", "TAXID", "1234567 A B M 000"),
    ("المعرف 1234567C، كلمة العبور", "TAXID", "1234567C"),
    ("Payeur : X, identifiant 1234567C/M/000", "TAXID", "1234567C/M/000"),
    ("N° CNSS : 12345678-90", "SOCIALID", "12345678-90"),
    ("matricule CNSS 12 345 678 90", "SOCIALID", "12 345 678 90"),
    ("رقم الانخراط بالصندوق: 123456-78", "SOCIALID", "123456-78"),
    ("رقم السجل الوطني للمؤسسات: 1234567W", "COMPANYID", "1234567W"),
    # France
    ("SIRET 123 456 789 00012, c'est juste ?", "COMPANYID", "123 456 789 00012"),
    ("SIREN : 123456789", "COMPANYID", "123456789"),
    ("N° TVA intracommunautaire : FR 32 123 456 789", "TAXID", "FR 32 123 456 789"),
    ("N° de sécurité sociale : 1 85 02 2A 116 025 61", "SOCIALID", "1 85 02 2A 116 025 61"),
    ("S21.G00.30.001,'1850275116025'", "SOCIALID", "1850275116025"),
    ("compte URSSAF 117000001234567890", "SOCIALID", "117000001234567890"),
    ("RIB : 30004 00800 0001A345678 53", "RIB", "30004 00800 0001A345678 53"),
    # Morocco
    ("ICE : 001525713001164", "COMPANYID", "001525713001164"),
    ("RC 326084 Casablanca", "COMPANYID", "326084"),
    ("IF : 74177894", "TAXID", "74177894"),
    ("immatriculé à la CNSS sous le 123456789", "SOCIALID", "123456789"),
    # Algeria
    ("NIF: 001216098765432", "TAXID", "001216098765432"),
    ("NIS : 0 990 1601 23456 78", "COMPANYID", "0 990 1601 23456 78"),
    ("A.I : 16012345678", "COMPANYID", "16012345678"),
    ("inscrite au 16/00-1234567 B 20", "COMPANYID", "16/00-1234567 B 20"),
    ("CCP 1234567 clé 89", "ACCOUNT", "1234567 clé 89"),
    ("رقم الضمان الاجتماعي للعامل 851234567890", "SOCIALID", "851234567890"),
    # the other Arab countries, same words
    ("ورقمي الضريبي ٤٤٨٥٨٠٧٥٨١", "TAXID", "٤٤٨٥٨٠٧٥٨١"),
    ("رقم البطاقه الضريبيه 850436740", "TAXID", "850436740"),
    ("السجل التجاري: 1010123456", "COMPANYID", "1010123456"),
    ("حولي على waelg@instapay", "ACCOUNT", "waelg@instapay"),
    # employees and accounts
    ("Matricule : 4521, service paie", "STAFFID", "4521"),
    ("matricule E-3845", "STAFFID", "E-3845"),
    ("My employee number is BS5691", "STAFFID", "BS5691"),
    ("الرقم الوظيفي: 20931", "STAFFID", "20931"),
    ("account number 373574374", "ACCOUNT", "373574374"),
    ("رقم الحساب eg183714219875811076613209293 باسم سارة", "IBAN", "eg183714219875811076613209293"),
    ("رقم الحساب 1985007903", "ACCOUNT", "1985007903"),
    ("CCP : 1234567 CLE : 89", "ACCOUNT", "1234567 CLE : 89"),
    ("الرقم الضريبى 850436740", "TAXID", "850436740"),
    ("الفاتورة بدها رقم الضريبة، هيو 788112601", "TAXID", "788112601"),
    ("https://registry.example/extract?cr=265571", "COMPANYID", "265571"),
    ("ICE 001525713 000071", "COMPANYID", "001525713 000071"),
    ("employee Ali (EMP-20931)", "STAFFID", "EMP-20931"),
    ("mon compte 1234567890 est bloqué", "ACCOUNT", "1234567890"),
    ("virement vers 007 780 0001205000005349 10", "RIB", "007 780 0001205000005349 10"),
    # the number first, the label after it
    ("850436740 est le numéro fiscal du client", "TAXID", "850436740"),
    ("123456789 est le SIREN du client", "COMPANYID", "123456789"),
    ("E-3845 est le matricule de Ali", "STAFFID", "E-3845"),
    ("1985007903 هو رقم الحساب", "ACCOUNT", "1985007903"),
    ("1234567890 est mon n° CNSS", "SOCIALID", "1234567890"),
    ("5585918073 هو رقم الاشتراك في التأمينات", "SOCIALID", "5585918073"),
    ("8302160584 est mon numéro CNSS", "SOCIALID", "8302160584"),
    # label on one line, number on the next, as in text copied from a PDF
    ("SIREN\n747090264\nPériode", "COMPANYID", "747090264"),
    ("المعرف الداخلي\nE-5418", "STAFFID", "E-5418"),
    # in a link
    ("https://espace.example.tn/releve?assure=5063201954&annee=2026", "SOCIALID", "5063201954"),
    ("https://impots.example/quittance?mf=87591268&annee=2026", "TAXID", "87591268"),
])
def test_found_whole_next_to_its_label(text, kind, value):
    found = {(e.type, e.value) for e in detect(text)}
    assert (kind, value) in found
    assert value not in redact(text)[0]


@pytest.mark.parametrize("text", [
    "Le compte 421 « Personnel - rémunérations dues » et le compte 42100000 sont soldés.",
    "Compte 6411 : 12 345,67 €, compte 512000 : 9 876,54 €",
    "La cotisation CNSS est de 9,18 % depuis 2023 ; CNSS T4 2026 : 7 650,189",
    "Déclaration CNSS à déposer avant le 15/04/2026",
    "Responsabilité civile : RC 2 000 000 € par sinistre",
    "RC 2025 reste à publier",
    "TVA 19 % : 130 329,18",
    "Votre SIRET doit compter 14 chiffres, le SIREN 9.",
    "Le matricule fiscal est obligatoire sur les factures depuis 2016.",
    "المعرف الجبائي إجباري منذ 2016",
    "نسبة الضمان الاجتماعي 9.18% قبل 2026/04/15",
    "Note 13 ice 1556 fr 12",
    "Compte rendu de la réunion du 12 mars 2026, 45 personnes",
    "رقم التتبع MF178208427CN لم يتحدث",
    "IF 2024 > 2023 THEN 1",
    "Attestation CNSS 2025/2026, RC 2025-26, الضمان الاجتماعي 2025/2026",
    "Salaire net NIS 4500, CR 1250000 DR 1250000",
    "IF amount >= 1000000 THEN",
    "MF 1250000 DT, IF du mois : 125000 DH, CNSS 1250000 millimes, GOSI 1250000 SAR",
    "assurance RC 1200, RC professionnelle 150000",
    "La CNSS compte 2 300 000 affiliés, matricule 125 salariés",
    "CNSS décret 2002-916, CNSS article 12345",
    "n° de tva : déclaration 01/2026",
    "تعود آخر الأرقام إلى 240 من السكان",
    "Le n° EMP n'est pas rempli, 20 lignes",
    "12345678 est le total de la colonne",
    "worker 1234 started, 350 employees, employee count 1200, staff: 200 people",
])
def test_accountants_numbers_that_identify_nobody_stay(text):
    assert not [e for e in detect(text) if e.type in {"TAXID", "COMPANYID", "SOCIALID", "STAFFID", "ACCOUNT", "RIB"}]


def test_check_digits_decide_without_a_label():
    kinds = lambda text: [e.type for e in detect(text)]  # noqa: E731
    assert kinds("FR 32 123 456 789") == ["TAXID"] and "TAXID" not in kinds("FR 33 123 456 789")
    assert kinds("001525713001164") == ["COMPANYID"] and "COMPANYID" not in kinds("001525713001165")
    assert kinds("73282932000074".replace("732829320", "732 829 320 ")) == ["COMPANYID"]   # SIRET with spaces


def test_every_rule_has_its_value_group_and_stays_fast():
    for kind, rx, _check in LABELLED_NUMBERS:
        assert "v" in rx.groupindex, kind
        for text in ("CNSS " * 4000, "12 " * 6000, "matricule n° de l'employé " * 800, "رقم " * 5000, "N° " * 6000, "\n" * 20000, "A1-" * 6000, "1 " * 8000, "123 " * 5000,
                     "12345678" + " " * 20000, "1 250,000 " * 2000):
            start = time.perf_counter()
            assert all(m.start("v") >= 0 for m in rx.finditer(text))
            assert time.perf_counter() - start < 1, (kind, re.sub(r"\s+", " ", text[:20]))


@pytest.mark.parametrize("text, hidden", [
    ("Matricule\tNom\tN° CNSS\tNet\n412\tHamdi\t1234567890\t980,500\n7\tZoghlami\t2234567890\t1 020,100\n", ["412", "7", "1234567890", "2234567890"]),
    ("Société;SIREN;RC;IF\nAlpha;123456789;55210;4455667\nBeta;223456789;88310;7755661\n", ["123456789", "55210", "4455667", "88310", "7755661"]),
    ("| الأجير | رقم الضمان الاجتماعي | الرقم الوظيفي |\n|---|---|---|\n| أ | 123456789 | 88 |\n| ب | 223456789 | 91 |\n", ["123456789", "88", "223456789", "91"]),
    ("المالك,السجل التجاري,النشاط\nأ,11916,بقالة\nب,54037,مخبز\n", ["11916", "54037"]),
])
def test_pasted_tables_are_read_by_their_column_titles(text, hidden):
    assert set(hidden) <= {text[a:b] for _kind, a, b in table_spans(text, "full", [])}


def test_other_columns_of_an_accountant_stay():
    text = "Compte\tLibellé\tSolde\n4432\tRémunérations dues\t55 962,93\n4441\tCaisse nationale\t12 423,50\n5141\tBanques\t150 062,18\n"
    assert table_spans(text, "full", []) == []


@pytest.mark.parametrize("text, masked", [
    # the amount after the number stays whole: "[SOCIALID_1] 500,000 DT" would be a wrong amount
    ("CNSS 1234567890 2 500,000 DT net", "CNSS [SOCIALID_1] 2 500,000 DT net"),
    ("CNSS 12345678-90 1 250,000", "CNSS [SOCIALID_1] 1 250,000"),
    ("MF 1234567 2 450,000 DT", "MF [TAXID_1] 2 450,000 DT"),
    ("compte 1234567890 12 500,00 €", "compte [ACCOUNT_1] 12 500,00 €"),
    ("SIREN 123456789 1 200 €", "SIREN [COMPANYID_1] 1 200 €"),
    ("matricule 412 2 350,000 DT", "matricule [STAFFID_1] 2 350,000 DT"),
    ("CNSS 1234567890 26 jours", "CNSS [SOCIALID_1] 26 jours"),
    ("CNSS : 12 345 678 900 DT", "CNSS : 12 345 678 900 DT"),
    # an IBAN with a wrong check digit is still one value
    ("RIB MA64 0115 1900 0001 2050 0053 4921", "RIB [IBAN_1]"),
    # another label begins after the comma
    ("MF non reçu, RIB 08006012345678901234", "MF non reçu, RIB [RIB_1]"),
    # a value that is already masked
    ("matricule : [DM_STAFFID_123]", "matricule : [DM_STAFFID_123]"),
])
def test_the_text_around_the_number_stays(text, masked):
    assert redact(text)[0] == masked


@pytest.mark.parametrize("text, masked", [
    # a label of capitals after the number is not its key letter
    ("MF : 1234567\nCIN : AB123456", "MF : [TAXID_1]\n[NATID_1]"),
    ("MF 1234567 DOB 12/05/1985", "MF [TAXID_1] [DOB_1]"),
    ("MF 1234567 TEL 987 654 32", "MF [TAXID_1] TEL [PHONE_1]"),
    ("IF 1234567 ICE 001 525 713 000 047", "IF [TAXID_1] ICE [COMPANYID_1]"),
    ("MF 1234567 ABM 000", "MF [TAXID_1]"),
    ("MF: 1234567a/b/m/000", "MF: [TAXID_1]"),
    ("M.F. 1234567-A-M-000", "M.F. [TAXID_1]"),
    # e-mail addresses, plates, IBANs and phones stay in one piece
    ("matricule 4512@example.tn", "matricule [EMAIL_1]"),
    ("Matricule véhicule 136 تونس 3518", "Matricule véhicule [PLATE_1]"),
    ("matricule 136 TU 3518", "matricule [PLATE_1]"),
    ("matricule 12345-A-67", "matricule [STAFFID_1]"),
    ("MF / IBAN : FR76 3000 3036 2000 0202 1690 705", "MF / IBAN : [IBAN_1]"),
    ("RIB 12345678901234567890 98 765 432", "RIB [RIB_1] [PHONE_1]"),
    # something else after the number
    ("SIREN 732829320 01/01/2024", "SIREN [COMPANYID_1] 01/01/2024"),
    ("SIREN 732 829 320 150,00 €", "SIREN [COMPANYID_1] 150,00 €"),
    ("Matricule 4512 1 enfant à charge", "Matricule [STAFFID_1] 1 enfant à charge"),
    ("matricule 4512 01234567", "matricule [STAFFID_1] [NATID_1]"),
    # lists
    ("matricules 4512, 4513 et 4517", "matricules [STAFFID_1], [STAFFID_2] et [STAFFID_3]"),
    ('{"matricules":[4512,4513,4514]}', '{"matricules":[[STAFFID_1],[STAFFID_2],[STAFFID_3]]}'),
    ("الأرقام الوظيفية: 4512، 4513", "الأرقام الوظيفية: [STAFFID_1]، [STAFFID_2]"),
    ("Numéros CNSS : 12345678-90, 12345679-91 et 3 autres", "Numéros CNSS : [SOCIALID_1], [SOCIALID_2] et 3 autres"),
    ("matricule 4512, 1 250,000 DT, 26 jours", "matricule [STAFFID_1], 1 250,000 DT, 26 jours"),
    # the hyphens of Word and PDF files, and a key set apart
    ("CNSS 12345678\u201190", "CNSS [SOCIALID_1]"),
    ("CNSS 12345678 \u2013 90", "CNSS [SOCIALID_1]"),
    ("CNSS 12345678 clé 90", "CNSS [SOCIALID_1]"),
    ("matricule TN-HR-4512", "matricule [STAFFID_1]"),
    # the number first
    ("732 829 320 RCS Paris", "[COMPANYID_1] RCS Paris"),
    ("4512 (matricule)", "[STAFFID_1] (matricule)"),
    # words, labels, amounts, dates and places after the number stay as they are
    ("MF 1234567 - TEL 216 71 234 567", "MF [TAXID_1] - TEL [PHONE_1] 567"),
    ("RC 526669 - RIB 082 0360 0050 4012 3456 78", "RC [COMPANYID_1] - RIB [RIB_1]"),
    ("RC 526669. RC n° 403851", "RC [COMPANYID_1]. RC n° [COMPANYID_2]"),
    ("RC 526669 - ICE 001234567000012", "RC [COMPANYID_1] - ICE [COMPANYID_2]"),
    ("MF 1234567B/N.I.F 430627336599943", "MF [TAXID_1]/N.I.F [TAXID_2]"),
    ("RC 526669. Le gérant est absent", "RC [COMPANYID_1]. Le gérant est absent"),
    ("السجل التجاري 433078. تم الدفع", "السجل التجاري [COMPANYID_1]. تم الدفع"),
    ("CNSS 1234567890 - 57 462 DA", "CNSS [SOCIALID_1] - 57 462 DA"),
    ("CNSS 1234567890 - 1 250,000 DT", "CNSS [SOCIALID_1] - 1 250,000 DT"),
    ("SIRET 73282932000074 - 1 250,00 €", "SIRET [COMPANYID_1] - 1 250,00 €"),
    ("CNSS 1234567890 - 08/12/2026", "CNSS [SOCIALID_1] - 08/12/2026"),
    ("RC 12345 - 75001 Paris", "RC [COMPANYID_1] - 75001 Paris"),
    ("RC 123456 - 98 123 456", "RC [COMPANYID_1] - [PHONE_1]"),
    ("MF 1234567/A/M/000 1 250,000 DT", "MF [TAXID_1] 1 250,000 DT"),
    ("matricule 4512, 2026", "matricule [STAFFID_1], 2026"),
    ("Matricule 4512, 1850 brut", "Matricule [STAFFID_1], 1850 brut"),
    ("Matricule 4512;1850;1420;430", "Matricule [STAFFID_1];1850;1420;430"),
    ("matricule 4512, 1250 pièces", "matricule [STAFFID_1], 1250 pièces"),
    ("RC 12345, 75001 Paris", "RC [COMPANYID_1], 75001 Paris"),
    ("matricules 4512 - 4513 - 4517", "matricules [STAFFID_1] - [STAFFID_2] - [STAFFID_3]"),
    ("RC 326084 et 326085", "RC [COMPANYID_1] et [COMPANYID_2]"),
    ("Part salarié 1250", "Part salarié 1250"),
    ("Coût employé 3200 par mois", "Coût employé 3200 par mois"),
    ("Codes paie : 1000, 2000 et 3000", "Codes paie : 1000, 2000 et 3000"),
    ("Mat 1200 g/m2", "Mat 1200 g/m2"),
    ("Charges 1250000 (CNSS)", "Charges 1250000 (CNSS)"),
    ("Montant 1250 (matricule 4512)", "Montant 1250 (matricule [STAFFID_1])"),
    ("Patente 350000", "Patente 350000"),
    ("AMO 1250000", "AMO 1250000"),
    ("matricule 4512-Salaire 1200", "matricule [STAFFID_1]-Salaire 1200"),
    ("matricule 4512-A", "matricule [STAFFID_1]"),
    ("732829320 (SIREN)", "[COMPANYID_1] (SIREN)"),
    # two labels before one number, more lists
    ("Mon matricule et ma carte 4532 0151 1283 0366", "Mon matricule et ma carte [CARD_1]"),
    ("SIRET et carte : 4532 0151 1283 0366", "SIRET et carte : [CARD_1]"),
    ("4512 est mon matricule, 4532 0151 1283 0366 est ma carte", "[STAFFID_1] est mon matricule, [CARD_1] est ma carte"),
    ("4512 هو الرقم الوظيفي و 4532 0151 1283 0366 بطاقتي", "[STAFFID_1] هو الرقم الوظيفي و [CARD_1] بطاقتي"),
    ("RC et RIB : 08 006 0123456789012 34", "RC et RIB : [RIB_1]"),
    ("RC et IBAN : FR76 3000 6000 0112 3456 7890 189", "RC et IBAN : [IBAN_1]"),
    ("رقم الموظف ورقم الهاتف 98123456", "رقم الموظف ورقم الهاتف [PHONE_1]"),
    ("Les matricules 4512, 4513 et 4517 sont absents", "Les matricules [STAFFID_1], [STAFFID_2] et [STAFFID_3] sont absents"),
    ("CNSS 123456789 et 123456780 sont à jour", "CNSS [SOCIALID_1] et [SOCIALID_2] sont à jour"),
    ("أرقام الموظفين 4512 و 4513 غائبون", "أرقام الموظفين [STAFFID_1] و [STAFFID_2] غائبون"),
    ("matricules => [4512, 4513]", "matricules => [[STAFFID_1], [STAFFID_2]]"),
    ("matricule 4512 / 4513", "matricule [STAFFID_1] / [STAFFID_2]"),
    ("ICE 001234567000045, 001234568000046", "ICE [COMPANYID_1], [COMPANYID_2]"),
    ("MF 1926773 T M.F\t0290028T", "MF [TAXID_1] M.F\t[TAXID_2]"),
    ("MF 1926773T ب.ت.و 08123456", "MF [TAXID_1] ب.ت.و [NATID_1]"),
    ("CNSS 1234567890 1 250 د", "CNSS [SOCIALID_1] 1 250 د"),
    ("03/11/2024 – 5 211 DT", "03/11/2024 – 5 211 DT"),
    ("10.09.2026 – 7808,32 EUR", "10.09.2026 – 7808,32 EUR"),
    ("Tél 71‑234‑567", "Tél [PHONE_1]"),
    ("MF 1234567A/M/123", "MF [TAXID_1]"),
    ("MF 1448221/M/DM/000", "MF [TAXID_1]"),
    ("CNSS 12345678 - 90.", "CNSS [SOCIALID_1]."),
    ("N° Sécurité sociale 2620233780507 32 173,33 h", "N° Sécurité sociale [SOCIALID_1] 173,33 h"),
    ("NIR 2 09 08 48 920 294 79 520,000 DT", "NIR [SOCIALID_1] 520,000 DT"),
    ("NIR 2 09 08 48 920 294 26 jours", "NIR [SOCIALID_1] 26 jours"),
    ("CNSS 1234567890 2026-08-22", "CNSS [SOCIALID_1] 2026-08-22"),
    ("MF 0070193 Y N° sécu 1234567890", "MF [TAXID_1] N° sécu [SOCIALID_1]"),
    ("Matricule 71931 و 06/2026", "Matricule [STAFFID_1] و 06/2026"),
    ("compte 25 397 7039810293184 11 649,360", "compte [RIB_1] 649,360"),
    ("RIB 0827 5911 8478 9405 5752. 04/10/2025", "RIB [RIB_1]. 04/10/2025"),
    ("المعرف الجبائي 0415189 D - E-mail", "المعرف الجبائي [TAXID_1] - E-mail"),
    ("CNSS 1 250,500", "CNSS 1 250,500"),
    # a phone, a card, an amount or a date after the label or a slash
    ("le numéro du salarié : 0661 23 45 67", "le numéro du salarié : [PHONE_1]"),
    ("رقم العامل: 0550 12 34 56", "رقم العامل: [PHONE_1]"),
    ("Matricule : 0612 345 678", "Matricule : [PHONE_1]"),
    ("Staff number: (212) 555-0147", "Staff number: [PHONE_1]"),
    ("Matricule 4521/98 123 456", "Matricule [STAFFID_1]/[PHONE_1]"),
    ("RC 1010123456/0550 12 34 56", "RC [COMPANYID_1]/[PHONE_1]"),
    ("RC 125478/1 250,500 DT", "RC [COMPANYID_1]/1 250,500 DT"),
    ("RC 1010123456/12/03/2019", "RC [COMPANYID_1]/12/03/2019"),
    ("Matricule 4521 4974 0123 4567 8907", "Matricule [RIB_1]"),
    ("N° employeur : 1234567/A/M/000", "N° employeur : [SOCIALID_1]"),
    ("SIREN/SIRET : 552 100 349 000 24", "SIREN/SIRET : [COMPANYID_1]"),
    ("TVA DE123456789 compte 0351835984788", "TVA [TAXID_1] compte [ACCOUNT_1]"),
    ("matricules 4512 et 4513 1 250,000 DT", "matricules [STAFFID_1] et [STAFFID_2] 1 250,000 DT"),
    ("SIRET 73282932000074 01 42 68 53 00", "SIRET [COMPANYID_1] [PHONE_1]"),
    ("Matricule 4521 - 05 22 36 54 78", "Matricule [STAFFID_1] - [PHONE_1]"),
    ("CNSS 1023654789\n055 123 4567", "CNSS [SOCIALID_1]\n[PHONE_1]"),
    ("CNSS 145263-78 / 05.22.36.54.78", "CNSS [SOCIALID_1] / [PHONE_1]"),
    ("NIR 1 85 05 2A 006 084 36", "NIR [SOCIALID_1]"),
    ("RC 125478 05 22 36 54 78", "RC [COMPANYID_1] [PHONE_1]"),
    ("MF 1234567A - 055 123 4567", "MF [TAXID_1] - [PHONE_1]"),
    ("SIREN 552 100 349 - 98 123 456", "SIREN [COMPANYID_1] - [PHONE_1]"),
    ("N° SS : 2 84 07 75 112\n045 69", "N° SS : [SOCIALID_1]"),
    # what the older rules hide stays hidden, whatever label stands before it
    ("Salarié n° 0661 234567", "Salarié n° [PHONE_1]"),
    ("N° agent commercial : 0033 6 12 34 56 78", "N° agent commercial : [PHONE_1]"),
    ("رقم الموظف: 0100 123 4567", "رقم الموظف: [PHONE_1]"),
    ("Mle 00212 661 23 45 67", "Mle [PHONE_1]"),
    ("Tél 98 123 456–rania@medina.tn", "Tél [PHONE_1]–[EMAIL_1]"),
    ("rania@medina.tn–98 123 456", "[EMAIL_1]–[PHONE_1]"),
    ("4539148803436467–98 123 456", "[CARD_1]–[PHONE_1]"),
    ("CNSS 1234567 M. Karim Trabelsi", "CNSS [SOCIALID_1] [PER_1]"),
    ("Mle 4512/M. Karim Trabelsi", "Mle [STAFFID_1]/[PER_1]"),
    ("RC : en cours, 1250 avenue Habib Bourguiba 8000 Nabeul", "RC : en cours, [LOC_1]"),
    ("RC et compte bancaire : 08 006 012345678901234", "RC et compte bancaire : [COMPANYID_1] [CARD_1]"),
    ("s.gharbi-EMP204@societe.com.tn", "[EMAIL_1]"),
    ("NSSF: 4.500.000 LL", "NSSF: 4.500.000 LL"),
    ("الضمان الاجتماعي 1.250.000 ل.ل", "الضمان الاجتماعي 1.250.000 ل.ل"),
    ("CNPS : 125 000 F CFA", "CNPS : 125 000 F CFA"),
    ("CNSS LBP 4500000", "CNSS LBP 4500000"),
    ("=IF(BRUT>250000,1)", "=IF(BRUT>250000,1)"),
    ("Affilié CNSS le 12 03 2026", "Affilié CNSS le 12 03 2026"),
    ("0600 TU 03/01/2027", "0600 TU 03/01/2027"),
    ("paie_2026-02-03-04-05-06.csv", "paie_2026-02-03-04-05-06.csv"),
    ("MF 1234567/A/M/000 M. Ali Ben Salah", "MF [TAXID_1] [PER_1]"),
    ("رقم الموظف: 0100  123  4567", "رقم الموظف: [PHONE_1]"),
    ("GOSI: SAR 125000", "GOSI: SAR 125000"),
    ("Employee ID 784  1987  1234567  1, visa", "Employee ID [CARD_1], visa"),
    ("MF : contact@topnet.tn 71 234 567", "MF : [EMAIL_1] [PHONE_1]"),
    ("Employee ID: j.smith@mail365.com", "Employee ID: [EMAIL_1]"),
    ("Salarié n° 0661 234567 J. Dupont", "Salarié n° [PHONE_1] J. Dupont"),
    ("Salarié n° 0661 234567 H. Trabelsi", "Salarié n° [PHONE_1] H. [PER_1]"),
    ("Salarié n° 0661 234567 Da Silva Maria", "Salarié n° [PHONE_1] [PER_1] Maria"),
    ("رقم الموظف 0661 234567 د. سنية الطرابلسي", "رقم الموظف [PHONE_1] د. [PER_1]"),
    ("Matricule 9821-4563 H. Trabelsi", "Matricule [STAFFID_1] H. [PER_1]"),
    ("Plaque 123 TUN 4567/Renault Clio", "Plaque [PLATE_1]/Renault Clio"),
    ("Matricule 4567 TUN 123", "Matricule [PLATE_1]"),
    ("SIREN 136 تونس 4221/19/09/2024", "SIREN [PLATE_1]/19/09/2024"),
    ("Matricule 4567 تونس 123", "Matricule [PLATE_1]"),
    ("Matricule : (524) 555-1016 2021-02-25", "Matricule : [PHONE_1] 2021-02-25"),
    ("Compte 1 72 06 63 845 147 69 $1,678.85", "Compte [ACCOUNT_1] $1,678.85"),
    ("Salarié n° Sonia TRABELSI Employee ID 2023-06-24", "Salarié n° [PER_1] TRABELSI Employee ID 2023-06-24"),
    ("CNSS 1234567890 26 J", "CNSS [SOCIALID_1] 26 J"),
    ("CNSS 1234567890 12 500 DA", "CNSS [SOCIALID_1] 12 500 DA"),
    ("CNSS 1234567890 1 250 د.ج", "CNSS [SOCIALID_1] 1 250 د.ج"),
    ("المعرف الجبائي : 4410 3348905/A/M/000", "المعرف الجبائي : 4410 [TAXID_1]"),
    ("رقم الحساب 847 040 110  6061325/A/M/000", "رقم الحساب [ACCOUNT_1]  [TAXID_1]"),
    ("véhicule 254 TUN 8417/57 boulevard de la Liberté", "véhicule [PLATE_1]/[LOC_1]"),
    ("رقم الموظف 0661 234567 نهج مرسيليا", "رقم الموظف [PHONE_1] [LOC_1]"),
    ("Matricule 145 cité El Khadra Tunis", "Matricule [LOC_1]"),
    ("RC 05241416/0601-584175", "RC [COMPANYID_1]/[PHONE_1]"),
    ("Matricule 4903/Mr Sonia Mansouri", "Matricule [STAFFID_1]/[PER_1]"),
    ("RC 556 862 951 00002 2 76 07 41 313 301 40", "RC [COMPANYID_1] [NATID_1]"),
    ("Matricule 4512, avenue de France", "Matricule [LOC_1]"),
    ("Tax ID: 7404235D Mr Peter Olsen", "Tax ID: [TAXID_1] [PER_1]"),
    ("CNSS carte 4532 0151 1283 0366 798,29 €", "CNSS carte [CARD_1] 798,29 €"),
    ("Employee ID 53 025,97 EUR", "Employee ID 53 025,97 EUR"),
    ("Portable,تاريخ الولادة,RCS\n052 947 5783,21", "Portable,تاريخ الولادة,RCS\n[PHONE_1],21"),
    ("N° employé,Passport,SIRET\n2 65 01 11 506 122 47,2817", "N° employé,Passport,SIRET\n[NATID_1],2817"),
    ("GSM,Matricule CNSS\n+966 52 309 1613,81785124", "GSM,Matricule CNSS\n[PHONE_1],[PHONE_2]"),
    ("Social security number,SIREN\n246-10-7990,590", "Social security number,SIREN\n[NATID_1],590"),
    ("N° Sécu,Code TVA\n1720949028250 70,5374000", "N° Sécu,Code TVA\n[NATID_1],5374000"),
    # links
    ("https://impots.example/?matriculeFiscal=1234567A&an=2026", "https://impots.example/?matriculeFiscal=[TAXID_1]&an=2026"),
])
def test_neighbours_lists_and_other_spellings(text, masked):
    assert redact(text)[0] == masked


def test_a_decimal_comma_is_not_the_comma_of_a_table():
    assert table_spans("Matricule 4512 net 950,500 DT", "full", []) == []


@pytest.mark.parametrize("text, hidden", [
    ("المنتج,السعر,الضمان\nثلاجة,900,24 شهر\nغسالة,700,12 شهر\n", set()),                    # warranty, not social security
    ("Item,USD,NIS\nBread,2,7\nOil,12,45\n", set()),                                          # shekels
    ("Milk\nIce\nBread\nEggs\nOlive oil\n", set()),
    ("Fournisseur;NIS;RC\nAlpha;001216098765499;55210\nBeta;001216098765498;4210\n", {"001216098765499", "55210", "001216098765498", "4210"}),
    ("Nom de naissance\tDate et lieu de naissance\tCompte CCP\tCode accès\nGharbi\t14/05/1995 Nabeul\t1234567 89\tsoleil\nHamdi\t02/11/1990 Sousse\t7654321 12\tlune\n",
     {"Gharbi", "14/05/1995 Nabeul", "1234567 89", "soleil", "Hamdi", "02/11/1990 Sousse", "7654321 12", "lune"}),
    ("الاسم\tعدد الانخراط\tتاريخ ومكان الولادة\tرمز العبور\nأحمد\t12345678\t14/05/1995 نابل\tشمس\nعلي\t22345678\t12/05/1995 نابل\tقمر\n",
     {"أحمد", "12345678", "14/05/1995 نابل", "شمس", "علي", "22345678", "12/05/1995 نابل", "قمر"}),
])
def test_titles_with_two_meanings_and_titles_of_personnel_files(text, hidden):
    assert {text[a:b] for _kind, a, b in table_spans(text, "full", [])} == hidden


def test_coding_agents_get_these_numbers_masked_too():
    assert [e.value for e in find("cnss = '1234567890'  # NIF 099916000123456, employee number 20931", "dev")] == ["1234567890", "099916000123456", "20931"]
    assert find("Fixes CR-12345, build 1234567890, worker 1234 started", "dev") == []


def test_the_readme_shows_what_the_code_does():
    for name in ("README.md", "README.fr.md"):
        rows = [row.split(" | ") for row in (ROOT / name).read_text(encoding="utf-8").splitlines() if re.search(r"`\[[A-Z]+_1\]`", row) and row.count(" | ") == 2]
        assert len(rows) > 3
        for _sector, typed, shown in rows:
            if "`" not in typed:
                assert redact(typed)[0] == shown.removesuffix(" |").replace("`", ""), name


VALUES = {   # each value as people type it after its label
    "MF": ("1234567/A/M/000", "1234567A", "7654321 B P 000"), "CNSS": ("1234567890", "12345678-90", "0123456789"), "SIREN": ("123456789", "123 456 789"),
    "SIRET": ("123 456 789 00012", "12345678900012"), "RC": ("326084", "B 123456"), "NIF": ("001216098765432",), "ICE": ("001 525 713 000 023", "001525713000023"),
    "matricule": ("4512", "E-3845", "412"), "RIB": ("08006012345678901234", "08 006 0123456789012 34"), "CIN": ("08123456",), "Tél": ("+216 98 765 432", "71 234 567"),
    "رقم الضمان الاجتماعي": ("1234567890",), "المعرف الجبائي": ("1234567أ/م/000", "1234567"), "الرقم الوظيفي": ("4512",), "رقم الحساب": ("1985007903",),
}
AMOUNTS = ("1 250,000 DT", "980,500", "2 500,00 €", "57 462 DA", "26 jours", "01/03/2026")


def test_two_things_on_one_line_never_cut_each_other():
    """Every labelled value is hidden whole, and an amount or a date beside it is never cut in half: "500,000 DT" for "2 500,000 DT"."""
    rnd, wrong = random.Random(24), []
    for _ in range(3000):
        label, other = rnd.sample(sorted(VALUES), 2)
        value, second = rnd.choice(VALUES[label]), rnd.choice(VALUES[other])
        between, colon = rnd.choice((" ", " - ", ", ", "\n", " / ", "  ", " ; ")), rnd.choice((" ", " : ", ": "))
        amount = label != "Tél" and rnd.random() < .5        # a phone and an amount: known limit of the phone rule
        text = f"{label}{colon}{value}{between}{(rest := rnd.choice(AMOUNTS)) if amount else other + colon + second}"
        masked = redact(text)[0]
        shown = re.sub(r"\[[A-Z]+_\d+\]", "§", masked)
        if any(map(str.isdigit, shown.replace(rest, "", 1) if amount else shown)):
            wrong.append((text, masked))
    assert not wrong, (len(wrong), wrong[:12])


def test_in_code_only_values_written_beside_their_label():
    from integrations.agent_core import find
    for text in ("matricule varchar(255), nom varchar(100)", "if (matricule.length > 4096)", "MATRICULE_MAX = 9999", "matricule not found, retry in 3000 ms",
                 "employee id lookup took 4512 ms", "SIRET check failed at offset 123456", "cnss batch 1234567 rows done", "VALUES (10001, 20000)", "build 12345 (RC)",
                 '{"svc":"commerce-api","msg":"ok","ts":1766570000}', "VAT_CACHE_TTL_MS=86400000", "SIRET_MAX_AGE_MS = 86400000", "fiscal_year_end: 20261231"):
        assert not find(text, "dev"), text
    for text in ("matricule 4512", "siret = 73282932000074", "WHERE matricule IN (4512, 4513, 4517)", '"cnss": "1234567890"', "# SIRET client Dupont: 73282932000099",
                 "matricule fiscal n° 1234567", 'account_number = "31679840"', "<nir>2 94 09 78 019 070 64</nir>",
                 "# numéro de sécu 2 84 09 92 244 168 21", "my account number is 33442972", "registre de commerce n° 326084", "employee_id: 20931", "رقم الحساب: 1985007903"):
        assert not any(c.isdigit() for c in "".join(ch for i, ch in enumerate(text) if not any(e.start <= i < e.end for e in find(text, "dev")))), text


def test_a_sentence_with_its_number_is_not_the_title_of_the_next_line():
    from integrations.mcp_server.worker import check
    for text in ("Mr Ellis, employee no 4471\nNet pay £1,987.63",
                 "Paul Lemoine, matricule 1187, tél 07 78 00 79 10\nSalaire brut 2 450,00 € net à payer 1 912,37 €"):
        second = text.index("\n")
        assert not [text[a:b] for _, a, b in check(text, "full", [], []) if a > second]
    for text, shown in (("Mot de passe 1,tournesol\nMot de passe 2,capucine", "tournesol"), ("Code PIN 1,4471\nCode PIN 2,9035", "4471"),
                        ("Clé WPA2,tournesol\nSSID,Bureau", "tournesol")):   # numbered labels keep their values hidden
        assert any(shown in text[a:b] for _, a, b in check(text, "full", [], [])), text
