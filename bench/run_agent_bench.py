"""Coding-agent plugin benchmark (integrations/agent_core.py, profile "dev"). No model, no network.

    python bench/run_agent_bench.py

1. Caught values on bench/agent_pii_v1.json: 19 lines, 52 sensitive values (Maghreb, Egypt/Levant, Gulf, French,
   English, secrets). WE WROTE THIS SET, in formats DataMuzzle knows, so read the number as optimistic. All values are
   invented; IBANs, Saudi and Emirates IDs carry valid check digits.
2. False alarms on the set's 8 clean lines (code, git and ls output, mixed-language log lines).
3. With directories as arguments: files with any detection in a 400-file sample of those source trees.
"""
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from integrations.agent_core import find  # noqa: E402


def covered(text, value, ents):
    s = text.index(value)
    chars = [i for i in range(s, s + len(value)) if not text[i].isspace()]
    return sum(any(e.start <= i < e.end for e in ents) for i in chars) / len(chars) >= 0.8


def main() -> int:
    data = json.loads((ROOT / "bench" / "agent_pii_v1.json").read_text(encoding="utf-8"))
    per, missed = defaultdict(lambda: [0, 0]), []
    for row in data["rows"]:
        ents = find(row["text"], "dev")
        for v in row["gold"]:
            ok = covered(row["text"], v, ents)
            per[row["group"]][0] += ok
            per[row["group"]][1] += 1
            if not ok:
                missed.append((row["group"], v))
    caught, total = sum(a for a, _ in per.values()), sum(b for _, b in per.values())
    print("group           caught")
    for g, (a, b) in per.items():
        print(f"{g:15s} {a}/{b}")
    print(f"CAUGHT: {caught}/{total}")
    for g, v in missed:
        print(f"  missed ({g}): {v}")
    clean_fa = [t for t in data["clean"] if find(t, "dev")]
    print(f"CLEAN LINES FLAGGED: {len(clean_fa)}/{len(data['clean'])}")

    # 3. optional: false alarms on source trees you name (code you know holds no personal data)
    #    python bench/run_agent_bench.py /usr/lib/python3.13 node_modules/typescript
    dirs = [Path(d) for d in sys.argv[1:]]
    if dirs:
        import random
        exts = {".py", ".js", ".ts", ".json", ".md", ".txt", ".yml", ".toml", ".sh", ".cfg"}
        files = [p for d in dirs for p in d.rglob("*") if p.is_file() and p.suffix in exts]
        random.Random(1).shuffle(files)
        files, by_type, t0 = files[:400], defaultdict(set), time.time()
        for p in files:
            for e in find(p.read_text(encoding="utf-8", errors="replace")[:20000], "dev"):
                by_type[e.type].add(p)
        print(f"SOURCE FILES WITH A DETECTION: {len(set().union(*by_type.values()) if by_type else set())}/{len(files)} "
              f"({time.time() - t0:.1f}s; emails and author names in code are real personal data, not false alarms)")
        for t, ps in sorted(by_type.items(), key=lambda x: -len(x[1])):
            print(f"  {t}: {len(ps)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
