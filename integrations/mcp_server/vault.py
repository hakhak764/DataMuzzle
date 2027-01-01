"""The session's list of real values and their placeholders. In memory only: it is gone when the server stops."""
from __future__ import annotations

import html
import json
import re
import secrets
from bisect import bisect_left, bisect_right
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import chain

MAX_VALUES = {"file": 200_000, "text": 20_000}   # one full-size file of short values fits
MAX_RESTORED = 5_000_000
_TAG_LETTERS = "BCDFGHJKLMNPQRSTVWXZ"   # no vowels (no words) and no digits (nothing the number rules could match)

# Where a link starts that could carry a value away when somebody opens it: any scheme:// (also as :\/\/ in JSON) or //, a mail, text
# or chat message, a domain or an address with a path, a Windows share. When in doubt it is a link: the user can always have the value
# on a line of its own. (?<!...) and the possessive ++ keep the search linear.
_APPS = r"(?:sms(?:to)?|skype|whatsapp|tg|xmpp|sips?|callto|facetime(?:-audio)?|viber|javascript|intent|ms-[a-z\-]+)"
_LINK = re.compile(rf"""(?ix)
      (?<![a-z0-9+.\-]) (?P<scheme>[a-z0-9+.\-]*+) : (?: // | \\/\\/ )
    | (?: (?<![:/]) // | (?<=["'=(<\s]) [\\/]{{2}} ) (?=\S)
    | https?: | (?P<own>mailto: | (?<![\w+.\-]) {_APPS}: (?=\S)) | www\.
    | (?<![\w.+\-]) [\w.+\-]++ @ [\w.\-]++ \?
    | (?<![\w.\-@]) (?<![^\x00-\x7f\s]) (?: (?:(?:[\w\-]|[^\x00-\x7f\s])++\.)++ (?:(?:[^\W\d_]|[^\x00-\x7f\s]){{2,}}|xn--[\w\-]++)
        | \d{{1,3}}(?:\.\d{{1,3}}){{3}} ) \.? (?::\d++)? [/?\#]
    | (?<![\w\\]) (?<!\b[a-z]:) \\\\ \w""")
# A mail address, or a name with two dots or more: looking up 98452117.evil.example is enough to tell its owner the number.
_NAME = re.compile(r"""(?x)
      (?<=<) [^\s@<>()\[\],;:"\\]++ @ (?:[\w\-]++\.)+ [\w\-]{2,}
    | (?<![\w.+\-?!#$%&~`^']) [\w.+\-?!#$%&~`^']++ @ (?:[\w\-]++\.)+ [\w\-]{2,}
    | (?<![\w.\-]) (?<![^\x00-\x7f\s]) (?: (?:[\w\-]|[^\x00-\x7f\s])++ \.){2,} (?:[\w\-]|[^\x00-\x7f\s]){2,} (?!@)""")
_FILE = re.compile(r"(?i)\.(?:pdf|docx?|xlsx?|pptx?|od[tsp]|csv|tsv|txt|json|xml|ya?ml|ini|conf|log|bak|sql|tar|gz|bz2|xz|7z|rar|png|jpe?g|gif|"
                   r"svg|webp|html?|css|js|ts|exe|dll)\Z")
# .env files hold these, and opening one as a link sends nothing: there, a value is put back.
_NOT_OPENED = re.compile(r"(?i)(?:postgres(?:ql)?|mysql|mariadb|mongodb|rediss?|amqps?|mssql|sqlserver|smtps?|kafka|nats|ldaps?|clickhouse|cassandra|"
                         r"couchbase|neo4j|bolt)"
                         r"(?:\+(?:srv|tls|ssl|psycopg2?|psycopg_async|asyncpg|pg8000|pymysql|mysqldb|mysqlconnector|aiomysql|asyncmy|"
                         r"pyodbc|aioodbc|pymssql))?")
