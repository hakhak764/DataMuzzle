# Illnesses, operations and treatments

"Karim souffre d'une hépatite C": the name was hidden, the illness stayed. This page is about the option that hides the illness too.

**Off by default, on purpose.** An AI can't explain a diagnosis that it doesn't see, and that is often the very question. Turn it on when the text only has to be reworded,
translated or put in order: a letter to the staff, a table of absences, an insurance file.

| where | how |
|---|---|
| browser extension | Settings, "Illness or treatment" |
| gateway, MCP server, coding plugins | `HIDE_ILLNESS=1` (`true`, `yes` and `on` work too) |

`Mme [PER_1] souffre d'une hépatite C.` becomes `Mme [PER_1] souffre d'une [ILLNESS_1].` The extension puts the real words back in the answer. In the gateway a text with an illness counts as private: the
model on your own server answers it, and nothing is sent out. Without the option the only change is that words such as `Diagnostic` and `العلاج`
are no longer taken for a part of somebody's name.

Every person on this page and in the tests is invented.

## How it decides

`gateway/rules/illness.py` (MIT) knows an illness in three ways, in French, Arabic (standard and dialects) and English, and in Arabic written with Latin letters:

- **Its name, when the name means nothing else**: `sclérose en plaques`, `epilepsy`, `الربو`, with what belongs to it (`cancer du poumon stade 4`, `التهاب الكبد الوبائي`). It is hidden whoever has it: "What is diabetes?"
  is hidden too. Endings do much of the work: `-ite`, `-itis`, `-ose`, `-ectomie`, `-pathy`, and for medicines `-pril`, `-statine`, `-mab`. About two hundred brands stand in a list (`Doliprane`, `Eliquis`, `بلافيكس`).
- **A word with other meanings, after words that say it of a person**: sugar, heart, pressure, depression, stroke. `عندها السكر` and "John had a stroke" are hidden; `سعر السكر`, "stroke: 2px", "au cœur du projet" and "la dépression de 1929" stay. The same goes for a pregnancy and a handicap: "ma collègue enceinte", `ابنه معاق`,
  "my husband is deaf", but not "the option is disabled". What a machine or a market has stays too: "the laptop has an infection", `الاقتصاد يعاني من نزيف`.
- **The value of a label or a column**: `Diagnostic : …`, `"allergies": [...]`, the cells under `التشخيص` or `Pathologie`, whatever they say. Under "Motif d'absence" only words that we know are hidden, because
  the next cell can say "congé annuel". A label that a program or a garage writes too ("Diagnosis: the disk is full") counts only when a patient, a doctor or a person stands near, and no
  screen, car or invoice. A payslip ("Maladie", "7 %") is left alone.

**An illness takes only what nothing else hid.** In "Traitement : mot de passe Tunis2026!xK" the password stays a password, with a tag of its own, and is found again when it comes back alone.
A name that is a part of the illness goes with it: "maladie de Parkinson".

Operations ("greffe de rein", `عملية القلب المفتوح`), treatments that tell the illness (chemotherapy, dialysis, insulin) and codes such as "CIM-10 : E11.9" are hidden as well.

## Where the lists come from

