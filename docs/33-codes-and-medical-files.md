# Passwords said in passing, codes, and the numbers of medical files

`mot de passe Netflix c'est soleil2019!`, `رمز الباب الرئيسي ٤٧٣١`, `552817 is your WhatsApp code`, `MRN 386704`: people write these in messages every day. The gateway knew the
passwords of programs (`password: …`, `DB_PASSWORD=…`), but not the way people say them, and it had no rule at all for the number of a patient's file.

Every value on this page and in the tests is invented.

## What is hidden

| kind | examples | tag |
|---|---|---|
| a password after its name, without a colon | `mdp Jasmin#2027`, `باسوورد الواي فاي تبعنا zaatar_12`, `the password is still sunflower9` | `SECRET` |
| a password said in another way | `pour ouvrir le fichier, tapez qamar9527`, `I reset it to CU16!amal`, `admin / P@ssw0rd!` | `SECRET` |
| a PIN, a PUK, the three digits on a card | `الرقم السري لبطاقة أمي هو 4471`, `CVV: 312` | `SECRET` |
| the code of a door, a safe, an alarm | `digicode 27A45`, `كود البناية ٧٧٤٠`, `the safe combination is 14-32-7` | `SECRET` |
| a code sent by text message | `Votre code est : 552817`, `وصلني كود من البنك 552817` | `SECRET` |
| the file of a patient | `dossier médical n° 386704`, `رقم الملف الطبي ٣٨٦٧٠٤`, `MRN-194077`, a link of a laboratory with `?file=…` | `STAFFID` |
| a health insurance policy, a member number | `policy no. HLT-2026-88120`, `بوليصة رقم 88120334`, `Member ID: XJK 884 120 993` | `STAFFID` |

A password of this kind needs letters together with a digit or a sign, because "the password is on the fridge" holds none. A number of four digits means nothing alone, so the word for it must stand right
beside it, or "is" must. Years, amounts, postcodes, product codes and error codes are left alone, also after the word "code".

We know of no official format for the number of a medical file in any of the 22 countries: each hospital has its own. These rules go by the label only. Rules: `gateway/secrets.py` (AGPL) and
`gateway/rules/labelled_numbers.py` (MIT). The browser extension uses the same ones, and hides PINs of four digits too. The coding plugins hide the passwords, but in their normal
profile they leave short codes and medical numbers readable, because in source code such numbers are nearly always harmless.

## Before and after

The gateway on the test part of [`bench/arab_coverage`](../bench/arab_coverage/) (4,785 invented values, 488 harmless lines) and of [`bench/payroll`](../bench/payroll/) (2,337 values, 136 harmless lines).
Nobody read these parts while the rules were written.

| | before | first count | now |
|---|---|---|---|
| passwords and codes, Arab countries | 13/47 | 21/47 | 26/47 |
| passwords and codes, payroll texts | 12/33 | 26/33 | 26/33 |
| medical file numbers | 10/54 | 36/54 | 36/54 |
| all kinds of data | 81.0% | 81.7% | **81.8%** |
| harmless lines with something hidden | 84/488 and 12/136 | the same | the same |

On 25,519 public sentences in Arabic, French, English, German, Dutch and Turkish and 900 source files, the new rules hide something four times: all four are real passcodes of
conference calls.

A reviewer (a separate Claude session) wrote new texts before reading the rules:

| | before | these rules, first run | after the fixes |
|---|---|---|---|
| values hidden, of 80 | 22 | 41 | 68 |
| harmless texts with something hidden, of 66 | 8 | 10 | 7 |

The first run is the fair number: the fixes were made with these texts at hand. The reviewer found ten faults. The worst: "pin" and 20,000 spaces took 14 seconds; `/admin/users?page=2` in an
access log was read as a password; "Impasse : négociations" too; and of `MRN 1234 5678` only the first half was hidden. All ten are fixed, with tests. On the way we saw that the extension became slower on very long
texts (from 0.4 to 0.7 seconds for 100,000 characters), and joined the new patterns until it was back near the old time.

One older mistake went with it: "حي" (a quarter) was also read at the end of "الصحي" (health), so that "التأمين الصحي بنسبة 12" lost a piece.

## What still gets through

- **A password that is an ordinary word** without a colon: "the wifi password is sunflower" is hidden, "wifi password sunflower" is not.
- **A code far from its name**: "I sent you the code by text: 71 93 05", "the three digits on the back are 947".
- **Words we don't know**, above all in dialects: "الكود سيكري", "الموديباس", "نومرو الدوسي".
- **A code in words**: "four eight one two".
- **A medical number without its label**, or in a table under a title that doesn't say what it is.
- **An illness** stays readable ("He has diabetes") unless you turn on `HIDE_ILLNESS` ([docs/35](35-illness.md)).

## What it costs

- "Alarm code 1203" on a machine is hidden like the code of an alarm at home.
- Member numbers of any club are hidden, not only those of a health insurance.
- In pasted tables, one more of 100 harmless look-alikes is hidden by the coding plugins (17 instead of 16).

## Limits of these numbers

The test lines are invented, by a model of the same family as the one that wrote the rules, and 47, 33 and 54 values are few. The test part was counted four times for this change. After the reviewer's texts
nobody wrote new ones, so the fixes themselves were checked only by the tests and by the author.
