"""Local model backends: Ollama (default) and any OpenAI-compatible local server (e.g. Magnitude). Config tests only: no speed or accuracy claim."""
import json
import sys

import httpx
import pytest

from tests.test_app import make_app
from gateway import local_llm


def _openai_transport(seen):
    def handler(req):
        seen.append((str(req.url), dict(req.headers), json.loads(req.content)))
        return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": "magnitude says hi"}}]})
    return httpx.MockTransport(handler)


def test_openai_backend_answers_local_route(tmp_path, monkeypatch):
    env = {"LOCAL_BACKEND": "openai", "LOCAL_BASE_URL": "http://127.0.0.1:8000", "LOCAL_API_KEY": "k-local", "LOCAL_MODEL": "my-model"}
    c, h, _, audit = make_app(tmp_path, monkeypatch, frontier=True, env=env)
    seen = []
    sys.modules["gateway.app"].app.state.transport = _openai_transport(seen)
    r = c.post("/v1/chat", json={"prompt": "عيطلي ع 98918698"}, headers=h).json()
    assert r["route"] == "local" and r["answer"] == "magnitude says hi"
    url, headers, payload = seen[0]
    assert url == "http://127.0.0.1:8000/v1/chat/completions"
    assert headers["authorization"] == "Bearer k-local"
    assert payload["model"] == "my-model" and payload["messages"][0]["content"] == "عيطلي ع 98918698"
    assert "98918698" not in audit.read_text() and "k-local" not in audit.read_text()
    assert c.get("/v1/status", headers=h).json()["local_backend"] == "openai"


def test_default_backend_is_ollama(monkeypatch):
    monkeypatch.delenv("LOCAL_BACKEND", raising=False)
    monkeypatch.delenv("LOCAL_BASE_URL", raising=False)
    url, _, payload = local_llm.build("qwen3:8b", "hi")
    assert url.endswith("/api/generate") and payload["think"] is False and payload["prompt"] == "hi"


def test_v1_suffix_and_json_mode(monkeypatch):
    monkeypatch.setenv("LOCAL_BACKEND", "openai")
    monkeypatch.setenv("LOCAL_BASE_URL", "http://localhost:9000/v1/")
    url, _, payload = local_llm.build("m", "x", json_mode=True, temperature=0)
    assert url == "http://localhost:9000/v1/chat/completions"
    assert payload["response_format"] == {"type": "json_object"} and payload["temperature"] == 0


@pytest.mark.parametrize("base", ["https://api.openai.com", "http://8.8.8.8:8000", "http://example.com"])
def test_remote_host_refused(monkeypatch, base):
    monkeypatch.setenv("LOCAL_BACKEND", "openai")
    monkeypatch.setenv("LOCAL_BASE_URL", base)
    monkeypatch.delenv("LOCAL_ALLOW_REMOTE", raising=False)
    with pytest.raises(RuntimeError):
        local_llm.build("m", "x")


@pytest.mark.parametrize("base", ["http://127.0.0.1:8000", "http://10.0.0.7:8000", "http://192.168.1.5:80", "http://magnitude:8000", "http://box.local:8000"])
def test_private_hosts_allowed(monkeypatch, base):
    monkeypatch.setenv("LOCAL_BACKEND", "openai")
    monkeypatch.setenv("LOCAL_BASE_URL", base)
    assert local_llm.build("m", "x")[0].startswith(base)


def test_bad_config_fails_loudly(monkeypatch):
    monkeypatch.setenv("LOCAL_BACKEND", "nope")
    with pytest.raises(RuntimeError):
        local_llm.backend()
    monkeypatch.setenv("LOCAL_BACKEND", "openai")
    monkeypatch.delenv("LOCAL_BASE_URL", raising=False)
    with pytest.raises(RuntimeError):
        local_llm.base_url()
