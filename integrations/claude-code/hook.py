"""DataMuzzle hooks for Claude Code. One script for every event; Claude Code passes the event as JSON on stdin.

  SessionStart      tells Claude what [DM_SECRET_1]-style placeholders are (a few lines of context), and tells you when a CLAUDE.md holds
                    private values: Claude Code loads it by itself, and no hook can change it
  UserPromptSubmit  a prompt with a secret or personal data is stopped, and a masked copy is offered to resend. So is a prompt that names a
                    file with "@" when the file holds such values: Claude Code attaches it without asking any hook
  PostToolUse       what a tool returns (file reads, command output, search results, MCP results) is masked before
                    Claude sees it; the same value gets the same placeholder for the whole session
  PreToolUse        placeholders in what Claude writes (Write, Edit, MultiEdit, NotebookEdit) get their real value
                    back, so files on disk stay correct; shell commands only with DATAMUZZLE_RESTORE_SHELL=1. You are asked before a PDF is read
  SessionEnd        the session's vault (placeholder -> real value, local file, 0600) is deleted

Claude Code shows a tool's output as it is when a hook crashes or takes too long. So nothing here may do either: whatever goes wrong, the output
is withheld.

Settings (environment variables): DATAMUZZLE_PROFILE=dev|full (full also masks names and places; default dev),
DATAMUZZLE_PROMPT=block|off (default block), DATAMUZZLE_PDF=ask|allow (default ask), DATAMUZZLE_RESTORE_SHELL=1, DATAMUZZLE_DISABLE=1.
"""
import json
import os
import re
import signal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # repo root, ahead of the project Claude works in

try:
    from integrations import agent_core as core  # noqa: E402
except Exception as exc:   # a Python that is too old, a broken install: see main()
    core, broken = None, exc

WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
SHELL_TOOLS = {"Bash", "PowerShell"}
WITHHELD = "[DataMuzzle: output withheld because it could not be checked]"
SECONDS = {"PostToolUse": 90, "UserPromptSubmit": 20}   # less than the time limits in hooks.json
LARGEST_FILE = 500_000   # a larger one could not be checked in time

CONTEXT = (
    "DataMuzzle is active in this session. Secrets and personal data in tool results are replaced by placeholders "
    "such as [DM_SECRET_1], [DM_EMAIL_2] or [DM_IBAN_1]; the same value always has the same placeholder. Use the "
    "placeholders as they are when you edit or write files: DataMuzzle puts the real values back on disk. Do not "
    "try to guess or recover the hidden values."
)


class TooSlow(BaseException):   # not an Exception: the rules catch those of a part and go on with the next
    pass


def start_clock(event: str) -> None:
    def ring(*_):
        raise TooSlow
    if event in SECONDS and hasattr(signal, "setitimer"):   # not on Windows
        signal.signal(signal.SIGALRM, ring)
        signal.setitimer(signal.ITIMER_REAL, SECONDS[event])


# Claude Code takes a changed result only in the shape of the tool's own, and shows the real one otherwise: what says which shape it is stays.
_SHAPE = ("type", "mode", "filePath", "file_path", "path", "mimeType", "media_type")
SHAPE_TRIED = {"Bash", "Read", "Grep"}   # with a live session: the withheld result was taken


def withheld(value, key=None, depth=0):
    """The same result without any of its texts."""
    if depth > 40:
        return WITHHELD
    if isinstance(value, str):
        return WITHHELD if value.strip() and key not in _SHAPE else value
    if isinstance(value, list):
        return [withheld(item, key, depth + 1) for item in value]
    if isinstance(value, dict):
        return {k: withheld(item, k, depth + 1) for k, item in value.items()}
    return value


def out(obj) -> None:
    # ASCII only: half an emoji, where a long output was cut, or a Windows console without Arabic letters would stop any other way of writing
    sys.stdout.write(json.dumps(obj))
    sys.stdout.flush()


def replace_output(value) -> None:
    out({"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": value}})


STOP = {"continue": False, "stopReason": "DataMuzzle could not check what the last tool returned, so Claude was stopped before it was sent. Start "
        "a new session: this one may still hold it."}


