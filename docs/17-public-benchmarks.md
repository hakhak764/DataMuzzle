# Independent benchmark on public NER corpora (not written by us)

Why: our own sets are author-written, so the numbers flatter us. `bench/public_ner.py` scores the same rules (`detect()`, rules only, no LLM, no Presidio) on published, human-annotated corpora with the same metrics as `bench/run_bench.py`. **The data is not stored in this repo** (licences differ): download it yourself.

## Sources and licences
| Corpus | Language / domain | Source | Licence | What we used |
|---|---|---|---|---|
| CLEANANERCorp (corrected ANERcorp), TEST split | Modern Standard Arabic, news (public figures, places) | github.com/iwan-rg/CLEANANERCorp | GPL-3.0 (repo LICENSE); the underlying ANERcorp has its own terms — check before redistributing | PERS→PER, LOC→LOC; ORG/MISC-only sentences dropped |
| Europeana Newspapers NER, French (BnF) | French, OCR of 1906 newspapers (L'Ouest-Éclair) | github.com/EuropeanaNewspapers/ner-corpora (`enp_FR.bnf.bio`) | CC0 | first 3000 sentences ≥6 tokens (split on "."), PER/LOC |

Run: `python bench/public_ner.py <file>` (Arabic) · `python bench/public_ner.py <file> --split-dot --min-tokens 6 --max 3000` (Europeana). They contain published public figures and place names only; nothing private was added to the repo.

## Results (rules only; before = v0.6, after = v0.7 = main)
| Corpus | PER recall | LOC recall | ALL | Leak (PII sentences with nothing detected) | False alarms on clean lines |
|---|---|---|---|---|---|
| CLEANANERCorp TEST (779 sentences: 677 with PER/LOC) | 22% → 22% | 14% → 15% | 19% → 19% | 60% → **59%** | 7/102 → 8/102 |
| Europeana FR (3000 sentences: 1517 with PER/LOC) | 22% → 36% | 11% → 17% | 17% → 27% | 71% → **59%** | 33/1483 → 49/1483 |

## Honest reading
- **On public news text, rules alone miss about 6 in 10 sentences that contain a person or place.** That is far worse than our author-written sets (leak 9% on the frozen unlisted-name set), which confirms those sets are optimistic and the rules must not be sold as a name detector for open text.
- Domain mismatch matters: these corpora are news (public figures, countries, regions, historical OCR with noise like "Meurtheet-Moselle"). The gateway targets Tunisian client prompts; many LOC golds here are countries/regions (France, Nord, Est) that our rules deliberately skip. Dialect/Arabizi/chat text is **not covered** by either corpus: no public, licensed Tunisian-dialect NER set with person names was found reachable from this sandbox (HuggingFace is blocked). Not measured: WikiANN, MultiNERD, Wojood (need HuggingFace).
- v0.7 helps on French (leak 71% → 59%) but adds false alarms (clean lines 2.2% → 3.3%). It does not help MSA news because those names have no cue words.
- The real protection for names is still the local-model layer (unmeasured on the server) and client term lists (`TERMS_DIR`); Presidio's English model has no Arabic.
