# Contributing to Private AI Lab

Thanks for helping. This project protects personal data, so two rules come before everything else:

1. **Never put real personal data in an issue, a pull request, a test or a benchmark file.** Invent every name, number and
   address. For checksummed formats (IBAN, DNI, codice fiscale, Aadhaar), generate values that pass the checksum but belong to
   no one, or use the example values published by the format's registry.
2. **Report how often it fails, not only that it works.** Every detector change comes with before and after numbers.

## Ways to help

| contribution | where to start |
|---|---|
| A missed identifier or name | open a "Missed identifier" issue with an invented example |
| A false alarm | open a "False alarm" issue with the clean sentence |
| A new country pack (ID formats, phone formats) | see "Adding an identifier format" below |
| Labelled dialect data | open an issue first: we need consented, anonymised samples only, and we agree the licence before anything is shared |
| A way to sneak data past the detector | see [SECURITY.md](SECURITY.md): report it privately first |

## Setup

```bash
git clone https://github.com/hakhak764/private-ai-lab
cd private-ai-lab
pip install -r requirements-dev.txt
pytest -q
python demo/run_demo.py
```

Python 3.13. The gateway has no model or API key requirement for tests: upstream models are mocked.

## Adding an identifier format

1. **Write the test set first.** Add a file in `bench/` with one sentence per line, gold values tagged inline as
   `[TYPE:value]`, plus clean sentences that look similar. Lines starting with `#` are comments.
2. **Freeze it** before touching the rules:
   `sha256sum bench/your_set.txt > bench/FROZEN_your_set.sha256` and commit both on their own.
3. **Measure the baseline**: `python bench/run_bench.py bench/your_set.txt -v`.
4. **Add the rule.** Formats with a checksum go in the MIT rule packs (`gateway/rules/intl_ids.py`) with a validator; formats without one must require
   their label (for example "passport no." or "QID") so that order numbers and invoices are not flagged.
5. **Add unit tests** with valid and invalid values in `tests/`.
6. **Check nothing else moved**: run every set in `bench/` before and after, and `python bench/attack_replay.py`.
7. **Write it up** in `docs/NN-short-name.md`: what changed, a before/after table, and the limits.

If you wrote both the test set and the rule, say so: the numbers are optimistic and must be labelled that way.

## Pull requests

- One change per pull request, with the "before" and "after" in its description.
- `pytest -q` must pass; CI also runs the attack replay gate.
- Keep dependencies out of `requirements.txt` unless the gateway itself needs them at runtime.
- No numbers like "100%" or "98%" from a set you wrote yourself.

## Licence

The core gateway is licensed under the [GNU AGPL-3.0](LICENSE) and the rule packs in `gateway/rules/` under [MIT](gateway/rules/LICENSE).
By contributing, you agree that your contribution is licensed under the licence of the files you change.
