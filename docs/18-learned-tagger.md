# Learned name/place tagger (v0.8) — what it is, what it gained, what it cost

**Idea.** Rules and lists only find names someone thought of. A tiny model learns the *context* around names (words before/after, word shape, prefixes/suffixes, Arabic clitics) so it also flags names that are in no list. It is an averaged perceptron in pure Python (`gateway/tagger.py`): no numpy, no model server, no GPU.

**Off by default.** Set `TAGGER_MODEL=/path/model.json.gz` to enable (`TAGGER_MARGIN`, default 0, favours PER/LOC over O when > 0 — it changed almost nothing in tests). Configured but unreadable → `UNVERIFIED` → fail-closed (request stays local). Weights are **not in git** (training-data licences differ: CLEANANERCorp GPL-3.0 / ANERcorp terms; Europeana CC0). Train them yourself:
```
python bench/synth_tn.py 3000 1 > synth.txt
python bench/train_tagger.py model.json.gz --ar cleananercorp_TRAIN.txt --fr enp_FR.bnf.bio --fr-skip 3000 --extra synth.txt --epochs 5
```
`--fr-skip 3000` keeps the first 3000 French sentences (the `docs/17` test set) out of training; the Arabic TRAIN/TEST files are the corpus's own split. ~30 s on one core. Public entities (brands, countries, big cities, months, common nouns) are ignored by the tagger (`names.TAGGER_IGNORE`) so "Tunisie Telecom", "Python" or "la France" are not flagged.

## Results (before = rules v0.7 alone; "public" = trained on public corpora only; "public+synth" = plus 3000 synthetic Tunisian-style chat sentences)
| Test set | Rules | + tagger (public) | + tagger (public+synth) |
|---|---|---|---|
| **CLEANANERCorp TEST** (Arabic news, independent) — leak · PER recall · FA | 59% · 22% · 8/101 | 16% · 59% · 9/101 | **15% · 60%** · 11/101 |
| **Europeana FR** (held out, independent) — leak · PER · FA | 59% · 36% · 49/1483 | 11% · 84% · 78/1483 | **13% · 85%** · 73/1483 |
| names_unlisted_v2 (frozen, author) — leak · PER · FA | 9% · 72% · 1/14 | 9% · 74% · 6/14* | **4% · 92% · 1/14** |
| tn_unlisted_probe (author) | 13% · 71% · 0/5 | 13% · 71% · 0/5 | 3% · 94% · 0/5 |
| arabic_pii_v3_heldout | 5% · 61% · 2/40 | 4% · 73% · 5/40* | 1% · 79% · 4/40 |
| arabic_pii_v2_heldout / tn_heldout_v4 | 4% / 0% | 0% / 0% | 0% / 0% (FA 1/12, 3/20) |
| pt_br_pii_v1 (30+10) | 7% | 3% | 0% (FA 1/10) |
\* before adding the public-entity ignore list; the "public+synth" column includes it. Margin sweep −0.3…+0.6: no meaningful change.

**Cost** (this sandbox, 1 core; not measured on the 1 GB droplet): model file ~0.5 MB gz; **+24 MB RSS** (25 → 49 MB); first call 65 ms (load), then **median 0.86 ms vs 0.51 ms** per request.

## Honest reading
- On **independent public text** the tagger cuts leakage from ~59% to ~11–15% of sentences with a person/place. These are real held-out splits of public corpora, but the same *domain* as the training data (news); they say nothing about Tunisian dialect chat.
- On **our own chat-style sets** the public data alone barely helps (leak unchanged); the gain (leak 9% → 4% on the frozen set, PER 72% → 92%) comes from synthetic training sentences that **I wrote in the same style as those test sets**, with half the names being random pseudo-names. Treat those numbers as optimistic; the style transfer to a real client's messages is unmeasured.
- Price: more false alarms on text with many capitalised places (French newspapers: 3.3% → ~5% of clean lines); false alarm = request stays local, not a leak. "Paris/Dubai/France" are ignored on purpose, so public-place gold labels in news count as misses.
- Not done / not measured: the local LLM as a second-pass verifier of uncertain spans (needs a model host; blocked here), a bigger transformer NER (WikiANN/Wojood/CAMeL need HuggingFace; too big for 1 GB anyway), a real Tunisian-dialect annotated set (none found public), a Tunisian client sample. The perceptron is the cheap middle step; for the dialect gap the next lever is a small annotated sample from a pilot client (with consent) used for training.
