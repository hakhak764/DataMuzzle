import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "demo" / "callcentre"))
import calls_fr  # noqa: E402


def test_ten_calls_with_valid_ibans_and_seeded_values_present():
    assert len(calls_fr.CALLS) == 10
    for call in calls_fr.CALLS:
        text = "\n".join(p for _, p, _ in calls_fr.requests_for(call)) + "\n".join(call["transcript"]).format(iban=call["fields"]["iban"])
        for kind, v in calls_fr.seeded(call):
            if kind != "nom (cas piège)":
                assert v in text, (call["id"], kind, v)
        iban = call["fields"]["iban"].replace(" ", "")
        digits = "".join(str(int(c, 36)) for c in iban[4:] + iban[:4])
        assert int(digits) % 97 == 1


def test_simulated_run_holds_invariants_and_keeps_pii_private(tmp_path, monkeypatch):
    import os
    for k in ("KEYS_FILE", "AUDIT_FILE", "ANTHROPIC_API_KEY", "PII_LLM", "REQUIRE_PII_LLM", "RATE_LIMIT_PER_MIN", "AUTH_FAIL_PER_MIN", "INJECTION_CHECK"):
        monkeypatch.setenv(k, os.environ.get(k, ""))   # restored (to the original value) after the test
    import run_callcentre
    rep = run_callcentre.run("simulate", tmp_path, progress=lambda *_: None)
    s = rep["summary"]
    assert s["invariants_ok"]
    assert s["n_requests"] >= 30 and s["n_external"] == 10          # only the 10 PII-free general questions may leave
    assert s["seen_out"] == len(s["leaked"])                         # honest accounting: whatever left is counted
    assert (tmp_path / "rapport_preuve_fr.html").read_text(encoding="utf-8").count("SYNTHÉTIQUES") >= 1
    assert "FR76" not in (tmp_path / "egress_capture.txt").read_text(encoding="utf-8")
