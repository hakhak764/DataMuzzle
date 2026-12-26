# SPDX-License-Identifier: MIT
"""Tables that programs write: rows of JSON and Python, [["login", "password"], ["ada", "soleil"]], and what SQL inserts. Each function returns the
text with these rows on lines of their own, a tab between two cells and the titles above, and where each of its characters stands in the original."""

from .escapes import Reading, unchanged
from .re_compat import re

_STRING = r"""\"(?:[^\"\\]|\\.)*+\"|'(?:[^'\\]|\\.)*+'"""
_KEY = r"""["'][^"'\n]{1,60}["']\s{0,5}:\s{0,5}"""
_FLAT = r"""\[[^\[\]{}]{0,20000}\]"""   # a list of values
# [[..., [(..., and {"columns": [...], "index": [...], "data": [[...
_ROWS = re.compile(rf"""((?:{_KEY}{_FLAT}\s{{0,80}},\s{{0,80}}(?:{_KEY}(?:{_FLAT}|[^,\[\]{{}}]{{0,100}})\s{{0,80}},\s{{0,80}}){{0,3}}{_KEY})?)[\[(]\s{{0,80}}[\[(]\s{{0,80}}(?=["'\d\-]|(?:null|None)\b)""")
_LINES = re.compile(r"""(?m)(?:^[\[(][ \t]{0,5}["'][^\n]*[\])][ \t]*\r?(?:\n|\Z)){2,}""")   # ["login", "password"] on one line, ["ada", "soleil"] on the next
_TOKEN = re.compile(rf"""{_STRING}|(?:\#|//)[^\n]*|[\[(\])]|,|[^\s,\[\]()"']+""", re.S)
_CONTROL = re.compile(r"\\[nrt]|[\t\r\n]")

_PART = r"""(?:\[[^\]\n]{1,128}\]|"[^"\n]{1,128}"|`[^`\n]{1,128}`|[\w$#@\-]{1,128}+)"""
_IDENTIFIER = rf"(?<![\w$#@\-]){_PART}(?:\s{{0,3}}\.\s{{0,3}}{_PART}){{0,3}}"
_INSERT = re.compile(rf"(?i)\b(?:insert\s+(?:(?:ignore|overwrite|or\s+\w+)\s+)?(?:into\s+)?(?:table\s+)?|replace\s+into\s+)({_IDENTIFIER})(?:\s+as\s+\w+)?\s*(?:partition\s*\([^()]{{1,500}}\)\s*)?"
                     rf"(?:\(([^()]{{1,4000}})\)\s*)?(?:overriding\s+\w+\s+value\s+|output\s+[^()'\"]{{1,500}}?)?(values?)\s*(?=(?:row\s*)?[(\-/])|"
                     rf"^copy\s+({_IDENTIFIER})\s*\(([^()]{{1,4000}})\)\s*from\s+stdin([^\n]*)\n", re.M)
_CREATE = re.compile(rf"(?i)\bcreate\s+(?:(?:global|local|temp|temporary|unlogged|external|or\s+replace)\s+){{0,3}}table\s+(?:if\s+not\s+exists\s+)?({_IDENTIFIER})\s*\(")
_COLUMN = re.compile(r"""\s*(?i:(?!(?:primary|unique|key|constraint|foreign|index|check|fulltext)\b))(\[[^\]\n]+\]|"[^"\n]+"|`[^`\n]+`|\w+)\s+\w""")
_IN_CREATE = re.compile(r"'(?:[^'\\]|''|\\.)*+'|--[^\n]*|/\*[^*]*\*/|[(),]", re.S)
_BLANK = r"(?:\s|--[^\n]*(?=\n)|/\*[^*]*\*/)*+"
# a text in quotes, a number, a sign (the name of a function goes with its bracket), or what is no value: NULL, DEFAULT, ?, %s, $1, :name, NOW() - 3
_SQL = re.compile(rf"""{_BLANK}(?:[eEnNbBxX]?'(?P<text>(?:[^'\\]|''|\\.)*+)'(?:::\w+)?|"(?P<quoted>(?:[^"\\]|""|\\.)*+)"|(?P<number>[+-]?\d[\d.]*)(?![\w.])|(?P<sign>\)(?:{_BLANK},)?|,|(?:[\w.]+\s*)?\()|"""
                  r"""(?P<other>[^'"(),;]+))""", re.S)


class _Writer:
    def __init__(self, text: str):
        self.text, self.last = text, 0
        self.out: list[str] = []
        self.starts: list[int] = []
        self.ends: list[int] = []

    def add(self, new: str, at: int) -> None:
        """A sign that stands nowhere in the original: nothing to hide in it."""
        self.out.append(new)
        self.starts += [at] * len(new)
        self.ends += [at] * len(new)

    def copy(self, a: int, b: int, cell: bool = False) -> None:
        """cell: on one line."""
        part = self.text[a:b]
        self.out.append(_CONTROL.sub(lambda m: " " * len(m.group()), part) if cell else part)
        self.starts += range(a, b)
        self.ends += range(a + 1, b + 1)

    def up_to(self, end: int) -> None:
        self.copy(self.last, end)
        self.last = end

    def reading(self) -> Reading:
        self.up_to(len(self.text))
        return "".join(self.out), self.starts, self.ends


