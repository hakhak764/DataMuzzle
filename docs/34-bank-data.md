# What a bank knows of a customer

`رقم العميل 458213`, `رصيد الحساب: 12,450.750 د.ل`, `رقم ورقة العائلة 118754`: before this change the project hid the account number and the IBAN beside them, and left
these three readable. Phones of Senegal were hidden only in part (`+221 [PHONE] 67`). All four came up when we prepared to write to banks in Libya and to a company in Senegal.

Every value on this page and in the tests is invented.

## What is hidden

| kind | examples | tag |
|---|---|---|
| the number of a customer | `رقم العميل 458213`, `N° client 77120`, `Cust. No. 662031`, `CIF: 0044981`, `Customer ID: A1B2C3D4`, `أرقام العملاء: 458213 و 458214` | `CLIENTID` |
| the balance of an account | `رصيد الحساب: 12,450.750 د.ل`, `Solde du compte au 31/12/2025 : 4 500,00 DT`, `my account balance is $4,300.12`, `رصيدي 750 دينار` | `BALANCE` |
| the paper and the booklet of a family (Libya) | `رقم ورقة العائلة 118754`, `كتيب العائلة: 118754`, `رقم القيد العائلي 5521` | `NATID` |
| phones of Senegal | `+221 77 123 45 67`, `Tél : 33 869 12 34`, `78.456.12.90` | `PHONE` |

In a table the title of the column decides: `رقم العميل`, `Solde du compte`, `Account balance`, and a bare `الرصيد`, `Solde` or `Balance` when a column with the number of a customer stands beside it.
The browser extension reads the same titles in Excel and PDF files.

The currency stays (`[BALANCE] د.ل`), and so does the date of the balance.

**In the coding plugins** (Claude Code and the others) all of this works in the normal profile, as people write it. `customer_id = 12345` and `{"account_balance": 12450.75}` stay: there they are a
program. One more thing changed there: **a phone without its country** is now hidden after "Tél", "Portable", "GSM", "Joignable au" and the like, and after a person's name: `Tél : 06 61 23 45 67`,
`Karim Bennani 06 61 23 45 67`. Before, the plugins knew "téléphone" and "tel", but not "tél" with its accent.

## Where the formats come from

| what | source | read |
|---|---|---|
| phones of Senegal: 9 digits; mobiles 70, 72, 75, 76, 77, 78, 79; fixed lines 30, 32, 33, 36, 39 | the national numbering plan as [published by the ITU](https://www.itu.int/dms_pub/itu-t/oth/02/02/T02020000B80006PDFE.pdf), October 3, 2023 | December 29, 2026 |
| رقم ورقة العائلة, رقم كتيب العائلة, رقم القيد: they are three fields of official Libyan forms | [form 32 of the Libyan consulate in Düsseldorf](https://libyaconsulate-duesseldorf.org/PDF/32.pdf) | December 29, 2026 |

**We found no source that says how many digits the Libyan paper and booklet have**, and there is no common format for customer numbers: every bank has its own. So these rules go by the label only. They take
2 to 12 digits after the words for the family paper, and at least 4 digits, with or without letters, after the words for a customer.

Rules: `gateway/rules/bank.py` and `gateway/rules/phones_dates.py`, both MIT.

## Before and after

Two reviewers (separate Claude sessions, one after the other) each wrote new texts before they read any rule: chat in Standard Arabic and Libyan dialect, letters, forms, call notes, statements, small tables, in
Arabic, French and English. The second one wrote after the faults that the first had found were fixed.

| values hidden completely | before | first run | after the fixes |
|---|---|---|---|
| first reviewer, gateway, of 91 | 17 | 56 | 83 |
| first reviewer, coding plugins, of 91 | 9 | 49 | 83 |
| first reviewer, extension, of 91 | 20 | 57 | 83 |
| **second reviewer, gateway, of 50** | 5 | **40** | 46 |
| **second reviewer, coding plugins, of 60** | 8 | **49** | 56 |
| **second reviewer, extension, of 50** | 9 | **40** | 46 |

| harmless texts with something hidden | before | first run | after the fixes |
|---|---|---|---|
| first reviewer, of 72: gateway, plugins, extension | 5, 1, 4 | 6, 0, 5 | 4, 0, 3 |
| second reviewer, of 62: gateway, plugins, extension | 4, 1, 4 | 4, 1, 4 | 4, 1, 4 |

**The first run of the second reviewer is the fair number: 40 of 50.** The last column was reached with these texts at hand.

The older frozen test sets hold almost none of these four kinds, so they only show that nothing else moved: the gateway hides 3,915 of 4,785 values of
[`bench/arab_coverage`](../bench/arab_coverage/) as before (81.8%), with the same 84 of 488 harmless lines. The plugins went from 64.0% to 64.2% there and from 46.3% to 47.0% on
[`bench/payroll`](../bench/payroll/), thanks to "Tél", with the same false alarms.

On 25,519 public sentences in Arabic, French, English, German, Dutch and Turkish and 900 source files, the new rules hide nothing that was not hidden before; nor do the plugins in 800 other source files.

The first reviewer found faults that the tests had missed. The worst: `Solde du compte au 31/12/2025` lost the last digit of its year; `رقم كتيب العائلة والهاتف 0912 345 678` hid half a phone that was
hidden whole before; the balances of an Arabic ledger were hidden. The second found that the extension had stopped hiding `customer_ssn = 536228714`. All are fixed, with tests.

## What still gets through

- **A balance without the word for an account**: "Solde : 455 000 FCFA" alone, "solde créditeur de 4 512,80 EUR", "compte débiteur, solde -12 430,00 TND". An accountant writes the same words about the books, and there the figures
  are the work.
- **A statement with the columns debit, credit and balance** keeps its balances, for the same reason. So does a table with a bare "Solde" and no column of customer numbers.
- **A number far from its label**: "I have the booklet with me, the number is 330915".
- **"رقم الكتيب" alone**, without the family: too many other booklets have a number.
- **Customer numbers of three digits**, and in tables those of four: a shop numbers its customers 1, 2, 3.
- **A number of Senegal without a word for "phone"** in the coding plugins, unless it begins with +221.

## What it costs

- The number of a customer of any shop is hidden, not only of a bank.
- An AI can't add up balances that it doesn't see. The gateway and the plugins have no switch for it, unlike for salaries ([docs/29](29-salaries.md));
  the extension can only switch off all bank data together, account numbers included.
- `75 120 45 60` is written like a mobile of Senegal and is hidden by the gateway and the extension, whatever it counts.
- On a pasted text of 100,000 characters that speaks of customers or accounts the extension takes 0.8 seconds instead of 0.5. Other texts take as long as before.

## Limits of these numbers

The texts are invented, by models of the same family as the one that wrote the rules, and 91 and 50 values are few. No bank has tried this with its own documents. **These rules lower the risk; they don't promise that
everything is hidden.** We read the title of the Central Bank of Libya's circular 18 of 2025 on customers' data, not its text, and claim nothing about what it demands.
