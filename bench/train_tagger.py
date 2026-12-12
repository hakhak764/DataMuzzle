"""Train gateway/tagger.py on public CoNLL-style corpora (not stored in git).
    python bench/train_tagger.py OUT.json.gz --ar TRAIN.txt [--fr enp_FR.bnf.bio --fr-skip 3000] [--epochs 5] [--min-count 2]
Arabic file: 'token TAG' per line, blank line between sentences (CLEANANERCorp). French: Europeana BIO ('.' ends a sentence);
the first --fr-skip sentences are held out (they are what bench/public_ner.py scores) and NOT trained on."""
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gateway.tagger import TAGS, Tagger, features  # noqa: E402
from public_ner import sentences  # noqa: E402

MAP = {"PERS": "PER", "PER": "PER", "LOC": "LOC"}


def load(path, sep, split_dot, skip=0, min_tokens=3):
    out = []
    for n, s in enumerate(sentences(path, sep, min_tokens, split_dot)):
        if n < skip:
            continue
        toks = [(w, 0, 0) for w, _ in s]
        tags = [MAP.get(t.split("-", 1)[-1].upper(), "O") if t != "O" else "O" for _, t in s]
        out.append((toks, tags))
    return out


def train(data, epochs, min_count, seed=1):
    cnt = Counter()
    for toks, tags in data:
        p1 = p2 = "O"
        for i in range(len(toks)):
            for f in features(toks, i, p1, p2):
                cnt[f] += 1
            p2, p1 = p1, tags[i]
    w, tot, ts, stamp = {}, {}, {}, {}
    step = 0
    rnd = random.Random(seed)

    def upd(f, k, d):
        if f not in w:
            w[f] = [0.0, 0.0, 0.0]; tot[f] = [0.0, 0.0, 0.0]; stamp[f] = [0, 0, 0]
        tot[f][k] += (step - stamp[f][k]) * w[f][k]
        stamp[f][k] = step
        w[f][k] += d

    for ep in range(epochs):
        rnd.shuffle(data)
        err = n = 0
        for toks, tags in data:
            p1 = p2 = "O"
            for i in range(len(toks)):
                step += 1
                fs = [f for f in features(toks, i, p1, p2) if cnt[f] >= min_count]
                s = [0.0] * 3
                for f in fs:
                    v = w.get(f)
                    if v:
                        s[0] += v[0]; s[1] += v[1]; s[2] += v[2]
                guess = max(range(3), key=lambda k: s[k])
                gold = TAGS.index(tags[i])
                n += 1
                if guess != gold:
                    err += 1
                    for f in fs:
                        upd(f, gold, 1.0); upd(f, guess, -1.0)
                p2, p1 = p1, TAGS[guess]
        print(f"epoch {ep + 1}: token error {err / n:.3%} ({len(w)} features)", flush=True)
    avg = {}
    for f, v in w.items():
        a = []
        for k in range(3):
            t = tot[f][k] + (step - stamp[f][k]) * v[k]
            a.append(round(t / step, 3))
        if any(abs(x) >= 0.002 for x in a):
            avg[f] = a
    return Tagger(avg)


if __name__ == "__main__":
    a = sys.argv[1:]
    out = a[0]
    data = []
    if "--ar" in a:
        data += load(a[a.index("--ar") + 1], " ", False)
    if "--extra" in a:   # additional CoNLL file(s), e.g. synthetic Tunisian chat (bench/synth_tn.py)
        data += load(a[a.index("--extra") + 1], " ", False, 0, 2)
    if "--fr" in a:
        data += load(a[a.index("--fr") + 1], " ", True, int(a[a.index("--fr-skip") + 1]) if "--fr-skip" in a else 0)
    print("training sentences:", len(data))
    t = train(data, int(a[a.index("--epochs") + 1]) if "--epochs" in a else 5, int(a[a.index("--min-count") + 1]) if "--min-count" in a else 2)
    t.save(out)
    print("saved", out, Path(out).stat().st_size // 1024, "KB,", len(t.w), "features")
