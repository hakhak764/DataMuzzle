"""The session's list of real values and their placeholders. In memory only: it is gone when the server stops."""
from __future__ import annotations

import html
import json
import re
import secrets
from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass
from itertools import chain

MAX_VALUES = {"file": 200_000, "text": 20_000}   # one full-size file of short values fits
MAX_RESTORED = 5_000_000
_TAG_LETTERS = "BCDFGHJKLMNPQRSTVWXZ"   # no vowels (no words) and no digits (nothing the number rules could match)

# Where a link starts that could carry a value away when somebody opens it: any scheme:// (also as :\/\/ in JSON) or //, a mail or
# text message, a domain or an address with a path, a Windows share. When in doubt it is a link: the user can always have the value
# on a line of its own. (?<!...) and the possessive ++ keep the search linear.
_LINK = re.compile(r"""(?ix)
      (?<![a-z0-9+.\-]) (?P<scheme>[a-z0-9+.\-]*+) : (?: // | \\/\\/ )
    | (?: (?<![:/]) // | (?<=["'=(<\s]) [\\/]{2} ) (?=\S)
    | https?: | mailto: | sms(?:to)?:[+\d,;().\-]*+[?:&] | www\.
    | (?<![\w.+\-]) [\w.+\-]++ @ [\w.\-]++ \?
    | (?<![\w.\-@]) (?: (?:[\w\-]++\.)++ (?:[^\W\d_]{2,}|xn--[\w\-]++) | \d{1,3}(?:\.\d{1,3}){3} ) (?::\d++)? [/?\#]
    | (?<![\w\\]) (?<!\b[a-z]:) \\\\ \w""")
# A mail address, or a name with two dots or more: looking up 98452117.evil.example is enough to tell its owner the number.
_NAME = re.compile(r"""(?x)
      (?<=<) [^\s@<>()\[\],;:"\\]++ @ (?:[\w\-]++\.)+ [\w\-]{2,}
    | (?<![\w.+\-?!#$%&*{}~`^']) [\w.+\-?!#$%&*{}~`^']++ @ (?:[\w\-]++\.)+ [\w\-]{2,}
    | (?<![\w.\-]) (?=[\w.\-]*[^\W\d_]) (?![\w.\-]*www\.) (?:[\w\-]++\.){2,} [\w\-]{2,} (?!@)""")
# .env files hold these, and opening one as a link sends nothing: there, a value is put back.
_NOT_OPENED = re.compile(r"(?i)(?:postgres(?:ql)?|mysql|mariadb|mongodb|rediss?|amqps?|mssql|sqlserver|smtps?|kafka|nats)"
                         r"(?:\+(?:srv|tls|ssl|psycopg2?|psycopg_async|asyncpg|pg8000|pymysql|mysqldb|mysqlconnector|aiomysql|asyncmy|"
                         r"pyodbc|aioodbc|pymssql))?")
_OPENED = re.compile(r"(?i)//|\\/|\]\(|https?:|www\.")
# Browsers read these as plain letters and dots in an address.
_WIDE = {0xFF01 + i: 0x21 + i for i in range(94)} | dict.fromkeys(map(ord, "。｡"), ".")
# Markdown and web pages also accept a link spelled as &#104;ttps or https\://
_CODED = re.compile(r"&(?:#\d{1,7}|#[xX][0-9a-fA-F]{1,6}|[A-Za-z][A-Za-z0-9]{1,31});?|\\u[0-9a-fA-F]{4}|\\[!-/:-@\[-`{-~]")
# Where a link ends: Markdown reads quotes and ">" as part of an address, so only at a space or "<". <https://...> ends at its ">",
# and "https://..." or [https://...] at the closing sign, when that comes later. In JSON a quote ends it.
_END, _END_JSON, _END_ANGLE = re.compile(r"[ \t\r\n\f\v<]"), re.compile(r'[ \t\r\n\f\v<]|(?<!\\)"'), re.compile(r"(?<!\\)>|[\r\n]")
_CLOSED_BY = {"[": "]", "{": "}", "|": "|]", '"': '"', "'": "'"}
# In a web page, <a href="https://..."> ends at the quote, and what follows is the text of the page.
_TAG = re.compile(r"""(?x) (?<!\\) <[a-zA-Z][a-zA-Z0-9\-]*+
    (?: \s++ [a-zA-Z_:][\w.:\-]*+ (?: \s*+ = \s*+ (?: "[^"]*+" | '[^']*+' | [^\s"'=<>`]++ ) )?+ )*+ \s*+ /?>""")
