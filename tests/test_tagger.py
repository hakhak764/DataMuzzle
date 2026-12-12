import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bench"))
import pytest  # noqa: E402

from gateway.pii import detect  # noqa: E402


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    from synth_tn import make
    from train_tagger import train
    data = []
    for toks in make(600, 3):
        data.append(([(w, 0, 0) for w, _ in toks], [t for _, t in toks]))
    p = tmp_path_factory.mktemp("m") / "t.json.gz"
    train(data, 3, 2).save(p)
    return str(p)


def test_off_by_default(monkeypatch):
    monkeypatch.delenv("TAGGER_MODEL", raising=False)
    assert detect("Appelle Zxqvbn sur le portable") is not None  # no crash, layer off


def test_tagger_finds_unseen_name_by_context(model, monkeypatch):
    monkeypatch.setenv("TAGGER_MODEL", model)
    t = "Contactez M. Zorbaghi chez le client demain"
    assert any(e.type == "PER" for e in detect(t))


def test_public_entities_ignored(model, monkeypatch):
    monkeypatch.setenv("TAGGER_MODEL", model)
    assert [e for e in detect("Quelle est la capitale de la France ?") if e.type in ("PER", "LOC")] == []


def test_fail_closed_when_model_missing(monkeypatch, tmp_path):
    monkeypatch.setenv("TAGGER_MODEL", str(tmp_path / "nope.json.gz"))
    assert any(e.type == "UNVERIFIED" for e in detect("bonjour"))
