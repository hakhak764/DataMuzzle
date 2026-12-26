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

import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from gateway.pii import Entity, detect, hide_salaries, salaries  # noqa: E402  (AGPL core, run locally)
from gateway.rules.country_patterns import _fold_lookalikes  # noqa: E402  (MIT rule pack)

PREFIX = "DM_"
PLACEHOLDER = re.compile(r"\[DM_([A-Z]+)_(\d+)\]")

# Types that are never masked in the dev profile: places collide with words in code ("route", "Avenue"), and a bare
# run of digits is not a value on its own. Names are kept: in code they are mostly real author names.
_DEV_SKIP = {"LOC", "NUMSEQ", "PLATE", "UNVERIFIED"}
# A run of digits and separators only ("1734567890", "2006-2008", "98 452 117"): kept only next to a label.
_BARE = re.compile(r"[\d\s.,|\-/()]+")
# Shapes that are a phone or a US SSN even without a label: 415-555-0132, (415) 555-0132, 536-22-8714.
_SHAPED = re.compile(r"\(?\d{3}\)?[\s.\-]\d{3}[\-.]\d{4}|\d{3}-\d{2}-\d{4}|784-?\d{4}-?\d{7}-?\d")
_LABEL = re.compile(
    r"(?i)(?:(?<![a-z])(?:national\s*id|id\s*(?:no|number|card|#)|iqama|qid|cin|cnie|nir|ssn|social\s*security|passport|"
    r"emirates\s*id|civil\s*id|qatar\s*id|tel|t[ée]l[ée]?phone|phone|mobile|cell|whats\s?app|fax|num[ée]ro|iban|rib|bic|account|compte|"
    r"card|carte|cpf|cnpj|matricule|cnss|cnam)(?![a-z])|"
    r"هوية|الهوية|هويته|هويتي|رقم|هاتف|جوال|موبايل|محمول|واتساب|حساب|الحساب|بطاقة|جواز|القومي|الوطني|الإقامة|الاقامة|"
    r"الآيبان|الايبان|آيبان|ايبان)")
_LABEL_WINDOW = 40
# Office numbers have no shape of their own, so in code only what is written like a value of the label counts: "matricule = 4512", not
# "matricule.length > 4096" or "SIRET check failed at offset 123456".
_OFFICE = {"TAXID", "SOCIALID", "COMPANYID", "STAFFID", "ACCOUNT"}
_OFFICE_LABEL = re.compile(
    r"(?i)(?<![a-z])(?:matricules?|cnss|cnam|cnrps|cnas|urssaf|siren|siret|nif|fiscale?|tva|vat|tax|commerce|num[ée]ro|account|compte|rib|"
    r"(?:employee|staff|payroll|badge)[\s_]*(?:id|number|no))(?![a-z])|رقم|حساب|الحساب")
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


def profile() -> str:
    p = os.environ.get("DATAMUZZLE_PROFILE", "dev").strip().lower()
    return p if p in {"dev", "full"} else "dev"


def keep(text: str, e: Entity, prof: str = "dev") -> bool:
    """Should this detection be masked for a coding agent?"""
    if e.type == "UNVERIFIED" or not e.value.strip():
        return False
    if prof == "full" or e.type == "AMOUNT":   # found only with HIDE_SALARIES=1
        return True
    if e.type in _DEV_SKIP:
        return False
    if e.type == "PER" and (e.value.isupper() or "\n" in e.value):   # API, KEY, MUST NOT: words, not names
        return False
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
        if e.type in _OFFICE and not (sum(c.isdigit() for c in e.value) > 7 and _LABEL.search(before)):
            label = max((m.end() for m in _OFFICE_LABEL.finditer(before)), default=-1)
            return label >= 0 and not _WORDS_BETWEEN.search(before[label:]) and not _UNIT.match(text[e.end:])
        return bool(_LABEL.search(before))
    return True


def find(text: str, prof: str | None = None) -> list[Entity]:
    prof = prof or profile()
    if not text or not text.strip():
        return []
    found = [e for e in detect(text) if keep(text, e, prof)]
    if not hide_salaries():
        return found
    # detect() takes "1450.500<tab>140.408" for a phone or a card, and keep() lets that go: it can still be what somebody earns
    found, taken = [e for e in found if e.type != "AMOUNT"], bytearray(len(text))
    for e in found:
        taken[e.start:e.end] = b"\1" * (e.end - e.start)
    for a in salaries(text):
        for m in re.finditer(rb"\0+", taken[a.start:a.end]):
            s, t = a.start + m.start(), a.start + m.end()
            if any(c.isdigit() for c in text[s:t]):
                found.append(Entity("AMOUNT", s, t, text[s:t]))
    return sorted(found, key=lambda e: e.start)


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


class Vault:
    """value <-> placeholder for one agent session. Same value, same placeholder, for the whole session."""

    def __init__(self, session: str):
        self.path = _session_file(session)
        self.by_value: dict[str, str] = {}
        self.by_tag: dict[str, str] = {}
        self.counters: dict[str, int] = {}
        self.dirty = False

    def load(self) -> "Vault":
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.by_tag = dict(data.get("tags", {}))
            self.counters = dict(data.get("counters", {}))
            self.by_value = {v: k for k, v in self.by_tag.items()}
        except (OSError, ValueError):
            pass
        return self

    def save(self) -> None:
        if not self.dirty:
            return
        payload = json.dumps({"tags": self.by_tag, "counters": self.counters}, ensure_ascii=False)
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
        if tag:
            return tag
        n = self.counters.get(etype, 0) + 1
        self.counters[etype] = n
        tag = f"[{PREFIX}{etype}_{n}]"
        self.by_value[value] = tag
        self.by_tag[tag] = value
        self.dirty = True
        return tag

    def mask(self, text: str, prof: str | None = None) -> tuple[str, int]:
        """Replace every kept detection with its session placeholder. Returns (masked text, number replaced)."""
        if not isinstance(text, str) or not text:
            return text, 0
        out, last, n = [], 0, 0
        for e in find(text, prof):
            if e.start < last:
                continue
            out.append(text[last:e.start])
            out.append(self.tag_for(e.type, e.value))
            last, n = e.end, n + 1
        out.append(text[last:])
        return "".join(out), n

    def restore(self, text: str) -> tuple[str, int]:
        """Put the real value back for every placeholder of THIS session. Unknown placeholders stay as they are."""
        if not isinstance(text, str) or "[DM_" not in text:
            return text, 0
        count = 0

        def sub(m: re.Match) -> str:
            nonlocal count
            v = self.by_tag.get(m.group(0))
            if v is None:
                return m.group(0)
            count += 1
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


# ---------------------------------------------------------------- walking JSON values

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
