"""Amounts of payslips, contracts and lists of salaries (gateway/rules/salaries.py). Every person and amount is invented."""
import time

import pytest

from gateway.pii import detect, salaries


def left(text):
    out = text
    for e in reversed(salaries(text)):
        out = out[:e.start] + "█" + out[e.end:]
    return out


@pytest.mark.parametrize("text,shown", [
    # one sentence
    ("Son salaire net est de 1 450,750 DT par mois.", "Son salaire net est de █ DT par mois."),
    ("Salaire brut mensuel : 2 850,00 €", "Salaire brut mensuel : █ €"),
    ("Gross pay: 4,200.00 USD, net pay: 3,150.00 USD", "Gross pay: █ USD, net pay: █ USD"),
    ("Elle touche 1730 net, lui 1900", "Elle touche █ net, lui █"),
    ("راتبه الأساسي 4500 ريال وبدل السكن 1125 ريال", "راتبه الأساسي █ ريال وبدل السكن █ ريال"),
    ("الراتب الصافي: ١٢٠٠٫٥٠٠ د.ت", "الراتب الصافي: █ د.ت"),
    ("يتقاضى العامل أجرا قدره 850 دينار", "يتقاضى العامل أجرا قدره █ دينار"),
    ("They pay me 3450 a month", "They pay me █ a month"),
    ("Le contrat prévoit 1 800 DT net, prime de l'Aïd 200 DT.", "Le contrat prévoit █ DT net, prime de l'Aïd █ DT."),
    ("Fourchette de salaire 2025-2026 : 1500-1800 DT", "Fourchette de salaire 2025-2026 : █ DT"),
    ("Package annuel 54k€, salaire: 1450dt", "Package annuel █€, salaire: █dt"),
    ("راتبي 3 آلاف درهم", "راتبي █ درهم"),
    ('{"name":"Ines","salary":1450,"bonus":200}', '{"name":"Ines","salary":█,"bonus":█}'),
    ("Son salaire est de 1450 DT, loin du SMIG à 528 DT.", "Son salaire est de █ DT, loin du SMIG à 528 DT."),
    ("Net à payer\n1650\nLe 28/02/2026", "Net à payer\n█\nLe 28/02/2026"),
    # a payslip: the word stands on the first line only
    ("BULLETIN DE PAIE\nBase\t1200,000\nPrime de rendement\t150,000\nRetenue CNSS\t123,930\nNet à payer\t1 105,420",
     "BULLETIN DE PAIE\nBase\t█\nPrime de rendement\t█\nRetenue CNSS\t█\nNet à payer\t█"),
    # tables: the title of the column says it
    ("Matricule;Nom;Net\n1042;Salah Ferjani;1450\n1043;Ines Mabrouk;980", "Matricule;Nom;Net\n1042;Salah Ferjani;█\n1043;Ines Mabrouk;█"),
    ('الموظف,رقم الحساب,صافي الدفعة\nهيا المطوع,55528444977,"12,000"\nطلال الرشيدي,4329798476,420',
     'الموظف,رقم الحساب,صافي الدفعة\nهيا المطوع,55528444977,"█"\nطلال الرشيدي,4329798476,█'),
])
def test_amounts_of_pay_are_found(text, shown):
    assert left(text) == shown


@pytest.mark.parametrize("text", [
    "Le SMIG régime 48 heures est de 528,320 DT.",                                       # everybody's
    "الحد الأدنى للأجر هو 17,10 درهم للساعة",
    "Le salaire est versé le 28 de chaque mois, article 1024 du code.",
    "Taux de cotisation salariale : 9,18 % en 2026",
    "La paie de mars 2026 est prête, 12 salariés, 35 heures.",
    "Facture n° 2026-118 : 1 450,000 DT, TVA 19 %",                                       # an amount, no pay
    "Prix du téléphone : 1200 DT",
    "Poids net 250 g, poids brut 300 g",
    "Il paie 45 DT de parking",
    "Net income rose to 4,200 million in 2024",
    "سعر الكيلو 3500 دينار",
    "سيارة الأجرة تكلف 3500 دينار",
    "صعد الألبوم إلى المرتبة 200 في القائمة",
    "وفي العام 1908 أجري سباق 3000 متر",
    "Prix : 1 200 € net de TVA",
    "Marge brute 45 000 €, résultat net 12 500 €",
    "net 30 days, invoice 1200",
])
def test_other_numbers_stay(text):
    assert left(text) == text


def test_a_new_subject_ends_it():
    text = "Salaire de base : 1 200,000\n\nBonjour,\nVoici le devis.\nMerci de le lire.\nCarrelage : 640,000"
    assert left(text) == text.replace("1 200,000", "█")


def test_off_unless_asked(monkeypatch):
    text = "Salaire net de Mme Ines Mabrouk (tél. 98 452 117) : 1 450,750 DT"
    monkeypatch.delenv("HIDE_SALARIES", raising=False)
    assert "AMOUNT" not in {e.type for e in detect(text)}
    monkeypatch.setenv("HIDE_SALARIES", "1")
    found = detect(text)
    assert [e.value for e in found if e.type == "AMOUNT"] == ["1 450,750"]
    assert {"PER", "PHONE"} <= {e.type for e in found}


def test_the_switch_uncovers_nothing(monkeypatch):
    """Where a number rule and an amount want the same figures, all of them are hidden."""
    text = "Nom\tBase\tCNSS\tNet\nFerjani Salah\t1045.250\t150.000\t1286.608\nMabrouk Ines\t98452117\t120,5\t2 100"
    hidden = {}
    for value in ("0", "1"):
        monkeypatch.setenv("HIDE_SALARIES", value)
        spans = [(e.start, e.end) for e in detect(text)]
        assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))
        hidden[value] = {i for s, e in spans for i in range(s, e) if text[i].isalnum()}
    assert hidden["0"] < hidden["1"]


def test_long_texts_take_no_time():
    for text in ("salaire 1 200,000 " * 6000, "net " * 25000, "paie\n" + "1 " * 50000, "salaire;" * 12000, 'net,"' * 20000, "Net\t" * 20000 + "\n" + "1200\t" * 20000):
        start = time.perf_counter()
        salaries(text)
        assert time.perf_counter() - start < 2, text[:20]
