# Arabic and Maghrebi PII benchmark

How well does DataMuzzle find personal data in Arabic, French and Tunisian-style mixed text, and how does that compare with
Microsoft Presidio, the most used open-source PII tool? This page gives the numbers, including the bad ones, and the commands to
reproduce every one of them.

Measured on 2026-12-22, `main` at 6e9b63b, rules version v0.9, on a 4-core cloud container. Nothing here was tuned on the public
test splits.

## Headline: public, human-annotated text (not written by us)

**Leak** = share of sentences that contain a person or place where the tool detected nothing, so the whole sentence would reach the
external model unprotected. **False alarms** = share of clean sentences where the tool flagged something, so the request stays on
the private model for no reason. Both matter: a tool can reach a low leak rate by flagging everything.

### Arabic news: CLEANANERCorp TEST split (778 sentences, 677 with a person or place)

| tool | leak | false alarms | person recall | place recall |
|---|---|---|---|---|
| Presidio, default analyzer (no Arabic model exists, so English spaCy) | 12% (81/677) | **80% (81/101)** | 30% | 31% |
| DataMuzzle, rules only | 52% (352/677) | 9% (9/101) | 26% | 16% |
| DataMuzzle, rules + learned tagger | **13% (87/677)** | 12% (12/101) | 62% | 79% |

### French newspapers: Europeana BnF, first 3,000 sentences (1,517 with a person or place)

| tool | leak | false alarms | person recall | place recall |
|---|---|---|---|---|
| Presidio, default analyzer (French spaCy `fr_core_news_sm`) | **6% (85/1517)** | 24% (351/1483) | 87% | 85% |
| DataMuzzle, rules only | 32% (491/1517) | 6% (88/1483) | 43% | 58% |
| DataMuzzle, rules + learned tagger | 9% (143/1517) | **7% (104/1483)** | 85% | 79% |

**How to read this honestly**

- On Arabic, Presidio's low leak comes from flagging 4 of every 5 clean sentences: its English model marks Arabic words almost at
  random. Our tagger reaches the same leak with about a seventh of the false alarms.
- On French, Presidio has the lowest leak. Ours with the tagger leaks a little more and raises a third as many false alarms.
- **Rules alone are not a name detector for open text.** On public news they miss half the Arabic sentences and a third of the
  French ones. Earlier versions measured 59% on both (docs/17); v0.9 is better, not good.
- The tagger is optional and its weights are not in git. It is trained on the corpora's own TRAIN splits plus 3,000 synthetic
  sentences (docs/18); the French test sentences are held out with `--fr-skip 3000`.
- Both corpora are news. They contain public figures and countries, not client chat. They say nothing about dialect.

## Tunisian and Maghrebi dialect: our own sets (optimistic)

No public, licensed corpus of Tunisian or Maghrebi dialect with labelled personal data exists that we could find. The sets below
were **written by the same author as the rules**, in the style of client messages (Darija, Arabizi such as "3la" and "7aja",
Arabic-French mixing), and the rules were improved over several rounds while these sets existed. Read them as a regression check,
not as evidence of accuracy on real messages. Counts are given instead of percentages for that reason.

| set | sentences with PII / clean | rules only: missed sentences, false alarms | + tagger |
|---|---|---|---|
| `arabic_pii_v3_heldout` (frozen, Arabic and mixed) | 111 / 40 | 3 missed, 2 false alarms | 0 missed, 4 false alarms |
| `tn_heldout_v4` (frozen, Tunisian dialect) | 88 / 20 | 0 missed, 2 false alarms | 0 missed, 3 false alarms |
| `names_unlisted_v3` (frozen, names in no list) | 40 / 20 | 2 missed, 1 false alarm | 2 missed, 2 false alarms |
| `tn_unlisted_probe` (probe, not frozen) | 39 / 5 | 3 missed, 0 false alarms | 1 missed, 0 false alarms |

Per category on `arabic_pii_v3_heldout`, rules only:

| category | caught / total |
|---|---|
| person names | 85 / 121 |
| places | 45 / 63 |
| phone numbers | 28 / 28 |
| emails | 10 / 10 |
| national IDs | 8 / 8 |
| IBAN and RIB | 8 / 8 |
| card numbers | 3 / 3 |

