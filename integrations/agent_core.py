"""DataMuzzle for coding agents: mask secrets and personal data before an agent's model sees them, put the real values
back in what the agent writes.

Shared by the Claude Code hooks (integrations/claude-code/hook.py) and the OpenCode plugin (integrations/opencode/),
through integrations/agent_cli.py. Detection is DataMuzzle's own rules layer (gateway.pii.detect); this module adds
what a coding agent needs on top of it:

  * a "dev" profile that drops the number shapes that fire on code (timestamps, sizes, dates, octal modes) unless a
    label such as "phone", "IBAN", "CIN" or "رقم الهوية" stands next to them, and skips names and places, which
    collide with identifiers in code;
  * a per-session vault, so the same value always gets the same placeholder ([DM_SECRET_1]) across every file, command
    and prompt of the session, and the placeholder can be turned back into the real value when the agent writes it.

Pure standard library. The vault holds the real values in a local file readable by your user only (0600), next to the
plugin's data; it is deleted when the session ends (Claude Code) and is never sent anywhere.
"""
from __future__ import annotations

import bisect
import csv
import glob
import hashlib
import itertools
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from gateway.coded import join, read_codes  # noqa: E402  (AGPL core, run locally)
from gateway.pii import Entity, add_amounts, add_cells, add_illnesses, detect, hide_illness, hide_salaries, illnesses, salaries  # noqa: E402  (AGPL core, run locally)
from gateway.rules.country_patterns import _fold_lookalikes  # noqa: E402  (MIT rule pack)
from gateway.rules.illness import is_title  # noqa: E402  (MIT rule pack)
from gateway.rules.tables import message_spans  # noqa: E402  (MIT rule pack)

PREFIX = "DM_"
PLACEHOLDER = re.compile(r"\[DM_([A-Z]+)_(\d+)\]")

# Types that are never masked in the dev profile: places collide with words in code ("route", "Avenue"), and a bare
# run of digits is not a value on its own. Names are kept: in code they are mostly real author names.
_DEV_SKIP = {"LOC", "NUMSEQ", "PLATE", "UNVERIFIED"}
# A run of digits and separators only ("1734567890", "2006-2008", "98 452 117"): kept only next to a label.
_BARE = re.compile(r"[\d\s.,|\-/()]+")
# Shapes that are a phone or a US SSN even without a label: 415-555-0132, (415) 555-0132, 536-22-8714.
_SHAPED = re.compile(r"\(?\d{3}\)?[\s.\-]\d{3}[\-.]\d{4}|\d{3}-\d{2}-\d{4}|784-?\d{4}-?\d{7}-?\d")
# Of a phone only, and right before it: "Portable : 0661-234567", "joignable au 98 123 456", not "portable build 20261229". Or a name: "Karim Bennani 06 61 23 45 67".
_CALL = re.compile(r"(?i)(?<![^\W_])(?:portable|gsm|(?:contact|standard)(?= ?:)|joindre|joignable|appel(?:er|ez|le)?)(?:[^\w\n(]|(?:au|le|la|sur|moi|nous|fixe|pro|perso|direct|est)(?![^\W_])){1,8}$")
_OF_SOMEONE = re.compile(r"(?<![^\W_])[A-ZÀ-Ý][^\W\d_]+[ \-][A-ZÀ-Ý][^\W\d_]+\s?[:,;|\t–\-]?\s*$")
_PAIRS = re.compile(r"0[5-7]([ .\-]?)\d\d(?:\1\d\d){3}")
_EIGHT_OF_A_DAY = re.compile(r"(?:19|20)\d\d(?:0[1-9]|1[0-2])[0-3]\d")
_LABEL = re.compile(
    r"(?i)(?:(?<![a-z])(?:national\s*id|id\s*(?:no|number|card|#)|iqama|qid|cin|cnie|nir|ssn|social\s*security|passport|"
    r"emirates\s*id|civil\s*id|qatar\s*id|t[ée]l|t[ée]l[ée]?phone|phone|mobile|cell|whats\s?app|fax|num[ée]ro|iban|rib|bic|account|compte|"
    r"card|carte|cpf|cnpj|matricule|cnss|cnam|livret|family\s+(?:paper|sheet|booklet|book))(?![a-z])|"
    r"عائل[ةهي]|هوية|الهوية|هويته|هويتي|رقم|هاتف|جوال|موبايل|محمول|واتساب|حساب|الحساب|بطاقة|جواز|القومي|الوطني|الإقامة|الاقامة|"
    r"الآيبان|الايبان|آيبان|ايبان)")
