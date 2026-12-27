# Identity papers and number plates

`driving licence 5452917`, `رقم لوحة السيارة: 4704 CF 11`: every Arab country gives these numbers its own shape, and many are plain digits. So a word beside the
number decides, as for the numbers of an office ([docs/28](28-office-numbers.md)). Rules: `gateway/rules/documents.py` (MIT), and the titles of columns in
`gateway/rules/tables.py`. Shapes and sources: [docs/26](26-arab-formats.md).

All values on this page and in the tests are invented.

## What is hidden

| paper | words we know (French, Arabic, English, some dialect) | tag |
|---|---|---|
| identity card | CIN, CNI, NIN, NNI, CPR, QID, national ID, رقم الهوية, الرقم القومي, بطاقة التعريف, رقم سجل القيد … | `NATID` |
| residence permit, visa | titre de séjour, residence permit, iqama, رقم الإقامة … | `NATID` |
| driving licence | permis de conduire, driving licence, رخصة القيادة, إجازة السوق … | `NATID` |
| passport | passeport, passport, رقم الجواز … | `PASSPORT` |
| number plate | plate, immatriculation, رقم اللوحة, نمرة العربية, or a vehicle beside a number that looks like a plate | `PLATE` |

- The word stays, the number goes: `CIN 08123456` becomes `CIN [NATID_1]`. Before, the letters `CIN` went with it.
- The word can stand before or after the number, further away in the same sentence if the number has the shape of a paper (`B05368272`), at the top of a column, or in a
  link (`?national_id=…`).
- A number of 9 to 15 digits, or one like `N04214411`, right behind a person's name is hidden without any word.
- Two shapes need no word: a Moroccan plate (`12345-ب-26`) and a French one (`AB-123-CD`).
- A Tunisian tax number under one of these words stays a tax number, and two numbers side by side get two tags.

## Before and after

The gateway on the test part of [`bench/arab_coverage`](../bench/arab_coverage/) (4,785 invented values, 488 harmless lines). Nobody read this part while the rules were written.

| kind | before | now |
|---|---|---|
| identity card | 93/164 | 122/164 |
| residence permit | 59/142 | 119/142 |
| passport | 123/214 | 194/214 |
| driving licence | 69/146 | 120/146 |
| number plate | 12/166 | 115/166 |
| all kinds of data | 70.3% | **77.4%** |
| harmless lines with something hidden | 84/488 | 84/488 |

By shape of the text, the five kinds together: tables 279/282, forms 65/65, notes 61/64, chat 55/86, links 39/64, sentences 171/271.

Other layers on the same lines: MCP server 71.0% to 77.5%, coding plugins 57.8% to 63.4%. On 25,519 public sentences in Arabic, French, English, German, Dutch and Turkish the new
rules hide nothing, and nothing new on 1,760 source and documentation files.

Two reviewers (separate Claude sessions) each wrote new texts before reading the rules:

| texts | main | these rules, first run | harmless texts with something hidden: main | first run |
|---|---|---|---|---|
| first reviewer, 156 values | 70 | 138 | 10/102 | 10/102 |
| second reviewer, after the first round of fixes, 79 values | 52 | 77 | 7/70 | 9/70 |

What they found is fixed, except for the limits below. The first run is the fair number: once a text has shown us a hole, it is no longer new.

On the outside set of [Bayanat Labs](27-arab-coverage.md#an-outside-check), whose lines are short and easy, the misses went from 74 to 20 of 1,345 values; 40 of 200 harmless
lines had something hidden, before and after.

## What still gets through

- **A plate with no word about a car**: "a fine for 4704 CF 11". In a sentence, about six plates in ten were still readable in the test; plain digits (`42868`) count
  only right behind a word such as "plate".
- **A number named in the sentence before**: "I lost my licence. The number is 5452917."
- **`ID 8574123` alone.** In software every row has an ID. `my ID is …`, `ID card …` and `national ID …` are read.
- **Links** whose address does not name the paper: `?id=8574123`.
- **New Moroccan plates** of January 2027, with a Latin letter and "MA".
- **Two plates in a row**: "voitures GH-482-KL, FT 739 BX et 4829 WZ 75": only the first is sure to go. Of identity cards, passports and licences the whole list goes ("CIN n° BK 482913, JE 307418").

## What it costs

Numbers that are no papers but stand right beside the same words are hidden too: a software licence number ("licence 5452917"), a number of 9 digits or more behind a name, a
reference written like a French plate (`AB-123-CD`). A year or a round thousand ("25000 permis") is left alone, except in a link. In columns of plates, a plain number of up to three digits is left alone
too, so the shortest plates of the Gulf stay readable there.

## Limits of these numbers

The test lines are invented, by a model of the same family as the one that wrote the rules. The test part was counted about fifteen times while the rules grew, so 77.4% flatters them;
the first count, 75.4%, is the fairer one. No plate rule was checked by a road authority of any country.
