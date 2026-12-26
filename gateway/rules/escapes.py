# SPDX-License-Identifier: MIT
"""Texts written in codes: JSON and source code write letters as \\u0645, line ends as \\n and quotes as \\", several times over in nested JSON;
HTML writes the cells of a table between tags; a mail, a log and "git diff" put something in front of every line. The functions return the text as a
person reads it, and where each of its characters starts and ends in the original, so what is found in it can be hidden there."""

from .re_compat import re

# (?<!\\) and the possessive *+ and ++ keep a long run of backslashes from being read again from every position.
ESCAPE = re.compile(r"""(?<!\\)(?:\\(?:\\\\)*+(["/])|\\++(?:u([dD][89abAB][0-9a-fA-F]{2})\\+u([dD][c-fC-F][0-9a-fA-F]{2})"""
                    r"""|u([0-9a-fA-F]{4})|([bfnrt])))""")
_CONTROL = {"b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
_TABLE_TAG = re.compile(r"(?i)(?:(?<!\s)\s++)?<(/?)(table|thead|tbody|tfoot|tr|td|th)\b[^<>]{0,500}>\s*+|</?(?:b|strong|i|em|u|code|span|font|p|small|kbd|div|a|label|br|sup|sub|mark)\b[^<>]{0,300}>|&nbsp;|&#160;")

_STRING = re.compile(r""":\s{0,5}"|"(?=\s{0,5}[}\]]|\s{0,5},\s{0,40}"[^"\n]{1,60}"\s{0,5}:)""")

_PREFIX = re.compile(r"(?:\A|\n)(?:(?:>[ \t]?)+|[ \t]*\[?\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?(?:[.,]\d{1,9})?(?:Z|[+-]\d\d:?\d\d)?\]?[ \t]+(?:\[?(?:INFO|DEBUG|WARN(?:ING)?|ERROR)\]?:?[ \t]+)?|"
                     r"[ \t]*#(?!\s*(?:define|undef|include|if|ifdef|ifndef|elif|else|endif|pragma)\b)[ \t]?(?=[^\n]{0,300}[^\s,;|](?:[;|\t]|,(?=\S)|  )[^\n]*\n(?![ \t]*#)))")
_DICT = re.compile(r"\{\s{0,40}'|\[\s{0,40}'")
_QUOTED = re.compile(r"(?<=[\[({,:\s])'[^'\n]{0,300}\"[^'\n]{0,300}'(?=\s{0,5}[\]),:}])")
_QUOTE = re.compile(r"(?<=[\[({,:])(\s{0,40})'|'(?=\s{0,5}[\]),:}])")
_HUNK = re.compile(r"(?m)^@@ -\d{1,9}(?:,\d{1,9})? \+\d{1,9}(?:,\d{1,9})? @@")
_DIFF = re.compile(r"(?:\A|\n)(?:@@ -\d{1,9}(?:,\d{1,9})? \+\d{1,9}(?:,\d{1,9})? @@ ?|[+\- ](?![+\-]{2} ))")

Reading = tuple[str, list[int], list[int]]   # the text, and where each character starts and ends in the original


def _read(text: str, pattern: re.Pattern, as_read) -> Reading:
    out, starts, ends, last = [], [], [], 0
    for m in pattern.finditer(text):
        new = as_read(m)
        out += [text[last:m.start()], new]
        starts.extend(range(last, m.start()))
        ends.extend(range(last + 1, m.start() + 1))
        starts.extend([m.start()] * len(new))
        ends.extend([m.end()] * len(new))
        last = m.end()
    out.append(text[last:])
    starts.extend(range(last, len(text)))
    ends.extend(range(last + 1, len(text) + 1))
    return "".join(out), starts, ends


def unchanged(text: str) -> Reading:
    return text, list(range(len(text))), list(range(1, len(text) + 1))


def unescape(text: str) -> Reading:
    """The text with escapes read as characters."""
    def as_read(m: re.Match) -> str:
        mark, high, low, single, control = m.groups()
        if high:
            return chr(0x10000 + ((int(high, 16) - 0xD800) << 10) + (int(low, 16) - 0xDC00))
        if single:
            return "\ufffd" if "\ud800" <= chr(int(single, 16)) <= "\udfff" else chr(int(single, 16))
        return mark or _CONTROL[control]
    return _read(text, ESCAPE, as_read)


def html_rows(text: str) -> Reading:
    """The text with the rows of its HTML tables on lines of their own and a tab between two cells."""
    first = True   # the next cell is the first of its row

    def as_read(m: re.Match) -> str:
        nonlocal first
        if m.group(2) is None:   # <b>, <code>
            return " " if m.group()[0] == "&" else ""
        closing, tag = m.group(1), m.group(2).lower()
        if tag not in ("td", "th"):
            first = True
            return "\n"
        if closing:
            return ""
        mark, first = "" if first else "\t", False
        return mark
    return _read(text, _TABLE_TAG, as_read)


def bare_lines(text: str) -> Reading:
    """The text without what stands in front of a line in "git diff" ("+", "-" or a space, and "@@ -1,3 +1,4 @@" before a title), in a quoted mail
    ("> "), in a log ("2026-12-01 10:00:01 INFO ") or before a title that is a comment ("# login;password")."""
    return _read(text, _DIFF if _HUNK.search(text) else _PREFIX, lambda m: "\n" if m.group()[0] == "\n" else "")


def python_quotes(text: str) -> str:
    """The same text, as long as before, with the dictionaries of Python, {'login': 'ada'}, in the quotation marks of JSON."""
    if not _DICT.search(text):
        return text
    text = _QUOTED.sub(lambda m: m.group().replace('"', "'"), text)   # 'a "b"'
    return _QUOTE.sub(lambda m: (m.group(1) or "") + '"', text)


def json_strings(text: str) -> str:
    """The same text, as long as before, with a line end where a string of JSON begins or ends: {"csv": "user;password ... soleil"}. The quotes of a
    CSV file, which stand beside its separators, stay."""
    return _STRING.sub(lambda m: " " * (len(m.group()) - 1) + "\n", text)
