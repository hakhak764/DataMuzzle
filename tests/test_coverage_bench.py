"""The coverage scorer: only a completely hidden value counts, and the frozen sets are the ones that were measured."""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bench"))
from run_coverage import COUNTRIES, load, state  # noqa: E402

SETS = ROOT / "bench" / "arab_coverage"


def test_half_a_number_is_not_hidden():
    text = "call 98 123 456"
    assert state(text, 5, 15, [("PHONE", 5, 15)]) == "hidden"
    assert state(text, 5, 15, [("PHONE", 5, 7), ("NUMSEQ", 8, 15)]) == "hidden"  # the space between two spans is not a leak
    assert state(text, 5, 15, [("PHONE", 5, 14)]) == "partly"
    assert state(text, 5, 15, []) == "visible"


def test_the_sets_are_frozen():
    for line in (ROOT / "bench" / "FROZEN_arab_coverage_v1.sha256").read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name


def test_every_country_is_in_the_test_set_and_no_pattern_is_in_both():
    dev, test = load(SETS / "dev.jsonl"), load(SETS / "test.jsonl")
    assert {line["country"] for line in test if line["gold"]} >= set(COUNTRIES)
    patterns = [{"-".join(line["id"].split("-")[:2]) for line in lines} for lines in (dev, test)]  # KIND-pattern-COUNTRY-serial
    assert not patterns[0] & patterns[1]
