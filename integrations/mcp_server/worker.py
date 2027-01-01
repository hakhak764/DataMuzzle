"""The detector process. Reads one JSON request on stdin, writes the positions of what it found on stdout.

detector.py starts it as `python -I worker.py` for every check. It is a separate process so that a text which makes a
rule slow can be stopped by a timeout, and so that nothing it prints can reach the MCP client. Standard library and
DataMuzzle's own rules only; no network.

    {"texts": ["..."], "profile": "full", "known": [["PHONE", "98 452 117"]]}
    -> {"results": [{"spans": [["PHONE", 5, 15]], "injection": false}]}
"""
import bisect
import faulthandler
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Installed package: the detector is copied next to this file (see pyproject.toml). Repository: it is two levels up.
sys.path[:0] = [str(HERE / "_core" if (HERE / "_core").is_dir() else HERE.parents[1]), str(HERE)]

from gateway.injection import injection_suspected  # noqa: E402
from gateway.names import AR_TITLES, LAT_TITLES  # noqa: E402
from gateway.pii import Entity, add_amounts, add_illnesses, detect, hide_illness, hide_salaries, illnesses, salaries  # noqa: E402
from gateway.rules.escapes import ESCAPE, unescape  # noqa: E402
from gateway.rules.tables import table_spans  # noqa: E402
from gateway.secrets import load_terms  # noqa: E402
from integrations.agent_core import around_placeholders, distinctive, keep, occurrences  # noqa: E402

Span = tuple[str, int, int]   # (type, start, end)

# Long texts are checked in overlapping windows, so the time grows with the length and not with its square. The overlap
# is longer than any value the rules know (a 4096-bit private key is about 3.3 KB), so each value fits in one window.
WINDOW, OVERLAP = 32_000, 8_000
# detector.py stops a slow check after 45 seconds. If the server itself is killed, this ends the process on its own.
LAST_RESORT_SECONDS = 60

# A placeholder that is already in the text: from this server (a masked copy) or from one of the coding-agent plugins.
_PLACEHOLDER = re.compile(r"\[DM(?:_[A-Z]+)+_\d{1,6}\]")

# Values that may run over a line end. For the others, a match over two lines is two values: a column of names, say.
_MULTILINE = {"SECRET", "TERM", "ENCODED"}
# Some rules match the label with the value ("CIN 08452196", "Mme Nadia Benjelloun"). The label is not secret, and
# without it the same person or number gets the same placeholder everywhere.
_VALUE_START = {"DOB": re.compile(r"\d"), "TAXID": re.compile(r"\d"),
                "NATID": re.compile(r"(?<![^\W_])(?:[A-Z]{1,2}\s?)?\d")}
_LABELLED = re.compile(r"(?i)(?<![^\W_])(?:cin|cnie|dob|m\.?f\.?)(?![^\W_])|carte|identit|fiscal|n[ée]e? le|naissance|birth|born|"
                       r"بطاق|تعريف|الجبائي|ميلاد|ولاد|مواليد|المولود")
_TITLE = re.compile(rf"(?:(?:{AR_TITLES}|{LAT_TITLES})\s+)+(?=\S+\s+\S)")


class Incomplete(Exception):
    """A configured detection layer did not run, so "nothing found" would be a guess."""


def windows(text: str):
    start = 0
    while True:
        end = min(len(text), start + WINDOW + OVERLAP)
        yield start, end
        if end == len(text):
            return
        cut = text.rfind("\n", start + WINDOW - 2_000, start + WINDOW)   # begin a window on a new line when there is one
        start = cut + 1 if cut != -1 else start + WINDOW


def _by_line(e: Entity) -> list[Entity]:
    if e.type in _MULTILINE or not re.search(r"[\r\n]", e.value):
        return [e]
    return [Entity(e.type, e.start + m.start(), e.start + m.end(), m.group()) for m in re.finditer(r"[^\r\n]+", e.value)]


def _without_label(e: Entity) -> int:
    """Where the value itself starts."""
    if e.type == "PER":
        m = _TITLE.match(e.value)
        return e.start + (m.end() if m else 0)
    m = _VALUE_START[e.type].search(e.value) if e.type in _VALUE_START else None
    return e.start + (m.start() if m and len(e.value) - m.start() >= 6 and _LABELLED.search(e.value[:m.start()]) else 0)


