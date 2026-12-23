"""The session's list of real values and their placeholders. In memory only: it is gone when the server stops."""
from __future__ import annotations

import json
import re
import secrets
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass

MAX_VALUES = {"file": 200_000, "text": 20_000}   # one full-size file of short values fits
MAX_RESTORED = 5_000_000
_TAG_LETTERS = "BCDFGHJKLMNPQRSTVWXZ"   # no vowels (no words) and no digits (nothing the number rules could match)

# Where a link starts that could carry a value away when somebody opens it: any scheme:// (also as :\/\/ in JSON) or //, a mail or
# text message, a domain or an address with a path, a name with two dots or more, a Windows share. When in doubt it is a link: the
# user can always put a space before the placeholder. (?<!...) and the possessive ++ keep the search linear.
_LINK = re.compile(r"""(?ix)
      (?<![a-z0-9+.\-]) (?P<scheme>[a-z0-9+.\-]*+) : (?: // | \\/\\/ )
    | (?: (?<![:/]) // | (?<=["'=(<\s]) [\\/]{2} ) (?=\S)
    | https?: | mailto: | sms(?:to)?:[+\d,;().\-]*+[?:&] | www\.
    | (?<![\w.+\-]) [\w.+\-]++ @ [\w.\-]++ \?
    | (?<![\w.\-]) (?: (?:[\w\-]++\.)++ (?:[^\W\d_]{2,}|xn--[\w\-]++) | \d{1,3}(?:\.\d{1,3}){3} ) (?::\d++)? [/?\#]
    | (?P<name> (?<![\w.+\-]) [\w.+\-]++ @ (?:[\w\-]++\.)+ [\w\-]{2,}
              | (?<![\w.\-]) (?=[\w.\-]*[^\W\d_]) (?![\w.\-]*www\.) (?:[\w\-]++\.){2,} [\w\-]{2,} (?!@) )
    | (?<![\w\\]) (?<!\b[a-z]:) \\\\ \w""")
# .env files hold these, and opening one as a link sends nothing: there, a value is put back.
_NOT_OPENED = re.compile(r"(?i)(?:postgres(?:ql)?|mysql|mariadb|mongodb|rediss?|amqps?|mssql|sqlserver|smtps?|kafka|nats)"
                         r"(?:\+(?:srv|tls|ssl|psycopg2?|psycopg_async|asyncpg|pg8000|pymysql|mysqldb|mysqlconnector|aiomysql|asyncmy|"
                         r"pyodbc|aioodbc|pymssql))?")
# Browsers read these as plain letters and dots in an address.
_WIDE = {0xFF01 + i: 0x21 + i for i in range(94)} | dict.fromkeys(map(ord, "。｡"), ".")
# Where a link ends: Markdown reads quotes and ">" as part of an address, so only at a space or "<", and in [text](https://...) at a
# space. <https://...> ends at its ">", and href="https://..." at its closing quote, whatever comes first.
_END = re.compile(r"[ \t\r\n\f\v<]")
_END_MARKDOWN = re.compile(r"[ \t\r\n\f\v]")
_END_ANGLE = re.compile(r"(?<!\\)>|[\r\n]")
_END_JSON = re.compile(r'"')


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


def _in_link(text: str, places: list[tuple[int, int]]) -> bool:
    """Would one of the values (places: where they start and end) be part of a link? Checked on the finished text."""
    in_json = _is_json(text)   # there, a quote always ends the address
    text, ends, at = text.translate(_WIDE), [e for _, e in places], 0
    while link := _LINK.search(text, at):
        start, end = link.start(), link.end()
        before = text[start - 1] if start else ""
        if not link["name"]:
            markdown = text[max(0, start - 4):start].rstrip().endswith(("](", "]:"))
            stop = (_END_ANGLE if before == "<" else _END_MARKDOWN if markdown else _END_JSON if in_json else _END).search(text, end)
            end = stop.start() if stop else len(text)
            if before in ("'", '"') and text[start - 2:start - 1] == "=":
                end = max(end, text.find(before, end))
        at = end
        rest = text[link.end():end]
        if link["scheme"] and _NOT_OPENED.fullmatch(link["scheme"]) and "://" not in rest and "www." not in rest.lower():
            continue
        i = bisect_right(ends, start)   # the first value that ends after the start of the link
        if i == len(places) or places[i][0] >= end:
            continue
        s, e = places[i]
        alone = not text[e:end].strip(".,;:!?)]}*_\\\"'>")   # nothing but the value after the start of the link
        if alone and (s <= start or (s == start + 2 and link.group() == "//" and not before.strip())):
            continue   # the value is itself the link (a webhook address, say), or it stands in a comment: //98452117
        return True
    return False