_OPENED = re.compile(r"(?i)//(?!\Z)|\\/|\]\(|https?:|www\.|mailto:|sms(?:to)?:")
# Browsers read these as plain letters and dots in an address.
_WIDE = {0xFF01 + i: 0x21 + i for i in range(94)} | dict.fromkeys(map(ord, "。｡"), ".")
# Markdown and web pages also accept a link spelled as &#104;ttps or https\://
_CODED = re.compile(r"&(?:#0*+\d{1,7}|#[xX]0*+[0-9a-fA-F]{1,6}|[A-Za-z][A-Za-z0-9]{1,31});?|\\u[0-9a-fA-F]{4}|\\[!-/:-@\[-`{-~]")
# Where a link ends: Markdown reads quotes and ">" as part of an address, so only at a space or "<". <https://...> ends at its ">",
# and "https://..." or [https://...] at the closing sign, when that comes later. In JSON a quote ends it.
_END, _END_JSON, _END_ANGLE = re.compile(r"[ \t\r\n\f\v<]"), re.compile(r'[ \t\r\n\f\v<]|(?<!\\)"'), re.compile(r"(?<!\\)>|[\r\n]")
_CLOSED_BY = {"[": "]", "{": "}", "|": "|]", '"': '"', "'": "'"}
# In a web page, <a href="https://..."> ends at the quote, and what follows is the text of the page.
_TAG = re.compile(r"""(?x) (?<!\\) <[a-zA-Z][a-zA-Z0-9\-]*+
    (?: \s++ [a-zA-Z_:][\w.:\-]*+ (?: \s*+ = \s*+ (?: "[^"]*+" | '[^']*+' | [^\s"'=<>`]++ ) )?+ )*+ \s*+ /?>""")
_QUOTED = re.compile(r"""=\s*+(["'])""")
_EMPTY_LINE = re.compile(r"\n[ \t]*+\r?\n")
# Places that hold an address by the rules of Markdown, reStructuredText, wikis, LaTeX and web pages. There, spaces do not end it,
# and it needs no slashes: any scheme will do.
_START = re.compile(r"(?i)(?<![a-z0-9+.\-])(?!tel:)[a-z][a-z0-9+.\-]*+[\t\r\n]*+:(?=[^ ])|[\\/][\t\r\n]*+[\\/]")
_MARKDOWN = re.compile(r"\]\((?:[ \t\r\n]*+<(?:[^<>\\\r\n]|\\.)*+>)?+|\\.|[()]|\n[ \t]*+\r?\n", re.S)
_LATEX = re.compile(r"\\(?:href|url|nolinkurl|includegraphics)\s*+(?:\[[^\]\r\n]*+\])?+\{|\\.|[{}]|\n[ \t]*+\r?\n", re.S)
_DEFINITION = re.compile(r"\]:[ \t]*+(?:\r?\n[ \t>]*+)?+<?+([^\r\n]*+)")
_RST = re.compile(r"(?m)^[ \t]*+(?:\.\.|__)[ \t]++([^\r\n]*+(?:\r?\n[ \t]++[^\r\n]++)*+)")
_ANGLE = re.compile(r"<([^<>`]*+)>`_|<([a-zA-Z][a-zA-Z0-9+.\-]{1,31}:[^<>\s]*+)")
_WIKI = re.compile(r"(?<!\S)!((?:https?:|//)[^\r\n!]*+)!|\|[ \t]*+([^\[\]|\r\n]*+)\]")
_ATTRIBUTE = re.compile(r"(?i)(?<![\w\-])(?:href|src|srcset|srcdoc|action|formaction|data|poster|background|cite|style|content|ping|longdesc|"
                        r"manifest|codebase|icon|on[a-z]+)\s*+=\s*+(?:([\"'])|(?=[^\s\"'>]))")
