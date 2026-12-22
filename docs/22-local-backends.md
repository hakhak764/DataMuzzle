# 22 — Local model backends (Ollama, or an OpenAI-compatible server such as Magnitude)

The private route answers on the client's own hardware. Until now that meant Ollama only. The gateway now also speaks the
OpenAI-compatible chat API, so a client who already runs a local inference engine (for example **Magnitude**) can use it.

**Status: supported by configuration and tested with a mock server. Not measured.** No detection, speed, memory or answer-quality claim is made for Magnitude
(or any non-Ollama backend) until it is run and measured on a client server. The detectors (regex, names, tagger) do not call the model at all;
only the optional context layer (`PII_LLM`), the optional difficulty triage (`DIFFICULTY_LLM`) and the local answer do, and their quality depends on the model served.

## Configuration (put in `/etc/gateway/gateway.env`, which the systemd unit already reads)

| Variable | Meaning |
|----------|---------|
| `LOCAL_BACKEND` | `ollama` (default) or `openai` |
| `LOCAL_BASE_URL` | Base URL of the local server. `openai`: required, e.g. `http://127.0.0.1:8000` (a base already ending in `/v1` is accepted). `ollama`: defaults to `OLLAMA_URL` / `http://127.0.0.1:11434` |
| `LOCAL_MODEL` | Model name the server knows (as before) |
| `LOCAL_API_KEY` | Optional Bearer key the local server requires (sent only to `LOCAL_BASE_URL`, never logged or audited) |
| `LOCAL_ALLOW_REMOTE=1` | Allow a non-private host. **Off by default** |

Example:

```
LOCAL_BACKEND=openai
LOCAL_BASE_URL=http://127.0.0.1:8000
LOCAL_MODEL=<the model name your server lists>
```

## What the gateway does

- `ollama`: `POST <base>/api/generate` (unchanged).
- `openai`: `POST <base>/v1/chat/completions` with one user message; the answer is read from `choices[0].message.content`.
  JSON-mode calls (context layer, triage) send `response_format: {"type": "json_object"}`; if a server ignores it, a reply that is not JSON makes that layer fail closed, as it already did.
- **The private route must stay private.** A `LOCAL_BASE_URL` whose host is not loopback / private-range / `.local` / a bare service name is refused (the local route then fails, and the existing fallback rules apply). `LOCAL_ALLOW_REMOTE=1` overrides this and is then the owner's decision.
- `/v1/status` (authenticated) shows `local_backend`.

## What the owner must still do

1. Install and start the server on the client's machine and note the model name it reports.
2. Set the variables above, restart the gateway, run one request through `/v1/chat` and read the audit line.
3. If the context layer is wanted, run `bench/run_bench.py` with `PII_LLM=1` against that model and publish the numbers whatever they are.
4. Measure memory and latency on that server before quoting any figure.
Evidence, not certification.

Tests: `tests/test_local_backend.py` (request shape, auth header, private-host guard, bad config).
