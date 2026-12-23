"""The detector process. Reads one JSON request on stdin, writes the positions of what it found on stdout.

detector.py starts it as `python -I worker.py` for every check. It is a separate process so that a text which makes a
rule slow can be stopped by a timeout, and so that nothing it prints can reach the MCP client. Standard library and
DataMuzzle's own rules only; no network.

    {"texts": ["..."], "profile": "full", "known": [["PHONE", "98 452 117"]]}
    -> {"results": [{"spans": [["PHONE", 5, 15]], "injection": false}]}
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Installed package: the detector is copied next to this file (see pyproject.toml). Repository: it is two levels up.
sys.path.insert(0, str(HERE / "_core" if (HERE / "_core").is_dir() else HERE.parents[1]))

from gateway.injection import injection_suspected  # noqa: E402
from gateway.pii import detect  # noqa: E402
from gateway.secrets import load_terms  # noqa: E402
from integrations.agent_core import keep  # noqa: E402

# Long texts are checked in overlapping windows, so the time grows with the length and not with its square. The overlap
# is longer than any value the rules know (a 4096-bit private key is about 3.3 KB), so each value fits in one window.
WINDOW, OVERLAP = 32_000, 8_000

# JSON and source code write non-ASCII letters as \u0645 and line ends as \n: "\u0645\u0646\u0649" is the name منى.
# The lookbehind and the possessive "++" keep a long run of backslashes from being read again from every position.
_ESCAPE = re.compile(r"(?<!\\)\\++(?:u([dD][89abAB][0-9a-fA-F]{2})\\+u([dD][c-fC-F][0-9a-fA-F]{2})|u([0-9a-fA-F]{4})|([nrt]))")
_CONTROL = {"n": "\n", "r": "\r", "t": "\t"}

# A placeholder that is already in the text (a masked copy checked again, or one of the coding-agent plugins).
_PLACEHOLDER = re.compile(r"\[DM(?:_[A-Z]+)+_\d{1,6}\]")


def unescape(text: str) -> tuple[str, list[int], list[int]]:
    """The text with \\u and \\n escapes read as characters, and where each character starts and ends in the original."""
    out, starts, ends, last = [], [], [], 0

    def copy(a: int, b: int) -> None:
        out.append(text[a:b])
        starts.extend(range(a, b))
        ends.extend(range(a + 1, b + 1))

    for m in _ESCAPE.finditer(text):
        copy(last, m.start())
        high, low, single, control = m.groups()
        if high:
            ch = chr(0x10000 + ((int(high, 16) - 0xD800) << 10) + (int(low, 16) - 0xDC00))
        elif single:
            ch = chr(int(single, 16))
            ch = "\ufffd" if "\ud800" <= ch <= "\udfff" else ch
        else:
            ch = _CONTROL[control]
        out.append(ch)
        starts.append(m.start())
        ends.append(m.end())
        last = m.end()
    copy(last, len(text))
    return "".join(out), starts, ends


def windows(text: str):
    start = 0
    while True:
        end = min(len(text), start + WINDOW + OVERLAP)
        yield start, end
        if end == len(text):
            return
        cut = text.rfind("\n", start + WINDOW - 2_000, start + WINDOW)   # begin a window on a new line when there is one
        start = cut + 1 if cut != -1 else start + WINDOW


class Incomplete(Exception):
    """A configured detection layer did not run, so "nothing found" would be a guess."""


def find(text: str, profile: str, terms: list[str]) -> list[tuple[str, int, int]]:
    spans = []
    for a, b in windows(text):
        part = text[a:b]
        readings = [(part, None, None)]
        if _ESCAPE.search(part):
            readings.append(unescape(part))
        for reading, starts, ends in readings:
            for e in detect(reading, terms=terms):
                if e.type == "UNVERIFIED":
                    raise Incomplete
                if e.end > e.start and keep(reading, e, profile):
                    s, t = (e.start, e.end) if starts is None else (starts[e.start], ends[e.end - 1])
                    if not _PLACEHOLDER.fullmatch(part, s, t):
                        spans.append((e.type, a + s, a + t))
    return merge(spans)


def merge(spans: list[tuple[str, int, int]]) -> list[tuple[str, int, int]]:
    """Join overlapping spans (windows overlap, and a value can match in both readings). The longest one names the type."""
    out: list[list] = []
    for kind, s, e in sorted(spans, key=lambda x: (x[1], -x[2])):
        if out and s < out[-1][2]:
            if e - s > out[-1][3]:
                out[-1][0], out[-1][3] = kind, e - s
            out[-1][2] = max(out[-1][2], e)
        else:
            out.append([kind, s, e, e - s])
    return [(kind, s, e) for kind, s, e, _ in out]


def _repeats(kind: str, value: str) -> bool:
    """Is this value distinctive enough to hide wherever it appears? "Mehdi Trabelsi" and "98452117" are, "admin" is not."""
    return 6 <= len(value) <= 200 and (any(c.isdigit() for c in value) or (kind == "PER" and " " in value.strip()))


def spread(text: str, spans: list[tuple[str, int, int]], known: list[tuple[str, str]]) -> list[tuple[str, int, int]]:
    """Also mask the other places where a recognised value appears without the words that gave it away the first time."""
    values = {v: k for k, v in known if _repeats(k, v)}
    values.update({text[s:e]: k for k, s, e in spans if _repeats(k, text[s:e])})
    if not values:
        return spans
    lengths: dict[str, set[int]] = {}
    for v in values:
        lengths.setdefault(v[:4], set()).add(len(v))
    extra, n = [], len(text)
    for m in re.finditer(r"(?<!\w)(?=\S)|(?<=\w)(?=[^\w\s])", text):
        i = m.start()
        for length in lengths.get(text[i:i + 4], ()):
            j = i + length
            v = text[i:j]
            if v in values and not (j < n and v[-1].isalnum() and text[j].isalnum()):
                extra.append((values[v], i, j))
    return merge(spans + extra)


def handle(request: dict) -> dict:
    terms = load_terms("mcp")   # optional: your own confidential words, TERMS_DIR/_all.txt and TERMS_DIR/mcp.txt
    known = [(k, v) for k, v in request.get("known", [])]
    results = []
    for text in request["texts"]:
        results.append({"spans": spread(text, find(text, request["profile"], terms), known),
                        "injection": injection_suspected(text)})
    return {"results": results}


if __name__ == "__main__":
    try:
        sys.stdout.write(json.dumps(handle(json.loads(sys.stdin.buffer.read()))))
    except Incomplete:
        sys.exit(3)
    except Exception:   # no traceback: it could quote the text
        sys.exit(1)
