#!/usr/bin/env bash
# Reproduce every number in BENCHMARK.md. Public corpora are NOT in this repo (licences differ): download them first.
#   AR=path/to/cleananercorp_TEST.txt        (github.com/iwan-rg/CLEANANERCorp, GPL-3.0)
#   FR=path/to/enp_FR.bnf.bio                (github.com/EuropeanaNewspapers/ner-corpora, CC0)
#   TAGGER_MODEL=path/to/model.json.gz       optional; train it as docs/18 says
#   PRESIDIO_PY=path/to/python               optional; a separate venv with bench/requirements-compare.txt + spaCy models
# Usage: AR=... FR=... bash bench/headline.sh
set -u
cd "$(dirname "$0")/.."
OWN="bench/arabic_pii_v3_heldout.txt bench/tn_heldout_v4.txt bench/names_unlisted_v3.txt bench/tn_unlisted_probe.txt"
TMP=$(mktemp -d)
python - "$AR" "$FR" "$TMP" <<'PY'
import sys; sys.path[:0] = ["bench", "."]
from public_ner import sentences, to_line
def conv(path, out, split_dot, mt, mx):
    lines = []
    for s in sentences(path, " ", mt, split_dot):
        line, other = to_line(s, False)
        if "[" not in line and other:
            continue
        lines.append(line)
        if len(lines) >= mx:
            break
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
conv(sys.argv[1], sys.argv[3] + "/ar.txt", False, 5, 10**9)
conv(sys.argv[2], sys.argv[3] + "/fr.txt", True, 6, 3000)
PY
summ() { grep -E "^(PER|LOC|ALL) |LEAK|False alarms"; }
for mode in rules tagger; do
  if [ "$mode" = tagger ]; then [ -n "${TAGGER_MODEL:-}" ] || continue; export TAGGER_MODEL; else saved=${TAGGER_MODEL:-}; unset TAGGER_MODEL; fi
  echo "### Private AI Lab, $mode"
  for f in "$TMP/ar.txt" "$TMP/fr.txt" $OWN; do echo "-- $(basename "$f")"; python bench/run_bench.py "$f" | summ; done
  [ "$mode" = rules ] && [ -n "$saved" ] && TAGGER_MODEL=$saved
done
if [ -n "${PRESIDIO_PY:-}" ]; then
  echo "### Presidio default analyzer"
  for f in "$TMP/ar.txt" $OWN; do echo "-- $(basename "$f") (en)"; "$PRESIDIO_PY" bench/compare_presidio.py "$f" | summ; done
  echo "-- fr.txt (fr)"; "$PRESIDIO_PY" bench/compare_presidio.py "$TMP/fr.txt" --lang fr --model fr_core_news_sm | summ
fi
rm -rf "$TMP"
