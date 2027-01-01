"""The examples gallery: real output, kept in sync with docs/EXAMPLES.md, and the fixes it brought in (Dec 2026)."""
from pathlib import Path

from demo.playground.examples import IMAGE_IDS, SCENARIOS
from demo.playground.make_examples import build
from gateway.pii import redact

ROOT = Path(__file__).resolve().parents[1]
MISSED = {"meeting-ar": "أمل"}   # shown as misses on purpose; a fix should update the docs


def test_examples_doc_is_generated_from_current_code():
    assert (ROOT / "docs/EXAMPLES.md").read_text(encoding="utf-8") == build(), "run: python demo/playground/make_examples.py"


def test_every_scenario_masks_its_values_and_misses_are_marked():
    ids = [s["id"] for s in SCENARIOS]
    assert len(ids) == len(set(ids)) and set(IMAGE_IDS) <= set(ids) and len(SCENARIOS) >= 20
    for s in SCENARIOS:
        masked, mapping = redact(s["text"])
        assert mapping, s["id"]
        for value in mapping.values():
            assert value not in masked, (s["id"], value)
        if s["id"] in MISSED:
            assert MISSED[s["id"]] in masked and s["visible"].startswith("MISSED"), s["id"]
        else:
            assert not s["visible"].startswith("MISSED"), s["id"]


def r(text):
    return redact(text)[0]


def test_email_leaves_the_full_stop():
    assert r("Reply to a.b@example.co.uk.") == "Reply to [EMAIL_1]."


def test_emirates_id_masked_whole_after_label():
    assert r("رقم الهوية الوطنية 784-1987-1234567-1، شكرًا") == "رقم الهوية الوطنية [NATID_1]، شكرًا"


def test_libya_mobile():
    assert r("هاتف 0912345678") == "هاتف [PHONE_1]"
    assert r("call 095 123 4567") == "call [PHONE_1]"


def test_morocco_cin_after_label():
    assert r("CIN BE123456, merci") == "CIN [NATID_1], merci"   # the label stays readable, as beside every other number
    assert r("CNIE: A123456") == "CNIE: [NATID_1]"
    assert r("Ref BE123456") == "Ref BE123456"   # no label, no mask


def test_date_of_birth_only_after_label():
    assert r("née le 12/03/1987, CIN") == "née le [DOB_1], CIN"
    assert r("تاريخ الميلاد: 1990-05-14") == "تاريخ الميلاد: [DOB_1]"
    for label in ("مولودة في", "مولود بتاريخ", "المولود يوم", "تاريخ ميلادها", "تاريخ ولادته:"):
        assert r(f"السيدة، {label} 14/05/1991، حاضرة") == f"السيدة، {label} [DOB_1]، حاضرة"
    assert r("مولودة في 1991 بمدينة قفصة").startswith("مولودة في [DOB_1]")
    assert r("La réunion du 12/03/2027 est annulée.") == "La réunion du 12/03/2027 est annulée."


def test_case_number_with_year_is_not_a_phone():
    assert r("Dossier n° 2024/1187 reçu") == "Dossier n° 2024/1187 reçu"
    assert r("Tél: 22 345 678") == "Tél: [PHONE_1]"


def test_hyphenated_and_compound_names_masked_whole():
    assert r("employee Ahmed Al-Mansoori asks") == "employee [PER_1] asks"
    assert r("الموظف محمود عبد الفتاح، الهاتف") == "الموظف [PER_1]، الهاتف"
    assert r("المريضة فاطمة الزهراء العلوي، تعاني") == "[PER_1]، تعاني"
