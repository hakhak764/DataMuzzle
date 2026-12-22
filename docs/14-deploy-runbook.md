# Deploy runbook (latest main) — nothing here has been run on the server by Claude

Server user `hakim` (root SSH disabled). Use the DigitalOcean Recovery Console, then `sudo -i`. Run one command at a time.
Step 0 of each phase is a check; stop and report if it is not as stated.

## Updating an existing deployment (one command)
After the first deploy, update with the script in the checkout. It never creates a client key and never touches `keys.json`, the audit log or `gateway.env`. It records the running commit, checks out `REF`, reinstalls requirements, restarts, checks `/health` and that a sensitive prompt still routes local, and **rolls back to the recorded commit by itself** if any step fails:
```
REF=<full SHA> bash <(curl -fsSL https://raw.githubusercontent.com/hakhak764/private-ai-lab/<full SHA>/infra/update-gateway.sh)
```
It does not rewrite the systemd unit or the Caddyfile; if `infra/` changed it prints a note, and then `deploy-gateway.sh` is needed (it mints a new client key). Tested locally with a stand-in `systemctl`: good update, same commit, broken app (rolled back), router that sends PII to frontier (rolled back); not run on the real server.

## Phase 1 — deploy and MEASURE (frontier stays OFF; no API key anywhere)
1. Pin the exact reviewed commit (after the PR is merged by the owner):
```
git ls-remote https://github.com/hakhak764/private-ai-lab.git refs/heads/main
```
2. Deploy (replace `<SHA>` with the full hash printed above, `<client>` with a name, and `<host>` with the server's public
   hostname; for the lab box that is its IP with dashes plus `.sslip.io`, kept out of the repository):
```
REF=<SHA> DOMAIN=<host> bash <(curl -fsSL https://raw.githubusercontent.com/hakhak764/private-ai-lab/<SHA>/infra/deploy-gateway.sh) <client>
```
   It prints the client key once and the audit anchor. Save both **off the server**.
3. Check health (expect `{"status":"ok"}`; `/health` is deliberately minimal, configuration is only on authenticated `/v1/status`):
```
curl -s 127.0.0.1:8080/health
```
4. Measure the deployed model (Ollama and the model are already on the server):
```
cd /opt/private-ai-lab && NER_MODEL=qwen2.5:0.5b .venv/bin/python bench/run_bench.py bench/arabic_pii_v3_heldout.txt --llm
```
```
cd /opt/private-ai-lab && NER_MODEL=qwen2.5:0.5b .venv/bin/python bench/run_bench.py bench/pt_br_pii_v1.txt --llm
```
   Or both at once, read-only (`infra/measure-detector.sh`, prints model, free memory and both results):
```
cd /opt/private-ai-lab && bash infra/measure-detector.sh qwen2.5:0.5b
```
   Send the outputs (ALL recall, LEAK RATE, false alarms) back. Publish them whatever they are. `NER_MODEL` now defaults to `LOCAL_MODEL`, so the explicit variable is only for clarity.

## Phase 2 — enable the name/place layer (only after phase 1 numbers are read)
1. Edit the env file (no key needed for this step):
```
echo 'PII_LLM=1' >> /etc/gateway/gateway.env
```
2. Restart and check the service answers, then read the layer state on `/v1/status` (authenticated):
```
systemctl restart gateway && sleep 3 && curl -s 127.0.0.1:8080/health
```
3. Test a sensitive request (client key from phase 1, typed at the prompt so it is not stored in shell history):
```
read -rs K; curl -s -H "Authorization: Bearer $K" -H 'content-type: application/json' -d '{"prompt":"My name is Hiba, call 0541236887"}' 127.0.0.1:8080/v1/chat; unset K
```
   Expect route `local`, never `frontier`.
   Cost cap: `FRONTIER_DAILY_TOKENS` (default 200000 tokens per client per UTC day; over it, requests are answered locally with reason `frontier_quota_exceeded`; `0` = unlimited) can be changed in `/etc/gateway/gateway.env`. The counter is in memory: a restart resets it, and the check happens before the call, so one request can overshoot.
4. Frontier (Claude) stays off until the owner adds `ANTHROPIC_API_KEY` to `/etc/gateway/gateway.env` himself, via `read -rs` + `sed`/editor. Claude never receives or uses the key.

## Phase 3 (optional) — Presidio layer, only after measuring memory (server has 1 GB)
Not enabled by default; +~130 MB RSS was measured off-server only. Check free memory before and after:
```
free -m
```
```
cd /opt/private-ai-lab && .venv/bin/pip install -r requirements-presidio.txt && .venv/bin/python -m spacy download en_core_web_sm
```
```
cd /opt/private-ai-lab && .venv/bin/python bench/measure_resources.py --presidio && .venv/bin/python bench/run_bench.py bench/arabic_pii_v3_heldout.txt --presidio
```
Only if memory is comfortable: `echo 'PII_PRESIDIO=1' >> /etc/gateway/gateway.env && systemctl restart gateway`, then `read -rs K; curl -s -H "Authorization: Bearer $K" 127.0.0.1:8080/v1/status; unset K` must show `"pii_presidio_layer":true` (`/health` is deliberately minimal and does not show it), and `free -m` again. Unverified risk: the service unit sets `MemoryDenyWriteExecute=true`; spaCy/numpy were not tested under it. If the gateway crashes or everything routes local after enabling, check `journalctl -u gateway -n 30` and report — do not loosen the sandbox without review. If the model is missing the gateway fails closed (everything routes local) — it does not leak.

## Phase 4 — client terms (secrets/injection/output scan are already on by default after deploying this version)
Per-client confidential terms (project and customer names, internal codes), one per line. Replace `<client>` with the client name used at deploy:
```
install -d -o root -g gateway -m 750 /etc/gateway/terms
```
```
printf 'Project Falcon\nAcme Holdings\n' > /etc/gateway/terms/<client>.txt && chown root:gateway /etc/gateway/terms/<client>.txt && chmod 640 /etc/gateway/terms/<client>.txt
```
```
echo 'TERMS_DIR=/etc/gateway/terms' >> /etc/gateway/gateway.env && systemctl restart gateway
```
A shared list for all clients goes in `/etc/gateway/terms/_all.txt`. Files are re-read when changed (no restart). A term missing from the list is not protected (`docs/15`).

## After any phase — evidence
Print the anchor again and store it off the server; copy the HMAC key to the client's safe, not to the server's backups:
```
cd /opt/private-ai-lab && .venv/bin/python -m gateway.verify_audit /var/lib/gateway/audit.jsonl --key-hex "$(grep AUDIT_HMAC_KEY /etc/gateway/gateway.env | cut -d= -f2)" --print-anchor
```
The tamper-evidence claim holds only if the anchor is stored off the server and the key is controlled by the client (`docs/offer/05-claims-register.md`).
