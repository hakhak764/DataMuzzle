"""Tiny trainable name/place tagger (v0.8): averaged perceptron over cheap token features. Pure Python, no numpy, no model
server. Memory = the weight table (a few MB); latency = well under 10 ms for a normal prompt.

It learns *context* (words around a name, word shape, affixes) from public NER corpora, so it can flag names that are in
no list. Weights are NOT stored in git (training-data licences differ): train with bench/train_tagger.py and point
TAGGER_MODEL at the file. Without a model file the layer is simply off (rules behave as before).
Fail-safe: `margin` > 0 favours PER/LOC over O (we prefer a false alarm — the request stays local — to a leak)."""
import gzip
import json
import os
import re

TAGS = ["O", "PER", "LOC"]
_TOKEN = re.compile(r"[\w'’\-]+|[^\w\s]", re.UNICODE)
_AR = re.compile(r"[؀-ۿ]")


def tokenize(text):
    return [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(text)]


def _strip(w):
    """Arabic clitic-insensitive base: drop و/ف/ب/ل/ك + ال (only when enough letters remain)."""
    b = w
    if _AR.search(w):
        for p in ("وال", "فال", "بال", "لل", "كال", "ال"):
            if b.startswith(p) and len(b) - len(p) >= 2:
                b = b[len(p):]
                break
        else:
            if len(b) > 3 and b[0] in "وفبلك":
                b = b[1:]
    return b


def _shape(w):
    if w.isdigit():
        return "D"
    if w.isupper() and len(w) > 1:
        return "U"
    if w[:1].isupper():
        return "C"
    return "l" if w.isalpha() else "x"


def features(toks, i, prev_tag, prev2_tag):
    w = toks[i][0]
    lw = w.lower()
    b = _strip(lw)
    f = ["bias", "w=" + lw, "b=" + b, "sh=" + _shape(w), "pt=" + prev_tag, "pt2=" + prev_tag + "|" + prev2_tag,
         "pt|b=" + prev_tag + "|" + b]
    for k in (1, 2, 3, 4):
        if len(b) > k:
            f.append(f"p{k}=" + b[:k])
            f.append(f"s{k}=" + b[-k:])
    if lw.startswith("ال") or lw[1:3] == "ال":
        f.append("hasAL")
    if "-" in w:
        f.append("hyph")
    if i == 0:
        f.append("first")
    for off, name in ((-1, "p"), (-2, "pp"), (1, "n"), (2, "nn")):
        j = i + off
        if 0 <= j < len(toks):
            ow = toks[j][0].lower()
            f.append(f"{name}w=" + _strip(ow))
            f.append(f"{name}sh=" + _shape(toks[j][0]))
        else:
            f.append(f"{name}w=<edge>")
    if i > 0:
        f.append("pw|w=" + _strip(toks[i - 1][0].lower()) + "|" + b)
    return f


class Tagger:
    def __init__(self, weights=None, margin=0.0):
        self.w = weights or {}      # feature -> [score per tag]
        self.margin = margin

    def _score(self, feats):
        s = [0.0, 0.0, 0.0]
        w = self.w
        for ft in feats:
            v = w.get(ft)
            if v:
                s[0] += v[0]; s[1] += v[1]; s[2] += v[2]
        return s

    def predict_tags(self, toks):
        tags, p1, p2 = [], "O", "O"
        for i in range(len(toks)):
            s = self._score(features(toks, i, p1, p2))
            s[1] += self.margin; s[2] += self.margin
            t = TAGS[max(range(3), key=lambda k: s[k])]
            tags.append(t); p2, p1 = p1, t
        return tags

    def spans(self, text):
        """[(type, start, end)] — consecutive same-type tokens are merged (only across whitespace)."""
        toks = tokenize(text)
        tags = self.predict_tags(toks)
        out, i = [], 0
        while i < len(toks):
            if tags[i] == "O" or not re.search(r"\w", toks[i][0]):
                i += 1
                continue
            j = i
            while j + 1 < len(toks) and tags[j + 1] == tags[i] and re.fullmatch(r"\s+", text[toks[j][2]:toks[j + 1][1]] or "x"):
                j += 1
            out.append((tags[i], toks[i][1], toks[j][2]))
            i = j + 1
        return out

    @classmethod
    def load(cls, path, margin=0.0):
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            return cls(json.load(fh), margin)

    def save(self, path):
        with gzip.open(path, "wt", encoding="utf-8") as fh:
            json.dump(self.w, fh, ensure_ascii=False, separators=(",", ":"))


_CACHE = {}


def get_tagger():
    """Lazy singleton from TAGGER_MODEL (+ TAGGER_MARGIN). None when not configured; raises if configured but unreadable."""
    path = os.environ.get("TAGGER_MODEL", "")
    if not path:
        return None
    key = (path, os.environ.get("TAGGER_MARGIN", "0"))
    if key not in _CACHE:
        _CACHE.clear()
        _CACHE[key] = Tagger.load(path, float(key[1]))
    return _CACHE[key]
