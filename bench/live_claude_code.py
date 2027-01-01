"""The plugin in a real Claude Code session, with a stand-in for the AI company on this machine that writes down what it receives.

    python bench/live_claude_code.py            # needs `claude` on the PATH; no account, no key, nothing leaves this machine

Every file, name and number is invented. For each case it prints which real values the stand-in received.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALUES = ["Trabelsi", "98 452 117", "08123456", "soleil", "Tunis2026!xK", "nadia.benjelloun"]


def stand_in(steps, got):
    """Answers the main conversation with one tool call after the other, then with "done"."""
    left = list(steps)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def _send(self, kind, body):
            self.send_response(200)
            self.send_header("content-type", kind)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self._send("application/json", b"{}")

        do_HEAD = do_GET

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
            if "messages" not in body or "count_tokens" in self.path:
                return self._send("application/json", b'{"input_tokens": 10}')
            got.append(json.dumps([body["messages"], body.get("system")], ensure_ascii=False))
            step = left.pop(0) if body.get("tools") and left else None
            block = {"type": "tool_use", "id": f"toolu_{len(got):04d}", "name": step[0], "input": {}} if step else {"type": "text", "text": ""}
            delta = {"type": "input_json_delta", "partial_json": json.dumps(step[1])} if step else {"type": "text_delta", "text": "done"}
            message = {"id": "msg_1", "type": "message", "role": "assistant", "model": body["model"], "content": [], "stop_reason": None, "stop_sequence": None,
                       "usage": {"input_tokens": 1, "output_tokens": 1}}
            reason = "tool_use" if step else "end_turn"
            if not body.get("stream"):
                whole = {**block, "input": step[1]} if step else {"type": "text", "text": "done"}
                return self._send("application/json", json.dumps({**message, "content": [whole], "stop_reason": reason}).encode())
            events = [{"type": "message_start", "message": message}, {"type": "content_block_start", "index": 0, "content_block": block},
                      {"type": "content_block_delta", "index": 0, "delta": delta}, {"type": "content_block_stop", "index": 0},
                      {"type": "message_delta", "delta": {"stop_reason": reason, "stop_sequence": None}, "usage": {"output_tokens": 5}}, {"type": "message_stop"}]
            self._send("text/event-stream", "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode())
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def session(prompt, steps, files, **env):
    with tempfile.TemporaryDirectory() as tmp:
        project, home, got = Path(tmp, "project"), Path(tmp, "home"), []
        for name, text in files.items():
            path = project / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        home.mkdir()
        steps = [(tool, {k: v.replace("PROJECT", str(project)) if isinstance(v, str) else v for k, v in given.items()}) for tool, given in steps]
        server = stand_in(steps, got)
        try:
            done = subprocess.run(
                ["claude", "-p", prompt, "--plugin-dir", str(ROOT), "--allowedTools", "Read,Bash,Write,Grep"], cwd=project, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL,
                env={"PATH": os.environ["PATH"], "HOME": str(home), "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{server.server_port}", "ANTHROPIC_API_KEY": "sk-not-a-key",
                     "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "DISABLE_TELEMETRY": "1", "DISABLE_AUTOUPDATER": "1", "NO_PROXY": "127.0.0.1", **env})
        finally:
            server.shutdown()
        written = {p.name: p.read_text(encoding="utf-8") for p in project.glob("out*")}
        return "\n".join(got), done.stdout, written


FILES = {"clients.csv": "nom,tel,cin,mot de passe\nMohamed Trabelsi,98 452 117,08123456,soleil\n", "app.env": "DB_PASSWORD=Tunis2026!xK\nADMIN=nadia.benjelloun@gmail.com\n",
         "export.json": json.dumps({"client": "محمد الطرابلسي", "password": "Tunis2026!xK"})}
CASES = {
    "a file is read": ("go", [("Read", {"file_path": "PROJECT/clients.csv"})]),
    "a command prints settings": ("go", [("Bash", {"command": "cat app.env", "description": "x"})]),
    "the command fails": ("go", [("Bash", {"command": "cat app.env; exit 3", "description": "x"})]),
    "it fails and waits for others": ("go", [("Bash", {"command": "(sleep 0.2; cat app.env) & wait; tail -1 clients.csv; ls nofile", "description": "x"})]),
    "the last rows of a table": ("go", [("Bash", {"command": "tail -1 clients.csv", "description": "x"})]),
    "a search finds a row": ("go", [("Grep", {"pattern": "98 4", "output_mode": "content"})]),
    "the prompt names a file with @": ("résume @clients.csv", []),
    "the same in Arabic": ("لخّص @clients.csv، من فضلك", []),
    "JSON with coded letters": ("go", [("Read", {"file_path": "PROJECT/export.json"})]),
    "a secret is written back": ("go", [("Bash", {"command": "cat app.env", "description": "x"}), ("Write", {"file_path": "PROJECT/out.env", "content": "PW=[DM_SECRET_1]\n"})]),
}


def main():
    if not shutil.which("claude"):
        sys.exit("claude is not on the PATH")
    print(subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip())
    leaks = 0
    for name, (prompt, steps) in CASES.items():
        sent, _, written = session(prompt, steps, FILES)
        out = [v for v in VALUES + ["\\u0645\\u062d\\u0645\\u062f", "محمد"] if v in sent or json.dumps(v)[1:-1] in sent]
        leaks += bool(out)
        kept = "" if not written else " | on disk: " + ("the real value" if "Tunis2026!xK" in "".join(written.values()) else "A PLACEHOLDER")
        print(f"{'LEAK' if out else 'ok  '} {name:32} received: {', '.join(out) or 'no real value'}; placeholders: {len(set(re.findall(r'DM_[A-Z]+_[0-9]+', sent)) - {'DM_SECRET_1', 'DM_EMAIL_2', 'DM_IBAN_1'})}{kept}")
    print(f"\n{len(CASES) - leaks} of {len(CASES)} cases without a leak")
    return 1 if leaks else 0


if __name__ == "__main__":
    sys.exit(main())
