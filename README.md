# Private AI Lab

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)

🇫🇷 [Version française](README.fr.md)

A privacy-aware AI gateway, built step by step while learning DevOps and cybersecurity.

**The problem:** companies want frontier-level AI, but cannot send sensitive data (clients, contracts, health, finance) to external APIs. Generic redaction tools are mostly built for English and miss names, numbers and addresses in Arabic, Tunisian/Maghrebi dialect and mixed Arabic-French text.

**The approach:** a gateway that keeps sensitive requests on a private model the company controls, sends only redacted, non-sensitive work to frontier models, and logs every decision in a tamper-evident audit trail.

## Roadmap
- [x] Phase 1 — Workstation + first local LLM (Ollama); small vs medium model comparison
- [x] Phase 2 — Hardened cloud server: key-only SSH, no root, ufw, fail2ban, auto security updates
- [x] Phase 3 — Private AI API behind a reverse proxy with TLS + authentication
- [x] Phase 4 — **Hybrid gateway** (v0.2): PII → private model; hard PII-free requests → Claude after redaction; easy ones stay local; tamper-evident audit log. v0.3 hardening in [`docs/11`](docs/11-hardening-v0.3.md); redeploy pending
- [ ] Phase 5 — **Arabic / Darija / French PII detection** with a measured benchmark against a generic tool
- [~] Phase 6 — Client-ready demo + proof report + offer kit ([`docs/12`](docs/12-phase6-demo-and-offer.md), [`docs/offer/`](docs/offer/)); monitoring and backups still to do

**Try it (no server, no API key):** `python demo/run_demo.py`

## Benchmark
Honest numbers, bad ones included, against Microsoft Presidio on public Arabic and French text: see [`BENCHMARK.md`](BENCHMARK.md).
On public Arabic news, rules alone still miss about half the sentences with a person or place (52%); with the optional learned
tagger the leak is 13% with 12% false alarms, where Presidio's default analyzer leaks 12% but flags 80% of clean sentences.
Reproduce with `bash bench/headline.sh`.

## Journal
See [`docs/`](docs/) — one file per step, including the problems hit and how they were solved.

## License
[GNU AGPL-3.0](LICENSE). You can use, change and share the code. If you run a modified version as a network service, you must
offer its source to the people who use it. For use under other terms (for example inside a closed commercial product), commercial
licensing is available on request: open an issue.
