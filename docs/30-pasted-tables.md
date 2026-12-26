# Pasted tables, in the gateway and the coding plugins

`login;password` on one line and `ada;sunflower` below: the word that gives the password away stands at the top of the column, not beside it. Until 26 December
2026 only the MCP server and the browser extension read titles. The gateway, the Claude Code plugin and the OpenCode plugin did not, and most passwords in pasted
tables reached the model. Now all of them share one reader, `gateway/rules/tables.py`.

All texts and values on this page and in the tests are invented.

## What is read

| shape | example |
|---|---|
| separators | CSV, `;`, tab, `|`, " / ", " - " |
| Markdown, and tables drawn by `psql`, `mysql`, `sqlite3` | `+-----+`, `│`, a line of dashes under the titles |
| columns lined up with two spaces or more | `kubectl get`, pandas, PowerShell, `sqlcmd` |
| forms: title and value on one line | `Password | sunflower` |
| lists: one title, one value per line | `Passwords:` over a list |
| JSON and Python | records, rows, column by column, one list per line, a table inside a string |
| SQL | `INSERT` (with the columns of a `CREATE TABLE` above), `REPLACE`, `COPY ... FROM stdin` |
| HTML tables | `<td>`, `<th>` |
| behind the marks of others | `git diff`, quoted mail (`> `), log lines, titles in a comment (`# login;password`) |

Titles are known in French, Arabic and English, for passwords, keys and codes, persons, phones, e-mails, birth dates, addresses, ID cards, passports, tax, social
security, company, employee and account numbers.

## Before and after

[`bench/tables/`](../bench/tables/) holds 420 texts: 260 tables with 1,001 values, and 160 harmless ones made to look alike (password policies, lists of columns,
price lists). A separate Claude session that saw no rule wrote them, and they were frozen before they were measured (`bench/FROZEN_tables_v1.sha256`). We read the
first part (`dev.jsonl`) while we worked; the second (`test.jsonl`, 624 values, 100 harmless texts) was only counted, never read.

| layer, test part | hidden completely: before | first run of the new reader | now | harmless texts with something hidden: before | first run | now | harmless letters and digits hidden: before | now |
|---|---|---|---|---|---|---|---|---|
| gateway | 48.9% | 82.1% | **88.6%** | 20/100 | 42/100 | 31/100 | 3.4% | 6.0% |
| coding plugins (`dev`) | 24.0% | 75.2% | **83.8%** | 4/100 | 27/100 | 16/100 | 1.0% | 3.5% |

**The price is more masking of harmless cells.** In the gateway a masked cell costs a little understanding. In code it costs more, so the plugins ask for more
proof: on 6,000 source and documentation files of a Linux machine, the reading of tables hides something in 5 of them (23 cells).

Two other frozen sets, gateway: 61.3% to 70.3% on the 22 Arab countries ([docs/27](27-arab-coverage.md)) and 50.6% to 57.5% on payroll texts
([docs/28](28-office-numbers.md)), with the same number of false alarms.

`python bench/run_coverage.py bench/tables/test.jsonl --layer gateway` (or `plugin`) prints these numbers.

## What still gets through

- **A table without titles**, or with titles we don't know. A column called only "Code" or "الرمز" stays, because it is usually a product code.
- **In the `dev` profile of the plugins:** a list of plain words under "password" without ":", and a single `password: sunflower`. In code such a word is nearly
  always a type or a variable. `DATAMUZZLE_PROFILE=full` hides both.
- **Names** in a column called only by a role ("Manager", "Kept by"), when the name is in no list.
- **Shapes we don't read:** LaTeX, MediaWiki, reStructuredText `list-table`, ClickHouse's "Pretty" output, `user:password` on every line, `->` between two cells,
  columns with a single space between them.
- **Values inside links**, such as `?phone=%2B216...`.
- **A sentence without ":"**, "the password is bureau_41": this is not a table, and the detector alone decides.
- **The browser extension** knows the new titles, but not yet the SQL, `git diff`, JSON-row and Python shapes.

A table so large or so odd that it cannot be read in a bounded time is never called clean: the gateway keeps the text on the private model, and the plugins hold
the output back.

## Limits of these numbers

The texts are invented, and the author is a model of the same family as the one that wrote the rules. The second part was counted seven times while the rules changed,
so the last column is a little flattering; the first run is the fairer guess for tables nobody here has seen. Expect less on real files.