_LABEL_WINDOW = 40
# Office numbers have no shape of their own, so in code only what is written like a value of the label counts: "matricule = 4512", not
# "matricule.length > 4096" or "SIRET check failed at offset 123456".
_OFFICE = {"TAXID", "SOCIALID", "COMPANYID", "STAFFID", "ACCOUNT"}
_OFFICE_LABEL = re.compile(
    r"(?i)(?<![a-z])(?:matricules?|cnss|cnam|cnrps|cnas|urssaf|siren|siret|nif|fiscale?|tva|vat|tax|commerce|num[ée]ro|account|compte|rib|"
    r"(?:employee|staff|payroll|badge)[\s_]*(?:id|number|no))(?![a-z])|رقم|حساب|الحساب")
# As people write them, not as a program does: "customer_id = 458213", "accountBalance: 1000".
_BANK_LABEL = {"CLIENTID": re.compile(r"(?i)(?:cust(?:omer(?:['’]s)?|\.)?|cif) +(?:id|(?:reference +)?number|no|#)|client +(?:id|number|n[°ºo])|(?:n[°ºo]\.?|num[ée]ro|id|code|identifiant|r[ée]f(?:[ée]rence|\.)?) +(?:de +|du +)?client|(?-i:CIF(?= *:))|عمي?ل|عملاء|زبون|زبائن|حريف|حرفاء"),
               "BALANCE": re.compile(r"(?i)(?<![\w.])(?:balance|solde|compte|reste)(?![a-z_])|رصيد|حساب")}
_WORDS_BETWEEN = re.compile(r"(?i)(?!(?:in|is|est|n|no|fiscale?|commerce|client)(?![^\W_]))(?<![^\W_])[^\W\d_](?![^:=]*:\s*[\"'(\[]*$)|(?<=[_.])[a-z]|(?<![=\-])>|<")
_UNIT = re.compile(r"(?i)\s?(?:[mµn]?s|rows?|bytes?|[km]i?b|px|chars?|items?|records?|times)\b")
# Integrity hashes and plain hex digests are high-entropy but public: lockfiles and git output are full of them.
_PUBLIC_HASH = re.compile(r"(?:sha(?:1|256|384|512)-[A-Za-z0-9+/=]+|[0-9a-f]{32,128})")
# What "token = X" / "password: X" captures in source code is usually an expression, not a value.
_CODE_VALUE = re.compile(r"[A-Za-z_.,]+|.*[(\[<{].*|.*:|\**|.*(?:abcdefgh|ABCDEFGH|01234567).*")
# Documentation addresses (RFC 2606 / 6761) are never real.
_DOC_EMAIL = re.compile(r"(?i).*@(?:[\w-]+\.)*(?:example\.(?:com|org|net)|example|test|invalid|localhost)")
# Not addresses: package@1.2.3 (npm specs) and git@host (ssh remotes).
_NOT_EMAIL = re.compile(r"(?i)[^@]+@[\d.]+|git@[\w.-]+")


_URL_PATH = re.compile(r"[a-z0-9_\-]+(?:/[a-z0-9_\-.]+)+")
_RANDOM_LETTERS = re.compile(r"[A-Za-z]{12,}")
# Long snake_case identifiers (compiler message keys, feature flags) are code, not keys.
_IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+){3,}")


def _code_like_secret(text: str, e: Entity) -> bool:
    v = e.value
    if _RANDOM_LETTERS.fullmatch(v) and sum(a.islower() != b.islower() for a, b in zip(v, v[1:])) >= 6 \
            and len(re.findall(r"[A-Z]{2,}", v)) >= 2:
        return False   # letters only, but random mixed case ("OtHWnsCGRlrwZbqcab"): a key, not a word
    if _PUBLIC_HASH.fullmatch(v) or _CODE_VALUE.fullmatch(v) or _IDENTIFIER.fullmatch(v) or len(re.sub(r"[^A-Za-z0-9]", "", v)) < 6:
        return True
    # a URL path cut after its domain ("docs.example.com/en-us/...") reads as a high-entropy string
    if text[max(0, e.start - 7):e.start].lower() == "base64,":   # data: URI (inline source maps, images)
        return True
    return _URL_PATH.fullmatch(v) is not None or (e.start > 0 and text[e.start - 1] in "./" and "/" in v)