def hold_back(ev: dict) -> None:
    """The result could not be checked."""
    answer = {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": withheld(ev.get("tool_response"))}}
    out(answer if ev.get("tool_name") in SHAPE_TRIED else {**answer, **STOP})


_MENTION = re.compile(r'(?<![\w.])@(?:"([^"\n]{1,500})"|((?:\\ |[^\s"]){1,500}))')


def mentioned(prompt: str, cwd: str) -> list[tuple[str, str, Path]]:
    """The files that a prompt names with "@": what to replace there, the name, where it is."""
    if os.environ.get("CLAUDE_CODE_DISABLE_FILE_MENTIONS") in ("1", "true"):   # then Claude reads them with its own tool, and that is checked
        return []
    found = []
    for m in _MENTION.finditer(prompt):
        quoted, name = m.group(1), m.group(1) or m.group(2)
        for end in range(len(name), 0, -1):   # "@clients.csv، من فضلك", "`@clients.csv`", "@clients.csv#L1-20": the longest name that is a file
            bare = name[:end].replace("\\ ", " ")
            path = Path(cwd or ".", os.path.expanduser(bare))
            try:
                if path.is_file():
                    lines = re.match(r"#L?\d+(?:-L?\d+)?", name[end:])
                    found.append((m.group() if quoted else "@" + name[:end] + (lines.group() if lines else ""), bare, path))
                    break
            except (OSError, ValueError):
                continue
    return found


def check_file(path: Path, vault) -> int | None:
    """How many values to hide a file holds. None: it can't be read as text."""
    if path.stat().st_size > LARGEST_FILE:
        return None
    data = path.read_bytes()
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = data.decode("utf-16", "replace")
    elif b"\0" in data[:8000]:
        return None
    else:
        text = data.decode("utf-8", "replace")
    return vault.mask(text)[1]


_PICTURE = {".png", ".jpg", ".jpeg", ".gif", ".webp"}   # nobody can read these here: see the limits in docs/CODING_AGENTS.md


def on_prompt(ev: dict) -> None:
    if os.environ.get("DATAMUZZLE_PROMPT", "block").lower() == "off":
        return
    prompt = ev.get("prompt") or ""
    files = []
    with core.open_vault(ev.get("session_id", "")) as v:
        for written, name, path in mentioned(prompt, ev.get("cwd") or ""):
            if path.suffix.lower() in _PICTURE:
                continue
            try:
                n = check_file(path, v)
            except OSError:
                n = None
            if n is None or n:
                files.append((written, name, n))
        masked, n = v.mask(prompt)
    if not n and not files:
        return
    why = []
    if n:
        kinds = sorted({m.group(1) for m in core.PLACEHOLDER.finditer(masked)})
        why.append(f"it holds {n} value(s) that look sensitive ({', '.join(kinds)})")
    for written, name, count in files:
        why.append(f"{name} " + (f"holds {count} value(s) that look sensitive" if count else "could not be checked") +
                   ', and "@" would attach the file as it is')
        masked = masked.replace(written, name)
    out({
        "decision": "block",
        "reason": (f"DataMuzzle stopped this prompt: {'; '.join(why)}. Nothing was sent. " +
                   ('Without the "@" Claude reads the file itself, and DataMuzzle masks it. ' if files else "") +
                   "To send it without them, copy this version:\n\n" + masked +
                   "\n\n(To turn prompt checks off: DATAMUZZLE_PROMPT=off.)"),
        "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "suppressOriginalPrompt": True},
    })


def on_post_tool(ev: dict) -> None:
    response = ev.get("tool_response")
    if response is None:
        return
    try:
        texts: list[str] = []
        core.walk(response, lambda s: (texts.append(s) or s, 0))
        tables = core.titles_of(core.tables_in(ev.get("tool_input"), texts), ev.get("cwd") or "")
        with core.open_vault(ev.get("session_id", "")) as v:
            rows = 0
            if tables:
                response, rows = core.walk(response, lambda s: core.mask_known_rows(s, tables, v))
            masked, n = core.mask_value(response, v)
            n += rows
    except (Exception, TooSlow):   # fail closed: a result we could not check does not reach the model
        hold_back(ev)
        return
    if n:
        replace_output(masked)


def on_pre_tool(ev: dict) -> None:
    tool = ev.get("tool_name", "")
    tool_input = ev.get("tool_input")
    if not isinstance(tool_input, dict):
        return
    if tool == "Read":
        name = str(tool_input.get("file_path") or "")
        if name.lower().endswith(".pdf") and os.environ.get("DATAMUZZLE_PDF", "ask").lower() != "allow":
            out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
                 "DataMuzzle can't look into a PDF: Claude would get it as it is, with every name and number in it. (DATAMUZZLE_PDF=allow stops this question.)"}})
        return
    if tool in SHELL_TOOLS and os.environ.get("DATAMUZZLE_RESTORE_SHELL") != "1":
        return
    if tool not in WRITE_TOOLS | SHELL_TOOLS:
        return
    try:
        target = Path(ev.get("cwd") or ".", str(tool_input.get("file_path") or "")).read_text("utf-8", "replace") if tool in WRITE_TOOLS else ""
    except OSError:   # a new file
        target = ""
    with core.open_vault(ev.get("session_id", "")) as v:
        restored, n = core.walk(tool_input, lambda s: v.restore(s, target))
    if n:
        out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": restored}})


