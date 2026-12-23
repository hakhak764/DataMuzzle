"""The session's list of real values and their placeholders. In memory only: it is gone when the server stops."""
from __future__ import annotations

import re
import secrets
from collections import Counter

MAX_VALUES = 200_000   # one full-size file of short values fits
_TAG_LETTERS = "BCDFGHJKLMNPQRSTVWXZ"   # no vowels (no words) and no digits (nothing the number rules could match)


class VaultFull(Exception):
    pass


class Vault:
    """value <-> placeholder, such as [DM_QXKRB_PHONE_1].

    The five letters are drawn at random when the server starts. So a document cannot contain a placeholder that works,
    one left over from an earlier session is never turned into someone else's data, and nothing here can be confused with
    the [DM_PHONE_1] of the Claude Code and OpenCode plugins.
    """

    def __init__(self) -> None:
        self.tag = "".join(secrets.choice(_TAG_LETTERS) for _ in range(5))
        self.pattern = re.compile(r"\[DM_" + self.tag + r"_[A-Z]+_\d+\]")
        self._placeholder: dict[tuple[str, str], str] = {}   # (origin, value) -> placeholder
        self._value: dict[str, str] = {}                      # placeholder -> value
        self._count: Counter[str] = Counter()

    def known(self, origin: str) -> list[tuple[str, str]]:
        return [(p.split("_")[2], v) for (o, v), p in self._placeholder.items() if o == origin]

    def _placeholder_for(self, kind: str, value: str, origin: str) -> str:
        """Same value, same placeholder, within one origin ("text" or "file").

        The origins are kept apart on purpose: if a guess passed to mask_text came back with a placeholder first seen in
        a file, the model could use the tool to test guesses about what that file hides.
        """
        if (origin, value) in self._placeholder:
            return self._placeholder[origin, value]
        if len(self._value) >= MAX_VALUES:
            raise VaultFull
        kind = re.sub(r"[^A-Z]", "", kind.upper()) or "VALUE"
        self._count[kind] += 1
        placeholder = f"[DM_{self.tag}_{kind}_{self._count[kind]}]"
        self._placeholder[origin, value] = placeholder
        self._value[placeholder] = value
        return placeholder

    def mask(self, text: str, spans: list[tuple[str, int, int]], origin: str) -> str:
        out, last = [], 0
        for kind, start, end in spans:
            out += (text[last:start], self._placeholder_for(kind, text[start:end], origin))
            last = end
        out.append(text[last:])
        return "".join(out)

    def count(self, text: str) -> tuple[Counter[str], int]:
        """How many placeholders of this session a text holds, by type, and how many look right but are unknown."""
        seen = self.pattern.findall(text)
        good = Counter(p.split("_")[2] for p in seen if p in self._value)
        return good, len(seen) - good.total()

    def restore(self, text: str) -> str:
        """A value can itself hold an older placeholder (a masked text masked again), so what is put back is checked too."""
        def real(m: re.Match[str]) -> str:
            value = self._value.get(m.group())
            return m.group() if value is None else self.restore(value)
        return self.pattern.sub(real, text)