# These join the address and the value only when they run, wherever the value stands.
_COMMENT = re.compile(r"//(?:(?:tel:)?+\Z|[A-Za-z_]\w*+[ \t]*+[=(])")   # in a program: //98452117, //phone = "98452117"
_FORM = re.compile(r"(?i)<form\b[^>]*?(?:[:&]|//)|<base\b|\bformaction\b")
_FORMULA = re.compile(r"(?i)\b(?:image|hyperlink|webservice|import(?:xml|data|html|feed|range))\s*+\(")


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
        # First hidden as pay, then found under "CIN": known() names it a CIN from now on, and the first placeholder keeps working.
        if value not in given or (kind != "AMOUNT" and given[value].startswith(f"[DM_{self.tag}_AMOUNT_")):
            if value not in given and len(given) >= MAX_VALUES[origin]:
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
    out, starts, ends, removed = [], [], [], [0]   # of each code; removed: by how much the text is shorter after it
    last = 0
    for m in _CODED.finditer(text):
        coded = m.group()
        plain = html.unescape(coded) if coded[0] == "&" else chr(int(coded[2:], 16)) if coded[1] == "u" and len(coded) > 2 else coded[1]
        if coded[0] == "&" and plain in "\t\r\n":
            plain = ""   # browsers leave these out of an address
        elif plain in "\"'<> ":
            plain = "_"   # written as a code, these do not end an address
        out += (text[last:m.start()], plain)
        last = m.end()
        starts.append(m.start())
        ends.append(last)
        removed.append(removed[-1] + len(coded) - len(plain))
    out.append(text[last:])

    def moved(position: int, end: bool) -> int:
        i = bisect_right(ends, position)
        if i < len(starts) and starts[i] < position:   # in the middle of a code
            return ends[i] - removed[i + 1] if end else starts[i] - removed[i]
        return position - removed[i]
    return "".join(out), [(moved(s, False), moved(e, True)) for s, e in places]


class _Next:
    """The next place of a pattern from a position on. Positions only grow, so all calls together read the text once."""

    def __init__(self, pattern: str | re.Pattern[str], text: str) -> None:
        self._pattern, self._text, self._at = re.compile(pattern), text, -1

    def __call__(self, position: int) -> int:
        if self._at < position:
            m = self._pattern.search(self._text, position)
            self._at = m.start() if m else len(self._text)
        return self._at


def _in_link(text: str, places: list[tuple[int, int]]) -> bool:
    """Would one of the values (places: where they start and end) be part of a link? Checked on the finished text."""
    if not places:
        return False
    if _FORM.search(text) or any("=" in text[max(0, m.start() - 200):m.start()].rpartition("\n")[2] and re.search(
            "https?:|//", text[m.end():m.end() + 300].partition("\n")[0]) for m in _FORMULA.finditer(text)):
        return True
    in_json, text = _is_json(text), text.translate(_WIDE)
    if _linked(text, places, in_json):
        return True
    return _CODED.search(text) is not None and _linked(*_decoded(text, places), in_json)


def _brackets(text: str, pattern: re.Pattern[str], signs: str) -> Iterator[tuple[int, int]]:
    r"""What stands in ](...) or \href{...}: up to the bracket that closes it, or the end of the paragraph."""
    depth = begin = 0
    for m in chain(pattern.finditer(text), [None]):
        sign = m.group() if m else "\n"
        if sign[0] == "]" or (sign[0] == "\\" and len(sign) > 2):
            begin, depth = begin if depth else m.start() + 2 if sign[0] == "]" else m.end(), depth + 1
        elif depth and sign[0] in signs + "\n":
            depth = depth + 1 if sign == signs[0] else depth - 1 if sign == signs[1] else 0
            if not depth:
                yield begin, m.start() if m else len(text)


