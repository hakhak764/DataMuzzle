"""What a bank knows of a customer: the customer number, the balance, the number of the family's paper; and the phones of Senegal. Every value here is invented."""
import random
import time

import pytest

from gateway.pii import detect
from gateway.rules.bank import BANK_DATA
from integrations.agent_core import find


def _shows(found, text: str, value: str) -> bool:
    at, seen = text.index(value), {i for e in found for i in range(e.start, e.end)}
    return any(c.isalnum() and at + i not in seen for i, c in enumerate(value))


def _masked(text: str, found) -> str:
    for e in sorted(found, key=lambda e: -e.start):
        text = text[:e.start] + "[X]" + text[e.end:]
    return text


NUMBERS = [
    ("رقم العميل 458213", "458213"),
    ("رقم العميل: ٠٠٤٥٨٢١٣", "٠٠٤٥٨٢١٣"),
    ("العميل رقم 458213 يطلب كشف حساب", "458213"),
    ("كود الزبون: LY-88213", "LY-88213"),
    ("رقم الحريف 1002-458213", "1002-458213"),
    ("Customer ID: C-458213", "C-458213"),
    ("customer number is 458213", "458213"),
    ("CIF No. 458213", "458213"),
    ("N° client 77120", "77120"),
    ("Code client : C00458", "C00458"),
    ("numéro de client 77120", "77120"),
    # grouped, with letters, after a few more words
    ("N° client : 1234 5678", "1234 5678"),
    ("رقم العميل 458 213", "458 213"),
    ("N° client 458213/LY", "458213/LY"),
    ("Réf. client 33910-B", "33910-B"),
    ("Cust. No. 662031", "662031"),
    ("CIF: 0044981", "0044981"),
    ("Your customer reference number is 662031", "662031"),
    ("mon numéro client est le 662031", "662031"),
    ("رقم الزبون (٥٥٢٠١٣٧) غير مطابق", "٥٥٢٠١٣٧"),
    ("رقم عميلي هو 6612095", "6612095"),
    ("رقم ملف العميل لدى المصرف هو C-448120", "C-448120"),
    ("أرقام العملاء: 458213 و 458214", "458213"),
    ("أرقام العملاء: 458213 و 458214", "458214"),
    ("رقمي كزبون عندكم هو 912604", "912604"),
    ("the customer's number is 7713092", "7713092"),
    ("ID client : 4410298", "4410298"),
    ("client ID 482913", "482913"),
    ("رقم العميل (CIF): 4410298", "4410298"),
    ("Customer number - 4410298", "4410298"),
    ("رقم العميل: 118/204/7", "118/204/7"),
    ("Customer ID: A1B2C3D4", "A1B2C3D4"),
    ("رقم ورقة العائلة: 1845 23 77", "1845 23 77"),
    ("ورقة العيلة متاعي رقمها 73340", "73340"),
    ("رقم ورقة العائلة 118754", "118754"),
    ("رقم ورقة العائلة: 20417", "20417"),
    ("ورقة العائلة رقم 417", "417"),
    ("رقم كتيب العائلة 118754", "118754"),
    ("رقم القيد العائلي 5521", "5521"),
    ("كتيب العائلة: 118754", "118754"),
    ("دفتر العائلة 118754", "118754"),
    ("رقم الكتيب العائلي/ ط-119034", "119034"),
    ("ورقة العائلة متاعنا رقمها 209443", "209443"),
    ("family booklet number 118754", "118754"),
    ("livret de famille n° 118754", "118754"),
]
BALANCES = [
    ("رصيد الحساب: 12,450.750 د.ل", "12,450.750"),
    ("رصيد حسابها الجاري هو ١٢٬٤٥٠٫٧٥٠ د.ل", "١٢٬٤٥٠٫٧٥٠"),
    ("رصيد الحساب رقم 0012-345678-001 هو 5,000.000 دينار", "5,000.000"),
    ("رصيد حساب الزبون بتاريخ 31/12/2026: 45,300 د.ل", "45,300"),
    ("الرصيد المتاح 890.500 د.ل", "890.500"),
    ("رصيدي 750 دينار فقط", "750"),
    ("رصيد الحساب 12 ألف دينار", "12 ألف"),
    ("Account balance: LYD 12,450.750", "12,450.750"),
    ("my account balance is $4,300.12", "4,300.12"),
    ("the balance in her savings account is 9800", "9800"),
    ("Le solde du compte au 31/12/2026 : 12 450,750 DT", "12 450,750"),
    ("Votre solde est de 1 250,45 €", "1 250,45"),
    ("solde disponible : -320,00 EUR", "320,00"),
    ("Solde du compte : 1 250 000 FCFA", "1 250 000"),
    ("Solde du compte au 31/12/2025 : 4 500,00 DT", "4 500,00"),
    ("Ancien solde au 01/12/2026 : 455 000", "455 000"),
    ("Opening balance 22,100.00", "22,100.00"),
    ("Account balance (LYD): 12,450.750", "12,450.750"),
    ("My balance shows LYD 3,415.500", "3,415.500"),
    ("الرصيد الحالي للحساب 73,920.000 دينار", "73,920.000"),
    ("رصيد حسابي نزل إلى 1,240.500", "1,240.500"),
    ("رصيدي في المصرف 27 ألف دينار", "27 ألف"),
    ("رصيد السيد سالم بلغ 52,118.300 د.ل", "52,118.300"),
    ("Account balance: 1204.5512 USD", "1204.5512"),
    ("Account balance: 1,24,530.00", "1,24,530.00"),
    ("Account balance: (1,204.55)", "1,204.55"),
    ("رصيد الحساب: 12 ألف و500 دينار", "12 ألف و500"),
    ("رصيد الحساب - 3200 د.ل", "3200"),
    ("باقي في حسابي 1870 دينار", "1870"),
    ("Il me reste 35 000 francs sur mon compte", "35 000"),
    ("the balance on the account stood at 15,002.10", "15,002.10"),
]
PHONES = [
    ("+221 77 123 45 67", "+221 77 123 45 67"),
    ("+221771234567", "+221771234567"),
    ("(+221) 76 123 45 67", "76 123 45 67"),
    ("WhatsApp +221-70-123-45-67", "+221-70-123-45-67"),
    ("Tél : 33 869 12 34", "33 869 12 34"),
    ("appelle-moi au 78.456.12.90", "78.456.12.90"),
    ("00221 77 123 45 67", "00221 77 123 45 67"),
    ("Awa Diop, 77 123 45 67", "77 123 45 67"),
]


