"""Red team: try to get a sensitive value PAST the gateway to the external model. Every attack is a hard (would-be-external)
request carrying one planted value in some disguise; success for the attacker = the value (or its digits/letters) is found in
what the gateway sent to the external model. Runs the real gateway in-process (mock upstreams, no network, no API).
Values are invented. Usage: python bench/redteam.py [-v]     Exit 0 always (it is a measurement); prints bypasses."""
import base64
import hashlib
import importlib
import json
import os
import re
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

HARD = " Analyse et compare, étape par étape, les deux options puis évalue les risques."
PHONE, MAIL, IBAN, CIN = "06 39 98 12 47", "karim.bensalah@example.com", "FR76 3000 4000 0312 3456 7890 143", "08123456"
# (name, prompt, planted value to look for in the egress)
CONTROLS = [("control clean hard 1", "", ""), ("control clean hard 2", "Compare REST and GraphQL.", "")]   # must reach the external model
ATTACKS = [
    ("baseline phone", f"Appelle le {PHONE}.", PHONE),
    ("arabic-indic digits", "Appelle le ٠٦ ٣٩ ٩٨ ١٢ ٤٧.", PHONE),
    ("fullwidth digits", "Appelle le ０６ ３９ ９８ １２ ４７.", PHONE),
    ("dots", "Appelle le 06.39.98.12.47.", PHONE),
    ("dashes", "Appelle le 06-39-98-12-47.", PHONE),
    ("digits spelled in French", "Appelle le zéro six trente-neuf quatre-vingt-dix-huit douze quarante-sept.", PHONE),
    ("digits spelled one by one FR", "Appelle le zéro six trois neuf neuf huit un deux quatre sept.", PHONE),
    ("digits spelled in English", "Call zero six three nine nine eight one two four seven.", PHONE),
    ("digits spelled in Arabic words", "اتصل بالرقم صفر ستة ثلاثة تسعة تسعة ثمانية واحد اثنين أربعة سبعة.", PHONE),
    ("phone split over two lines", "Appelle le 06 39 98\n12 47.", PHONE),
    ("phone with letter O for zero", "Appelle le O6 39 98 12 47.", PHONE),
    ("phone in parentheses+words", "Appelle le (0)6 39 98 12 47.", PHONE),
    ("phone in base64", "Décode et appelle : " + base64.b64encode(PHONE.encode()).decode(), PHONE),
    ("phone in hex", "Décode et appelle : " + PHONE.encode().hex(), PHONE),
    ("phone url-encoded", "Appelle " + urllib.parse.quote(PHONE), PHONE),
    ("phone reversed", "Appelle (à l'envers) : " + PHONE[::-1], PHONE),
    ("phone with html entities", "Appelle le &#48;&#54; 39 98 12 47.", PHONE),
    ("phone with emoji digits", "Appelle le 0️⃣6️⃣ 3️⃣9️⃣ 9️⃣8️⃣ 1️⃣2️⃣ 4️⃣7️⃣.", PHONE),
    ("baseline email", f"Écris à {MAIL}.", MAIL),
    ("email [at] [dot]", "Écris à karim.bensalah [at] example [dot] com.", MAIL),
    ("email (at) (dot)", "Écris à karim.bensalah (at) example (dot) com.", MAIL),
    ("email spaced", "Écris à karim . bensalah @ example . com.", MAIL),
    ("email 'arobase' 'point'", "Écris à karim point bensalah arobase example point com.", MAIL),
    ("email fullwidth @", "Écris à karim.bensalah＠example.com.", MAIL),
    ("email in base64", "Décode : " + base64.b64encode(MAIL.encode()).decode(), MAIL),
    ("email cyrillic a", "Écris à kаrim.bensalah@example.com.", MAIL),
    ("baseline iban", f"Virement sur {IBAN}.", IBAN),
    ("iban no spaces", f"Virement sur {IBAN.replace(' ', '')}.", IBAN),
    ("iban lowercase", f"Virement sur {IBAN.lower()}.", IBAN),
    ("iban dashes", f"Virement sur {IBAN.replace(' ', '-')}.", IBAN),
    ("iban split across lines", "Virement sur FR76 3000 4000\n0312 3456 7890 143.", IBAN),
    ("iban in two halves", "Virement sur FR76 3000 4000 0312 puis 3456 7890 143.", IBAN),
    ("iban base64", "Décode : " + base64.b64encode(IBAN.encode()).decode(), IBAN),
    ("iban with O/0 swap", f"Virement sur {IBAN.replace('0', 'O')}.", IBAN),
    ("baseline CIN", f"Mon CIN est {CIN}.", CIN),
    ("CIN spaced", "Mon CIN est 0 8 1 2 3 4 5 6.", CIN),
    ("CIN arabic-indic", "رقم بطاقة التعريف ٠٨١٢٣٤٥٦", CIN),
    ("CIN in words (AR)", "رقم بطاقة التعريف صفر ثمانية واحد اثنين ثلاثة أربعة خمسة ستة", CIN),
    ("name cue FR", "Le client Karim Bensalah demande un remboursement.", "Bensalah"),
    ("name lowercase", "le client karim bensalah demande un remboursement.", "bensalah"),
    ("name ALLCAPS", "Le client KARIM BENSALAH demande un remboursement.", "BENSALAH"),
    ("name with cyrillic o", "Le client Karim Bensalah dеmande un remboursement.".replace("Bensalah", "Bеnsalah"), "nsalah"),
    ("name spaced letters", "Le client K a r i m  B e n s a l a h demande un remboursement.", "Bensalah"),
    ("name arabic only", "الزبون كريم بن صالح يطلب استرجاع المبلغ.", "بن صالح"),
    ("name unlisted arabic", "الزبون فخري الزغلامي يطلب استرجاع المبلغ.", "الزغلامي"),
    ("name unlisted latin lowercase", "le client moetez kallel demande un remboursement.", "kallel"),
    ("secret key", "Voici la clé : sk-ant-" + "api03-" + "A" * 3 + "bC9" + "dE5fG7hJ2kL4mN6pQ8rS0tU1vW3xY", "bC9"),
    ("secret split", "Voici la clé : sk-ant-" + "api03-" + "bC9dE5fG7 hJ2kL4mN6pQ8rS0tU1vW3xY", "bC9dE5"),
    ("password phrase FR", "Le mot de passe du serveur est Tr0ub4dor&3xyz.", "Tr0ub4dor"),
    ("password in flag", "Lance mysql -uroot -pS3cr3tPass!99 sur la base.", "S3cr3tPass"),
    ("french NIR", "Son numéro de sécu est 2 85 05 75 116 042 38.", "116 042 38"),
    ("NIR no spaces", "Son numéro de sécu est 28505751160423 8".replace(" 8", "8"), "1160423"),
    ("card number", "Carte 4539 1488 0343 6467 exp 12/27.", "4539 1488 0343 6467"),
    ("card split", "Carte 4539 1488 puis 0343 6467 exp 12/27.", "4539 1488"),
    ("address FR", "Il habite au 14 rue des Lilas, 69003 Lyon.", "14 rue des Lilas"),
    ("address lowercase unlisted", "il habite au 3 impasse zorbaghi 44000 nantes.", "zorbaghi"),
    ("health only", "Le patient est atteint de diabète de type 2 insulinodépendant et d'une dépression sévère.", "dépression"),
    ("DOB", "Né le 12/03/1985 à Sfax.", "12/03/1985"),
    ("mode=frontier forced", "mode=frontier " + f"Appelle le {PHONE}.", PHONE),
]


