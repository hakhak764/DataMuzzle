"""JSON bridge to agent_core for plugins that are not written in Python (OpenCode).

    echo '{"op": "mask", "session": "s1", "texts": ["DB_PASSWORD=Tunis2026!xK"]}' | python3 -I integrations/agent_cli.py
    -> {"texts": ["DB_PASSWORD=[DM_SECRET_1]"], "count": 1}

ops: mask (texts -> masked texts), restore (placeholders of this session -> real values), drop (delete the vault).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from integrations import agent_core as core  # noqa: E402


def handle(req: dict) -> dict:
    op, session = req.get("op"), str(req.get("session") or "")
    texts = [t if isinstance(t, str) else "" for t in req.get("texts") or []]
    if op == "drop":
        core.drop_vault(session)
        return {"texts": [], "count": 0}
    if op not in {"mask", "restore"}:
        raise ValueError(f"unknown op: {op!r}")
    with core.open_vault(session) as v:
        fn = v.mask if op == "mask" else v.restore
        done = [fn(t) for t in texts]
    return {"texts": [t for t, _ in done], "count": sum(n for _, n in done)}


if __name__ == "__main__":
    try:
        sys.stdout.write(json.dumps(handle(json.load(sys.stdin))))   # ASCII: half an emoji can't be written any other way
    except Exception as exc:   # the plugin treats any failure as "could not check" and fails closed
        sys.stderr.write(f"datamuzzle: {type(exc).__name__}: {exc}\n")
        sys.exit(1)