def json_rows(text: str) -> Reading:
    if not _ROWS.search(text) and not _LINES.search(text):
        return unchanged(text)
    w = _Writer(text)
    found = sorted([(m.start(), m) for m in _ROWS.finditer(text)] + [(m.start(), m) for m in _LINES.finditer(text)], key=lambda x: x[0])
    spent = 0
    for start, m in found:
        if start < w.last:
            continue
        if m.re is _LINES:
            w.up_to(start)
            for line in re.finditer(r"[^\n]+", m.group()):
                _write_rows(w, start + line.start(), 0, start + line.end())
            w.last = m.end()
            w.add("\n", w.last)   # an empty line: what follows is no row
            continue
        begin, titled = m.end(1), m.group(1) != ""
        rows, stop = _write_rows(None, begin, 1, len(text), text)
        if rows < 2 and not titled:
            spent += stop - begin
            if spent > 10 * len(text) + 10_000:   # "[[1, [[1, [[1, ..."
                raise ValueError("too many rows that do not close")
            continue
        w.up_to(start)
        w.add("\n", start)
        if titled:
            _write_rows(w, start + m.group(1).index("["), 0, begin)
        _write_rows(w, begin, 1, len(text))
        w.last = stop
        w.add("\n", stop)
    return w.reading()


def _write_rows(w: _Writer | None, start: int, row: int, end: int, text: str = "") -> tuple[int, int]:
    """The cells of the lists at depth row + 1, from start on: how many rows, and where the outermost list ends. w None: only count."""
    text = w.text if w else text
    opened: list[str] = []
    rows = 0
    for m in _TOKEN.finditer(text, start, end):
        token, depth = m.group(), len(opened)
        if token in "[(":
            opened.append("]" if token == "[" else ")")
            rows += depth == row
        elif token in "])":
            if not opened or opened.pop() != token:   # program code
                return rows, m.start()
            if w and depth - 1 == row:
                w.add("\n", m.start())
            if depth == 1:
                return rows, m.end()
        elif token == ",":
            if w and depth == row + 1:
                w.add("\t", m.start())
        elif token[0] == "#" or token[:2] == "//":   # a remark
            continue
        elif depth > row:
            if w:
                quoted = token[0] in "\"'"
                w.copy(m.start() + quoted, m.end() - quoted, True)
        elif token not in ("...", "null", "None", "true", "false", "True", "False") and not token.isdigit():   # something else than rows
            return rows, m.start()
    return rows, end   # cut off, as the output of a command often is


def _columns_of(text: str, start: int, end: int) -> list[str]:
    """The names of the columns in CREATE TABLE users (id int, login varchar(80) COMMENT 'a; b', ...), from behind its bracket on."""
    names, depth, last = [], 1, start
    for m in _IN_CREATE.finditer(text, start, min(end, start + 50_000)):
        sign = m.group()
        depth += (sign == "(") - (sign == ")")
        if depth == 0 or (depth == 1 and sign == ","):
            if column := _COLUMN.match(text, last, m.start()):
                names.append(_name(column.group(1)))
            last = m.end()
        if depth == 0:
            break
    return names


def _name(column: str) -> str:
    return re.split(r"""\.(?=[^\]"`]*$|[\["`])""", column.strip())[-1].strip(' "`[]')


def sql_rows(text: str) -> Reading:
    """INSERT INTO users (login, password) VALUES ('ada', 'soleil'), ('bob', ...); the names of the columns can also stand in the CREATE TABLE
    above. And COPY users (login, password) FROM stdin."""
    if not _INSERT.search(text):
        return unchanged(text)
    w = _Writer(text)
    creates = list(_CREATE.finditer(text))
    known = {_name(m.group(1)).lower(): _columns_of(text, m.end(), after.start() if after else len(text)) for m, after in zip(creates, [*creates[1:], None])}
    for m in _INSERT.finditer(text):
        if m.start() < w.last:
            continue
        table, columns, copied = m.group(1) or m.group(4), m.group(2) or m.group(5), m.group(4) is not None
        names = [_name(c) for c in columns.split(",")] if columns else known.get(_name(table).lower(), [])
        if not names:
            continue
        w.up_to(m.start())
        w.add("\n" + ("," if copied and "csv" in m.group(6).lower() else "\t").join(names) + "\n", m.start())
        w.last = m.end()
        depth = 0   # 1 in a row, 2 inside the brackets of a function: crypt('soleil', ...)
        while not copied and (cell := _SQL.match(text, w.last)):
            group, sign = cell.lastgroup, cell.group("sign") or ""
            if not depth and sign[-1:] != "(":   # behind the last row: the end of a string in a program
                break
            if group in ("text", "quoted", "number"):
                w.copy(*cell.span(group), True)
            elif sign[:1] == ")":
                depth -= 1
                w.add("\n" if not depth else "\t" if sign[-1:] == "," and depth == 1 else " ", cell.start())
            elif sign == ",":
                w.add("\t" if depth == 1 else " ", cell.start())
            depth += sign[-1:] == "("
            w.last = cell.end()
        if not copied:
            w.add("\n\n", w.last)   # an empty line: what follows is no row
    return w.reading()
