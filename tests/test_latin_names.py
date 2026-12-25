"""Names in Latin letters: capitals, and given names with a family name. All names and numbers are invented."""
import time

import pytest

from gateway.latin_names import find_latin_names
from gateway.pii import detect, redact


def names(text):
    return [text[e.start:e.end] for e in detect(text) if e.type == "PER"]


@pytest.mark.parametrize("text, name", [
    # payroll files and bank transfers
    ("VIR SALAIRE 10/2026;MZOUGHI NADIA;1.250,500", "MZOUGHI NADIA"),
    ("08/09/2025\tOD\t425000\tAvance MZOUGHI HOUDA\t200,000", "MZOUGHI HOUDA"),
    ("AVANCE NADIA 200", "NADIA"),
    ("BEN AMOR ZIED", "BEN AMOR ZIED"),
    ("DE LA ROCHE SEBASTIEN", "DE LA ROCHE SEBASTIEN"),
    ("MOHAMED ALI BEN SALEM", "MOHAMED ALI BEN SALEM"),
    ("FATMA EZZAHRA TRABELSI", "FATMA EZZAHRA TRABELSI"),
    ("ABD EL KADER BOUZID", "ABD EL KADER BOUZID"),
    ("JEAN-PIERRE DUPONT", "JEAN-PIERRE DUPONT"),
    ("D'ALMEIDA JOSE", "D'ALMEIDA JOSE"),
    ("S21.G00.30.002,'MOREL'", "MOREL"),
    ("S21.G00.30.004,'ETIENNE'", "ETIENNE"),
    # forms, letters, chats
    ("Nom : GUERFI", "GUERFI"),
    ("NOM ET PRENOM : GUERFI MOEZ", "GUERFI MOEZ"),
    ("Mme KOWALSKI", "KOWALSKI"),
    ("Mme LE GOFF", "LE GOFF"),
    ("née KAROUI", "KAROUI"),
    ("le salarié GUERFI", "GUERFI"),
    ("Titulaire du compte : EL FASSI Ghita", "EL FASSI Ghita"),
    ("Bénéficiaire : MEJRI Nadia, n° carte", "MEJRI Nadia"),
    ("DUPONT Jean-Pierre", "DUPONT Jean-Pierre"),
    ("Jean-Pierre DUPONT", "Jean-Pierre DUPONT"),
    ("Nom            : CHERNI", "CHERNI"),
    ("Prénom : Ghizlane", "Ghizlane"),
    ("madame OUERTANI", "OUERTANI"),
    ("Docteur JEBALI", "JEBALI"),
    ("VIR INST M GUERFI", "GUERFI"),
    ("VIR SALAIRE BA MAMADOU", "BA MAMADOU"),
    ("Mme SY", "SY"),
    ("Mohamed Slaheddine GHARSALLAH", "Mohamed Slaheddine GHARSALLAH"),
    ("HONORAIRES GABSI MONCEF 1200,000", "GABSI MONCEF"),
    ("TICKETS RESTAURANT ROUSSEL SOPHIE", "ROUSSEL SOPHIE"),
    ("MOHAMED SLAHEDDINE GHARSALLAH", "MOHAMED SLAHEDDINE GHARSALLAH"),
    ("Nadia MZOUGHI NADIA.MZOUGHI@EXEMPLE.TN", "Nadia MZOUGHI"),
    ("Mme LEBŒUF", "LEBŒUF"),
    ("Nom de jeune fille : PERRIN", "PERRIN"),
    ("Nom du père : KOWALSKI", "KOWALSKI"),
    ("VIR SALAIRE MOHAMED ABDEL RAHMAN 1200,000", "MOHAMED ABDEL RAHMAN"),
    ("PAYEE HODA ABDEL MONEIM SHAWKY SALARY NOV", "HODA ABDEL MONEIM SHAWKY"),
    ("Hoda Abdel Moneim Shawky", "Hoda Abdel Moneim Shawky"),
    ("MOHAMED OULD SIDI\nTél : 98 123 456", "MOHAMED OULD SIDI"),
    ("Given names: BENOÎT", "BENOÎT"),
    ("OUERGHI SEIF EDDINE", "OUERGHI SEIF EDDINE"),
    ("EL OUAFI SALAH EDDINE", "EL OUAFI SALAH EDDINE"),
    ("MED ALI BEN ROMDHANE", "MED ALI BEN ROMDHANE"),
    ("KAROUI SLIM", "KAROUI SLIM"),
    ("VIREMENT VIA KARIM ZOUARBI 250,000", "KARIM ZOUARBI"),
    ("JULIE NOYER 1250,00", "JULIE NOYER"),
    ("M. NOYER", "NOYER"),
    ("docs/CV_ZOUARBI_KARIM.pdf", "ZOUARBI_KARIM"),
    ("Mme DUVERNAC veuve MARZELLE", "MARZELLE"),
    ("CV Rim CHERNOUFI.pdf", "Rim CHERNOUFI"),
    ("Contrat_MARZELLE_Julie.docx", "MARZELLE_Julie"),
    ("ATTESTATION-TLILANI-HEDI.pdf", "TLILANI-HEDI"),
    ("0208006012345678901234ZOUARBI KARIM      000001187220", "ZOUARBI KARIM"),
    ("Équipe : Karim Zouarbi/Benoît Lagrandier", "Benoît Lagrandier"),
    ("AYARI ZINE EL ABIDINE", "AYARI ZINE EL ABIDINE"),
    ("ABDEL FATTAH MOUSTAFA", "ABDEL FATTAH MOUSTAFA"),
    ("ABDEL WADOUD KHENISSI", "ABDEL WADOUD KHENISSI"),
    ("SIDI OULD BRAHIM GARDIEN", "SIDI OULD BRAHIM"),
    ("Le salarié(e) : KOWALCZYK Jerzy", "KOWALCZYK Jerzy"),
    ("Nom marital : KOWALCZYK", "KOWALCZYK"),
    ('customer_name: "KOWALCZYK JERZY"', "KOWALCZYK JERZY"),
    ("Nom :\nKOWALCZYK", "KOWALCZYK"),
    ("Nom et prénom(s) : KOWALCZYK Jerzy", "KOWALCZYK Jerzy"),
    ("Nom du candidat : KOWALCZYK", "KOWALCZYK"),
    ("M.DUMONT est absent", "DUMONT"),
    ("Mr al-Harbi is away", "al-Harbi"),
    ("Nicolas van der Berg", "Nicolas van der Berg"),
    ("EMPLOYEE NAME: FAISAL BIN TURKI BIN FAHD AL OTAIBI", "FAISAL BIN TURKI BIN FAHD AL OTAIBI"),
    ("Mme d'Ornano est absente", "d'Ornano"),
    ("Mme N'Diaye est absente", "N'Diaye"),
    # ordinary letters
    ("Ask Peter Whitlock for the invoice", "Peter Whitlock"),
    ("pour la 2035 de M. Étienne Dumont", "Étienne Dumont"),
    ("émis à Audrey de La Roche non débité", "Audrey de La Roche"),
    ("Merci, Virginie", "Virginie"),
    ("Hi Fathi,\nplease find", "Fathi"),
    ("rib de samia ben salah : ", "samia ben salah"),
    ("Dalal bint Hazza Al-Fadhli,97", "Dalal bint Hazza Al-Fadhli"),
    ("ask Kanaan Al-Shawwa today", "Kanaan Al-Shawwa"),
    ("Cheikh Ould El Bechir", "Cheikh Ould El Bechir"),
])
def test_the_whole_name_is_hidden(text, name):
    found = names(text)
    assert any(name in f for f in found), found