@pytest.mark.parametrize("text, value", NUMBERS + BALANCES + PHONES)
def test_it_is_hidden_whole(text, value):
    assert not _shows(detect(text), text, value)


@pytest.mark.parametrize("text, value", NUMBERS + BALANCES + PHONES[:5])
def test_the_coding_plugins_hide_it_too(text, value):
    assert not _shows(find(text, "dev"), text, value)


# What stood after one of these labels and was hidden before the labels were known: it still is, all of it.
@pytest.mark.parametrize("text, value", [("رقم كتيب العائلة والهاتف 0912 345 678", "0912 345 678"), ("Livret de famille n° 4532 0151 1283 0366", "4532 0151 1283 0366"),
                                         ("Solde du compte 08 006 0123456789 01 : 4 500 DT", "08 006 0123456789 01")])
def test_an_older_value_after_a_new_label_is_not_cut(text, value):
    assert not _shows(detect(text), text, value) and not _shows(find(text, "dev"), text, value)


@pytest.mark.parametrize("text", ["Tél : 06 61 23 45 67", "Tél. 06.61.23.45.67", "tél : 0661234567", "**Tél :** 05 22 98 11 40", "Tél (bureau) : 05 22 98 11 40", "Portable : 0661-234567", "GSM : 98 123 456", "Standard : 01 42 68 53 00",
                                  "Joignable au 05 22 98 11 40", "appelle-moi au 98 123 456", "Contact: 221 77 830 65 49", "Karim Bennani 06 61 23 45 67"])