_QUOTED = re.compile(r"""=\s*+(["'])""")
# Inside [text](here), [name]: here and <a href="here"> spaces do not end an address, and it needs no slashes.
_START = re.compile(r"(?i)(?<![a-z0-9+.\-])(?!tel:)[a-z][a-z0-9+.\-]*+:(?=[^ ])|[\\/][\t\r\n]*+[\\/]")
_MARKDOWN = re.compile(r"\]\((?:[ \t\r\n]*+<(?:[^<>\\\r\n]|\\.)*+>)?+|\\.|[()]|\n[ \t]*+\r?\n", re.S)
_DEFINITION = re.compile(r"(?m)^[ \t>]*+(?:(?:[*+\-]|\d{1,9}[.)])[ \t]++)*+\[(?!\^)(?:[^\]\\\r\n]|\\.)++\]:[ \t]*+(?:\r?\n[ \t>]*+)?+([^\r\n]*+)")


class VaultFull(Exception):
    pass


class TooLong(Exception):
    pass


@dataclass(frozen=True)
class Restored:
    text: str
    by_type: dict[str, int]
    unknown: int     # placeholders with this session's tag that were never given out
    in_link: bool    # a real value would end up inside a link

    @property
    def total(self) -> int:
        return sum(self.by_type.values())


class Vault:
    """value <-> placeholder, such as [DM_QXKRB_PHONE_1].

    The five letters are drawn at random when the server starts. So a document cannot contain a placeholder that works,
    one left over from an earlier session is never turned into someone else's data, and nothing here can be confused with
    the [DM_PHONE_1] of the Claude Code and OpenCode plugins.
    """

    def __init__(self) -> None:
        self.tag = "".join(secrets.choice(_TAG_LETTERS) for _ in range(5))
        self._pattern = re.compile(rf"\[DM_{self.tag}_([A-Z]+)_\d+\]")
        self._placeholder: dict[str, dict[str, str]] = {"file": {}, "text": {}}   # origin -> value -> placeholder
        self._value: dict[str, str] = {}                                           # placeholder -> value
        self._count: Counter[str] = Counter()

    def known(self, origin: str) -> list[tuple[str, str]]:
        return [(p.split("_")[2], v) for v, p in self._placeholder[origin].items()]

    def size(self, origin: str) -> int:
        return len(self._placeholder[origin])

    def _placeholder_for(self, kind: str, value: str, origin: str) -> str:
        """Same value, same placeholder, within one origin ("text" or "file").

        The origins are kept apart on purpose: if a guess passed to mask_text came back with a placeholder first seen in
        a file, the model could use the tool to test guesses about what that file hides.
        """
        given = self._placeholder[origin]
        if value not in given:
            if len(given) >= MAX_VALUES[origin]:
                raise VaultFull
            kind = re.sub(r"[^A-Z]", "", kind.upper()) or "VALUE"
            self._count[kind] += 1
            given[value] = f"[DM_{self.tag}_{kind}_{self._count[kind]}]"
            self._value[given[value]] = value
        return given[value]

    def mask(self, text: str, spans: list[tuple[str, int, int]], origin: str) -> str:
        out, last = [], 0
        for kind, start, end in spans:
            out += (text[last:start], self._placeholder_for(kind, text[start:end], origin))
            last = end
        out.append(text[last:])
        return "".join(out)

    def restore(self, text: str) -> Restored:
        """One pass: the detector never puts a placeholder inside a value, so there is nothing to put back twice."""
        matches = [(m, self._value.get(m.group())) for m in self._pattern.finditer(text)]
        if len(text) + sum(len(v) for _, v in matches if v) > MAX_RESTORED:
            raise TooLong
        out, last, size, places, by_type = [], 0, 0, [], Counter()
        for m, value in matches:
            if value is None:
                continue
            by_type[m.group(1)] += 1
            before = text[last:m.start()]
            size += len(before) + len(value)
            places.append((size - len(value), size))
            out += (before, value)
            last = m.end()
        out.append(text[last:])
        restored = "".join(out)
        return Restored(restored, dict(sorted(by_type.items())), len(matches) - len(places), _in_link(restored, places))


def _is_json(text: str) -> bool:
    """One JSON document, or one per line."""
    try:
        json.loads(text)
        return True
    except (ValueError, RecursionError):
        pass
    try:
        return all(isinstance(json.loads(line), (dict, list)) for line in text.splitlines() if line.strip())
    except (ValueError, RecursionError):
        return False


def _decoded(text: str, places: list[tuple[int, int]]) -> tuple[str, list[tuple[int, int]]]:
    r"""The text with &#58; and \: as ":", and where the values are in it."""
    def plain(m: re.Match[str]) -> str:
        coded = m.group()
        return html.unescape(coded) if coded[0] == "&" else chr(int(coded[2:], 16)) if coded[1] == "u" else coded[1]
    out, moved, last, size = [], [], 0, 0
    for s, e in [*places, (len(text), len(text))]:
        before, value = _CODED.sub(plain, text[last:s]), _CODED.sub(plain, text[s:e])
        moved.append((size + len(before), size := size + len(before) + len(value)))
        out += (before, value)
        last = e
    return "".join(out), moved[:-1]