@pytest.mark.parametrize("text, first, second", [
    ("MZOUGHI;NADIA;1200", "MZOUGHI", "NADIA"),
    ("MZOUGHI, Nadia", "MZOUGHI", "Nadia"),
    ("MM. DUVERNAC ET MARZELLE SONT CONVOQUES", "DUVERNAC", "MARZELLE"),
    ("Mmes Trabzi et Jebnouni", "Trabzi", "Jebnouni"),
    ("MM. DUVERNAC, KOWALCZYK ET MARZELLE", "DUVERNAC", "MARZELLE"),
    ("BELKADHIRA ép. HAMZOUI Nassima", "BELKADHIRA", "HAMZOUI Nassima"),
    ("0001MZOUGHI   HOUDA     1200", "MZOUGHI", "HOUDA"),
    ("PASSENGER NAME: TAZI/LOUBNA MRS", "TAZI", "LOUBNA"),
    ("ABOU JAOUDE (Rita)", "JAOUDE", "Rita"),
    ("NADIA;MZOUGHI;1200", "MZOUGHI", "NADIA"),
    ("GHARSALLAH;MOHAMED AZIZ;1200", "GHARSALLAH", "MOHAMED AZIZ"),
    ("CHERNI      WIDED      1250,000", "CHERNI", "WIDED"),
    ('"DE LA FONTAINE","BLANDINE",1250', "DE LA FONTAINE", "BLANDINE"),
    ("VALUES (12, 'CHERNI', 'WIDED')", "CHERNI", "WIDED"),
    ("<td>CHERNI</td><td>WIDED</td>", "CHERNI", "WIDED"),
    ('{"nom": "Cherni", "prenom": "Wided"}', "Cherni", "Wided"),
    ("Nom\tSOUISSI\nPrénom\tNeila", "SOUISSI", "Neila"),
    ("NOM : GUERFI PRENOM : MOEZ", "GUERFI", "MOEZ"),
    ("MME BEN SALAH EP. TRABELSI", "BEN SALAH", "TRABELSI"),
    ("NADIA MZOUGHI EP TRABELSI", "MZOUGHI", "TRABELSI"),
    ("MM. KOWALSKI et NOWAK", "KOWALSKI", "NOWAK"),
])
def test_both_parts_are_hidden(text, first, second):
    masked = redact(text)[0]
    assert first not in masked and second not in masked


