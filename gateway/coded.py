"""Text written in codes, read as a person would read it, before anything is looked for in it.

Python's json.dumps writes "محمد" as \\u0645\\u062d\\u0645\\u062f, a web page writes "é" as &eacute;, a saved mail as =C3=A9 and a link writes "@" as
%40. The rules see none of the names and numbers in such a text. detect_coded() looks at the text as it stands and as it reads, and hides in the
original what it finds in either.
"""
import html
import re

from .pii import Entity, add_illnesses, detect

_CODE = re.compile(
    r"(?P<json>(?<!\\)\\+u(?:[dD][89abAB][0-9a-fA-F]{2}\\+u[dD][c-fC-F][0-9a-fA-F]{2}|[0-9a-fA-F]{4}))"   # \u0645, and the two halves of an emoji
    r"|(?P<html>&(?:#[0-9]{1,7}|#[xX][0-9a-fA-F]{1,6}|[A-Za-z][A-Za-z0-9]{1,30});)"
    r"|(?P<hex>(?<!\\)(?:\\+x[0-9a-fA-F]{2})+)"
    r"|(?P<link>(?:%[0-9a-fA-F]{2})+)"
    r"|(?P<mail>=\r?\n|(?:=[0-9A-F]{2})+)")
_BYTE = {"hex": re.compile(r"\\+x([0-9a-fA-F]{2})"), "link": re.compile(r"%([0-9a-fA-F]{2})"), "mail": re.compile(r"=([0-9A-F]{2})")}


_FIRST = ("SECRET", "TERM")


def _characters(m: re.Match) -> list[tuple[str, int, int]] | None:
    """The characters that one piece of code stands for, and where each is written. None: it is no code after all."""
    kind, raw, at = m.lastgroup, m.group(), m.start()
    if kind == "json":
        units = [int(x, 16) for x in re.findall(r"u([0-9a-fA-F]{4})", raw)]
        char = chr(0x10000 + ((units[0] - 0xD800) << 10) + (units[1] - 0xDC00)) if len(units) == 2 else chr(units[0])
        return [("\ufffd" if "\ud800" <= char <= "\udfff" else char, at, m.end())]
    if kind == "html":
        read = html.unescape(raw)
        return None if read == raw else [(c, at, m.end()) for c in read]
    if raw[0] == "=" and raw[-1] == "\n":   # a line that a mail program folded
        return []
    places = [(int(x.group(1), 16), at + x.start(), at + x.end()) for x in _BYTE[kind].finditer(raw)]
    out, i = [], 0
    while i < len(places):
        first = places[i][0]
        size = 1 if first < 0x80 else 2 if 0xC2 <= first < 0xE0 else 3 if 0xE0 <= first < 0xF0 else 4 if 0xF0 <= first < 0xF5 else 0
        try:
            char = bytes(b for b, _, _ in places[i:i + size]).decode("utf-8") if size and i + size <= len(places) else ""
        except UnicodeDecodeError:
            char = ""
        if not char:
            return None
        out.append((char, places[i][1], places[i + size - 1][2]))
        i += size
    return out


def read_codes(text: str) -> tuple[str, list[int], list[int]] | None:
    """The text as it reads, and where each of its characters starts and ends in the original. None: it holds no codes."""
    out, starts, ends, last, any_code = [], [], [], 0, False
    for m in _CODE.finditer(text):
        chars = _characters(m)
        if chars is None:
            continue
        any_code = True
        out.append(text[last:m.start()])
        starts.extend(range(last, m.start()))
        ends.extend(range(last + 1, m.start() + 1))
        for c, s, e in chars:
            out.append(c)
            starts.append(s)
            ends.append(e)
        last = m.end()
    if not any_code:
        return None
    out.append(text[last:])
    starts.extend(range(last, len(text)))
    ends.extend(range(last + 1, len(text) + 1))
    return "".join(out), starts, ends


def join(text: str, first: list[Entity], second: list[Entity]) -> list[Entity]:
    """Two lists of findings in the same text as one, in order and apart from each other. Where they overlap, a secret names the type, and else the
    longer one: what is done about a secret is done about all of it."""
    out: list[Entity] = [e for e in first + second if e.type == "UNVERIFIED"]
    size = 0
    for e in sorted((e for e in first + second if e.type != "UNVERIFIED" and e.start < e.end), key=lambda e: (e.start, -e.end)):
        last = out[-1] if out and out[-1].type != "UNVERIFIED" else None
        if last is None or e.start >= last.end:
            out.append(Entity(e.type, e.start, e.end, e.value))
            size = e.end - e.start
            continue
        if (e.type in _FIRST, e.end - e.start) > (last.type in _FIRST, size):
            last.type, size = e.type, e.end - e.start
        last.end = max(last.end, e.end)
        last.value = text[last.start:last.end]
    return out


def detect_coded(text: str, use_llm: bool = False, *args, find=detect, **kwargs) -> list[Entity]:
    """detect(), also for what is written in codes. The local model is asked once, about the text as it reads."""
    read = read_codes(text)
    if read is None:
        return find(text, use_llm, *args, **kwargs)
    plain, starts, ends = read
    found = []
    for e in find(plain, use_llm, *args, **kwargs):
        s, t = (starts[e.start], ends[e.end - 1]) if e.start < e.end else (0, 0)
        found.append(Entity(e.type, s, t, text[s:t]))
    first = find(text, False, *args, **kwargs)
    ill = [(e.type, e.start, e.end) for e in first + found if e.type == "ILLNESS"]   # last, as in detect(): an IBAN in codes stays an IBAN
    if not ill:
        return join(text, first, found)
    return add_illnesses(text, join(text, [e for e in first if e.type != "ILLNESS"], [e for e in found if e.type != "ILLNESS"]), ill)
