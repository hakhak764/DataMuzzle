"""The session's list of real values and their placeholders. In memory only: it is gone when the server stops."""
from __future__ import annotations

import re
import secrets
from collections import Counter
from dataclasses import dataclass

MAX_VALUES = {"file": 200_000, "text": 20_000}   # one full-size file of short values fits
MAX_RESTORED = 5_000_000
_TAG_LETTERS = "BCDFGHJKLMNPQRSTVWXZ"   # no vowels (no words) and no digits (nothing the number rules could match)

# Where a link starts that could carry a value away when somebody opens it: any scheme:// except database addresses (.env
# files hold them, and nothing opens them), a mail or text message, www., a bare domain with a path, a Windows share.
_DATABASES = ("postgres", "postgresql", "mysql", "mariadb", "mongodb", "mongodb+srv", "redis", "rediss", "amqp", "amqps", "mssql",
              "sqlserver")
_LINK = re.compile("(?i)" + "".join(f"(?<!{re.escape(d)})" for d in _DATABASES) + r"://|mailto:|sms(?:to)?:[+\d]*\?|www\.|"
                   r"(?<![\w:/])//\w|(?<![\w:\\])\\\\\w|(?<![\w\-])[\w\-]++\.[^\W\d_]{2,}/")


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
        out, last, size, starts, by_type = [], 0, 0, [], Counter()
        for m, value in matches:
            if value is None:
                continue
            by_type[m.group(1)] += 1
            before = text[last:m.start()]
            starts.append(size + len(before))
            size += len(before) + len(value)
            out += (before, value)
            last = m.end()
        out.append(text[last:])
        restored = "".join(out)
        return Restored(restored, dict(sorted(by_type.items())), len(matches) - len(starts), _in_link(restored, starts))


def _in_link(text: str, starts: list[int]) -> bool:
    """Does a link begin before one of the values, in the same word? Checked on the finished text, one word at a time."""
    i = 0
    for word in re.finditer(r"\S+", text):
        first = i
        while i < len(starts) and starts[i] < word.end():
            i += 1
        if i > first and (link := _LINK.search(word.group())) and word.start() + link.start() < starts[i - 1]:
            return True
    return False
