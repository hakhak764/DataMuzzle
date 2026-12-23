"""The browser extension's detector must find exactly what the Python detector finds.

extension/detector/detector.js is compiled from gateway/*.py by extension-tools/py2js.py. These tests fail if the committed
file is stale, or if the two detectors disagree on any benchmark line, example, test literal or seeded fuzz text.
"""
import ast
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from demo.playground.examples import SCENARIOS  # noqa: E402
from gateway.pii import detect  # noqa: E402

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")
TAG = re.compile(r"\[([A-Z_]+):([^\]]*)\]")


def corpus() -> list[str]:
    texts = [s["text"] for s in SCENARIOS]
    for f in sorted((ROOT / "bench").iterdir()):
        if f.suffix in {".txt", ".tsv", ".json", ".py"}:
            lines = [TAG.sub(lambda m: m.group(2), ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
            texts += lines
            texts += ["\n".join(lines[i:i + 25]) for i in range(0, len(lines), 25)]   # context across lines
    for f in sorted((ROOT / "tests").glob("*.py")):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.strip():
                texts.append(n.value)
    return sorted({t for t in texts if len(t) <= 6000})


# Characters that behave differently in the two languages if the port is careless: marks, joiners, other digits, astral letters.
TRICKY = ["\u200b", "\u200f", "\u0640", "\u0301", "\u064b", "\u0670", "\ufe0f", "\u20e3", "\xa0", "\u2028", "\x1c", "İ", "ı", "ß",
          "ſ", "K", "ﬁ", "²", "Ⅷ", "٣", "۷", "०", "０", "Ａ", "ﷺ", "😀", "𝟗", "𝐀", "𐤀", "𑁦", "一", "ʼ", "’", "_", "O", "l", "\n", "\t",
          " ", ".", "-", "/", ",", "(", "[", "]", "+", "@", "%41", "ال", "بن", "و"]


def fuzz(texts: list[str], n: int, seed: int = 20261223) -> list[str]:
    rng, out = random.Random(seed), []
    pool = [t for t in texts if 4 < len(t) < 400]
    for _ in range(n):
        t = rng.choice(pool)
        for _ in range(rng.randint(1, 5)):
            i, op = rng.randrange(len(t) + 1), rng.random()
            if op < 0.45:
                t = t[:i] + rng.choice(TRICKY) + t[i:]
            elif op < 0.65:
                t = t[:i] + t[i + rng.randint(1, 4):]
            elif op < 0.8:
                other = rng.choice(pool)
                j = rng.randrange(len(other))
                t = t[:i] + other[j:j + rng.randint(3, 60)] + t[i:]
            elif op < 0.9:
                t = t[:i] + t[i:].swapcase()
            else:
                t = t[:i] + t[i:i + 12][::-1] + t[i + 12:]
        out.append(t)
    return out


def js(texts: list[str]) -> list:
    r = subprocess.run([NODE, str(ROOT / "extension-tools" / "detect_stdin.mjs")], input=json.dumps(texts).encode(),
                       capture_output=True, timeout=300)
    assert r.returncode == 0, r.stderr.decode()[-2000:]
    return json.loads(r.stdout)


def compare(texts: list[str]) -> list[str]:
    diffs = []
    for t, got in zip(texts, js(texts), strict=True):
        want = [[e.type, e.start, e.end] for e in detect(t)]
        if want != got:
            diffs.append(f"{t[:200]!r}\n   python {want}\n   js     {got}")
    return diffs


def test_generated_file_is_current():
    r = subprocess.run([sys.executable, str(ROOT / "extension-tools" / "py2js.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr + r.stdout


def test_same_result_on_every_benchmark_line_example_and_test_string():
    texts = corpus()
    assert len(texts) > 2500
    diffs = compare(texts)
    assert not diffs, f"{len(diffs)} of {len(texts)} differ:\n" + "\n".join(diffs[:10])


def test_same_result_on_fuzzed_text():
    texts = fuzz(corpus(), 6000)
    diffs = compare(texts)
    assert not diffs, f"{len(diffs)} of {len(texts)} differ:\n" + "\n".join(diffs[:10])
