import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "demo" / "client_audit"))
sys.path.insert(0, str(ROOT / "demo" / "callcentre"))


def test_blocks_are_split_on_dash_lines(tmp_path):
    import run_audit
    p = tmp_path / "s.txt"
    p.write_text("un\nsuite\n---\n\n deux \n  ---  \n\n---\ntrois\n", encoding="utf-8")
    assert run_audit.read_blocks(p) == ["un\nsuite", "deux", "trois"]


def test_simulated_audit_keeps_known_values_and_terms_inside(tmp_path, monkeypatch):
    for k in ("KEYS_FILE", "AUDIT_FILE", "ANTHROPIC_API_KEY", "PII_LLM", "REQUIRE_PII_LLM", "RATE_LIMIT_PER_MIN",
              "AUTH_FAIL_PER_MIN", "INJECTION_CHECK", "TERMS_DIR"):
        monkeypatch.setenv(k, os.environ.get(k, ""))
    import run_audit
    d = ROOT / "demo" / "client_audit"
    rep = run_audit.run(run_audit.read_blocks(d / "exemple_echantillon.txt"), "Exemple", "simulate",
                        run_audit.read_lines(d / "exemple_valeurs.txt"), run_audit.read_lines(d / "exemple_termes.txt"),
                        tmp_path, progress=lambda *_: None)
    s = rep["summary"]
    assert s["invariants_ok"] and s["n_requests"] == 4
    assert s["n_pii_external"] == 0 and s["watched_seen"] == 0
    out = (tmp_path / "egress_capture.txt").read_text(encoding="utf-8")
    assert "Orion" not in out and "Dubois" not in out
    md = (tmp_path / "rapport_audit_fr.md").read_text(encoding="utf-8")
    assert "pas un certificat" in md
    assert "Pré-audit gratuit" in md and "pilote" in md
