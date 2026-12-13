#!/usr/bin/env bash
# Updates an already-deployed gateway to a new commit, in one command, as root:
#   REF=<commit SHA or tag> bash /opt/private-ai-lab/infra/update-gateway.sh
# Keeps client keys, the audit log and /etc/gateway/gateway.env untouched (it never creates a key).
# Records the running commit, checks out REF, reinstalls dependencies, restarts the gateway, then checks
# /health and that a sensitive prompt still routes local. If any step fails it returns to the recorded commit.
# It does NOT rewrite the systemd unit or Caddyfile: if infra/ changed it says so (use deploy-gateway.sh then).
set -uo pipefail
REF="${REF:?set REF to the reviewed commit SHA (or tag) to deploy; there is no default}"
APP="${APP:-/opt/private-ai-lab}"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:8080/health}"
[ "$(id -u)" = 0 ] || { echo "run as root (sudo -i)"; exit 1; }
[ -d "$APP/.git" ] || { echo "no deployment at $APP: use deploy-gateway.sh first"; exit 1; }

git_() { git -C "$APP" "$@"; }
PREV=$(git_ rev-parse HEAD) || exit 1
[ -z "$(git_ status --porcelain --untracked-files=no)" ] || { echo "local changes in $APP: stop"; exit 1; }
echo "current: $PREV"

health() {   # up to 20 s for the service to answer {"status":"ok"}
  for _ in $(seq 20); do curl -fs "$HEALTH_URL" 2>/dev/null | grep -q '"status":"ok"' && return 0; sleep 1; done; return 1
}
private_route() {   # a prompt with a phone number must be detected and must route local, never frontier
  (cd "$APP" && "$APP/.venv/bin/python" - <<'PY'
from gateway.pii import detect
from gateway.router import decide
p = "My name is Hiba, call 0541236887. Explain TLS 1.3 handshake resumption in depth."
d = decide(p, pii_found=bool(detect(p)), mode="frontier", frontier_ok=True)
assert d.route == "local", d
PY
  )
}
install_and_restart() {
  "$APP/.venv/bin/pip" install -q -r "$APP/requirements.txt" && systemctl restart gateway
}
rollback() {
  echo "FAILED: $1 -> rolling back to $PREV"
  git_ checkout -q "$PREV" && install_and_restart
  if health; then echo "rolled back, gateway healthy at $PREV"; else echo "ROLLBACK ALSO UNHEALTHY: journalctl -u gateway -n 40"; fi
  exit 1
}

git_ fetch -q --tags origin || { echo "fetch failed"; exit 1; }
git_ checkout -q "$REF" || { echo "cannot check out $REF"; exit 1; }
git_ merge -q --ff-only "origin/$REF" 2>/dev/null || true   # only when REF is a branch
NEW=$(git_ rev-parse HEAD)
[ "$NEW" != "$PREV" ] || echo "already at $NEW (re-checking anyway)"
if ! git_ diff --quiet "$PREV" "$NEW" -- infra/; then
  echo "NOTE: infra/ changed between $PREV and $NEW; the systemd unit and Caddyfile were NOT updated (see docs/14)."
fi

install_and_restart || rollback "pip install or restart"
health              || rollback "/health did not answer"
private_route       || rollback "sensitive prompt did not route local"
echo "OK: gateway at $NEW (was $PREV). Client keys and audit log unchanged. Rollback: REF=$PREV bash $APP/infra/update-gateway.sh"