_SURE_KEY = re.compile(r"(?!.*(?:abcdefgh|ABCDEFGH|01234567|[xX]{6}))(?:(?:npm|hf)_[A-Za-z0-9]{30,}|whsec_[A-Za-z0-9+/=]{24,}|dop_v1_[a-f0-9]{40,}|shp(?:at|ca|pa|ss)_[A-Fa-f0-9]{32}|"
                       r"SG\.[\w\-]{16,}\.[\w\-]{20,}|GOCSPX-[\w\-]{20,}|hooks\.slack\.com/services/\S+)")
_IN_ADDRESS = re.compile(r"://([^\s:/@]{1,80}):$")   # postgres://app:PASSWORD@db.internal
_THIS_MACHINE = re.compile(r"@(?:localhost|127\.|0\.0\.0\.0|\[::1\])")
_SAMPLE = re.compile(r"(?i)[$<{%\[*].*|(?:my|your|the)?[_\-]?(?:pass(?:word|wd)?|pwd|secret|token|user|x+)")


def profile() -> str:
    p = os.environ.get("DATAMUZZLE_PROFILE", "dev").strip().lower()
    return p if p in {"dev", "full"} else "dev"


def keep(text: str, e: Entity, prof: str = "dev") -> bool:
    """Should this detection be masked for a coding agent?"""
    if e.type == "UNVERIFIED" or not e.value.strip():
        return False
    if prof == "full":
        return True
    if e.type in _DEV_SKIP:
        return False
    if e.type == "PER" and (e.value.isupper() or "\n" in e.value):   # API, KEY, MUST NOT: words, not names
        return False
    if e.type == "SECRET" and text[e.end:e.end + 1] == "@" and (user := _IN_ADDRESS.search(text[max(0, e.start - 90):e.start])) and _code_like_secret(text, e):
        # a plain word is a password there too, but not in "guest:guest@localhost"
        return not (_SAMPLE.fullmatch(e.value) or user.group(1).lower() in (e.value.lower(), "default") or _THIS_MACHINE.match(text, e.end))
    if e.type == "SECRET" and _SURE_KEY.fullmatch(e.value):
        return True
    if e.type == "SECRET" and _code_like_secret(text, e):
        return False
    if e.type == "EMAIL" and (_DOC_EMAIL.fullmatch(e.value) or _NOT_EMAIL.fullmatch(e.value)):
        return False
    if e.type == "PHONE" and ":" in e.value:   # an IPv6 address
        return False
    if _BARE.fullmatch(_fold_lookalikes(e.value)) and e.type not in {"SECRET", "TERM"}:   # 0o170000 counts as digits
        if _SHAPED.fullmatch(e.value.strip()):
            return True
        before = text[max(0, e.start - _LABEL_WINDOW):e.start].rsplit("\n", 1)[-1]   # same line only
        if e.type == "PHONE" and ((_CALL.search(before) and not _EIGHT_OF_A_DAY.fullmatch(e.value)) or (_PAIRS.fullmatch(e.value) and _OF_SOMEONE.search(before))):
            return True
        if e.type in _BANK_LABEL:
            return _BANK_LABEL[e.type].search(before) is not None
        if e.type in _OFFICE and not (sum(c.isdigit() for c in e.value) > 7 and _LABEL.search(before)):
            label = max((m.end() for m in _OFFICE_LABEL.finditer(before)), default=-1)
            return label >= 0 and not _WORDS_BETWEEN.search(before[label:]) and not _UNIT.match(text[e.end:])
        return bool(_LABEL.search(before))
    return True


def find(text: str, prof: str | None = None, ill: bool = True) -> list[Entity]:
    """ill: off for a caller that adds them itself, after the values it remembers."""
    prof = prof or profile()
    if not text or not text.strip():
        return []
    found = detect(text, tables=False, amounts=False, addresses=prof == "full")
    cells = message_spans(text, prof, [(e.type, e.start, e.end) for e in found])   # the title of a column is label enough, in any profile
    cells = around_placeholders(text, cells, PLACEHOLDER)   # the masked copy of a table, sent again
    found = [e for e in found if keep(text, e, prof)]
    if read := read_codes(text):   # "\u0645\u062d\u0645\u062f" in a JSON file, "&eacute;" in a page, "%40" in a link
        plain, starts, ends = read
        coded = [Entity(e.type, starts[e.start], ends[e.end - 1], text[starts[e.start]:ends[e.end - 1]])
                 for e in detect(plain, tables=False, amounts=False, addresses=prof == "full") if e.start < e.end and keep(plain, e, prof)]
        found = join(text, found, coded)
    found = add_cells(text, found, cells)
    # After keep(): detect() takes "1450.500<tab>140.408" for a phone or a card, keep() lets that go, and it can still be what somebody earns.
    found = add_amounts(text, found, salaries(text)) if hide_salaries() else found
    return add_illnesses(text, found, ill_in(text)) if ill and hide_illness() else found


