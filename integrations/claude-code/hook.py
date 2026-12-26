"""DataMuzzle hooks for Claude Code. One script for every event; Claude Code passes the event as JSON on stdin.

  SessionStart      tells Claude what [DM_SECRET_1]-style placeholders are (a few lines of context)
  UserPromptSubmit  a prompt with a secret or personal data is stopped, and a masked copy is offered to resend
  PostToolUse       what a tool returns (file reads, command output, search results, MCP results) is masked before
                    Claude sees it; the same value gets the same placeholder for the whole session
  PreToolUse        placeholders in what Claude writes (Write, Edit, MultiEdit, NotebookEdit) get their real value
                    back, so files on disk stay correct; shell commands only with DATAMUZZLE_RESTORE_SHELL=1
  SessionEnd        the session's vault (placeholder -> real value, local file, 0600) is deleted

Settings (environment variables): DATAMUZZLE_PROFILE=dev|full (full also masks names and places; default dev),
DATAMUZZLE_PROMPT=block|off (default block), DATAMUZZLE_RESTORE_SHELL=1, DATAMUZZLE_DISABLE=1.
"""
import json
import os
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

CONTEXT = (
    "DataMuzzle is active in this session. Secrets and personal data in tool results are replaced by placeholders "
    "such as [DM_SECRET_1], [DM_EMAIL_2] or [DM_IBAN_1]; the same value always has the same placeholder. Use the "
    "placeholders as they are when you edit or write files: DataMuzzle puts the real values back on disk. Do not "
    "try to guess or recover the hidden values."
)


def withheld(value, key=None):
    """The same result without any of its texts."""
    if isinstance(value, str):
        return WITHHELD if value.strip() and key not in ("type", "filePath", "file_path", "path", "mimeType", "media_type") else value
    if isinstance(value, list):
        return [withheld(item, key) for item in value]
    if isinstance(value, dict):
        return {k: withheld(item, k) for k, item in value.items()}
    return value


def out(obj) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))


def on_prompt(ev: dict) -> None:
    if os.environ.get("DATAMUZZLE_PROMPT", "block").lower() == "off":
        return
    prompt = ev.get("prompt") or ""
    with core.open_vault(ev.get("session_id", "")) as v:
        masked, n = v.mask(prompt)
    if not n:
        return
    kinds = sorted({m.group(1) for m in core.PLACEHOLDER.finditer(masked)})
    out({
        "decision": "block",
        "reason": (f"DataMuzzle stopped this prompt: it holds {n} value(s) that look sensitive ({', '.join(kinds)}). "
                   "Nothing was sent. To send it without them, copy this masked version:\n\n" + masked +
                   "\n\n(To turn prompt checks off: DATAMUZZLE_PROMPT=off.)"),
        "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "suppressOriginalPrompt": True},
    })


def on_post_tool(ev: dict) -> None:
    response = ev.get("tool_response")
    if response is None:
        return
    try:
        with core.open_vault(ev.get("session_id", "")) as v:
            masked, n = core.mask_value(response, v)
    except Exception:   # fail closed: a result we could not check does not reach the model
        masked, n = withheld(response), 1
    if n:
        out({"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": masked}})


def on_pre_tool(ev: dict) -> None:
    tool = ev.get("tool_name", "")
    if tool in SHELL_TOOLS and os.environ.get("DATAMUZZLE_RESTORE_SHELL") != "1":
        return
    if tool not in WRITE_TOOLS | SHELL_TOOLS:
        return
    tool_input = ev.get("tool_input")
    if not isinstance(tool_input, dict):
        return
    with core.open_vault(ev.get("session_id", "")) as v:
        restored, n = core.walk(tool_input, v.restore)
    if n:
        out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": restored}})


def main() -> int:
    if os.environ.get("DATAMUZZLE_DISABLE") == "1":
        return 0
    ev = json.load(sys.stdin)
    name = ev.get("hook_event_name")
    if core is None:   # fail closed: Claude Code shows a tool's output as it is when a hook crashes
        if name == "PostToolUse":
            out({"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": withheld(ev.get("tool_response"))}})
        else:
            sys.stderr.write(f"DataMuzzle cannot run with Python {sys.version.split()[0]}: {broken}\n")
        return 2 if name == "UserPromptSubmit" else 0
    if name == "SessionStart":
        out({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": CONTEXT}})
    elif name == "UserPromptSubmit":
        on_prompt(ev)
    elif name == "PostToolUse":
        on_post_tool(ev)
    elif name == "PreToolUse":
        on_pre_tool(ev)
    elif name == "SessionEnd":
        core.drop_vault(ev.get("session_id", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
