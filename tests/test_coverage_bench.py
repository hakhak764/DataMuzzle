"""The coverage scorer: only a completely hidden value counts, and the frozen sets are the ones that were measured."""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bench"))
from run_coverage import COUNTRIES, load, score, state  # noqa: E402

SETS = ROOT / "bench" / "arab_coverage"


def test_half_a_number_is_not_hidden():
    text = "call 98 123 456"
    assert state(text, 5, 15, [("PHONE", 5, 15)]) == "hidden"
    assert state(text, 5, 15, [("PHONE", 5, 7), ("NUMSEQ", 8, 15)]) == "hidden"  # the space between two spans is not a leak
    assert state(text, 5, 15, [("PHONE", 5, 14)]) == "partly"
    assert state(text, 5, 15, []) == "visible"
    assert state("!!??", 0, 4, []) == "visible"   # no letter and no digit, still a password


def test_harmless_text_hidden_beside_a_value_is_counted():
    text = "mail a@example.com or b@example.com"
    line = {"id": "x", "country": "XX", "kind": "EMAIL", "lang": "en", "shape": "chat", "plain": text, "gold": [("EMAIL", 5, 18)]}
    r = score([line], "gateway")
    assert (r["clean"], r["partly"]) == ([0, 0], 0) and r["lang"]["en", "EMAIL"] == [1, 1]
    assert r["beside"] == [11, 17]   # the second address, not "mail" and "or"


def test_the_sets_are_frozen():
    for line in "".join((ROOT / "bench" / f"FROZEN_{name}_v1.sha256").read_text() for name in ("arab_coverage", "payroll", "tables")).splitlines():
        digest, name = line.split()
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name


def test_every_country_is_in_the_test_set_and_no_pattern_is_in_both():
    dev, test = load(SETS / "dev.jsonl"), load(SETS / "test.jsonl")
    assert {line["country"] for line in test if line["gold"]} >= set(COUNTRIES) - {"FR"}
    patterns = [{"-".join(line["id"].split("-")[:2]) for line in lines} for lines in (dev, test)]  # KIND-pattern-COUNTRY-serial
    assert not patterns[0] & patterns[1]


def test_no_wrong_layer_and_no_look_at_the_test_set():
    for args in (["dev.jsonl", "--layer", "extension"], ["test.jsonl", "-v"]):
        run = subprocess.run([sys.executable, ROOT / "bench" / "run_coverage.py", SETS / args[0], *args[1:]], capture_output=True, text=True)
        assert run.returncode == 2 and not run.stdout, args