def ill_in(text: str) -> list[tuple[str, int, int]]:
    """Where illnesses stand in a text, also in one written in codes."""
    ill = [(e.type, e.start, e.end) for e in illnesses(text)]
    if read := read_codes(text):
        plain, starts, ends = read
        ill += [(e.type, starts[e.start], ends[e.end - 1]) for e in illnesses(plain)]
    return around_placeholders(text, ill, PLACEHOLDER)


def around_placeholders(text: str, spans: list[tuple[str, int, int]], placeholder: re.Pattern) -> list[tuple[str, int, int]]:
    """Leave placeholders as they are. A value never holds one, so putting values back takes one pass and cannot grow."""
    placeholders = [m.span() for m in placeholder.finditer(text)]
    if not placeholders:
        return spans
    out, begins = [], [s for s, _ in placeholders]
    for kind, s, e in spans:
        i = max(0, bisect.bisect_right(begins, s) - 1)
        while i < len(placeholders) and placeholders[i][0] < e:
            a, b = placeholders[i]
            if b > s:
                out += [(kind, s, a)] if a > s else []
                s = b
            i += 1
        out += [(kind, s, e)] if s < e else []
    return [(kind, a, b) for kind, a, b in out if not text[a:b].isspace()]


def distinctive(kind: str, value: str) -> bool:
    """Is a value worth hiding wherever it appears? "Mehdi Trabelsi" and "98452117" are; "admin" and "sha256" are not."""
    if kind == "PER":
        return 6 <= len(value) <= 200 and " " in value.strip()
    if kind in ("AMOUNT", "BALANCE"):   # a round one can be a price elsewhere
        return sum(c.isdigit() for c in value) > 5 and re.search(r"[.,\u066b](?![0٠]+$)\d{2,3}$", value) is not None
    if kind == "SECRET":
        return 8 <= len(value) <= 200 and re.search(r"\d|[^\w\s.,:;/()\-]", value) is not None
    return 6 <= len(value) <= 200 and any(c.isdigit() for c in value)


def occurrences(text: str, values: dict[str, str], lengths: dict[str, set[int]] | None = None) -> list[tuple[str, int, int]]:
    """Every place where one of the values stands as a whole word. lengths: of the values, by their first six characters, for many calls."""
    if lengths is None:
        lengths = {}
        for v in values:
            lengths.setdefault(v[:6], set()).add(len(v))
    out, n = [], len(text)
    for m in re.finditer(r"(?<![^\W_])(?=\S)|(?<=[^\W_])(?=[^\w\s]|_)", text):
        i = m.start()
        for length in lengths.get(text[i:i + 6], ()):
            j = i + length
            v = text[i:j]
            if j <= n and v in values and not (j < n and v[-1].isalnum() and text[j].isalnum()) and not (values[v] == "AMOUNT" and re.search(r"\d[ .,'\u00a0\u202f]$", text[max(0, i - 2):i])):
                out.append((values[v], i, j))
    return out


# ---------------------------------------------------------------- vault

def state_dir() -> Path:
    base = os.environ.get("DATAMUZZLE_STATE_DIR") or os.environ.get("CLAUDE_PLUGIN_DATA")
    d = Path(base) if base else Path.home() / ".cache" / "datamuzzle"
    d.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    return d


