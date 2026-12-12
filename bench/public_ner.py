"""Independent benchmark on PUBLIC NER corpora (not written by us). Reads CoNLL-style files (token TAG, blank line between
sentences), keeps PERS/PER and LOC entities as gold, and scores the gateway rules exactly like bench/run_bench.py.
Data is NOT stored in this repo (licences differ) — download it yourself; see docs/17-public-benchmarks.md.

    python bench/public_ner.py PATH [--sep ' '] [--min-tokens 5] [--max N] [--per-only]
Clean sentences = no PER/LOC/ORG/MISC gold at all (so an ORG flagged as a place is not hidden as a false alarm)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gateway.pii import detect  # noqa: E402
from metrics import evaluate, print_report  # noqa: E402

KEEP = {"PERS": "PER", "PER": "PER", "PERSON": "PER", "LOC": "LOC", "LOCATION": "LOC", "GPE": "LOC"}
OTHER = {"ORG", "MISC", "ORGANIZATION", "FAC", "NORP", "EVENT", "PRODUCT"}


def sentences(path, sep, min_tokens, split_dot=False):
    """split_dot: corpora without blank lines (Europeana BIO) — a '.' token ends a sentence; I-only tags get a B- at run start."""
    sent = []
    for line in Path(path).read_text(encoding="utf-8").splitlines() + [""]:
        if split_dot and line.strip() and line.split()[0] in (".", "?", "!"):
            line = ""
        if line.strip():
            parts = line.rsplit(sep, 1) if sep else line.split()
            if len(parts) >= 2:
                sent.append((parts[0].strip(), parts[-1].strip()))
        elif sent:
            if len(sent) >= min_tokens:
                prev = "O"
                for k, (w, t) in enumerate(sent):
                    if t.startswith("I-") and prev[2:] != t[2:]:      # an I- tag that does not continue an entity starts one
                        sent[k] = (w, "B-" + t[2:])
                    prev = t
                yield sent
            sent = []


def to_line(sent, per_only):
    out, i, has_other = [], 0, False
    while i < len(sent):
        tok, tag = sent[i]
        base = tag.split("-", 1)[-1].upper() if tag != "O" else "O"
        if tag.startswith("B-") or (tag.startswith("I-") and base in KEEP):
            j = i + 1
            while j < len(sent) and sent[j][1].upper() == "I-" + base:
                j += 1
            words = " ".join(w for w, _ in sent[i:j])
            if base in KEEP and not (per_only and KEEP[base] != "PER"):
                out.append(f"[{KEEP[base]}:{words}]")
            else:
                out.append(words); has_other = has_other or base in OTHER or base in KEEP
            i = j
        else:
            out.append(tok); i += 1
    return " ".join(out), has_other


def main():
    a = sys.argv[1:]
    path = a[0]
    sep = a[a.index("--sep") + 1] if "--sep" in a else " "
    mt = int(a[a.index("--min-tokens") + 1]) if "--min-tokens" in a else 5
    mx = int(a[a.index("--max") + 1]) if "--max" in a else 10**9
    per_only = "--per-only" in a
    split_dot = "--split-dot" in a
    lines = []
    for s in sentences(path, sep, mt, split_dot):
        line, other = to_line(s, per_only)
        if "[" not in line and other:
            continue            # has ORG/MISC only: neither PII nor a clean sentence
        lines.append(line)
        if len(lines) >= mx:
            break
    r = evaluate(lines, lambda t: [(e.type, e.start, e.end) for e in detect(t) if e.type != "UNVERIFIED"])
    print(f"Source: {Path(path).name}   sentences: {len(lines)}")
    print_report(r, "-v" in a)


if __name__ == "__main__":
    main()
