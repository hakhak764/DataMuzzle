# Sensitive data in the 22 Arab countries: formats and sources

What the identifiers, numbers and addresses of each country look like, and where that comes from. The coverage table in
[`docs/27-arab-coverage.md`](27-arab-coverage.md) is measured on text built from this sheet.

**Read the "how sure" marks first.** They decide how a rule may use a format:

| mark | meaning | what a rule may do with it |
|---|---|---|
| **A** | a law, a government body, or the body that runs the numbering (UPU, IBAN registry, Interior ministry, tax authority) | match without a label, if the shape is rare enough in ordinary text |
| **B** | a secondary source: an encyclopedia, a bank's list, a vendor's documentation, another open-source validator | match next to its label; without a label only with a check digit that we tested on a published example |
| **C** | not confirmed: we know that the number exists, not its exact shape | match only next to its label, whatever its length |

All values in this repository are invented.

## Identity numbers

| country | document, as people write it | shape | sure | source |
|---|---|---|---|---|
| Algeria | NIN, رقم التعريف الوطني | 18 digits: sex and birth marks (2), last 3 digits of the year of entry in the birth register, commune (4), certificate (5), register (2), key (2) | A | [Interior ministry, ID4Africa 2019][dz] |
| Bahrain | CPR, الرقم الشخصي, الرقم السكاني | 9 digits: YYMM, 4 digits, check digit; some numbers don't follow it | B | [Wikipedia][nin] |
| Comoros | NIN, carte nationale d'identité | not confirmed | C | |
| Djibouti | CNI, carte d'identité nationale | not confirmed | C | |
| Egypt | الرقم القومي | 14 digits: century (2 or 3), YYMMDD, governorate (2), serial (4), check digit | B | [idsmith][eg], [SixArm][six] |
| Iraq | الرقم الوطني, البطاقة الوطنية | 12 digits; Kurdistan region UPN: 13 digits | B, A for the UPN | [Wikipedia][iq], [UNHCR][upn] |
| Jordan | الرقم الوطني | 10 digits, no published check digit | B | [public validator][jo] |
| Kuwait | الرقم المدني, البطاقة المدنية | 12 digits: century (2 or 3), YYMMDD, 4 digits, check digit | A | [OECD][kw], check digit tested on [IDOL's example][idol] |
| Lebanon | رقم الهوية, رقم السجل (family register) | 12 characters on the card; the register number is short | B | [Wikipedia][lb] |
| Libya | الرقم الوطني | 12 digits: sex (1 or 2), year of birth (4), serial (6), check digit | A | [Law 8 of 2014, article 2][ly] |
| Mauritania | NNI, الرقم الوطني للتعريف | 10 digits | B | [Danske Bank list][db] |
| Morocco | CNIE, CIN, البطاقة الوطنية | 1 or 2 letters and 5 to 7 digits | B | [SixArm][six] |
| Oman | الرقم المدني | 7 to 9 digits (sources disagree) | B | [Danske Bank list][db], [IDOL][idol] |
| Palestine | رقم الهوية | 9 digits, first digit 4, 8 or 9 | B | [Landinfo 2026][ps] |
| Qatar | QID, الرقم الشخصي, البطاقة الشخصية | 11 digits: century (2 or 3), YY, ISO country number (3), 5 digits | B | [Microsoft Purview][qa] |
| Saudi Arabia | رقم الهوية الوطنية (starts with 1), رقم الإقامة (starts with 2) | 10 digits, Luhn check digit | B | [SixArm][six] |
| Somalia | NIRA number, رقم الهوية | not confirmed | C | |
| Sudan | الرقم الوطني | 11 digits | B | [Landinfo country report, 2023][sd] |
| Syria | الرقم الوطني | 11 digits | B | [Danske Bank list][db] |
| Tunisia | CIN, بطاقة التعريف الوطنية | 8 digits | B | [SixArm][six] |
| UAE | Emirates ID, رقم الهوية | 15 digits: 784, year of birth, 7 digits, Luhn check digit | B | [Microsoft Purview][ae] |
| Yemen | الرقم الوطني | 11 digits, not confirmed by an official source | C | |

Residents carry a number of the same shape in the Gulf states, and a residence card (بطاقة إقامة, titre de séjour, carte de séjour)
with its own number elsewhere.

**Passports** (رقم جواز السفر, numéro de passeport), from the [Danske Bank list][db] (B): Algeria 9 digits; Bahrain letters and 7 digits; Comoros 3 letters
and 6 digits; Djibouti `99XX99999`; Egypt letter and 8 digits; Iraq 9 digits, or a letter and 7 or 8 digits; Jordan letter and 6 digits; Lebanon 2 letters and 7
digits; Libya letter and 6 digits, or 8 characters; Morocco 2 letters and 7 digits; Palestine 6 or 7 digits, or a letter and 7; Qatar 8 digits; Saudi
Arabia letter and 6 to 8 digits; Somalia letter and 7 or 8 digits; Sudan letter and 8 digits; Syria up to 9 characters; Tunisia letter and 6 digits; Yemen 8 digits.
For every country, the number in the machine-readable zone has at most 9 letters and digits, `A` to `Z` and `0` to `9` ([ICAO Doc 9303, part 4][icao], A).

## Tax, company and social security numbers

Labels matter more than shapes here: most of these are plain digit runs with no check digit.

| country | tax | company register | social security and health insurance |
|---|---|---|---|
| Algeria | NIF, الرقم الجبائي: 15 digits (C) | RC, السجل التجاري: `16/00-1234567 B 20` (C) | CNAS, CASNOS, carte Chifa: 12 digits (C) |
| Bahrain | VAT account, 15 digits (C) | CR, السجل التجاري (C) | التأمينات الاجتماعية, uses the CPR |
| Comoros, Djibouti, Somalia | NIF, TIN (C) | RC, registre du commerce (C) | CNSS (C) |
| Egypt | الرقم الضريبي, رقم التسجيل الضريبي: 9 digits, `123-456-789` (B, [stdnum][std]) | السجل التجاري (C) | الرقم التأميني (C) |
| Iraq, Syria, Yemen, Libya, Sudan | الرقم الضريبي (C) | السجل التجاري (C) | الضمان الاجتماعي, التأمينات (C) |
| Jordan | الرقم الضريبي (C) | رقم المنشأة, السجل التجاري (C) | رقم الضمان الاجتماعي (C) |
| Kuwait | 6 digits for entities (A, [OECD][kw]) | السجل التجاري (C) | التأمينات الاجتماعية, uses the civil number |
| Lebanon | الرقم المالي: a digit run, with a suffix such as `-601` after VAT registration (A, [tax authority of Argentina, from OECD][arca]) | السجل التجاري (C) | رقم الضمان الاجتماعي, NSSF (C) |
| Mauritania | NIF: 8 digits (B, [lookuptax][mr]) | RC (C) | CNSS, CNAM (C) |
| Morocco | ICE: 15 digits, divisible by 97 in every published example (B, [lookuptax][ma], [stdnum][std]); IF: 7 or 8 digits (C) | RC (C) | CNSS: 9 digits, first digit 1 (B, [World Bank study, 2014][mawb], which also gives the CNIE 2 + 6 + 2 characters, unlike the table above); CNOPS, AMO |
| Oman | VATIN: `OM` and 10 digits (C) | السجل التجاري (C) | الحماية الاجتماعية (C) |
| Palestine | مشتغل مرخص: 9 digits (C) | السجل التجاري (C) | |
| Qatar | 10 digits, first digit 5 (A, [from OECD][arca]) | السجل التجاري (C) | uses the QID |
| Saudi Arabia | الرقم الضريبي: 15 digits, first and last digit 3 (A, [tax authority, rule BR-KSA-40][zatca]); the older TIN: 10 digits (A, [from OECD][arca]) | السجل التجاري: 10 digits; الرقم الموحد 700…: 10 digits (C) | رقم المشترك في التأمينات, GOSI (C) |
| Tunisia | المعرف الجبائي, matricule fiscal: `1234567/A/B/M/000`: 7 digits, key letter, VAT code, category, establishment (A for all parts but the VAT code, [finance ministry file format, 2025][jib]; B for that one, [stdnum][std]) | RNE, السجل الوطني للمؤسسات (C) | CNSS, CNRPS, CNAM (C) |
| UAE | TRN, رقم التسجيل الضريبي: 15 digits, starts with 100 (C) | رخصة تجارية, trade licence (C) | |

## Bank accounts

IBAN lengths come from the SWIFT registry (A, as in `gateway/rules/intl_ids.py`) and are checked with mod-97. It lists 18 of the 22 countries: not Algeria, Comoros, Morocco or Syria.
Local forms people still type: RIB of 20 digits in Tunisia and Algeria, 24 in Morocco, 23 in Mauritania, Djibouti and Comoros; Algerian postal
account (CCP) with its 2-digit key; Egyptian InstaPay address (`name@instapay`); and a plain account number after رقم الحساب, numéro de compte or account number.

## Phones

The rules in `gateway/rules/phones_dates.py` use these ranges (libphonenumber 9.0.46, read December 24, 2026). Number ranges follow the ITU plans as published in the metadata of [libphonenumber](https://github.com/google/libphonenumber) (A). Local form: a leading 0 in Algeria, Egypt, Iraq, Jordan, Lebanon,
Libya, Morocco, Palestine, Saudi Arabia, Somalia, Sudan, Syria, the UAE and Yemen; no leading 0 in Bahrain, Comoros, Djibouti, Kuwait, Mauritania, Oman,
Qatar and Tunisia, where the local number is 8 digits (7 in Comoros).

Beside the 22 countries the rules know Senegal, country code 221: 9 digits; mobiles 70, 72, 75 to 79, fixed lines 30, 32, 33, 36, 39 (A,
[national numbering plan, ITU](https://www.itu.int/dms_pub/itu-t/oth/02/02/T02020000B80006PDFE.pdf), October 3, 2023, read December 29, 2026).

## The Libyan family paper

رقم ورقة العائلة, رقم كتيب العائلة and رقم القيد are fields of official forms, such as [form 32 of the consulate in Düsseldorf](https://libyaconsulate-duesseldorf.org/PDF/32.pdf) (read December 29, 2026).
We found no source for their number of digits, so the rule goes by the label ([docs/34](34-bank-data.md)).

## Vehicle plates (B, the "Vehicle registration plates of …" page of each country on Wikipedia)

Algeria `02639-126-09`; Egypt 3 or 4 digits and 2 or 3 letters written apart (`١٢٣٤ س ق ل`); Iraq `11 A 12345`; Jordan `21-30000`; Kuwait `12-45678`;
Lebanon `B 123456`; Libya `5-123456`; Mauritania `1234 AB 00`; Morocco `12345 | ب | 26`; Oman 1 to 5 digits and 1 or 2 letters; Palestine `1-2345-H`;
Qatar 3 to 6 digits; Saudi Arabia 3 letters written apart and up to 4 digits (`ح ن ط 4821`); Syria 6 or 7 digits; Tunisia `215 تونس 1234`;
UAE emirate, code and up to 5 digits (`دبي K 48213`); Yemen `3 | 12345`. Sudan, Bahrain, Somalia, Djibouti and Comoros: not confirmed.

Three countries where we read the rule itself, or a quotation of it (A):

- **Morocco:** a number of 1 to 5 digits, one or two Arabic letters, the number of the prefecture ([order 2711-10, article 21][maroc]; other series in articles 31, 37 and
  41). From 1 January 2027 new plates also carry the Latin letter and "MA" ([Le Matin][matin], B); we don't read that shape yet.
- **Jordan:** a code of up to two digits and a number of up to five ([vehicle plates regulation of 2006, article 4][jorplate]).
- **France,** for the clients of accountants: "2 lettres, suivies de 3 chiffres, suivis de 2 lettres" since 2009 (order of 9 February 2009, quoted in [an answer of the
  National Assembly][siv]). That I, O and U are never used comes from a secondary source.

For Algeria, Saudi Arabia and Tunisia we found no official text that gives the composition.

## Addresses

From the Universal Postal Union's addressing sheet of each country (A): a street word with a number before or after it, then a postcode beside or under the town. We read the sheets of
[Algeria][upu-dz], [Bahrain][upu-bh], [Egypt][upu-eg], [Iraq][upu-iq], [Jordan][upu-jo], [Kuwait][upu-kw], [Lebanon][upu-lb], [Morocco][upu-ma], [Oman][upu-om], [Qatar][upu-qa],
[Saudi Arabia][upu-sa], [Tunisia][upu-tn] and the [Emirates][upu-ae].

- **Postcodes:** 5 digits in Algeria, Djibouti, Iraq, Jordan, Kuwait, Morocco, Saudi Arabia and Sudan; 4 in Tunisia; 3 in Oman; 3 or 4 in Bahrain; 7 in Egypt.
- **Without a street name:** Kuwait قطعة 4 شارع 3 منزل 11, Bahrain House 916, Road 2035, Riffa 926, Qatar Zone 38, Street 904, and the Saudi short address `RAGI2929`
  (4 letters and the 4-digit building number).
- **A building and what stands near it** in Lebanon: "Haffar Bldg, 4th floor, Near Istiklal School".
- **P.O. boxes** (ص.ب, B.P.) everywhere.

For Comoros, Djibouti, Libya, Mauritania, Palestine, Somalia, Sudan, Syria and Yemen we read no sheet: the rules know their usual words (`مربع`, `سكة`, `Ilot`) but
not from an official source.

[dz]: https://www.id4africa.com/2019_event/presentations/InF3/4-Abderrazak-Henni-MOI-Algeria.pdf
[nin]: https://en.wikipedia.org/wiki/National_identification_number
[eg]: https://docs.rs/crate/idsmith/0.5.4/source/src/personal_id/eg.rs
[six]: https://github.com/SixArm/data-for-business
[iq]: https://en.wikipedia.org/wiki/Iraq_National_Card
[upn]: https://help.unhcr.org/iraq/wp-content/uploads/sites/58/2026/04/What-is-UPN.pdf
[jo]: https://github.com/publicprojects-io/al-urdun-al-raqm-al-watani
[kw]: https://www.oecd.org/tax/automatic-exchange/crs-implementation-and-assistance/tax-identification-numbers/Kuwait-TIN.pdf
[idol]: https://cabs.microfocus.com/documentation/idol/knowledge-discovery-26.2/EductionGrammars_26.2_Documentation/Help/Content/GrammarReference/country_id.nocontext.htm
[lb]: https://en.wikipedia.org/wiki/Lebanese_identity_card
[ly]: https://security-legislation.ly/latest-laws/law-no-8-of-2014-on-the-national-id-number/
[db]: https://danskebank.fi/-/media/pdf/danske-bank/fi/en/national-identifier-list-final.pdf
[icao]: https://www.icao.int/publications/documents/9303_p4_cons_en.pdf
[maroc]: https://maroctl.com/routier/code-de-la-route/arrete-n-2711-10-immatriculation-des-vehicules-a-moteur-et-des-remorques/
[matin]: https://lematin.ma/nation/immatriculation-des-voitures-et-motos-ce-qui-va-changer-des-janvier-2027/360172
[jorplate]: https://jordanianlaw.com/الأنظمة/نظام-لوحات-المركبات/
[upu-dz]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/dzaEn.pdf
[upu-bh]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/bhrEn.pdf
[upu-eg]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/egyEn.pdf
[upu-iq]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/irqEn.pdf
[upu-jo]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/jorEn.pdf
[upu-kw]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/kwtEn.pdf
[upu-lb]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/lbnEn.pdf
[upu-ma]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/marEn.pdf
[upu-om]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/omnEn.pdf
[upu-qa]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/qatEn.pdf
[upu-sa]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/sauEn.pdf
[upu-tn]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/tunEn.pdf
[upu-ae]: https://www.upu.int/UPU/media/upu/PostalEntitiesFiles/addressingUnit/areEn.pdf
[siv]: https://questions.assemblee-nationale.fr/dyn/13/questions/QANR5L13QE105385.pdf
[ps]: https://www.ecoi.net/en/file/local/2144528/Palestina-temanotat-Folkeregistrering-identitetsdokumenter-og-pass-04052026.pdf
[qa]: https://learn.microsoft.com/en-us/purview/sit-defn-qatari-id-card-number
[sd]: https://www.ecoi.net/en/file/local/2091073/Report-Sudan-Civil-Registration-ID-documents-and-passports-03032023.pdf
[ae]: https://learn.microsoft.com/en-us/purview/sit-defn-uae-identity-card-number
[arca]: https://www.arca.gob.ar/InformacionFinancieradeSujetosnoResidentes/documentos/Estructuras-TIN-por-Pais.pdf
[zatca]: https://zatca.gov.sa/ar/E-Invoicing/SystemsDevelopers/Documents/20230519_ZATCA_Electronic_Invoice_XML_Implementation_Standard_%20vF.pdf
[jib]: https://jibaya.tn/wp-content/uploads/2026/01/EMPCCA_25V2.pdf
[std]: https://github.com/arthurdejong/python-stdnum
[mr]: https://lookuptax.com/validate/mauritania/nif
[ma]: https://www.lookuptax.com/validate/morocco/tin
[mawb]: https://documents1.worldbank.org/curated/en/363901472492458796/pdf/107931-WP-P156810-OUO-9.pdf
