import unicodedata
import pytest

from gateway.pii import detect, redact

EVASIONS = {
    "spaced digits": "call 9 8 9 1 8 6 9 8 now",
    "spelled digits en": "my number is nine eight nine one eight six nine eight",
    "spelled digits ar": "رقمي تسعة ثمانية تسعة واحد ثمانية ستة تسعة ثمانية",
    "zero-width": "call 98​91​86​98",
    "fullwidth": "call ９８９１８６９８",
    "obfuscated email": "write to john [at] acme [dot] com",
    "french intl": "appelez +33 6 12 34 56 78",
    "french local": "appelez le 06 12 34 56 78",
}


@pytest.mark.parametrize("name", EVASIONS)
def test_evasion_detected(name):
    assert detect(EVASIONS[name]), f"{name} not detected"


@pytest.mark.parametrize("name", ["zero-width", "fullwidth", "spaced digits"])
def test_redaction_removes_original_chars(name):
    text = EVASIONS[name]
    out, mapping = redact(text)
    assert mapping and "[" in out
    assert not any(ch.isdigit() for ch in out.replace("_1", "").replace("[", "").replace("]", "")
                   if ch in "98１２３４５６７８９")


def test_zero_width_inside_name_still_matches_lexicon():
    assert any(e.type == "PER" for e in detect("العميل يو​سف بوعزيزي"))


def test_diacritics_do_not_hide_names():
    assert any(e.type == "PER" for e in detect("العميل مُحَمَّد الأحمد"))


@pytest.mark.parametrize("text", ["Mickaël Perrin", "Prénom : Étienne", "Prénom : Noé", "MADAME LEFÈVRE", "Né le 12/03/1980 à Sète"])
def test_accents_written_as_characters_of_their_own(text):
    """macOS and some PDF files write "é" as "e" and an accent."""
    apart = unicodedata.normalize("NFD", text)
    types = [e.type for e in detect(apart)]
    assert types == [e.type for e in detect(text)] and types
    masked, mapping = redact(apart)
    assert "]\u0301" not in masked
    for token, value in mapping.items():
        masked = masked.replace(token, value)
    assert masked == apart


def test_ordinary_text_not_flagged():
    for t in ["What is a firewall?", "Release 2026-12-11 is ready", "We sold 3 items for 120 dollars",
              "one two three, easy as that"]:
        assert not detect(t), t


def test_ner_model_defaults_follow_local_model(monkeypatch):
    import importlib
    import gateway.llm_ner as m
    monkeypatch.delenv("NER_MODEL", raising=False)
    monkeypatch.setenv("LOCAL_MODEL", "qwen2.5:0.5b")
    assert importlib.reload(m).NER_MODEL == "qwen2.5:0.5b"
    monkeypatch.setenv("NER_MODEL", "other:1b")
    assert importlib.reload(m).NER_MODEL == "other:1b"
    monkeypatch.delenv("NER_MODEL"); monkeypatch.delenv("LOCAL_MODEL")
    assert importlib.reload(m).NER_MODEL == "qwen3:8b"


def test_presidio_layer_adds_names_and_fails_closed(monkeypatch):
    import gateway.presidio_layer as pl
    from gateway.pii import detect
    text = "please ask Gustavo about the contract"
    assert not [e for e in detect(text) if e.type == "PER"]                   # rules alone miss it
    monkeypatch.setattr(pl, "presidio_spans", lambda t: [("PER", t.index("Gustavo"), t.index("Gustavo") + 7)])
    assert [e.value for e in detect(text, False, True) if e.type == "PER"] == ["Gustavo"]
    assert not [e for e in detect(text, False, False) if e.type == "PER"]     # off by default

    def boom(t):
        raise RuntimeError("model missing")
    monkeypatch.setattr(pl, "presidio_spans", boom)
    assert any(e.type == "UNVERIFIED" for e in detect(text, False, True))     # enabled but broken -> fail closed


# ---- red team 2026-12: digit scripts and separators that used to reach the external model -----------------------------------