def test_a_phone_without_its_country_is_hidden_from_a_coding_agent(text):
    assert not any(c.isdigit() for c in _masked(text, find(text, "dev")))


@pytest.mark.parametrize("text", ["portable build 20261229", "standard 98123456 bytes", "standard: 20261118", "bytes 07 12 34 56 78 ff", "hours = 06 07 08 09 10", "cpu family 25 build 20261118", "call(98123456)", "delay 98 123 456 ms", "contact_id = 98123456"])
def test_what_is_no_phone_stays_for_a_coding_agent(text):
    assert not find(text, "dev")


@pytest.mark.parametrize("text, kind", [("رقم العميل 00458213", "CLIENTID"), ("رصيد الحساب: 12,450.750 د.ل", "BALANCE"), ("رقم ورقة العائلة 118754", "NATID")])
def test_the_tag_says_what_it_is(text, kind):
    assert [e.type for e in detect(text)] == [kind]


@pytest.mark.parametrize("text", [
    # points, goals, holidays, stock
    "رفع الفريق رصيده إلى 45 نقطة", "في رصيده 12 هدفا هذا الموسم", "رصيد الإجازات المتبقي 12 يوما", "رصيد المخزون 450 قطعة", "رصيد الحساب غير كاف", "The leave balance is 12 days", "Solde de congés : 12 jours",
    "الرصيد المتاح: 35 قطعة", "Solde disponible : 3 vouchers", "رصيد العميل من النقاط بلغ 450 نقطة", "رصيد الاحتياطي الأجنبي بلغ 84 مليار دينار",
    # the books of an accountant
    "Solde du compte 512 à justifier", "solde de tout compte : voir annexe", "balance sheet 2026", "le solde de la facture 2026-118 est payé",
    "Solde du compte au 31/12/2025", "Le compte 411 présente un solde débiteur de 12 500,00 €", "Solde du compte 512.100 à justifier", "solde du compte 411000 : 12 500,00 €",
    # other numbers
    "رقم الطلب 458213", "رقم الفاتورة 2026-00451", "عدد العملاء 12000", "خدم البنك 45000 عميل", "العائلة رقم واحد في البلاد", "Order number 458213", "client 12 sur 45", "CIF Tripoli 45000 USD",
    "Valeur CIF: 125000", "Incoterm CIF: 12500", "Family book: 1500 recipes", "Savings balance: 3 months of expenses", "Opening balance: 3 tests failed", "Il reste 500 € sur la facture", "Virer 500 € sur mon compte", "Customer numbers rose to 52000", "Customer no longer owes 4500", "رقم كتيب العائلة يتكون من 10 أرقام", "The customer number is 10 digits long", "رقم العميل: 458 213 دينار",
    "ligne 12 : 30 125 10 20", "Ciment 70 500 12 45",
    "La facture de 77 123 456 FCFA", "le total est de 77 123 45 personnes", "réf 33-869-12",
    # programs
    "client_id = 123456", "customerId = 123456", "customer_number in range(1000, 2000)", "soldeCompte = 1000.50", "self.solde_du_compte = 0", "Account balance check failed at line 45",
])
def test_look_alikes_stay(text):
    assert not detect(text)


@pytest.mark.parametrize("text", ["customer_id = 458213", "accountBalance: 1000.50", "account_balance = 12450.75", "WHERE customer_id = 458213", "solde_compte: 1500.00", '{"customer_id": 458213, "account_balance": 12450.75}'])
def test_code_stays_readable_for_a_coding_agent(text):
    assert not find(text, "dev")


