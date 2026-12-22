# International identifiers: beyond Maghreb formats

Until now the rules knew Tunisian, Gulf, Egyptian, French and Brazilian ID formats. Identifiers that clients in Europe, the Gulf,
Libya or India type every day went to the external model untouched: a US SSN, a UK National Insurance number, a Spanish DNI,
a Qatari QID, a Libyan national number, a passport number. `gateway/rules/intl_ids.py` adds them (an MIT-licensed rule pack).

## What is covered

| identifier | rule | needs a label? |
|---|---|---|
| IBAN, 88 registry countries | country length from the IBAN registry, then ISO 7064 mod-97 | no |
| US SSN | dashed `ddd-dd-dddd`, area/group/serial rules (no 000, 666, 9xx, 00, 0000) | no when dashed, yes otherwise |
| UK National Insurance number | official prefix and suffix letters | no |
| Spain DNI / NIE | mod-23 control letter | no |
| Italy codice fiscale | check character (omocodia letters allowed) | no |
| India Aadhaar | Verhoeff check | no when spaced 4-4-4, yes otherwise |
| Qatar QID, Kuwait civil ID, Bahrain CPR, Libyan / Jordanian / Egyptian national number, iqama, generic "national ID" | 8 to 14 digits | yes (English, French, Arabic labels) |
| Passport numbers | 6 to 9 capitals and digits, at least one digit | yes (EN, FR, ES, IT, DE, AR labels) |

Where a label is present, only the number is replaced, so `QID 28763412345` becomes `QID [NATID_1]` and the external model still
knows what kind of value it was.

## Numbers (rules only)

`bench/intl_ids_v1.txt`: 45 lines with one identifier each (no names, so a leak means the identifier was missed) and 25 clean
lines. Frozen with `bench/FROZEN_intl_ids_v1.sha256` before the rules were written.

| | before | after |
|---|---|---|
| sentences leaked | 23/45 | 0/45 |
| NATID recall | 6/24 | 24/24 |
| PASSPORT recall | 1/7 | 7/7 |
| IBAN recall | 13/14 | 14/14 |
| false alarms on clean lines | 3/25 | 3/25 (same three, from the older name and phone rules) |

Every older benchmark set keeps the same leak and false-alarm counts. Attack replay is unchanged: red team 1/59, injection 13/16,
secrets 0/30, worst time on the 8,000-character input under 60 ms.

**Read these as optimistic.** The same author wrote the set and the rules, and knew which formats were in it. A set written by
someone else, or real client text, will score lower.

## False alarms on look-alike numbers

`bench/intl_ids_fuzz.py` puts seeded random values in clean sentences ("Order X ships on Monday"), in shapes close to the ID
formats. Share of sentences the new rules flag, 3,000 per shape:

| random value shaped like | flagged |
|---|---|
| bare 8 to 14 digit run | 0% |
| IBAN (country + digits + groups) | 0% |
| random code, 6 to 12 capitals and digits | 0% |
| NIE | 0.5% |
| codice fiscale | 1.6% (check letter: about 1 in 26 by chance) |
| DNI | 3.4% (control letter: about 1 in 23) |
| Aadhaar 4-4-4 | 7.5% (Verhoeff: about 1 in 10) |
| UK NINO | 55% |
| dashed SSN `ddd-dd-dddd` | 89% |

The last two formats have no checksum, so any value in that exact shape is treated as an identifier. That is a choice to fail
closed: a dashed 3-2-4 number in a message is redacted even when it is a part number. If a client's own codes use that shape, add
them to the client's allowed terms rather than loosening the rule.

## Limits

* Formats come from public descriptions. The Libyan, Qatari, Kuwaiti and Jordanian numbers are matched only after a label because
  we have no confirmed checksum or structure for them; an unlabelled number is not caught by this layer.
* No German tax ID, Dutch BSN, Polish PESEL, Turkish TC Kimlik yet. Each has a checksum and is a good next addition.
* Addresses (street + number) are still not detected in any language.
