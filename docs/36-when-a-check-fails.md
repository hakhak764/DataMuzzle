# 36. When a check fails, nothing leaves

A review of the whole project on 1 January 2027, from the outside first: what does a stranger get, and what happens when something goes wrong? The rules were looked at many times
before. This time it was the wiring around them. All data is invented.

## What was found

| where | what went wrong | now |
|---|---|---|
| Claude Code plugin | A long output cut in the middle of an emoji made the hook crash, and Claude Code shows the real output when a hook crashes | every answer is written in ASCII; whatever breaks, the output is withheld |
| | A check that takes too long ends the same way, and a run of `sk-sk-sk-` made one rule slow | the rule takes linear time; after 90 seconds the output is withheld |
| | The "withheld" notice overwrote a field that says what kind of answer it is, for a search; Claude Code ignores an answer of another kind and shows the real one | such fields stay; for a tool whose answer was never tried, Claude is stopped too |
| | `@clients.csv` in a prompt attaches the file, and no hook sees it | the file is looked into first and the prompt is stopped |
| | The output of a shell command that fails was not masked, and no hook can change it | the command ends as one that prints `Exit code 1`, and its output is masked like any other |
| | `tail`, `grep` and a file read from the middle show rows without the titles that say what is private | the titles are taken from the file |
| | PDF files went to the model whole | you are asked first |
| | `mysql://root:soleil@…`, `npm_…`, `hf_…`, `whsec_…` and an address as the name of a field stayed | hidden |
| Gateway, and the plugin | Letters in codes: `\u0645` (Python writes Arabic that way), `&eacute;`, `=C3=A9`, `%40` | read as letters first ([`gateway/coded.py`](../gateway/coded.py)) |
| Gateway with `PII_LLM=1` | The local model answered `{}`, something else, or what a pasted text told it to, and that counted as "no names" | two names of our own are added to each question, before and after the text. If the model does not give both back, or names somebody who is not in the text, the text stays on the private model |
| Gateway, client terms | After a letter such as `ß` or `İ` the wrong characters were hidden | hidden where they stand |
| Audit log | A last line that was cut (disk full) made every later request fail | it is put in a file of its own, and the next entry notes its size and hash |

## Measured

- **Live:** `python bench/live_claude_code.py`, real Claude Code 2.1.358 and a stand-in for the AI company: 3 of 10 cases without a real value before, 10 of 10 now.
- **The local model's answers:** of ten that are no answer, a name that the rules do not know left with six of the first eight; now with none.
- **Nothing else moved:** coding-agent set 52 of 52 and 0 of 8 clean lines, attack replay 1 of 59, secrets 0 of 30, all as before.
- **A second reader** (an AI that had not written the change) broke the first version in 20 ways: a filter for failing commands that could hang, `@clients.csv،` with an
  Arabic comma, `GROSSMANN` for the term `Großmann`. The filter was replaced by one line of shell, the others were fixed, and its scripts were run again: 6,000
  generated texts and 3,000 tables with nothing uncovered that was hidden before. Nobody has read the repairs themselves.
- `tests/test_fail_closed.py` holds a test for each line of the table.

## What stays open

- **How often a small local model forgets the added names** was not measured: each time, a request stays on the private model that could have gone out. Safe, and slower. `bench/ci_model_bench.sh` can tell.
- **Disguises typed on purpose** pass: digits with a sign between each (`9*8*4*5`), base32, text coded twice, words backwards. Somebody who wants to send a number out can.
- The other limits are in [CODING_AGENTS.md](CODING_AGENTS.md#limits).
