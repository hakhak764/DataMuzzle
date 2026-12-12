"""Démo « passeport de conformité IA » pour centres d'appels — 10 conversations fictives en français.

Fait passer 10 conversations (≈32 requêtes) dans le VRAI gateway (gateway/app.py, inchangé), puis produit un rapport de preuve
de 2 pages en français à partir du journal d'audit (chaîne HMAC) et du registre de sortie (egress).

Deux modes :
  --simulate (défaut) : modèles simulés, aucune dépendance externe, aucun appel réseau — sert aux tests/CI et à voir le rapport.
  --live               : le modèle PRIVÉ est le vrai Ollama de votre machine (OLLAMA_URL, LOCAL_MODEL, défaut qwen3:8b) et la couche
                         « contexte » (noms/lieux) passe par ce modèle (PII_LLM=1, REQUIRE_PII_LLM=1). Le modèle EXTERNE reste un
                         ENREGISTREUR : ce qui partirait vers Internet est capturé mot pour mot, mais RIEN n'est envoyé (aucune clé API).
Option : TAGGER_MODEL=chemin/vers/modele.json.gz active le tagger appris (docs/18).
Sortie : demo/callcentre/out/{rapport_preuve_fr.md, rapport_preuve_fr.html, egress_capture.txt, audit.jsonl}.
"""
import argparse
import hashlib
import importlib
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import calls_fr  # noqa: E402
from report_fr import build_report  # noqa: E402


class _LiveTransport(httpx.AsyncBaseTransport):
    """Ollama = vrai réseau local ; api.anthropic.com = enregistreur (rien ne sort)."""
    def __init__(self, recorder):
        self.real = httpx.AsyncHTTPTransport()
        self.recorder = recorder

    async def handle_async_request(self, request):
        if request.url.host == "api.anthropic.com":
            return self.recorder(request)
        return await self.real.handle_async_request(request)


def run(mode="simulate", out=None, progress=print):
    live = mode == "live"
    out = Path(out or ROOT / "demo" / "callcentre" / "out")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="pal-cc-"))
    key = "demo-centre-appels"
    (work / "keys.json").write_text(json.dumps({hashlib.sha256(key.encode()).hexdigest(): "centre-demo"}))
    H = {"Authorization": f"Bearer {key}"}
    egress = []                                   # charges utiles qui seraient parties vers le modèle externe, mot pour mot

    def recorder(req):
        body = json.loads(req.content)
        egress.append(body["messages"][0]["content"])
        return httpx.Response(200, json={"content": [{"type": "text", "text": "[réponse externe simulée]"}],
                                         "usage": {"input_tokens": 60, "output_tokens": 40}})

    def sim_upstream(req):
        if req.url.host == "api.anthropic.com":
            return recorder(req)
        return httpx.Response(200, json={"response": "[réponse du modèle privé simulée]"})

    env = {"KEYS_FILE": str(work / "keys.json"), "AUDIT_FILE": str(work / "audit.jsonl"), "ANTHROPIC_API_KEY": "recorder-not-a-real-key",
           "PII_LLM": "1" if live else "0", "REQUIRE_PII_LLM": "1" if live else "0", "RATE_LIMIT_PER_MIN": "1000", "AUTH_FAIL_PER_MIN": "1000",
           "INJECTION_CHECK": "1"}
    for k, v in env.items():
        os.environ[k] = v
    import gateway.app as m
    m = importlib.reload(m)
    m.app.state.transport = _LiveTransport(recorder) if live else httpx.MockTransport(sim_upstream)
    c = TestClient(m.app)

    rows = []                                      # une ligne par requête
    t0 = time.time()
    for call in calls_fr.CALLS:
        for kind, prompt, has_pii in calls_fr.requests_for(call):
            n0 = len(egress)
            r = c.post("/v1/chat", json={"prompt": prompt}, headers=H)
            r = r.json() if r.status_code == 200 else {"route": f"erreur {r.status_code}", "reason": "-", "pii_detected": []}
            rows.append(dict(call=call["id"], kind=kind, has_pii=has_pii, route=r["route"], reason=r["reason"],
                             pii=r["pii_detected"], sent=egress[n0:]))
            progress(f"  appel {call['id']:>2} · {kind:<9} → {r['route']:<8} PII: {','.join(r['pii_detected']) or '-'}")
    elapsed = time.time() - t0

    from gateway.audit import anchor, load_key
    log = work / "audit.jsonl"
    k = load_key(log)
    anc = anchor(log)
    layers = {"mode": mode, "rules": True, "llm": live, "tagger": bool(os.environ.get("TAGGER_MODEL")),
              "local_model": m.LOCAL_MODEL if live else "simulé", "elapsed_s": round(elapsed), "version": m.app.version}
    rep = build_report(log, k, anc, calls_fr.CALLS, rows, egress, layers)
    (out / "rapport_preuve_fr.md").write_text(rep["md"], encoding="utf-8")
    (out / "rapport_preuve_fr.html").write_text(rep["html"], encoding="utf-8")
    (out / "egress_capture.txt").write_text("\n\n".join(f"[{i}] {t}" for i, t in enumerate(egress, 1)) or "(rien n'est sorti)", encoding="utf-8")
    shutil.copy(log, out / "audit.jsonl")
    (out / "anchor.txt").write_text(anc + "\n")        # en production : à conserver HORS du serveur
    shutil.rmtree(work, ignore_errors=True)
    return rep


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--simulate", action="store_true")
    g.add_argument("--live", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    print("Passeport de conformité IA — démo centres d'appels (données 100 % fictives)")
    rep = run("live" if a.live else "simulate", a.out)
    s = rep["summary"]
    print(f"\nRésultat : {s['n_requests']} requêtes · {s['n_local']} restées en privé · {s['n_external']} parties vers le modèle externe (enregistreur) · "
          f"valeurs sensibles semées : {s['seeded']} · retrouvées dans ce qui est sorti : {s['seen_out']} · invariants : {'OK' if s['invariants_ok'] else 'ÉCHEC'}")
    print(f"Rapport : {(Path(a.out) if a.out else ROOT / 'demo' / 'callcentre' / 'out') / 'rapport_preuve_fr.html'}")
    sys.exit(0 if s["invariants_ok"] else 1)