def _by_cell(e: Entity) -> list[tuple[int, int]]:
    """Two cells of a table row are two values: "2345678<tab>3" is not one phone number, and the tab has to stay."""
    start = _without_label(e)
    if e.type in _MULTILINE:
        return [(start, e.end)]
    return [(start + m.start(), start + m.end()) for m in re.finditer(r"[^\s|](?:[^\t|]*[^\s|])?", e.value[start - e.start:])]


def _whole_escapes(escapes: list[re.Match], begins: list[int], s: int, t: int) -> tuple[int, int] | None:
    """Keep a span found in the text as it is from cutting an escape in two, which would break a JSON file.

    None when it is made of the digits of \\u0631: those are not a number. The other reading sees the real text.
    """
    i, j = bisect.bisect_left(begins, s) - 1, bisect.bisect_left(begins, t) - 1
    if i >= 0 and s < escapes[i].end():
        if (escapes[i].group(2) or escapes[i].group(4)) and (j > i or t - escapes[i].end() < 4):
            return None
        s = escapes[i].start()
    if j >= 0 and t < escapes[j].end():
        t = escapes[j].end()
    return s, t


def find(text: str, profile: str, terms: list[str]) -> list[Span]:
    """Everything the rules recognise. Spans can overlap: windows do, and a value can match in both readings. The text is read twice: as it is, and
    with the escapes of JSON and source code read as the characters they stand for."""
    spans = []

    def splits_a_word(i: int) -> bool:
        return 0 < i < len(text) and text[i - 1].isalnum() and text[i].isalnum()

    for a, b in windows(text):
        part = text[a:b]
        escapes = list(ESCAPE.finditer(part))
        begins = [m.start() for m in escapes]
        for reading, starts, ends in [(part, None, None)] + ([unescape(part)] if escapes else []):
            for found in detect(reading, terms=terms, tables=False, amounts=False, addresses=profile == "full"):
                if found.type == "UNVERIFIED":
                    raise Incomplete
                for e in _by_line(found):
                    if e.end <= e.start or not (keep(reading, e, profile) or keep(reading, found, profile)):
                        continue
                    for s, t in _by_cell(e):
                        whole = (starts[s], ends[t - 1]) if starts else _whole_escapes(escapes, begins, s, t)
                        if whole is None:
                            continue
                        s, t = whole
                        # Half of a longer word or number, cut by the edge of the window. The next window sees it whole.
                        if t - s < OVERLAP and ((s == 0 and splits_a_word(a)) or (t == len(part) and splits_a_word(b))):
                            continue
                        spans.append((e.type, a + s, a + t))
    return spans + (_whole(text, salaries) if hide_salaries() else []) + (_whole(text, illnesses) if hide_illness() else [])


def _whole(text: str, read) -> list[Span]:
    """What people earn or suffer from, read in the whole text: the title of the column can stand a thousand rows above."""
    spans, escapes = [], list(ESCAPE.finditer(text))
    begins = [m.start() for m in escapes]
    for reading, starts, ends in [(text, None, None)] + ([unescape(text)] if escapes else []):
        for e in read(reading):
            whole = (starts[e.start], ends[e.end - 1]) if starts else _whole_escapes(escapes, begins, e.start, e.end)
            if whole is not None:
                spans.append((e.type, *whole))
    return spans


def merge(spans: list[Span]) -> list[Span]:
    """Join overlapping spans. The longest one names the type."""
    out: list[list] = []
    for kind, s, e in sorted(spans, key=lambda x: (x[1], -x[2])):
        if out and s < out[-1][2]:
            if e - s > out[-1][3]:
                out[-1][0], out[-1][3] = kind, e - s
            out[-1][2] = max(out[-1][2], e)
        else:
            out.append([kind, s, e, e - s])
    return [(kind, s, e) for kind, s, e, _ in out]


def _paid(text: str, hidden: list[Span], amounts: list[Span]) -> list[Span]:
    """What is left of the amounts beside the rest: "22 609 121,1234567" is a phone and a passport, though it can be read as one amount."""
    escapes = list(ESCAPE.finditer(text)) if amounts else []
    begins = [m.start() for m in escapes]
    found = add_amounts(text, [Entity(k, s, e, "") for k, s, e in hidden], [Entity(k, s, e, "") for k, s, e in merge(amounts)])
    left = [_whole_escapes(escapes, begins, x.start, x.end) for x in found if x.type == "AMOUNT"]
    return [("AMOUNT", *whole) for whole in left if whole is not None]