def _session_file(session: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", session or "default")[:80]
    if not safe.strip("_"):
        safe = hashlib.sha256((session or "").encode()).hexdigest()[:16]
    return state_dir() / f"vault-{safe}.json"


class _Lock:
    """Advisory lock: Claude Code runs the hooks of parallel tool calls at the same time."""

    def __init__(self, path: Path):
        self.path = path.with_suffix(".lock")
        self.fh = None

    def __enter__(self):
        self.fh = os.fdopen(os.open(self.path, os.O_RDWR | os.O_CREAT, 0o600), "a+")
        try:
            import fcntl
            fcntl.flock(self.fh, fcntl.LOCK_EX)
        except ImportError:   # Windows: no flock; hooks of one session rarely race there
            pass
        return self

    def __exit__(self, *exc):
        try:
            import fcntl
            fcntl.flock(self.fh, fcntl.LOCK_UN)
        except ImportError:
            pass
        self.fh.close()


def _ordinary(kind: str, value: str) -> bool:
    """A number that many other things have too, a size, a port, a day: hidden under its title, and not looked for in the rest of the session."""
    return kind == "DOB" or (kind not in ("SECRET", "PER", "AMOUNT") and _BARE.fullmatch(value) is not None and sum(c.isdigit() for c in value) < 8)


class Vault:
    """value <-> placeholder for one agent session. Same value, same placeholder, for the whole session."""

    def __init__(self, session: str):
        self.path = _session_file(session)
        self.by_value: dict[str, str] = {}
        self.by_tag: dict[str, str] = {}
        self.counters: dict[str, int] = {}
        self.wanted: dict[str, str] = {}   # values to look for in every text of the session, and their type
        self.lengths: dict[str, set[int]] = {}
        self.dirty = False

    def load(self) -> "Vault":
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.by_tag = dict(data.get("tags", {}))
            self.counters = dict(data.get("counters", {}))
            self.by_value = {v: k for k, v in self.by_tag.items()}
            for value, tag in self.by_value.items():
                self._look_for(PLACEHOLDER.fullmatch(tag).group(1), value)
        except (OSError, ValueError):
            pass
        return self

    def save(self) -> None:
        if not self.dirty:
            return
        payload = json.dumps({"tags": self.by_tag, "counters": self.counters})   # ASCII: a value from a Latin-1 file can't be written otherwise
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".vault-")
        try:
            os.chmod(tmp, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(payload)
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        self.dirty = False

    def tag_for(self, etype: str, value: str) -> str:
        tag = self.by_value.get(value)
        if tag and (etype == "AMOUNT" or not tag.startswith(f"[{PREFIX}AMOUNT_")):   # first hidden as pay, then found under "CIN": from now on it is a CIN
            return tag
        n = self.counters.get(etype, 0) + 1
        self.counters[etype] = n
        tag = f"[{PREFIX}{etype}_{n}]"
        self.by_value[value] = tag
        self.by_tag[tag] = value
        self.dirty = True
        return tag

    def _look_for(self, kind: str, value: str) -> None:
        if distinctive(kind, value) and not _ordinary(kind, value) and not (kind == "AMOUNT" and value in self.wanted):
            self.wanted[value] = kind
            self.lengths.setdefault(value[:6], set()).add(len(value))

    def _find(self, text: str, prof: str | None) -> list[Entity]:
        """What to replace, in order and apart from each other."""
        found = find(text, prof, ill=False)
        ill = ill_in(text) if text.strip() and hide_illness() else []
        for e in found + [x for x in add_illnesses(text, found, ill) if x.type == "ILLNESS"]:
            self._look_for(e.type, e.value)
        # A password recognised under its title in users.csv comes back without the title: "grep ada users.csv"
        again = occurrences(text, self.wanted, self.lengths)
        ill += around_placeholders(text, [x for x in again if x[0] == "ILLNESS"], PLACEHOLDER)
        again = [x for x in again if x[0] != "ILLNESS"]
        hard = [e for e in found if e.type != "AMOUNT"]   # an amount is no edge: an account number and the wage beside it both go
        begins, ends = [e.start for e in hard], list(itertools.accumulate((e.end for e in hard), max))
        again = [(k, a, b) for k, a, b in again if (i := bisect.bisect_right(ends, a)) == len(hard) or b <= begins[i] or (
            a <= begins[i] and ends[bisect.bisect_left(begins, b) - 1] <= b)]   # apart from what is found, or all around it
        apart, last = [], 0
        found = add_cells(text, found, around_placeholders(text, again, PLACEHOLDER))
        for e in add_illnesses(text, found, ill) if ill else found:   # last: a password that we know stays one in "Traitement : ..."
            if e.start >= last:
                apart.append(e)
                last = e.end
        return apart

    def mask(self, text: str, prof: str | None = None) -> tuple[str, int]:
        """Replace every kept detection with its session placeholder. Returns (masked text, number replaced)."""
        if not isinstance(text, str) or not text:
            return text, 0
        found = self._find(text, prof)
        out, last = [], 0
        for e in found:
            out.append(text[last:e.start])
            out.append(self.tag_for(e.type, e.value))
            last = e.end
        out.append(text[last:])
        return "".join(out), len(found)

    def mask_rows(self, titles: list[str], rows: list[list], prof: str | None = None) -> tuple[list[list], int]:
        """The rows of a table that is a value of JSON, with every value replaced that shows itself by the title of its column. They are read as one
        text with a tab between two cells; a cell that is no short text or number is left as it is. titles: [] when the first row holds them."""
        def as_text(cell) -> str:
            cell = str(cell) if isinstance(cell, (str, int, float)) and not isinstance(cell, bool) else ""
            return cell if len(cell) <= 300 and not re.search(r"[\t\r\n]", cell) else ""

        head = titles or (rows[0] if rows else [])
        done, total, size = [list(row) for row in rows], 0, max(1, 50_000 // max(1, len(head)))
        for first in range(0, len(rows), size):
            lines = ["\t".join(map(as_text, head))]
            starts, places, at = [], [], len(lines[0]) + 1   # where a cell begins in the text, and which one it is
            for i in range(max(first, 0 if titles else 1), min(len(rows), first + size)):
                written = [as_text(cell) for cell in rows[i]]
                for j, cell in enumerate(written):
                    starts.append(at)
                    places.append((i, j, cell))
                    at += len(cell) + 1
                at += not written
                lines.append("\t".join(written))
            text = "\n".join(lines)
            cells: dict[tuple[int, int], list[tuple[int, int, str]]] = {}
            for e in self._find(text, prof):
                k = max(0, bisect.bisect_right(starts, e.start) - 1)
                while k < len(places) and starts[k] < e.end:   # a first name and a family name in two cells are one person
                    i, j, cell = places[k]
                    a, b = max(e.start - starts[k], 0), min(e.end - starts[k], len(cell))
                    if a < b and cell[a:b].strip():
                        cells.setdefault((i, j), []).append((a, b, e.type))
                    k += 1
            for (i, j), found in cells.items():
                cell, out, last = as_text(rows[i][j]), [], 0
                for a, b, kind in found:
                    out += [cell[last:a], self.tag_for(kind, cell[a:b])]
                    last = b
                done[i][j], total = "".join(out) + cell[last:], total + len(found)
        return done, total

    def restore(self, text: str, target: str | None = None) -> tuple[str, int]:
        """Put the real value back for every placeholder of THIS session. Unknown placeholders stay as they are. target: what the file holds that the
        text goes into. A value that was found in codes ("\\u0645\\u062d") is written in codes only where it stands like that."""
        if not isinstance(text, str) or "[DM_" not in text:
            return text, 0
        count = 0

        def sub(m: re.Match) -> str:
            nonlocal count
            v = self.by_tag.get(m.group(0))
            if v is None:
                return m.group(0)
            count += 1
            if target is not None and v not in target and (read := read_codes(v)):
                return read[0]
            return v
        return PLACEHOLDER.sub(sub, text), count


def open_vault(session: str):
    """with open_vault(id) as v: ...   (locked, loaded, saved on exit)"""
    class _Ctx:
        def __enter__(self_inner):
            self_inner.v = Vault(session)
            self_inner.lock = _Lock(self_inner.v.path)
            self_inner.lock.__enter__()
            return self_inner.v.load()

        def __exit__(self_inner, *exc):
            try:
                if exc[0] is None:
                    self_inner.v.save()
            finally:
                self_inner.lock.__exit__(*exc)
    return _Ctx()


def drop_vault(session: str) -> None:
    p = _session_file(session)
    for f in (p, p.with_suffix(".lock")):
        try:
            f.unlink()
        except OSError:
            pass


# ---------------------------------------------------------------- rows of a table that come without its titles

_TABLE_END = re.compile(r"(?i)\.(?:csv|tsv)(?![\w.])")
_FILE_NAME = re.compile(r"(?:[^\s'\"|;<>()&=]|\\ )+$")
_BEFORE_A_ROW = re.compile(r"(?i)(?:(?P<file>[^\n:]{1,400}\.(?:csv|tsv))[:\-](?:\d+[:\-])?|\s*\d+(?:[:\-]|→|\t))?")


def _cells(line: str, sep: str) -> list[str]:
    """The cells as they are written, quotation marks included."""
    out, start, quoted = [], 0, False
    for i, c in enumerate(line):
        if c == '"':
            quoted = not quoted
        elif c == sep and not quoted:
            out.append(line[start:i])
            start = i + 1
    return out + [line[start:]]


def table_files(command: str) -> list[str]:
    """The .csv and .tsv files that a shell command names."""
    names = []
    for m in _TABLE_END.finditer(command):
        before = command[max(0, m.start() - 300):m.start()]
        quote = command[m.end():m.end() + 1]
        if quote in ("'", '"') and quote in before:
            names.append(before[before.rindex(quote) + 1:] + m.group())
        elif name := _FILE_NAME.search(before):
            names.append(name.group() + m.group())
    return names


def titles_of(names, cwd: str = "") -> dict[str, tuple[str, list[str]]]:
    """Of the tables among these files: what parts the cells, and the first line."""
    found: dict[str, tuple[str, list[str]]] = {}
    names = list(dict.fromkeys(names))
    for pattern in [n for n in names if re.search(r"[*?\[]", n)][:5]:   # grep ada */*.csv
        names += itertools.islice(glob.iglob(os.path.join(glob.escape(cwd or "."), os.path.expanduser(pattern)), recursive=True), 50)
    for name in list(dict.fromkeys(names))[:100]:
        path = Path(cwd or ".", os.path.expanduser(name.replace("\\ ", " ")))
        try:
            if path.suffix.lower() not in (".csv", ".tsv") or not path.is_file():
                continue
            with open(path, "rb") as f:
                lines = f.read(65536).decode("utf-8-sig", "replace").splitlines()
        except (OSError, ValueError):
            continue
        head = next((line for line in lines if line.strip()), "")
        sep = max("\t;,|", key=head.count)
        if 0 < head.count(sep) < 200:
            found[name] = (sep, next(csv.reader([head], delimiter=sep), []))
    return found


def tables_in(tool_input, texts) -> list[str]:
    """The names of the table files that a tool was asked about, or that its answer puts in front of each line."""
    names = [v for k, v in tool_input.items() if isinstance(v, str) and k in ("file_path", "path")] if isinstance(tool_input, dict) else []
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    names += table_files(command) if isinstance(command, str) else []
    for text in texts:
        names += [m.group("file") for line in text.split("\n") if (m := _BEFORE_A_ROW.match(line)) and m.group("file")]
    return names


def mask_known_rows(text: str, tables: dict[str, tuple[str, list[str]]], vault: "Vault", prof: str | None = None) -> tuple[str, int]:
    """"tail -3 clients.csv", "grep ada *.csv" and a file read from line 500 on show rows without the titles that say what is private in them. The
    titles are taken from the file itself."""
    if not tables or not isinstance(text, str):
        return text, 0
    lines, total = text.split("\n"), 0
    for name, (sep, titles) in tables.items():
        rows = []   # the line, where the row begins in it, its cells
        for i, line in enumerate(lines):
            m = _BEFORE_A_ROW.match(line)
            for at in {m.end(), 0} if m.group("file") in (None, name) else ():
                cells = _cells(line[at:].rstrip("\r"), sep)
                if len(cells) == len(titles) and [c.strip().strip('"') for c in cells] != [t.strip() for t in titles]:
                    rows.append((i, at, cells))
                    break
        if not rows:
            continue
        bare = [[c.strip().strip('"') for c in cells] for _, _, cells in rows]
        done, n = vault.mask_rows(titles, bare, prof)
        total += n
        for (i, at, cells), old, new in zip(rows, bare, done):
            if old != new:
                end = "\r" if lines[i].endswith("\r") else ""
                lines[i] = lines[i][:at] + sep.join(c if a == b else c.replace(a, b, 1) for c, a, b in zip(cells, old, new)) + end
    return "\n".join(lines), total


# ---------------------------------------------------------------- walking JSON values

_VALUE_AS_NAME = re.compile(r"@|(?:\d[^\w\n]{0,2}){7}")   # the name of a field that is itself an address or a number

SKIP_KEYS = {"type", "filePath", "file_path", "path", "tool_use_id", "toolUseId", "mimeType", "media_type", "base64",
             "interrupted", "isImage", "returnCodeInterpretation", "noOutputExpected"}


def walk(value, fn, key: str | None = None):
    """Apply fn(str) -> (str, n) to every string inside a JSON value. Returns (new value, total n)."""
    if isinstance(value, str):
        return (value, 0) if key in SKIP_KEYS else fn(value)
    if isinstance(value, list):
        total, out = 0, []
        for item in value:
            v, n = walk(item, fn, key)
            out.append(v)
            total += n
        return out, total
    if isinstance(value, dict):
        total, out = 0, {}
        for k, item in value.items():
            v, n = walk(item, fn, k)
            out[k] = v
            total += n
        return out, total
    return value, 0


def mask_value(value, vault: Vault, prof: str | None = None, inside: bool = False):
    """walk(value, vault.mask), and also the tables that are values of JSON themselves: [["login", "password"], ["ada", "soleil"]], [{"login": "ada",
    "password": "soleil"}] and {"columns": ["login", "password"], "rows": [["ada", "soleil"]]}. String by string, no title stands over "soleil"."""
    total = 0
    if isinstance(value, dict) and hide_illness():   # {"name": "Paul", "allergies": ["kiwi", "latex"]}: a list under one title
        row = {k: v for k, v in value.items() if k not in SKIP_KEYS and not isinstance(v, (list, dict))}
        lists = [k for k, v in value.items() if isinstance(k, str) and isinstance(v, list) and v and not any(isinstance(x, (list, dict)) for x in v) and is_title(k)]
        for k in lists if len(row) <= 50 else []:
            rows, _ = vault.mask_rows(["#", *row, k], [["#", *(row.values() if i == 0 else [""] * len(row)), x] for i, x in enumerate(value[k])], prof)
            total += sum(new[-1] != x for new, x in zip(rows, value[k]))
            value = {**value, k: [new[-1] for new in rows]}
    if isinstance(value, list) and len(value) > 1 and all(isinstance(row, list) for row in value):
        value, total = vault.mask_rows([], value, prof)
        inside = True
    elif isinstance(value, list) and value and all(isinstance(row, dict) for row in value):
        titles = list(dict.fromkeys(k for row in value for k in row if k not in SKIP_KEYS))
        if len(titles) <= 200:   # more are no titles: {"/etc/hosts": ..., "/etc/passwd": ...}
            rows, total = vault.mask_rows(titles, [[row.get(k) for k in titles] for row in value], prof)
            value, inside = [{**row, **{k: cell for k, cell in zip(titles, cells) if k in row}} for row, cells in zip(value, rows)], True
    elif isinstance(value, dict) and not inside:
        value = dict(value)
        columns: dict[int, list[str]] = {}   # {"login": ["ada", "bob"], "password": ["soleil", ...]}: lists of one length
        for k, v in value.items():
            if isinstance(v, list) and v and not any(isinstance(item, (list, dict)) for item in v):
                columns.setdefault(len(v), []).append(k)
        headings = [value[k] for k in columns.get(1, [])] + [value[k] for width, keys in columns.items() if width > 1 for k in keys]
        for k, v in value.items():
            if isinstance(v, list) and v and all(isinstance(row, list) and len(row) == len(v[0]) for row in v):
                for titles in [names for names in headings if len(names) == len(v[0]) and all(isinstance(name, str) for name in names)][:5]:
                    value[k], n = vault.mask_rows(titles, value[k], prof)
                    total += n
        for titles in [[k for k, v in value.items() if not isinstance(v, (list, dict)) and k not in SKIP_KEYS]] + [keys for keys in columns.values() if len(keys) <= 200]:
            lists = bool(titles) and isinstance(value[titles[0]], list)
            rows, n = vault.mask_rows(titles, [list(row) for row in zip(*(value[k] for k in titles))] if lists else [[value[k] for k in titles]], prof)
            value.update(zip(titles, map(list, zip(*rows)) if lists else rows[0]))
            total += n
    if isinstance(value, list):
        done = [mask_value(item, vault, prof, inside) for item in value]
        return [v for v, _ in done], total + sum(n for _, n in done)
    if isinstance(value, dict):
        names = {k: vault.mask(k, prof) if isinstance(k, str) and _VALUE_AS_NAME.search(k) else (k, 0) for k in value}   # {"98 452 117": {...}}
        value, total = {names[k][0]: v for k, v in value.items()}, total + sum(n for _, n in names.values())
        parts = {k: mask_value(item, vault, prof) if isinstance(item, (list, dict)) else walk(item, lambda s: vault.mask(s, prof), k) for k, item in value.items()}
        return {k: v for k, (v, _) in parts.items()}, total + sum(n for _, n in parts.values())
    return walk(value, lambda s: vault.mask(s, prof))
