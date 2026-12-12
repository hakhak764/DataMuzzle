"""v0.7 shape rules: unlisted names/places found by cue + typographic shape (no lexicon, no model)."""
from gateway.pii import detect


def found(t):
    return [(e.type, t[e.start:e.end]) for e in detect(t)]


def test_latin_relation_cue_unlisted_name():
    assert ("PER", "Oumayma Khadraoui") in found("el client Oumayma Khadraoui mouch raDya 3al service")


def test_latin_place_prefix():
    assert any(t == "LOC" for t, _ in found("Livrer le colis à Menzel Zzzxq demain"))


def test_arabic_residence_cue_place():
    assert any(t == "LOC" for t, _ in found("أنا ساكن في زنبقيا قريب من المحطة"))


def test_arabic_place_prefix():
    assert any(t == "LOC" for t, _ in found("الدار في سيدي ثابت قريب من المحطة"))


def test_english_title_case_not_flagged():
    for t in ("Explain how New York Times uses Machine Learning in Data Science",
              "What is the Industrial Revolution and the French Revolution?"):
        assert found(t) == []


def test_brands_not_flagged():
    assert found("Quel est le tarif de Tunisie Telecom pour la 5G ?") == []