def _ill(text: str, hidden: list[Span], ill: list[Span]) -> list[Span]:
    """Both, where an illness takes what nothing else hid."""
    if not ill:
        return hidden
    escapes = list(ESCAPE.finditer(text))
    begins = [m.start() for m in escapes]
    out = []
    for x in add_illnesses(text, [Entity(k, s, e, text[s:e]) for k, s, e in hidden], ill):
        whole = _whole_escapes(escapes, begins, x.start, x.end) if x.type == "ILLNESS" else (x.start, x.end)
        if whole is not None:
            out.append((x.type, *whole))
    return out


def spread(text: str, spans: list[Span], known: list[tuple[str, str]]) -> list[Span]:
    """Join the spans, and add the other places where a recognised value appears without the words that gave it away.

    known: values already recognised in other texts of the session.
    """
    hard, ill = merge([x for x in spans if x[0] not in ("AMOUNT", "ILLNESS")]), [x for x in spans if x[0] == "ILLNESS"]
    own = _ill(text, hard, ill)
    paid = _paid(text, own, [x for x in spans if x[0] == "AMOUNT"])
    values, on_one_line = {}, {}
    seen = [*known, *((k, text[s:e]) for k, s, e in spans if k not in ("AMOUNT", "ILLNESS")), *((k, text[s:e]) for k, s, e in own + paid if k in ("AMOUNT", "ILLNESS"))]
    for kind, value in sorted(seen, key=lambda x: x[0] not in ("AMOUNT", "ILLNESS")):   # these first: a CIN that also stood in a row of pay stays a CIN
        value = value.rstrip('\\"')   # as it stands in JSON: hiding the closing quote elsewhere would break that file
        if distinctive(kind, value) and not re.search(r"[\r\n]", value):
            values[value] = kind
            if not re.search(r"[\r\n]", read := unescape(value)[0]):
                on_one_line[read] = kind   # a value may not join two lines of a file that writes them as \n
    more = occurrences(text, values) if values else []
    if values and ESCAPE.search(text):
        plain, starts, ends = unescape(text)
        more += [(k, starts[s], ends[e - 1]) for k, s, e in occurrences(plain, on_one_line)]
    # A repeat may contain what was found here, but not cut into it: a hostile file could plant "last digits; next column"
    # as a value, and the way it then changed this file's masking would tell whether the guess was right.
    begins = [s for _, s, _ in own]

    def fits(s: int, e: int) -> bool:
        i = max(0, bisect.bisect_right(begins, s) - 1)
        while i < len(own) and own[i][1] < e:
            if own[i][2] > s and not (s <= own[i][1] and own[i][2] <= e) and not (own[i][0] == "ILLNESS" and own[i][1] <= s and e <= own[i][2]):
                return False
            i += 1
        return True

    more = [x for x in more if fits(x[1], x[2])]
    own = _ill(text, merge(hard + [x for x in more if x[0] not in ("AMOUNT", "ILLNESS")]), ill + [x for x in more if x[0] == "ILLNESS"])
    own += _paid(text, own, paid + [x for x in more if x[0] == "AMOUNT"])
    return around_placeholders(text, sorted(own, key=lambda x: x[1]), _PLACEHOLDER)


def check(text: str, profile: str, terms: list[str], known: list[tuple[str, str]]) -> list[Span]:
    found = find(text, profile, terms)
    return spread(text, found + table_spans(text, profile, [x for x in found if x[0] != "ILLNESS"]), known)


def handle(request: dict) -> dict:
    terms = load_terms("mcp")   # optional: your own confidential words, TERMS_DIR/_all.txt and TERMS_DIR/mcp.txt
    known = [(k, v) for k, v in request.get("known", [])]
    results = []
    for text in request["texts"]:
        spans = check(text, request["profile"], terms, known)
        results.append({"spans": spans, "injection": injection_suspected(text) or injection_suspected(unescape(text)[0])})
    return {"results": results}


if __name__ == "__main__":
    faulthandler.dump_traceback_later(LAST_RESORT_SECONDS, exit=True, file=open(os.devnull, "w"))
    try:
        sys.stdout.write(json.dumps(handle(json.loads(sys.stdin.buffer.read()))))
    except Incomplete:
        sys.exit(3)
    except Exception:   # no traceback: it could quote the text
        sys.exit(1)
