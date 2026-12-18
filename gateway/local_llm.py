"""Private local model backend: Ollama (default) or any OpenAI-compatible local server (e.g. Magnitude).

  LOCAL_BACKEND   ollama (default) | openai
  LOCAL_BASE_URL  base URL of the local server. ollama: defaults to OLLAMA_URL / http://127.0.0.1:11434.
                  openai: required, e.g. http://127.0.0.1:8000  (the gateway calls <base>/v1/chat/completions;
                  a base that already ends in /v1 is accepted)
  LOCAL_API_KEY   optional Bearer key the local server wants (never logged)
  LOCAL_ALLOW_REMOTE=1  allow a non-private host (default: refused — the private route must stay on the client's own hardware)

Only the request/response shape differs; routing, PII detection and audit are unchanged. Nothing here is a measurement:
no detection or speed claim is made for any backend until it is measured on the client's own server (docs/22).
"""
import ipaddress
import os
from urllib.parse import urlparse


def backend() -> str:
    b = os.getenv("LOCAL_BACKEND", "ollama").strip().lower()
    if b not in ("ollama", "openai"):
        raise RuntimeError(f"LOCAL_BACKEND must be 'ollama' or 'openai', got {b!r}")
    return b


def base_url() -> str:
    default = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434") if backend() == "ollama" else ""
    url = (os.getenv("LOCAL_BASE_URL") or default).rstrip("/")
    if not url:
        raise RuntimeError("LOCAL_BACKEND=openai needs LOCAL_BASE_URL")
    return url


def is_private_host(host: str) -> bool:
    if host in ("localhost", "") or host.endswith(".local") or host.endswith(".internal") or "." not in host and ":" not in host:
        return True   # localhost, mDNS, docker/compose service names
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_loopback or ip.is_private or ip.is_link_local


def check_private(url: str) -> None:
    if os.getenv("LOCAL_ALLOW_REMOTE") == "1":
        return
    host = urlparse(url).hostname or ""
    if not is_private_host(host):
        raise RuntimeError(f"local model host {host!r} is not private; refusing (set LOCAL_ALLOW_REMOTE=1 only if you mean it)")


def build(model: str, prompt: str, *, json_mode: bool = False, temperature: float | None = None) -> tuple[str, dict, dict]:
    """Return (url, headers, payload) for one non-streaming completion on the configured local backend."""
    base = base_url()
    check_private(base)
    if backend() == "ollama":
        payload: dict = {"model": model, "prompt": prompt, "stream": False}
        if json_mode:
            payload["format"] = "json"
        if temperature is not None:
            payload["options"] = {"temperature": temperature}
        if model.startswith("qwen3"):
            payload["think"] = False
        return f"{base}/api/generate", {}, payload
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False}
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    if temperature is not None:
        payload["temperature"] = temperature
    headers = {"Authorization": f"Bearer {os.environ['LOCAL_API_KEY']}"} if os.getenv("LOCAL_API_KEY") else {}
    path = "/chat/completions" if base.endswith("/v1") else "/v1/chat/completions"
    return f"{base}{path}", headers, payload


def text_of(data: dict) -> str:
    """Extract the model's text from either response shape."""
    if "choices" in data:
        return ((data["choices"] or [{}])[0].get("message") or {}).get("content") or ""
    return data.get("response", "")