@pytest.mark.parametrize("text", [
    "VIR SALAIRE OCTOBRE 2026", "NET A PAYER", "SALAIRE DE BASE   INDEMNITE DE TRANSPORT", "PRIME DE FIN D'ANNEE", "HEURES SUP 25%", "SALAIRE;PRIME;NET", "NOM;PRENOM;CIN",
    "GRAND LIVRE GENERAL", "SOCIETE GENERALE", "CREDIT AGRICOLE CIB", "BANQUE ZITOUNA AGENCE", "TOTAL ENERGIES", "FACTURE EDF PARTICULIERS", "PRIX TTC", "CDI TEMPS PLEIN",
    "M. LE DIRECTEUR", "MME LA PRESIDENTE", "Mme la Directrice", "Nom : SARL ZITOUNA", "Nom du produit : IPHONE", "Prénom : OUI", "Nom : N/A", "Signature : OUI",
    "Titulaire : BIAT", "Bénéficiaire : STEG", "Client : CARREFOUR", "Client : ABC CONSEIL", "le salarié CDI", "employé SMIC", "HE SAID NO", "IMPORTANT: PLEASE READ",
    "EXPORT TO PDF", "SELECT NAME FROM USERS", "API KEY", "JSON SCHEMA", "name = MAX_SIZE", "NAME=PATH", "SAINT DENIS CEDEX", "CLINIQUE LES OLIVIERS", "HOTEL YASMINE HAMMAMET",
    "TUBE INOX 20 MM ACIER GALVANISE", "TAILLE M NOIR", "DR INVENTORY 5,000", "CADEAUX NOEL", "BLEU MARINE", "CPAM NANCY", "HASSI MESSAOUD", "BEYROUTH LIBAN",
    "SALARIE DETACHE", "Max Retries: 5", "DB_NAME=ORDERS", "Project name: ATLAS", "Nom : Banque Zitouna", "Nom\tVille\tAge", "NOM   PRENOM   SALAIRE", "SFAX;TUNIS;SOUSSE",
    "JEAN SLIM HOMME 40", "POLO MARINE XL", "Eid Al-Fitr", "Basel III", "Claude Desktop", "Max Tokens", "MAX ALLOWED PACKET", "REGLEMENT STE EL AMEL", "FOIRE DE SIDI THABET", "Masjid Al Haram", "Nom :\nFonction :\nService :", "SITUATION FAMILIALE MARIE DEUX ENFANTS", "Situation : MARIE SANS ENFANT", "CONGE MOULOUD", "Rabi Al-Awwal", "Dhu Al-Hijjah", "POSE PIERRE NATURELLE", "DD.MM.YYYY", "JJ.MM.AAAA", "MM.AAAA", "Nom :\nCachet et signature", "Nom :\nFait à Tunis", "CHEMISE SLIM FIT 41", "MUR PIERRE CALCAIRE FACADE SUD", "JEAN BOOTCUT BRUT T40", "PEINTURE COULEUR CLAIRE SATINEE 15L", "JANTE ALU RIM 16 POUCES", "src/adam_optimizer_v2.txt", "Bilan_Societe_2026.xlsx", "SALARIEE NEE LE", "MAITRE DE CONFERENCES EN GESTION", "Nom\tRôle", "Recycle Bin Folder", "Linux Mint Cinnamon", "DEGLET NOUR", "MABROUK A TOUTE L'EQUIPE",
    "MAITRE D'APPRENTISSAGE", "Selon Al-Jazeera", "Époux : DECEDE", "S.A.R.L. M.B.C.", "MONSIEUR LE RECEVEUR DES FINANCES", "MONSIEUR LE MAIRE", "M. LE PROCUREUR", "JORDAN KUWAIT BANK", "NAME=GATEWAY", "MAITRE D'OUVRAGE DELEGUE", "Full Name: Required", "Prénom : Facultatif", "madame la présidente", "Madame, Monsieur,", "Christian et Chrétien", "Al-Qaeda", "Merci, Bonjour", "Salut !", "numéro de compte bancaire", "adresse de livraison client",
])
def test_ordinary_words_stay(text):
    assert find_latin_names(text) == []