We wrote them ourselves, from general knowledge, and copied no dictionary. To check the English one we used the names of the [Human Disease Ontology](https://github.com/DiseaseOntology/HumanDiseaseOntology),
which is in the public domain (CC0 1.0), release of December 22, 2026, read December 29, 2026. It is not part of this repository.

| its list | recognised |
|---|---|
| cancers | 680 of 729 |
| infectious diseases | 386 of 536 |
| rare diseases | 2,346 of 3,585 |

**We found no list for French or Arabic that we could read here and whose licence allows it**, so those two were checked by reviewers' texts only.

## Before and after

Seven reviewers (separate Claude sessions, one after the other) each wrote new texts before they read any rule: letters to the staff, forms, tables, chat in the dialects of several countries. What each one found was
fixed before the next one began. Without the option 7 of the 146 values of the sixth reviewer and 3 of the 122 of the seventh are hidden, by chance: "Parkinson" looks like a name.

| reviewer | hidden on the first run | harmless texts hit | hidden after the fixes | harmless texts hit |
|---|---|---|---|---|
| 1 | 90 of 110 | 1 of 60 | 109 of 110 | 0 of 60 |
| 2 | 92 of 104 | 3 of 70 | 104 of 104 | 0 of 70 |
| 3, harder texts | 99 of 133 | 3 of 60 | 125 of 133 | 0 of 60 |
| 4 | 112 of 153 | 3 of 45 | 150 of 153 | 0 of 45 |
| 5 | 91 of 110 | 3 of 55 | 107 of 110 | 0 of 55 |
| 6, January 1, after the merge with [docs/36](36-when-a-check-fails.md) | 120 of 146 | 10 of 51 | 142 of 146 | 2 of 51 |
| 7, January 1 | 111 of 122 | 4 of 45 | 117 of 122 | 0 of 45 |

**The first run is the fair number.** The last two together: 231 of 268 (86%), 115 of 119 in tables and forms and 116 of 149 in sentences; Arabic 87 of 104, French 80 of 84, English 40 of 52, mixed 24 of 28. All seven: 715 of
878 (81%). The last two columns were reached with these texts at hand, and each new reviewer still found new misses. In the last four reviews the gateway, the coding plugins and the extension gave the same results, but for two
values written as `\u0633` that the script of the sixth did not let the extension read. The harmless texts were written to be difficult, with words that have two meanings.

**What else the last two found.** Reading the code, and not only the numbers, they found faults that five reviews had missed: a password in a field such as `Traitement` was hidden as an illness, so the gateway let it
through in an answer and a coding session forgot it; `"RAS\nhépatite C"` inside JSON lost its `\n`, and the file broke; a table with many columns took a minute. All are repaired, each with a test. Then 2,100 generated
texts with passwords, phones, accounts and names in medical fields were read with the option off and on, by the gateway, both profiles of the coding plugins and the MCP server: nothing that is hidden without the option
shows with it, each text comes back exactly, and no JSON breaks that did not break before. Nobody else has read the repairs of the seventh review.

The frozen test set of 22 countries ([docs/27](27-arab-coverage.md)) holds 52 illnesses. Nobody read it while writing the rules.

| the option is | gateway | coding plugins | harmless lines hit, gateway |
|---|---|---|---|
| off | 3,915 of 4,785 (81.8%) | 3,080 (64.4%) | 84 of 488 |
| on | 3,961 of 4,785 (82.8%) | 3,126 (65.3%) | 94 of 488 |

So 46 of the 52 illnesses are hidden, and the option touches 10 more of the 488 harmless lines. The payroll and table sets hold no illness, and there nothing changes. **With the option off every count is the same as before.**

**False alarms.** On 25,519 public sentences of news and web pages in French, English, Arabic and Turkish and 900 source files, the option hides something 159 times. We read them all: about nine in ten are a real illness
or treatment, said of nobody in particular ("Asthma affects 268 million people"). In the source files it is one word, MUMPS, the name of a programming language. The harmless lines that the option adds in the development part of our test set are of the same kind; those of the frozen part we didn't read.

## What still gets through

- **A word with other meanings with nothing that says it of a person**: "sucre et tension, comme d'habitude", "dépression" alone on a line.
- **Rare illnesses outside a label, a column or words such as "atteint de"**: one rare disease in three of the English list above.
- **Medicines that are in no list and have no known ending**, except under a label or a column such as "Traitement en cours" or `العلاج`.
- **What gives an illness away without its name**: "il voit un cardiologue tous les mois", "séances à l'hôpital le mardi", a sick leave of six months.
- **Sentences, above all in Arabic dialects**: on the first runs of the last two reviews about one value in five in sentences was missed, against one in thirty in tables and forms. We know the common words of some countries, not all of them, and Latin letters are spelled in many ways.
- **Tables that are not made with `;`, `,`, tabs or `|`**: columns lined up with spaces, HTML, SQL.
- **An Arabic name before a word with two meanings**: `ليلى حامل` is a pregnancy, `أحمد حامل اللقب` is not, and the first stays too unless a word such as `زميلتي` stands before it or a month behind it.
- **An encoded text** (base64), and in the MCP server `%C3%A9` and `&eacute;`. `\u00e9` is read everywhere.
- **A table wider than 20,000 characters a line**, and what stands on a second line of one item in a list of a tool's answer.

## What it costs

- **With the option on, a medical question can't be answered.** That is what the option is for.
- Some words are hidden though nobody is ill: "retards à cause du covid", "la chute de cheveux" in a hairdresser's advertisement, "le syndrome du lundi".
- The names of hospitals and leagues lose the word: "Ligue contre le [ILLNESS]".
- A table of nobody's health is hidden when it looks like one of people: `Name;Symptoms` in a list of servers, `Nom;Traitement` in a list of files. 7 of 30 such tables were.
- 100,000 characters take the extension 0.3 seconds more with the option on, and nothing without it. In the gateway and the coding plugins reading takes about twice as long: 1.8 seconds for 100,000 characters in place of 0.9, so
  Claude Code's hook withholds or stops a very large text sooner ([docs/36](36-when-a-check-fails.md)).

## Limits of these numbers

The texts are invented, by models of the same family as the one that wrote the rules, and they are few. No hospital, insurer or office has tried this with its own documents. **The option lowers the risk; it doesn't promise that
every illness is hidden**, and it makes no text anonymous.
