"""Company, tax, social security, employee and account numbers next to their label. Every number here is invented."""
import re
import sys
import time
from pathlib import Path

import pytest

from gateway.pii import detect, redact
from gateway.rules.labelled_numbers import LABELLED_NUMBERS

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integrations" / "mcp_server"))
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
    # the number first, the label after it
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
        for text in ("CNSS " * 4000, "12 " * 6000, "matricule n° de l'employé " * 800, "رقم " * 5000, "N° " * 6000, "\n" * 20000, "A1-" * 6000):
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