class _Next:
    """The next place of a pattern from a position on. Positions only grow, so all calls together read the text once."""

    def __init__(self, pattern: re.Pattern[str], text: str) -> None:
        self._pattern, self._text, self._at = pattern, text, -1

    def __call__(self, position: int) -> int:
        if self._at < position:
            m = self._pattern.search(self._text, position)
            self._at = m.start() if m else len(self._text)
        return self._at


def _in_link(text: str, places: list[tuple[int, int]]) -> bool:
    """Would one of the values (places: where they start and end) be part of a link? Checked on the finished text."""
    if not places:
        return False
    in_json, text = _is_json(text), text.translate(_WIDE)
    if _linked(text, places, in_json):
        return True
    return _CODED.search(text) is not None and _linked(*_decoded(text, places), in_json)


def _linked(text: str, places: list[tuple[int, int]], in_json: bool) -> bool:
    starts, ends = [s for s, _ in places], [e for _, e in places]

    def inside(a: int, b: int) -> list[tuple[int, int]]:
        """The values with at least one character between a and b."""
        return places[bisect_right(ends, a):bisect_left(starts, b)]

    # [text](here): up to the bracket that closes it, or the end of the paragraph
    depth = begin = 0
    for m in chain(_MARKDOWN.finditer(text), [None]):
        sign = m.group() if m else "\n"
        if sign.startswith("]("):
            begin, depth = begin if depth else m.start() + 2, depth + 1
        elif depth and sign[0] in "()\n":
            depth = depth + 1 if sign == "(" else depth - 1 if sign == ")" else 0
            end = m.start() if m else len(text)
            if not depth and (found := inside(begin, end)):
                (s, e), only = found[0], len(found) == 1
                if not (only and text[begin:s].strip() in ("", "tel:") and not text[e:end].strip()):
                    return True

    # [name]: here
    for m in _DEFINITION.finditer(text):
        found = inside(*m.span(1))
        if found and _START.search(text, m.start(1), found[-1][0] + 1):
            return True

    # <a href="here">, and any other attribute of a web page
    ends_of: dict[int, int] = {}   # where the text of an attribute starts and ends
    if tag := re.search("<[a-zA-Z]", text):
        quote = {sign: _Next(re.compile(sign), text) for sign in "\"'"}
        for m in _QUOTED.finditer(text, tag.end()):
            found = inside(m.end(), quote[m[1]](m.end()))
            if found and _START.search(text, m.end(), found[-1][0] + 1):
                return True
        ends_of = {m.end(): text.find(m[1], m.end()) for t in _TAG.finditer(text) for m in _QUOTED.finditer(text, *t.span())}

    # a link anywhere in the text
    space, angle = _Next(_END_JSON if in_json else _END, text), _Next(_END_ANGLE, text)
    line_end = _Next(re.compile(r"[\r\n]"), text)
    closing = {sign: _Next(re.compile(r'(?<!\\)"' if sign == '"' else re.escape(sign)), text) for sign in "]}|\"'"}
    harmless, at = [], 0
    while link := _LINK.search(text, at):
        start, at = link.span()
        before = text[start - 1] if start else ""
        if start in ends_of:
            end = ends_of[start]
        elif before == "<":
            end = angle(at)
        else:
            end = space(at)
            for sign in _CLOSED_BY.get(before, ""):
                closed = closing[sign](at)
                end = max(end, closed) if closed < line_end(at) else end
        if link["scheme"] and _NOT_OPENED.fullmatch(link["scheme"]) and not _OPENED.search(text, at, end):
            harmless.append((start, end))
            at = max(at, end)
            continue
        found = inside(start, end)
        if found:
            s, e = found[0]
            alone = not text[e:end].strip(".,;:!?)]}*_\\\"'>")   # nothing but the value after the start of the link
            if not alone or not (s <= start or (not before.strip() and text[start:s] in ("//", "//tel:"))):
                return True   # else the value is itself the link (a webhook address, say), or it stands in a comment: //98452117

    # an address or a name with the value in it, unless the value is the whole address
    opened = [a for a, _ in harmless]
    for m in _NAME.finditer(text):
        if any(e < m.end() or (s > m.start() and "@" not in text[s:e]) for s, e in inside(*m.span())):
            i = bisect_right(opened, m.start())
            if not i or harmless[i - 1][1] <= m.start():
                return True
    return False
