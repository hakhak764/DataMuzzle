# 23 — Trial: the rules filter in Rust (measured, not adopted)

**Question.** Would rewriting the personal-data filter (`gateway/pii.py` with `names.py`, `secrets.py`,
`normalize.py`, rules only) in Rust make the gateway faster, and would it stay exactly as accurate?

**Answer: same accuracy, but no useful speed gain. Recommendation: keep the Python filter; do not merge Rust into the gateway.**

## What was built

`rust/redact/` — a faithful port of the rules-only `detect()` (normalisation, secrets, number patterns with their
checksums, base64/hex/%-encoded blobs, names and places). Not ported, because they are optional layers: client term
lists, the learned tagger, the local-LLM layer, Presidio.

To keep the two from drifting, the Rust code holds **no copy** of any pattern or word list: `rust/export_rules.py`
exports them (and Python's own Unicode tables) from the Python modules into `rust/redact/rules.json`, and Rust compiles
the same pattern strings. Only the control logic (about 250 lines of `names.py`) is hand-ported.

## Results (full tables in `rust/RESULTS.md`, regenerate with `python rust/compare.py`)

**Same output.** 4,653 of 4,659 texts give exactly the same entities (type, start, end): every benchmark set, the
secrets set, all 971 string literals of `tests/` and 2,994 of 3,000 seeded fuzz mutations. The 6 differences are all
in the fuzz set and all come from Unicode edge cases (a combining accent U+0301 typed after a letter, the Turkish
dotted İ, tatweel inside a word): Rust's regex engine counts accent marks as word letters, Python's does not. In 3 of
the 6, Rust finds **less** (for privacy that is the bad direction), in 3 it finds more or a longer span.

**Same benchmark numbers.** Leak rate, false alarms, entities caught and extra spans are identical on all 9 labelled
sets (e.g. Tunisian held-out v4: 0/88 PII lines leaked and 2/20 clean lines flagged, for both).

**Speed (cloud container, 4 cores, both warm):**

| messages | Python | Rust | Rust / Python |
|---|---:|---:|---:|
| 562 short benchmark sentences (≈48 characters) | 4,110 to 4,519 per second, median 217–231 µs | 5,054 to 5,519 per second, median 178–189 µs | 1.1x to 1.3x |
| 3 long messages (≈10,000 characters) | median 33–35 ms | median 35–36 ms | 0.9x to 1.0x |

(ranges = two runs of `rust/compare.py`, 3 and 5 rounds.)

## Why there is no real gain

1. Python's `re` engine is already written in C. The patterns rely on look-behind and look-ahead, which Rust's fast
   `regex` crate does not support, so the port needs `fancy-regex`, which is also a backtracking engine.
2. The filter is not where the time goes. It takes about 0.2 ms per message; the local model takes seconds per
   sentence on the server (doc 18, PR #30). Even a 10x faster filter would save under 0.2 ms per request.
3. Hand-tuning the Rust version (rewriting the look-arounds by hand) could make it faster, but for the reason above
   the user would not notice, so it was not done.

## How it would plug in, and what it would cost

* Two ways: a Python extension built with PyO3/maturin (`import redact_rs`, same process, no network hop), or a
  separate binary/sidecar called over a pipe or HTTP. The extension is the sensible one; the sidecar adds a hop that
  costs more than the filter itself.
* Cost of keeping both: every change to `names.py` logic must be made twice, and a parity check (`rust/compare.py`,
  run in CI by `.github/workflows/rust-parity.yml`) must stay green. Patterns and word lists are exported, so they
  cannot drift, but `rules.json` must be regenerated after each rule change (`python rust/export_rules.py`; the CI job
  fails if it is stale). Deploy gets a compile step and a Rust toolchain on the build machine.
* Unicode tables: Python 3.13 uses Unicode 15.1; the Rust NFKC crate may be newer. Characters added after 15.1 could
  be normalised differently.

## Side finding: a pattern in `names.py` that never matches

Three rules (kinship cue `_KIN_AR`, client cue `_REL_AR_EXTRA`, "call X" `_CALL_AR`) build their
"word + ال-surname" branch as `"ال" + AR_WORD[1:-1] + "+"`. Because `AR_WORD[1:-1]` drops the opening `[` of the
character class, the result is a literal string, not a class, and that branch can never match. Example, rules only:

* `خويا فرحات القلعي جا اليوم` → nothing detected (the kinship rule was written for exactly this);
* `كلم فرحات القلعي` → only `فرحات` is masked, the family name stays visible.

The Rust port reproduces the bug on purpose (parity). The fix is one line per rule (`"ال" + AR_WORD[1:]`, i.e. keep
the `[`), but it changes detection, so it belongs in its own PR measured on the held-out sets.
