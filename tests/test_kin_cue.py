"""Cue + unlisted Arabic name pair. The ال-surname branch of three rules never matched (broken character class)."""
import pytest

from gateway.pii import detect


def per(text):
    return [text[e.start:e.end] for e in detect(text, False) if e.type == "PER"]


@pytest.mark.parametrize("text,name", [
    ("خويا فرحات القلعي جا اليوم", "فرحات القلعي"),        # kinship cue: nothing was detected before
    ("كلم فرحات القلعي غدوة", "فرحات القلعي"),             # "call X": the family name stayed visible before
    ("الزبونة نادرة البجاوي ما خلصتش", "نادرة البجاوي"),   # client cue
])
def test_family_name_after_cue_is_fully_covered(text, name):
    assert any(name in p for p in per(text))


@pytest.mark.parametrize("text", [
    "الزبون دفع المبلغ كامل", "خويا يحب القهوة برشا", "الموظف قدم الاستقالة امس", "كلم المدير الفني غدوة",
])
def test_verb_and_object_after_cue_is_not_a_name(text):
    assert per(text) == []