def test_a_label_beside_a_name_stays():
    assert redact("HONORAIRES GABSI MONCEF 1200,000")[0] == "HONORAIRES [PER_1] 1200,000"
    assert redact("WALID TRABELSI VALIDE LE 12/11")[0] == "[PER_1] VALIDE LE 12/11"
    assert redact("MZOUGHI NADIA TERRASSIERE")[0] == "[PER_1] TERRASSIERE"   # a word in no list
    assert redact("HADDAD;AMINA;FEMALE")[0] == "[PER_1];[PER_2];FEMALE"


@pytest.mark.parametrize("text", ["NET NADIA " * 6000, "CHEIKH " * 8571, "SIDI CHEIKH " * 5000, "BEN CHEIKH " * 5000, "ABDEL " * 10000, "MM. A et " * 6000, "NOM\t" * 15000, "TAZI/" * 12000, "A" * 60000, "A " * 30000, "NADIA " * 10000, "BEN " * 15000, "Nadia Ben " * 6000, "M. " * 20000, "Nom : " * 10000, "Aa-" * 20000, "A'" * 30000,
                                  "Al-" * 20000, "Aa Al-" * 10000, "rib de " * 8000, "Merci, " * 8000, "NADIA;" * 10000, "Aa bin " * 8000])
def test_stays_fast(text):
    start = time.perf_counter()
    find_latin_names(text)
    assert time.perf_counter() - start < 2


def test_a_name_whose_first_word_went_with_a_number():
    assert "KARIM" not in redact(":50K:/TN5908006012345678901234\nZOUARBI KARIM\nNABEUL")[0]
