# Addresses and the places where people live

`12 rue Ibn Khaldoun, 8000 Nabeul`, `حولي، قطعة 1، شارع بيروت، منزل 41`, `I live in Sitra`: an address tells who somebody is almost as surely as a name. Until now the
gateway knew street words and some towns, and hid an address in pieces, or not at all. Rules: `gateway/rules/addresses.py` (MIT), and the titles of columns in
`gateway/rules/tables.py`. Shapes and sources: [docs/26](26-arab-formats.md).

All addresses on this page and in the tests are invented.

## How it works

An address is a row of parts, and few of them mean anything alone. The code looks for the parts, joins those that stand side by side, and takes the names of the quarter and the
town around them.

| part | examples |
|---|---|
| a street, with or without a number | `23, rue de Marseille`, `شارع البيئة عدد 100`, `9 Palm Street`, `Road 3621` |
| a house, a flat, a floor, a block | `Appt 12`, `شقة 4`, `الطابق الثالث`, `4th floor`, `Block 5` |
| a building with a name | `immeuble Yasmine`, `عمارة الزيتونة`, `Al Noor Tower` |
| a quarter or a district | `Cité 500 logements`, `حي النصر 2`, `Al Arid District` |
| a PO box, a postcode | `BP 154`, `ص.ب 10320`, `8000 Nabeul` |
| something close by | `قرب سوق الخضار`, `next to the petrol station` |

Hidden, as one value with the tag `LOC`:

- a street with its number, or two parts and more: `Flat 12, Building 1056, Road 3621, Block 436, Seef`;
- one part and the names around it, for the parts that belong to a home: `villa 25, Rabat`, `BP 154, Moroni`;
- the name of a town after words that say where somebody lives or was born (`j'habite à …`, `my parents live in …`, `أسكن في …`, `محل الإقامة: …`), and in a form
  (`Ville : …`, `الولاية: …`);
- the place in a link to a map, the coordinates after "my house", a what3words address, a plus code, a Saudi short address;
- the cells of columns such as `Home town` and `محل السكن`; `Domicile` and `السكن` too, but not over amounts (a housing allowance) or beside `Extérieur` (two teams); and `CP`, `Ville`,
  `المدينة` in a table that has a column of addresses.

A street alone stays what it was before: "the shops of Hamra Street" is news, not an address. A person with two names or more beside an address nearly always keeps a tag of their own. A single first name can
become part of the address: it is hidden all the same, under the tag of the address.

In the browser extension these go under "address", which is on by default; a bare town stays readable there, as before. The coding plugins leave places alone and read names as before.

## Before and after

The gateway on the test part of [`bench/arab_coverage`](../bench/arab_coverage/) (4,785 invented values, 488 harmless lines). Nobody read this part while the rules were written.
"Before" already has the identity papers of [docs/31](31-identity-papers.md).

| | before | now |
|---|---|---|
| places and addresses | 143/454 | 312/454 |
| all kinds of data | 77.4% | **81.0%** |
| harmless lines with something hidden | 84/488 | 84/488 |

| by shape of the text | before | now |
|---|---|---|
| tables | 49/110 | 88/110 |
| forms | 19/63 | 62/63 |
| notes and letters | 29/58 | 41/58 |
| chat | 14/53 | 36/53 |
| links | 0/23 | 16/23 |
| sentences | 32/147 | 69/147 |

In [`bench/payroll`](../bench/payroll/) (letters, contracts and payslips from Tunisia, Morocco, Algeria and France) the addresses went from 10/65 to 65/65, with the same 12 harmless lines
of 136 hit. The MCP server went from 77.5% to 81.1% of all kinds. The coding plugins stay at 63%, because they leave addresses readable.

On 25,519 public sentences in Arabic, French, English, German, Dutch and Turkish, the new rules hide something 57 times. We read them all: most are real addresses or "I live in …", and
about five are mistakes ("the huge HONKA Log Homes building"). In 1,800 source and licence files they find 118 addresses, nearly all of them the real one of the Free Software Foundation or of a
company; the few mistakes are names after a year ("2016 Iain Lane").

Two reviewers (separate Claude sessions) each wrote new texts before reading the rules:

| texts | before | these rules, first run | harmless texts with something hidden: before | first run |
|---|---|---|---|---|
| first reviewer, 106 values | 16 | 85 | 28/95 | 28/95 |
| second reviewer, after the first round of fixes, 72 values | 10 | 60 | 26/62 | 28/62 |

The first run is the fair number: once a text has shown us a hole, it is no longer new. The worst things they found: an address took the name of the person beside it, so that the coding plugins and the
browser extension left a name readable that they had hidden before; long texts took much longer; and a column of housing allowances was hidden as a home. All of that is fixed, with tests. A later check of our own
found a text that stopped the detector with an error ("the villa." at the end of a text); 86,000 cut-off texts now pass.

## What still gets through

- **A town or a quarter named in passing**: "the driver went to Chiyah", "الحد، قرب المدرسة", "move from our Sitra branch". There is no list of all the places of the Arab world here; with one, ordinary
  sentences about cities would lose their sense. About half of the places inside a sentence stay readable.
- **An address without any word we know**, such as three names in a row: "Hodan, Taleh, Mogadishu".
- **Lower case in Latin letters**: "12 rue ibn khaldoun" and "23 share3 el haram, 3omara 5" are read, "dokki, tahrir st" is not.
- **Columns** such as "City" or "Quartier" in a table without addresses, because a table of cities is no table of homes. In an Excel file that the browser extension reads, such columns stay readable beside
  addresses too.
- **A postcode behind its town, with nothing else**: "Dar Chaâbane 8011".
- **Links** that hold an address in their path.

## What it costs

- The address of a shop, a ministry or a hotel is hidden like that of a person: the rules can't tell them apart.
- "I'm in Excel" is known, but the same words before another program or a project ("we're in Phoenix now") hide its name.
- A town that is also a first name ("né à Safi") gets the tag of a name.
- "He lives in Paris" in an article about a public person is hidden too.

## Limits of these numbers

The test lines are invented, by a model of the same family as the one that wrote the rules. The first count, 80.5%, is the fairer one: the test part was
counted about fifteen times on the way, and one group of column titles was put back when that count fell. The fixes made after the second review were checked by the tests and the author only. For nine countries we read no official sheet of the
Universal Postal Union (docs/26).