def test_the_columns_of_a_bank():
    text = "الاسم\tرقم العميل\tرقم ورقة العائلة\tرصيد الحساب\nسالم الفيتوري\t458213\t20417\t12,450.750\nمنى بن عيسى\t458214\t20418\t980"
    for found in (detect(text), find(text, "dev")):
        assert not any(_shows(found, text, v) for v in ("458213", "20417", "12,450.750", "458214", "20418", "980"))
        assert not [e for e in found if e.start < text.index("\n")]   # the titles stay
    text = "N° client;Solde du compte\n77120;-45,50 €\n77121;1 250,00 €"
    assert not any(_shows(detect(text), text, v) for v in ("77120", "45,50", "77121", "1 250,00"))


@pytest.mark.parametrize("titles", ["رقم العميل;الاسم;الرصيد", "N° client;Nom;Solde", "customer_number;name;balance", "CIF;Name;Balance", "customer id;name;credit limit;balance"])
def test_a_bare_balance_beside_the_number_of_a_customer(titles):
    limit = "5000;" if "limit" in titles else ""
    text = titles + f"\n772018;Awa Diop;{limit}1180.500\n772019;Omar Fall;{limit}90.250"
    for found in (detect(text), find(text, "dev")):
        assert not any(_shows(found, text, v) for v in ("772018", "1180.500", "772019", "90.250"))


@pytest.mark.parametrize("text", ["order_id,customer_id,total\n1,1001,45.00\n2,1002,80.10", "Compte;Débit;Crédit;Solde\n411002;350,50;;350,50\n512001;;350,50;0,00",
                                  "Compte;Intitulé;Débit;Crédit;Solde du compte\n411002;Loyer;350,50;;350,50\n512001;Banque;;350,50;0,00", "Compte;Libellé;Solde du compte\n411000;Clients;12500,00\n512000;Banque;8230,45",
                                  "رقم الحساب;اسم الحساب;مدين;دائن;رصيد الحساب\n1101;الصندوق;5000;3200;1800\n2101;الموردون;0;7400;7400", "Article;Stock;Solde disponible\nVis 4mm;1200;800\nVis 6mm;1300;900",
                                  "Produit;CIF;FOB\nAcier;125000;118000\nBois;98000;91000"])
def test_the_columns_of_a_shop_and_of_the_books_stay(text):
    assert not [e for e in detect(text) if e.type in ("CLIENTID", "BALANCE")]


def test_any_row_of_these_words_is_read_to_the_end():
    words = "رصيد الحساب رقم العميل ورقة العائلة هو : بتاريخ 31/12/2026 12,450.750 د.ل دينار 458213 +221 77 123 45 67 solde du compte est de 1 250 000 FCFA balance is $ 4,300.12 customer number \n - , 12 ألف".split(" ")
    rnd = random.Random(4)
    for _ in range(1500):
        text = " ".join(rnd.choice(words) for _ in range(rnd.randint(2, 14)))
        for e in detect(text):
            assert 0 <= e.start < e.end <= len(text) and text[e.start:e.end] == e.value


@pytest.mark.parametrize("part", ["رصيد الحساب ", "رصيد الحساب رقم 12345678 ", "solde du compte n° 1234 5678 ", "رقم العميل ", "ورقة العائلة رقم ", "balance of the ", "رصيدي 1 234 ", "+221 77 ", "77 123 45 ", "1 234 ",
                                  "رصيد الحساب" + " " * 40_000, "رصيد الحساب" + " هو" * 13_000, "solde du compte" + ":" * 40_000, "رصيدي " + "1 234 " * 7_000, "رقم العميل " + "1" * 40_000])
def test_a_long_text_takes_no_long_time(part):
    text = part * max(1, 40_000 // len(part))
    t = time.process_time()
    for _, rx, _ in BANK_DATA:
        for _ in rx.finditer(text):
            pass
    assert time.process_time() - t < 1
