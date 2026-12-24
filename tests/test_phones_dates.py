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
])
def test_other_forms(text, masked):
    assert redact(text)[0].replace("[LOC_1]", "Tanger").replace("[PER_1]", "Tanger") == masked


@pytest.mark.parametrize("text", [
    "La prochaine réunion est fixée au 25/08/2027 à 17h30", "livraison le 26.04.2027", "Invoice INV-2026-7512 for 4377.91", "période 2013-2014", "error 0x80079107",
    "tél 24/12/2026", "fax 2026-12-24", "call 12345 rows", "01.02.2026 10:30", "le 28 mars 2026", "3 December 2026", "العام 1997", "total 21 655 529 DT", "Le compte courant présente un solde de 12 450 000 au 31/12/2026",
])
def test_dates_and_counts_stay(text):
    assert redact(text)[0] == text


def test_rules_stay_fast():
    for kind, rx, _check in [*WITH_CODE, *AFTER_A_WORD, *LOCAL_PHONES]:
        for text in ("+216 " * 5000, "tél " * 6000, "né le " * 5000, "0 1 " * 6000, "00212" * 5000, "1 " * 10000, "05 22 " * 4000, "تاريخ " * 5000, "phone" + " " * 20000):
            start = time.perf_counter()
            assert all(m.start("v") >= 0 for m in rx.finditer(text))
            assert time.perf_counter() - start < 1, (kind, text[:12])