def _linked(text: str, places: list[tuple[int, int]], in_json: bool) -> bool:
    starts, ends = [s for s, _ in places], [e for _, e in places]

    def inside(a: int, b: int) -> list[tuple[int, int]]:
        """The values with at least one character between a and b."""
        return places[bisect_right(ends, a):bisect_left(starts, b)]

    def own(a: int, b: int, found: list[tuple[int, int]]) -> bool:
        """The link holds one value and nothing else: tel:98452117, mailto:ada@mail.tn, or the value is a whole address."""
        (s, e), before = found[0], text[a:found[0][0]].strip().lower()
        return len(found) == 1 and not text[e:b].strip() and (before in ("", "tel:") or (before == "mailto:" and "@" in text[s:e]))

    def places_for_an_address() -> Iterator[tuple[int, int]]:
        yield from _brackets(text, _MARKDOWN, "()")
        yield from _brackets(text, _LATEX, "{}")
        yield from (m.span(1) for m in _DEFINITION.finditer(text) if _START.match(text, m.start(1)))
        yield from (m.span(1) for m in _RST.finditer(text))
        for pattern in (_ANGLE, _WIKI):
            yield from (m.span(m.lastindex) for m in pattern.finditer(text))
        close = _Next(r"\]\]", text)
        yield from ((m.end(), close(m.end())) for m in re.finditer(r"\[\[", text) if close(m.end()) < len(text))
        if tag := re.search("<[a-zA-Z]", text):
            quote = {'"': _Next('"', text), "'": _Next("'", text), None: _Next(r"[\s>]", text)}
            yield from ((m.end(), quote[m[1]](m.end())) for m in _ATTRIBUTE.finditer(text, tag.end()))

    scheme, last = _Next(_START, text), 0
    for a, b in places_for_an_address():
        if a < last:   # the next kind of place: from the top again
            scheme = _Next(_START, text)
        last = a
        found = inside(a, b)
        if found and scheme(a) < found[-1][0] and not own(a, b, found):
            return True

    # a link anywhere in the text
    ends_of = {m.end(): text.find(m[1], m.end()) for t in _TAG.finditer(text) if not _EMPTY_LINE.search(t.group())
               for m in _QUOTED.finditer(text, *t.span())}   # where the text of an attribute starts and ends
    space, angle = _Next(_END_JSON if in_json else _END, text), _Next(_END_ANGLE, text)
    line_end = _Next(r"[\r\n]", text)
    closing = {sign: _Next(r'(?<!\\)"' if sign == '"' else re.escape(sign), text) for sign in "]}|\"'"}
    harmless, at, nothing_after = [], 0, (0, 0)
    while link := _LINK.search(text, at):
        start, at = link.span()
        before, exact = text[max(0, start - 3):start].rstrip(" ")[-1:] or text[start - 1:start], start in ends_of
        if exact:
            end = ends_of[start]
        elif text[max(0, start - 1):start] == "<" and text[max(0, start - 2):start - 1] != "\\":
            end = angle(at)
            exact = text[end:end + 1] == ">" and space(at) > end
        else:
            end = space(at)
            for sign in _CLOSED_BY.get(before, ""):
                closed = closing[sign](at)
                end = max(end, closed) if closed < line_end(at) else end
        found = inside(start, end)
        if (link["scheme"] and _NOT_OPENED.fullmatch(link["scheme"]) and not _OPENED.search(text, at, end) and not (
                found and re.compile(r"[,<>()|\"'\[\]]|(?<!\d);").search(text, at, found[-1][0]))):
            harmless.append((start, end))
            at = max(at, end)
        elif not found:
            at = max(at, end) if exact else at
        else:
            s, e = found[0]
            if (e, end) != nothing_after:   # is there nothing but the value after the start of the link?
                if text[e:end].strip(".,;:!?)]}*_\\\"'>"):
                    return True
                nothing_after = (e, end)
            comment = not text[max(0, start - 1):start].strip() and _COMMENT.match(text, start, s)
            if not (s <= start or comment or (link["own"] and s == at and (link["own"].lower() != "mailto:" or "@" in text[s:e]))):
                return True   # else the value is itself the link (a webhook address, say), or it stands in a comment: //98452117

    # an address or a name with the value in it, unless the value is the whole address
    opened = [a for a, _ in harmless]
    for m in _NAME.finditer(text):
        found = inside(*m.span())
        # In "ssh root@41.226.10.12" the value is all that stands after the "@": it goes to nobody else.
        if any(e < m.end() or (s > m.start() and "@" not in text[s:e] and "@" in m.group() and text[s - 1] != "@") for s, e in found) and not (
                "@" not in m.group() and _FILE.search(m.group())):
            i = bisect_right(opened, m.start())
            if not i or harmless[i - 1][1] <= m.start():
                return True
    return False
