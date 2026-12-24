"""Text normalisation before PII detection, with an index map back to the original text.

Defeats trivial evasions: zero-width / bidi / soft-hyphen characters hidden inside numbers or names,
full-width and presentation-form characters (NFKC), Arabic diacritics and tatweel. An accent written as a character of
its own ("e" + U+0301, as macOS and some PDF files write "é") is joined to its letter.
Every output character maps to the index of the original character it came from, so spans found on
the normalised text can be applied to (and redacted from) the original text.
"""
import re
import unicodedata

_STRIP = {chr(c) for c in range(0x064B, 0x0660)} | {"ٰ", "ـ", "­", "\ufe0f", "\u20e3"}   # + emoji variation selector / keycap
# "K a r i m": four or more single letters separated by single spaces are one word
_SPACED = re.compile(r"(?<![^\W\d_])[^\W\d_](?: [^\W\d_]){3,}(?![^\W\d_])")


def normalize(text: str) -> tuple[str, list[int]]:
    out: list[str] = []
    idx: list[int] = []
    for i, ch in enumerate(text):
        if ch in _STRIP or unicodedata.category(ch) == "Cf":  # Cf: zero-width, bidi marks, etc.
            continue
        if "\u0300" <= ch <= "\u036f" and out:
            whole = unicodedata.normalize("NFC", out[-1] + ch)
            if len(whole) == 1:
                out[-1] = whole
            continue
        for c in unicodedata.normalize("NFKC", ch):
            out.append(c)
            idx.append(i)
    joined = "".join(out)
    if " " in joined:
        keep = [True] * len(joined)
        for m in _SPACED.finditer(joined):
            for i in range(m.start(), m.end()):
                if joined[i] == " ":
                    keep[i] = False
        if not all(keep):
            joined = "".join(c for c, k in zip(joined, keep) if k)
            idx = [x for x, k in zip(idx, keep) if k]
    return joined, idx


def to_original(idx: list[int], s: int, e: int) -> tuple[int, int]:
    """Map a span [s, e) on the normalised text back to the original text."""
    if not idx or s >= e:
        return 0, 0
    return idx[s], idx[e - 1] + 1