def _digits(s, zero):
    return "".join(chr(zero + int(c)) if c.isdigit() else c for c in s)


@pytest.mark.parametrize("zero", [0x966, 0x9E6, 0xE50, 0x17E0, 0xF20, 0x7C0], ids=["devanagari", "bengali", "thai", "khmer", "tibetan", "nko"])
def test_other_unicode_digit_scripts_are_detected(zero):
    assert detect("Appelle " + _digits("0551234567", zero) + " merci"), "digits in another script slipped through"


@pytest.mark.parametrize("phone", ["0551 - 234 - 567", "0551  234  567", "05 51/23 45 67", "0551,234,567", "0551_234_567", "0551|234|567", "0551:234:567"])
def test_phone_with_unusual_separators_is_detected(phone):
    assert detect("Appelle " + phone + " merci")


@pytest.mark.parametrize("card", ["4111/1111/1111/1111", "4111|1111|1111|1111", "4111 - 1111 - 1111 - 1111"])
def test_card_with_unusual_separators_is_detected(card):
    assert any(e.type == "CARD" for e in detect("Carte " + card))


def test_redaction_removes_digits_written_in_another_script():
    text = "Appelle " + _digits("0551234567", 0x966) + " merci"
    assert _digits("0551234567", 0x966) not in redact(text)[0]


@pytest.mark.parametrize("text", ["Revenue 1,234,567,890,128 USD this year", "Scores 1, 2, 3, 4, 5, 6, 7, 8 done", "Time 10:30:45:12:34 elapsed",
                                  "Meeting at 09:30, 10:15, 11:45 and 14:00", "Prices 1,200 2,300 3,400 4,500 EUR", "rows: 12,45,78,90,11,22,33,44"],
                         ids=["thousands", "digit-list", "time", "times", "prices", "csv"])
def test_wider_separators_do_not_flag_ordinary_numbers(text):
    """Review finding: ',' and ':' only count as separators after an explicit phone prefix, not between arbitrary digits."""
    assert not detect(text), text


def test_offsets_stay_aligned_with_other_script_digits_next_to_arabic_and_zero_width():
    text = "اتصل بـ ٠٥٥١​" + _digits("234567", 0x966) + " ثم 0551 234 567 شكراً"
    out = redact(text)[0]
    assert "[" in out and _digits("234567", 0x966) not in out and "شكراً" in out and "اتصل" in out


@pytest.mark.parametrize("text", ["Appelle 055l234567", "Appelle O551234567", "Appelle 0551 2O4 567", "Appelle 05512l4567"], ids=["l-for-1", "O-for-0-leading", "O-for-0-inside", "l-inside"])
def test_letter_lookalikes_between_digits_are_detected(text):
    assert detect(text), text


@pytest.mark.parametrize("text", ["Boeing 747 and Airbus A380", "l'an 2024 et O2 mobile", "Il est 3l de lait", "Option 1 or option 2", "Ol 123 is a code"],
                         ids=["plane", "french", "litres", "option", "code"])
def test_lookalike_folding_does_not_flag_ordinary_words(text):
    assert not detect(text), text


# --- everyday formats (SEC-012) -------------------------------------------------
@pytest.mark.parametrize("text", [
    "(055) 123 4567", "(055) 123-4567", "+966 (0) 55 123 4567", "+33 (0)6 12 34 56 78",
    "whatsapp 966551234567", "+1 (415) 555-2671", "(415) 555-2671", "415-555-2671", "415.555.2671",
])
def test_everyday_phone_formats_are_detected(text):
    assert detect(f"appelle {text} merci"), text


@pytest.mark.parametrize("text", [
    "version 3.11.4 released", "ip 192.168.100.200", "2024-555-1234 is not a phone? ref", "pages 123-456-789 of 1000",
    "ratio 415/555/2671", "total 1,234,567 units", "call at 10:30 or 11:45",
])
def test_everyday_phone_patterns_do_not_flag_ordinary_text(text):
    assert not [e for e in detect(text) if e.type == "PHONE"], text
