"""False-alarm stress test for the international ID rules (gateway/rules/intl_ids.py).

Builds seeded random clean sentences that carry number and code shapes close to the ID formats (order numbers, invoice
codes, serials, tracking codes, random 2-letter + digits runs) and counts how many the new rules flag. No real data.
Usage: python bench/intl_ids_fuzz.py [N]   (default 5000, seed 2026)
"""
import random
import string
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway.rules.intl_ids import find_intl_ids  # noqa: E402

TEMPLATES = [
    "Order {x} ships on Monday.", "Invoice {x} is attached.", "Serial {x} is under warranty.", "Tracking code {x}.",
    "Reference {x} for the support ticket.", "رقم الطلب {x} جاهز", "Commande {x} expédiée.", "Pedido {x} enviado.",
    "Batch {x} passed QA.", "Product code {x} is out of stock.", "Build {x} failed on CI.", "Room {x} is free.",
]


def shapes(r: random.Random) -> str:
    k = r.randrange(9)
    d = lambda n: "".join(r.choice(string.digits) for _ in range(n))  # noqa: E731
    up = lambda n: "".join(r.choice(string.ascii_uppercase) for _ in range(n))  # noqa: E731
    al = lambda n: "".join(r.choice(string.ascii_uppercase + string.digits) for _ in range(n))  # noqa: E731
    return [lambda: d(r.randint(8, 14)),                         # bare digit runs
            lambda: f"{d(3)}-{d(2)}-{d(4)}",                       # SSN shape
            lambda: f"{d(8)}{up(1)}",                              # DNI shape
            lambda: f"{up(1)}{d(7)}{up(1)}",                       # NIE-ish shape
            lambda: f"{up(2)} {d(2)} {d(2)} {d(2)} {r.choice('ABCD')}",   # NINO shape
            lambda: f"{up(6)}{d(2)}{up(1)}{d(2)}{up(1)}{d(3)}{up(1)}",  # codice fiscale shape
            lambda: f"{d(4)} {d(4)} {d(4)}",                       # Aadhaar shape
            lambda: f"{up(2)}{d(2)} " + " ".join(al(4) for _ in range(r.randint(3, 6))),  # IBAN shape
            lambda: al(r.randint(6, 12))][k]()                     # random code


def main(n: int = 5000, seed: int = 2026) -> float:
    r = random.Random(seed)
    flagged = 0
    by_type: dict[str, int] = {}
    for _ in range(n):
        s = r.choice(TEMPLATES).format(x=shapes(r))
        hits = find_intl_ids(s)
        if hits:
            flagged += 1
            for t, *_ in hits:
                by_type[t] = by_type.get(t, 0) + 1
    rate = flagged / n
    print(f"intl ID rules: {flagged}/{n} random clean sentences flagged = {rate:.1%}  by type: {by_type}")
    return rate


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 5000)