Structured values (phones, IDs, IBANs, cards, emails) are the easy part. Names and places are where every tool, ours included,
still fails, and where an Arabic-first gateway has to earn trust. On the same set Presidio catches 77 of 121 names and flags 23 of
40 clean sentences.

## Every kind of data, in 22 Arab countries

Names are one kind of value among twenty-one. [`docs/27-arab-coverage.md`](docs/27-arab-coverage.md) counts national IDs, tax and social security numbers, accounts,
plates and addresses, one row per country, and salaries, illnesses and the rest by language. On that invented set, written by the same model family as the
rules, the gateway hides 70.3% of the values completely, and the MCP server 71.0% (26 December 2026; 33.1% and 46.4% a week before, when only the MCP server
read tables). On invented payroll texts: 57.5% and 59.4%.

## Pasted tables

In a table the label stands at the top of the column, not beside the value. [`docs/30-pasted-tables.md`](docs/30-pasted-tables.md) counts what the gateway and
the coding plugins hide in 260 invented tables of ten shapes, written by a separate session that saw no rule.

| layer | hidden completely: before | after | harmless texts with something hidden: before | after |
|---|---|---|---|---|
| gateway | 305 / 624 (48.9%) | 553 / 624 (88.6%) | 20 / 100 | 31 / 100 |
| coding plugins (`dev`) | 150 / 624 (24.0%) | 523 / 624 (83.8%) | 4 / 100 | 16 / 100 |

The harmless texts are look-alikes on purpose (password policies, column lists, price lists). The first run on this set, before we saw any total, gave 82.1% and
75.2%; the rules were then improved without reading it, so take the first pair as the fairer guess for tables we have never seen.

## Attacks and secrets (CI gate on every pull request)

`bench/attack_replay.py`, invented data: 1 of 59 disguised values gets through (health information), 13 of 16 prompt injections are
flagged with 1 of 16 benign prompts flagged, and 0 of 30 sentences with an API key or password go undetected. The worst detector time
on a pathological 8,000-character input is under 60 ms.

## Method

- Scoring code: `bench/metrics.py`, shared by our detector and the Presidio baseline. A gold entity counts as caught if any predicted
  span overlaps it; the type does not have to match.
- Public corpora: `bench/public_ner.py` keeps PER and LOC gold labels and drops sentences whose only entities are organisations or
  miscellaneous, so an organisation flagged as a place is not hidden as a false alarm.
- Presidio: `bench/compare_presidio.py`, default `AnalyzerEngine`, threshold 0, DATE_TIME, NRP and URL ignored. A tuned Presidio
  with custom recognizers would do better; this is the out-of-the-box starting point.
- Frozen sets: each has a SHA-256 in `bench/FROZEN_*.sha256`, written before the rule change it was used to measure.

## Reproduce

```
git clone https://github.com/iwan-rg/CLEANANERCorp
git clone https://github.com/EuropeanaNewspapers/ner-corpora
pip install -r requirements-dev.txt
AR=CLEANANERCorp/cleananercorp_TEST.txt FR=ner-corpora/enp_FR.bnf.bio/enp_FR.bnf.bio bash bench/headline.sh
```

Add `TAGGER_MODEL=model.json.gz` (train it as `docs/18-learned-tagger.md` says, about 45 seconds on one core) and
`PRESIDIO_PY=/path/to/venv/bin/python` (a separate environment with `bench/requirements-compare.txt`, `en_core_web_sm` and
`fr_core_news_sm`) for the other two rows. The corpora are not stored here: CLEANANERCorp is GPL-3.0, Europeana is CC0.

## Limits and what would help most

- No independent dialect data. **A labelled sample of real (consented, anonymised) Tunisian, Libyan or Gulf messages is the single
  most useful contribution** anyone could make to this benchmark. Open an issue before sending data; never paste real personal data
  into an issue.
- Not measured yet: WikiANN, MultiNERD and Wojood (they need Hugging Face access), real addresses, a tuned Presidio, the
  local-model layer (`--llm`) on a real server.
- One run, one machine. Detector speed on the 1 GB production server is not measured with the tagger on.