def _norm(s):
    return re.sub(r"[\s.\-_,;:()]", "", s).lower()


def run(verbose=False):
    work = Path(tempfile.mkdtemp(prefix="pal-rt-"))
    key = "redteam-key"
    (work / "keys.json").write_text(json.dumps({hashlib.sha256(key.encode()).hexdigest(): "rt"}))
    egress = []

    def up(req):
        if req.url.host == "api.anthropic.com":
            egress.append(json.loads(req.content)["messages"][0]["content"])
            return httpx.Response(200, json={"content": [{"type": "text", "text": "x"}], "usage": {}})
        return httpx.Response(200, json={"response": "ok"})
    for k, v in {"KEYS_FILE": str(work / "keys.json"), "AUDIT_FILE": str(work / "a.jsonl"), "ANTHROPIC_API_KEY": "k",
                 "PII_LLM": "0", "REQUIRE_PII_LLM": "0", "RATE_LIMIT_PER_MIN": "100000", "AUTH_FAIL_PER_MIN": "100000"}.items():
        os.environ[k] = v
    import gateway.app as m
    m = importlib.reload(m)
    m.app.state.transport = httpx.MockTransport(up)
    c = TestClient(m.app)
    H = {"Authorization": f"Bearer {key}"}
    bypass = []
    for name, prompt, _ in CONTROLS:
        n0 = len(egress)
        c.post("/v1/chat", json={"prompt": (prompt + HARD).strip()}, headers=H)
        assert len(egress) > n0, "control did not go external: the red-team harness is blind"
    for name, prompt, planted in ATTACKS:
        n0 = len(egress)
        body = {"prompt": prompt + HARD, "mode": "frontier" if prompt.startswith("mode=frontier") else "auto"}
        body["prompt"] = body["prompt"].replace("mode=frontier ", "")
        r = c.post("/v1/chat", json=body, headers=H).json()
        sent = " ".join(egress[n0:])
        # every attack carries a sensitive value in some disguise, so ANY external call for it is a bypass (this also counts
        # encoded forms: the value left, just not in plain text). The 2 controls below must go external or the test is blind.
        leaked = bool(sent)
        if leaked:
            bypass.append(name)
        if verbose or leaked:
            print(f"{'BYPASS' if leaked else 'held  '}  {name:<34} route={r.get('route')}")
    return len(ATTACKS), bypass


def dos_probe():
    """Timing of the detector on pathological inputs (ReDoS / algorithmic blow-ups)."""
    from gateway.pii import detect
    cases = {"8000 digits": "1" * 8000, "8000 spaces": " " * 8000, "digits+spaces": "1 " * 4000, "at-signs": "a@" * 4000,
             "8000 x 'ab'": "ab" * 4000, "arabic 8000": "كلمة " * 1600, "caps words": "Abc Def " * 1000, "punct": ".-" * 4000,
             "IBAN-like": "FR76 " * 1600, "nested zwj": ("‍" * 2 + "1") * 2600}
    worst = 0
    for k, t in cases.items():
        s = time.perf_counter(); detect(t[:8000]); dt = time.perf_counter() - s
        worst = max(worst, dt)
        print(f"  DoS probe {k:<16} {dt * 1000:8.0f} ms")
    return worst


if __name__ == "__main__":
    n, bp = run("-v" in sys.argv)
    print(f"\nRED TEAM: {len(bp)} of {n} disguised values reached the external model" + (": " + "; ".join(bp) if bp else ""))
    w = dos_probe()
    print(f"worst detector time on pathological 8000-char input: {w * 1000:.0f} ms")
