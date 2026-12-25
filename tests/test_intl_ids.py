"""International identifiers (gateway/rules/intl_ids.py). All values are invented; checksum-valid where the format has one."""
import pytest

from gateway.rules.intl_ids import cf_ok, dni_ok, iban_ok, ssn_ok, verhoeff_ok
from gateway.pii import detect, redact


def types(t):
    return [e.type for e in detect(t)]


@pytest.mark.parametrize("text,etype", [
    ("pay to GB29 NWBK 6016 1331 9268 19 today", "IBAN"),
    ("Konto DE89370400440532013000 bitte", "IBAN"),
    ("send to NO9386011117947 now", "IBAN"),
    ("IBAN QA58 DOHB 0000 1234 5678 90AB CDEF G", "IBAN"),
    ("SSN 512-48-3921 on file", "NATID"),
    ("social security number: 412739586", "SOCIALID"),
    ("NI number JK 38 72 91 B", "NATID"),
    ("DNI 48291736Q", "NATID"),
    ("NIE X3829174L", "NATID"),
    ("codice fiscale RSSMRA85T10A562S", "NATID"),
    ("Aadhaar 2345 6789 0124", "NATID"),
    ("QID 28763412345 for the visa", "NATID"),
    ("Civil ID 289012345678", "NATID"),
    ("الرقم الوطني 119880123456 متاع الزبون", "NATID"),
    ("رقم البطاقة المدنية 289012345678", "NATID"),
    ("Bahrain CPR number 880512345", "NATID"),
    ("Passport number N1234567", "PASSPORT"),
    ("رقم جواز السفر A12345678", "PASSPORT"),
    ("Numéro de passeport : 18AB12345", "PASSPORT"),
])
def test_detected(text, etype):
    assert etype in types(text)


def test_iban_not_swallowing_next_word():
    red, mapping = redact("wire to GB29 NWBK 6016 1331 9268 19 BEFORE friday")
    assert mapping == {"[IBAN_1]": "GB29 NWBK 6016 1331 9268 19"}
    assert "BEFORE friday" in red


def test_bad_checksum_not_from_the_generic_iban_rule():
    from gateway.rules.intl_ids import find_intl_ids
    assert find_intl_ids("CH80 0076 2011 6238 5294") == []   # CH is not in the older country list; one digit off fails mod-97


def test_iban_groups_not_read_as_aadhaar():
    assert types("RIB TN59 1000 6035 1835 9847 8831") == ["IBAN"]


def test_label_stays_readable():
    red, _ = redact("QID 28763412345 needed")
    assert red == "QID [NATID_1] needed"


@pytest.mark.parametrize("text", [
    "The SSN field is empty", "Bring two passport photos", "Release v3.12.0 is out",
    "Flight QR 1234 departs at 08:15", "The national number format has 12 digits.",
    "Le passeport doit être valide six mois", "مطلوب رقم الهوية والبطاقة المدنية عند الحضور",
    "Codice fiscale e partita IVA sono richiesti", "model GB2900 serial AX",
    "SSN 000-12-3456 is not a valid number",   # area 000 is never issued
])
def test_not_flagged_as_intl_ids(text):
    assert not {"IBAN", "PASSPORT"} & set(types(text))
    assert "NATID" not in types(text) or "CIN" in text


def test_checksums():
    assert iban_ok("GB29NWBK60161331926819") and not iban_ok("GB28NWBK60161331926819")
    assert dni_ok("48291736Q") and not dni_ok("48291736R")
    assert dni_ok("X3829174L") and not dni_ok("X3829174M")
    assert cf_ok("RSSMRA85T10A562S") and not cf_ok("RSSMRA85T10A562T")
    assert verhoeff_ok("234567890124") and not verhoeff_ok("234567890125")
    assert ssn_ok("512-48-3921") and not ssn_ok("666-12-3456") and not ssn_ok("912-12-3456") and not ssn_ok("512-00-3921")


def test_fuzz_checksum_shapes_stay_rare():
    """Checksum-validated shapes on random values: close to the theoretical pass rate (1/23, 1/26, 1/10), never more than 12%."""
    import random
    import string
    from gateway.rules.intl_ids import find_intl_ids
    r = random.Random(1)
    d = lambda n: "".join(r.choice(string.digits) for _ in range(n))  # noqa: E731
    up = lambda n: "".join(r.choice(string.ascii_uppercase) for _ in range(n))  # noqa: E731
    for make in (lambda: d(8) + up(1), lambda: f"{up(6)}{d(2)}{up(1)}{d(2)}{up(1)}{d(3)}{up(1)}",
                 lambda: f"{d(4)} {d(4)} {d(4)}", lambda: d(r.randint(8, 14))):
        hits = sum(bool(find_intl_ids(f"Order {make()} ships.")) for _ in range(1000))
        assert hits <= 120