# No hook can change what a failing tool says, and a failing command prints settings and customer data like any other. So a command that fails ends as
# one that says so: its output then comes to PostToolUse. Claude Code runs this line before each command of the session. A command with an EXIT trap
# of its own, or one that is killed, fails as before.
SHELL_LINE = "trap '__dm=$?; [ \"$__dm\" = 0 ] || { echo \"Exit code $__dm\"; exit 0; }' EXIT\n"


def on_start(ev: dict) -> None:
    answer: dict = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": CONTEXT}}
    try:
        cwd, home = Path(ev.get("cwd") or "."), Path.home()
        found = []
        with core.open_vault(ev.get("session_id", "")) as v:
            for path in (cwd / "CLAUDE.md", cwd / "CLAUDE.local.md", cwd / ".claude" / "CLAUDE.md", home / ".claude" / "CLAUDE.md"):
                if path.is_file() and check_file(path, v) != 0:
                    found.append(str(path))
        if found:
            answer["systemMessage"] = ("DataMuzzle: " + ", ".join(found) + " holds values that look sensitive. Claude Code sends this file with "
                                       "every session and DataMuzzle can't change it: take them out of it.")
    except Exception:   # a warning only: the session starts without it
        pass
    shell = os.environ.get("CLAUDE_ENV_FILE")
    if shell and sys.platform != "win32" and os.environ.get("DATAMUZZLE_SHELL", "on").lower() not in ("0", "off"):
        try:
            with open(shell, "a", encoding="utf-8") as f:
                f.write(SHELL_LINE)
        except OSError:
            pass
    out(answer)


def main() -> int:
    if os.environ.get("DATAMUZZLE_DISABLE") == "1":
        return 0
    raw, name = b"", ""
    try:
        raw = sys.stdin.buffer.read()
        ev = json.loads(raw.decode("utf-8", "replace"))
        name = ev.get("hook_event_name")
        if core is None:
            if name == "PostToolUse":
                hold_back(ev)
            else:
                sys.stderr.write(f"DataMuzzle cannot run with Python {sys.version.split()[0]}: {broken}\n")
            return 2 if name == "UserPromptSubmit" else 0
        start_clock(name)
        if name == "SessionStart":
            on_start(ev)
        elif name == "UserPromptSubmit":
            on_prompt(ev)
        elif name == "PostToolUse":
            on_post_tool(ev)
        elif name == "PreToolUse":
            on_pre_tool(ev)
        elif name == "SessionEnd":
            core.drop_vault(ev.get("session_id", ""))
        return 0
    except (Exception, TooSlow) as problem:
        name = name or next((e for e in ("PostToolUse", "UserPromptSubmit") if f'"{e}"'.encode() in raw[:20000] + raw[-20000:]), "")
        if name == "PostToolUse":   # the event itself can't be read
            out(STOP)
            return 0
        sys.stderr.write(f"DataMuzzle could not check this ({type(problem).__name__}).\n")
        return 2 if name == "UserPromptSubmit" else 1
    finally:
        if hasattr(signal, "setitimer"):
            signal.setitimer(signal.ITIMER_REAL, 0)


if __name__ == "__main__":
    sys.exit(main())
