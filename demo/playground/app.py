"""DataMuzzle playground: paste text, see what would be masked before it reaches an LLM.

Rules only (no model, no API key, nothing leaves the machine). It runs the same detector as the gateway
(`gateway.pii.redact`) and shows the masked text plus each value that was found.

    uvicorn demo.playground.app:app --port 8000      # then open http://127.0.0.1:8000
    docker compose up                                # same, in a container

This is a local demo page, not the gateway: no client keys, no routing, no audit log. Do not expose it on the internet.
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field

from demo.playground.examples import SCENARIOS
from gateway.pii import detect, redact

MAX_CHARS = 5000

app = FastAPI(title="DataMuzzle playground", version="0.1", docs_url=None, redoc_url=None)

EXAMPLES = [x["text"] for x in SCENARIOS]   # realistic, invented; docs/EXAMPLES.md shows the same set with its misses


class RedactIn(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_CHARS)


@app.post("/api/redact")
def api_redact(body: RedactIn):
    ents = [e for e in detect(body.text) if e.type != "UNVERIFIED"]
    masked, mapping = redact(body.text, entities=ents)
    return {
        "masked": masked,
        "found": [{"tag": tag, "value": value} for tag, value in mapping.items()],
        "layer": "rules only",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>DataMuzzle playground</title><link rel="icon" type="image/png" href="/favicon.png">
<style>
 body{font-family:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans Arabic",sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1f2328;background:#fff}
 h1{margin:.2rem 0;font-size:1.6rem} .sub{color:#57606a;margin:0 0 1.2rem}
 textarea{width:100%;min-height:120px;font:inherit;padding:.7rem;border:1px solid #d0d7de;border-radius:8px;box-sizing:border-box}
 button{font:inherit;padding:.5rem 1rem;border-radius:8px;border:1px solid #d0d7de;background:#f6f8fa;cursor:pointer;margin:.3rem .3rem 0 0}
 button.go{background:#1f6feb;color:#fff;border-color:#1f6feb}
 .box{border:1px solid #d0d7de;border-radius:8px;padding:.8rem;margin-top:1rem;white-space:pre-wrap;unicode-bidi:plaintext;min-height:2rem}
 .label{font-weight:600;margin-top:1.2rem} table{border-collapse:collapse;margin-top:.5rem} td{border-bottom:1px solid #eaeef2;padding:.3rem .8rem .3rem 0;unicode-bidi:plaintext}
 .note{color:#57606a;font-size:.9rem;margin-top:1.5rem}
</style></head><body>
<h1>DataMuzzle playground</h1>
<p class="sub">Paste a prompt. See what an external LLM would receive after masking. Rules only, runs on this machine, nothing is sent anywhere.</p>
<textarea id="t" dir="auto" placeholder="Type or paste text in Arabic, French, English or a mix..."></textarea>
<div id="ex"></div>
<button class="go" id="go">Mask it</button>
<div class="label">What the external model would receive</div><div class="box" id="out" dir="auto"></div>
<p class="note" id="vis"></p>
<div class="label">What was found (stays on your server)</div><table id="found"></table>
<p class="note">Honest limits: rules alone miss about half the Arabic news sentences with a name or place, and a third of French ones.
Phones, emails, IBANs, cards and national IDs are caught far more reliably. Full numbers: BENCHMARK.md in the repository.</p>
<script>
const EX = __EXAMPLES__;
const ex = document.getElementById('ex');
EX.forEach(s => { const b = document.createElement('button'); b.textContent = s.label;
  b.onclick = () => { document.getElementById('t').value = s.text; document.getElementById('vis').textContent = 'Left visible: ' + s.visible; run(); };
  ex.appendChild(b); });
async function run() {
  const text = document.getElementById('t').value; if (!text.trim()) return;
  const r = await fetch('/api/redact', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({text})});
  const out = document.getElementById('out'), tb = document.getElementById('found'); tb.textContent = '';
  if (!r.ok) { out.textContent = 'Error ' + r.status + ' (max 5000 characters)'; return; }
  const j = await r.json(); out.textContent = j.masked;
  if (!j.found.length) { const tr = tb.insertRow(); tr.insertCell().textContent = 'Nothing detected'; }
  j.found.forEach(f => { const tr = tb.insertRow(); tr.insertCell().textContent = f.tag; tr.insertCell().textContent = f.value; });
}
document.getElementById('go').onclick = () => { document.getElementById('vis').textContent = ''; run(); };
</script></body></html>"""


_FAVICON = Path(__file__).with_name("favicon.png").read_bytes()   # the fox icon, docs/assets/logo


@app.get("/favicon.png", include_in_schema=False)
def favicon():
    return Response(_FAVICON, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/", response_class=HTMLResponse)
def page():
    import json
    return PAGE.replace("__EXAMPLES__", json.dumps([{"label": x["id"], "text": x["text"], "visible": x["visible"]} for x in SCENARIOS], ensure_ascii=False).replace("</", "<\\/"))
