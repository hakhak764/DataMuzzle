"""Illnesses, operations and treatments (gateway/rules/illness.py). Every person is invented."""
import time

import pytest

from gateway.pii import detect, illnesses, redact


def left(text):
    out = text
    for e in reversed(illnesses(text)):
        out = out[:e.start] + "█" + out[e.end:]
    return out


@pytest.mark.parametrize("text,shown", [
    # a name that means nothing else
    ("Karim est atteint d'une sclérose en plaques depuis 2019.", "Karim est atteint d'une █ depuis 2019."),
    ("Mme Ben Ali souffre de diabète de type 2 et d'hypertension artérielle.", "Mme Ben Ali souffre de █ et d'█."),
    ("Mon père a un cancer du poumon stade 4.", "Mon père a un █."),
    ("DIAGNOSTIC : HEPATITE B CHRONIQUE. Dr Ali", "DIAGNOSTIC : █. Dr Ali"),
    ("Une gastro-entérite et un lymphome de Hodgkin", "Une █ et un █"),
    ("Il souffre d'un trouble bipolaire.", "Il souffre d'un █."),
    ("On m'a diagnostiqué une maladie de Behçet.", "On m'a diagnostiqué une █."),
    ("She has type 1 diabetes and needs breaks.", "She has █ and needs breaks."),
    ("My mother was diagnosed with stage 3 breast cancer in June.", "My mother was diagnosed with █ in June."),
    ("My son has ADHD and mild autism.", "My son has █ and █."),
    ("يعاني الموظف محمد من ارتفاع ضغط الدم والسكري.", "يعاني الموظف محمد من █ و█."),
    ("التشخيص: التهاب الكبد الوبائي ج", "التشخيص: █"),
    ("هو مريض بالرّبو منذ طفولته.", "هو مريض ب█ منذ طفولته."),
    ("لديها ورم خبيث في الثدي.", "لديها █."),
    ("ابنتي عندها طيف التوحد", "ابنتي عندها █"),
    # operations, treatments, a pregnancy
    ("خضعت والدتي لعملية القلب المفتوح في مارس.", "خضعت والدتي ل█ في مارس."),
    ("Je suis sous chimiothérapie jusqu'en juin.", "Je suis sous █ jusqu'en juin."),
    ("Opéré du genou droit en avril", "Opéré du █ en avril"),
    ("Sa femme est enceinte de 5 mois.", "Sa femme est █."),
    ("زوجتي حامل في الشهر السادس.", "زوجتي █."),
    ("تتناول الأنسولين مرتين يوميًا.", "تتناول █ مرتين يوميًا."),
    # a word with other meanings, said of a person
    ("Il est malade du cœur et suivi à la clinique.", "Il est malade du █ et suivi à la clinique."),
    ("Elle est en arrêt pour dépression.", "Elle est en arrêt pour █."),
    ("John had a stroke last year.", "John had a █ last year."),
    ("He suffers from depression and anxiety.", "He suffers from █ and █."),
    ("عنده السكر والضغط.", "عنده █ و█."),
    ("توفي بسبب القلب", "توفي بسبب █"),
    ("mama 3andaha el sokkar w el daght", "mama 3andaha █ w █"),
    # rare ones, in no list
    ("تم تشخيص حالته بمتلازمة غيلان باريه.", "تم تشخيص حالته ب█."),
    ("Il a été diagnostiqué avec une ichtyose vulgaire.", "Il a été diagnostiqué avec une █."),
    # an absence, a question, an adjective before or behind
    ("Absent : grippe", "Absent : █"),
    ("C'est quoi l'angoisse ?", "C'est quoi l'█ ?"),
    ("ما هي الحصبة؟", "ما هي █؟"),
    ("acute myeloid leukemia, psoriatic arthritis", "█, █"),
    ("une hernie inguinale étranglée", "une █"),
    ("myocardite, otitis, drépanocytose, coloscopie", "█, █, █, █"),
    ('{"motif_absence": "dépression"}', '{"motif_absence": "█"}'),
    ("عملت عملية الزايدة", "عملت █"),
    # medicines, symptoms, words of a dialect
    ("Depuis son burn-out elle prend de la sertraline.", "Depuis son █ elle prend de la █."),
    ("يشتكي من تساقط الشعر بعد تكميم معدة", "يشتكي من █ بعد █"),
    ("ولدي عندو بوحمرون ولا بوشوكة", "ولدي عندو █ ولا █"),
    ("ana 3andi 2olon 3asabi", "ana 3andi █"),
    ("He is allergic to the antibiotic.", "He is █."),
    ("Sa dépendance aux antidouleurs inquiète.", "Sa █ aux antidouleurs inquiète."),
    ("يعاني من دوار البحر", "يعاني من █"),
    # pregnancy and handicap, and brands of medicines
    ("Ma collègue enceinte de 6 mois demande un siège.", "Ma collègue █ demande un siège."),
    ("Suite à ma grossesse j'ai changé de poste.", "Suite à ma █ j'ai changé de poste."),
    ("My husband is deaf.", "My husband is █."),
    ("مرتي حبلى في الشهر السادس", "مرتي █ في الشهر السادس"),
    ("ابنه معاق", "ابنه █"),
    ("Motif d'absence : enceinte", "Motif d'absence : █"),
    ("Elle est sous Humira et Eliquis.", "Elle est sous █ et █."),
    ("وياخذ بلافيكس وأسبرين", "وياخذ █ و█"),
    # a sentence that goes on on the next line, two spaces for one
    ("Elle souffre d'une sclérose en\nplaques depuis 2019.", "Elle souffre d'une █ depuis 2019."),
    ("Il est en arrêt  pour dépression.", "Il est en arrêt  pour █."),
    # codes
    ("CIM-10 : E11.9", "CIM-10 : █"),
    ("ICD-10 F32.1, F41", "ICD-10 █"),
    # said of a name
    ("Just between us, Priya is pregnant.", "Just between us, Priya is █."),
    ("Mme Haddad est enceinte de quatre mois.", "Mme Haddad est █."),
    ("[PER_1] est enceinte, [PER_2] est sourd.", "[PER_1] est █, [PER_2] est █."),
    ("زميلتي هناء حامل في الشهر السادس.", "زميلتي هناء █."),
    ("خويا عندو dépression.", "خويا عندو █."),
    ("صار عندي كسر بالحوض بعد حادث سيارة.", "صار عندي █ بعد حادث سيارة."),
    ("يعاني من حساسية شديدة من الفول السوداني.", "يعاني من █."),
    ("ووصف لها سوماتريبتان ثم ليفوثيروكس.", "ووصف لها █ ثم █."),
    ("She is wheelchair-bound after a spinal cord injury.", "She is █ after a █."),
    ("He takes naltrexone, hx of HTN.", "He takes █, hx of █."),
    ("Salma is bipolar and takes lithium.", "Salma is █ and takes █."),
    ("My neighbour is deaf in one ear.", "My neighbour is █."),
    ("Elle a une allergie aux œufs.", "Elle a une █."),
    ("عنده عسر القراءة.", "عنده █."),
    ("بعد الحادث انكسرت رجله.", "بعد الحادث █."),
])
def test_what_somebody_suffers_from_is_hidden(text, shown):
    assert left(text) == shown


@pytest.mark.parametrize("text", [
    "L'entreprise souffre d'un manque de personnel.", "Le projet a atteint de nouveaux sommets.", "Taux d'atteinte de l'objectif annuel : 87 %.",
    "Diagnostic de performance énergétique : classe D", "Le diagnostic de la situation financière sera remis lundi.", "La dépression économique de 1929",
    "La fracture numérique reste un problème.", "Assurance maladie : 9,18 % du salaire", "Cotisation maladie 120,500", "Au cœur du projet",
    "Il a pris le sucre et le café.", "Il a du sucre dans son café.", "Le moteur a une tension de 220 V.", "Réseau HTA/BT : le poste HTA alimente 12 clients.",
    "Problème de main-d'œuvre", "un problème au sein de l'équipe", "un problème de pied de page", "Mon ordinateur a un virus, que faire ?",
    "victime d'une attaque par ransomware", "Traitement de la paie de novembre : terminé", "Traitement : 2 450,000 DT", "Bonjour Noémie, vois avec Jérémie Dupont",
    "La vidéo est encodée en H.264/AVC.", "SEP 2026, MS Word, 2 TB of data", "Réunion à 10:00 IST", "Mon signe est cancer ascendant lion.",
    "stroke: 2px; stroke-width: 3; fill: none", '<path stroke="red" d="M0"/>', "The build is sick, and the cold start takes 3 s.", "Diagnosis: the disk is full",
    "The diagnosis of the network issue took an hour.", "Condition: new, Color: red", "Reason: price too high", "a joint operation with customs",
    "The valve failure stopped the plant.", "cash flow was positive for the third quarter", "Her stroke is getting faster in the pool.", "Imposter syndrome is common.",
    "She has MS Office and my MS Teams is down", "Did you get my cold email?", "The truck had a breakdown", "budget amputé de 12 %", "a cold chain sensor",
    "La panne est survenue suite à une attaque.", "Délai de prescription : cinq ans", "Le cours a atteint de nouveaux sommets", "carence en personnel", "les cataractes du Nil",
    "Congé maladie de Karim Haddad", "congé maladie de trois jours", "Raison : trop cher", "Motif : retard de livraison", "Le goût ? très bon",
    "لدي شقيقة تعيش في صفاقس", "عندكم سكر وزيت؟", "شوربة سرطان البحر", "ضعف اليد العاملة المؤهلة", "زراعة في قلب الصحراء", "انسداد في صمام الغاز",
    "توقف الخادم بسبب الضغط", "تراجعت الأسواق بسبب القلق", "عندي ضغط، نأجل الاجتماع", "مرض محمد الطرابلسي أمس", "3andi disque dur jdid", "3andek sokkor w zit?",
    "تعاني الشركة من نقص السيولة.", "عملية البيع تمت أمس.", "الضغط على الزر يفتح القائمة.", "سعر السكر ارتفع هذا العام.", "في قلب المدينة العتيقة.",
    "حامل البطاقة رقم 5 يدخل أولا.", "عندي ضغط في العمل هذه الأيام.", "العملية: تحويل بنكي", "حساسية البيانات عالية، يجب تشفيرها.", "السيد محمد الزهري مدير المبيعات.",
    "ورق دوالي محشي", "تمر سكري مفتل", "عملية زراعة الزيتون تبدأ في نوفمبر.", "شلل في حركة المرور", "تم إجهاض المشروع", "عندي كسر في الشاشة", "برج السرطان اليوم",
    "مشكلة في رأس المال العامل", "3andna sokkor w zit fel 7anout",
    # each was hidden in the last review
    "Le projet a des dépendances npm obsolètes.", "On a pas mal avancé sur le projet.", "Les calculs avancés sont dans l'onglet 3.", "Le moteur a une tension nominale de 220 V.",
    "Problème de tension sur la ligne 3", "J'ai un problème de vue dans Django.", "Il y a une dépression au large de l'Irlande.", "Batterie au lithium, 5000 mAh",
    "La faiblesse chronique du dinar pèse sur les importations.", "Le module enceinte est désactivé.", "The option is disabled.", "The laptop has an infection, wipe it.",
    "The laptop was diagnosed with a faulty fan.", "The table arrived with a broken leg.", "If the batter has lumps, whisk again.", "He works on MS Edge.",
    "Horoscope\nBélier : amour\nCancer : argent", "Ordonnance : expulsion du locataire sous huit jours", "Maladie : 7 % part patronale", "Médicaments : 45,200 DT",
    "Nom : Karim\nAppareil : iPhone 12\nDiagnostic : écran cassé", '{"Name":"web1","health_status":"unhealthy","port":80}',
    "فشل كلي في المشروع", "مشكلة في كلية العلوم", "عندي الظهر اجتماع مع المدير", "زراعة اللوز في سيدي بوزيد", "مشاكل في عين دراهم بسبب الثلج",
    "أزمة السكر والقهوة تتواصل", "لدي قلق بشأن موعد التسليم", "الهجوم بالسلاح الكيماوي", "100 كرون سويدي", "الاقتصاد يعاني من نزيف حاد", "جهازي أصيب بفيروس",
    "3andi el ghda m3a client", "3andi disque externe 1 tera", "La réforme a accouché d'une souris.", "I'm allergic to meetings.", "He is allergic to the change.", "On attend un enfant de huit ans.",
    "HEARING AIDS AND VISUAL AIDS", "La loi de Parkinson dit que le travail s'étale.", "Symptoms: app crashes at login", "Son intolérance à la fraude est connue.",
    "أنا حامل لشهادة الإجازة.", "عندي سكر وطحين.", "Our company is pregnant with ideas.", "La Banque est sourde.", r"C:\new\temp\report.txt",
    "Love is blind.", "L'amour est aveugle.", "Paris est paralysée par la grève.", "The zone is blind to radar.", "L'enceinte est fermée.",
    "زميلتي سلمى حاملة شهادة الماجستير.", "GERD dam talks resume in Cairo.", "ajouter 100 g de la farine", "Reason: disk full", "يحتاج إلى جراحة عاجلة في هيكل التكاليف.",
])
def test_the_same_words_elsewhere_stay(text):
    assert left(text) == text


@pytest.mark.parametrize("text,values", [
    # columns: an irregular row, a total, quotes, a cell of two lines, a second table, an empty line
    ("Nom\tDiagnostic\tJours\nSami\tvertiges\t5\nAli\tnausées\nMona\ttympan percé\t3", ["vertiges", "nausées", "tympan percé"]),
    ('Nom;Diagnostic;Jours\nSami;"vertiges; nausées répétées";5\nTotal;;5\nAli;fatigue;2;', ["vertiges; nausées répétées", "fatigue"]),
    ('Nom;Diagnostic\nSami;"vertiges\net nausées"\nAli;fatigue', ["vertiges\net nausées", "fatigue"]),
    ("Nom\tDiagnostic\tJours\nSami\tvertiges\t5\nSous-total\nAli\tnausées\t2", ["vertiges", "nausées"]),
    ("Patient;Diagnostic\nAli;fatigue\n\nTraitement suivi;Patient\nLevothyrox;Ali", ["fatigue", "Levothyrox"]),
    ("| Nom | Pathologie |\n|---|---|\n| Ali | fatigue |", ["fatigue"]),
    ("Nom,Maladie chronique,Âge\nAli,vertiges,34\nMona,néant,20", ["vertiges"]),
    ("المريض,التشخيص,الطبيب\nسامي الغربي,دوار,د. منى\nهدى جبار,لا يوجد,د. منى", ["دوار"]),
    # titles in the first column, or in pairs
    ("Diagnostic\tvertiges positionnels\nTraitement en cours\tLevothyrox 50", ["vertiges positionnels", "Levothyrox 50"]),
    ("Nom | Ali | Diagnostic | vertiges", ["vertiges"]),
    # labels: in the middle of a line, a list, the next line, JSON, XML
    ("Patient: Sami, Diagnostic: vertiges positionnels, Traitement: Levothyrox 50", ["vertiges positionnels", "Levothyrox 50"]),
    ("المريض: سامي، التشخيص: دوار الوضعة، العلاج: بيتاسيرك", ["دوار الوضعة", "بيتاسيرك"]),
    ("Patient : Ali\nDiagnostic :\nvertiges positionnels\nMédecin : Dr X", ["vertiges positionnels"]),
    ("Antécédents :\n- fatigue\n- vertiges\nAutre", ["fatigue", "vertiges"]),
    ('{"patient":"Ali","allergies":["arachide","lait"],"age":5}', ["arachide", "lait"]),
    ("<patient><nom>Ali</nom><diagnostic>vertiges</diagnostic></patient>", ["vertiges"]),
    ("Employé : Ali Ben Salah. Diagnostic : vertiges positionnels", ["vertiges positionnels"]),
    ("Patient: Lina\nTraitement en cours : Lévothyrox 75\nAllergies : aucune", ["Lévothyrox 75"]),
    # in a table that has begun, a title is a value; a column of absences holds holidays too
    ("Nom;Diagnostic;Traitement\nKarim Haddad;Allergie;Zyrtec 10\nPaul Brunet;vertiges;Tanganil", ["Allergie", "Zyrtec 10", "vertiges", "Tanganil"]),
    ("Employé;Type d'absence;Jours\nHaddad;Maladie;3\nBrunet;Congé annuel;5\nMorel;Mission Lyon;1", []),
    ("Employé;Motif d'absence;Jours\nHaddad;grippe;3\nBrunet;Congé annuel;5\nMorel;dépression;1", ["grippe", "dépression"]),
    ("Champ | Valeur | Remarque\nDiagnostic | vertiges | à revoir\nVille | Lyon | ok", ["vertiges", "à revoir"]),
    ("Rapport;Clinique\nNom;Diagnostic;Ancienneté\nAli;vertiges;3", ["vertiges"]),
    ('{"diagnostic":"allergie"}', ["allergie"]),
    # a column for each person, commas with a space, Arabic commas, a second table of the same width, titles with something behind them
    ("Nom;Sami;Eva\nDiagnostic;vertiges;palpitations", ["vertiges", "palpitations"]),
    ("Nom, Pathologie, Ville\nSami, vertiges, Sfax", ["vertiges"]),
    ("الاسم، المرض، المدينة\nسامي، دوار، صفاقس", ["دوار"]),
    ("Name;Diagnosis;Amount\nLuc;vertigo;12\n\nName;Manager;Amount\nLuc Petit;Rania Selmi;1200", ["vertigo"]),
    ("Nom;Diagnostic (CIM-10);Jours\nSami;vertiges;2", ["vertiges"]),
    ("Nom;Pathologie déclarée;Jours\nSami;vertiges;2", ["vertiges"]),
    ("الاسم;المرض الحالي\nسامي;دوار", ["دوار"]),
    ('{"name":"Ali","medical_history":"vertigo"}', ["vertigo"]),
    ("Nom;Diagnostic\n[PER_1];[ILLNESS_1]", []),   # hidden before
    ("Bonjour Mme Blin,\nTraitement : la commande est en cours", []),
    ("Nom : Karim\nOpération : virement de 200 DT", []),
    ("Mrs Lee\nReason: package arrived broken", []),
    ("reason: null pointer in patient_service", []),
    # no titles in the first row, a letter below the table, a table of things
    ("Maladie;1500,000;4,75;71,250\nRetraite;1500,000;3,00;45,000", []),
    ("Haddad;Maladie;12/03\nBrunet;Congé;14/03", []),
    ("Médicaments;45\nLoyer;900", []),
    ("Nom,Diagnostic,Jours\nAli,vertiges,3\n\nBonjour Paul, merci pour ton message, à demain", ["vertiges"]),
    ("Appareil;Diagnostic;Prix\niPhone 12;écran cassé;80", []),
    ("Nom;Traitement;Allergies alimentaires\nAli;Tanganil;noix", ["Tanganil", "noix"]),
    ("الاسم;اسم المرض;الأيام\nسامي;دوار;3", ["دوار"]),
    ("الاسم;سبب الإجازة;الأيام\nآمال;ولادة;60\nسامي;زواج;3", ["ولادة"]),
    # a ticket, a pay table, a payslip, fields, a second table without an empty line
    ("Ticket,Symptoms,Owner\n4412,login page blank,Dan", []),
    ("Nom;Traitement;Montant\nAli Ben Salah;Salaire de base;1200", []),
    ("Rubrique;Organisme;Taux\nMaladie;CNAM;6,75", []),
    ("Culture;Maladie;Traitement\nTomate;mildiou;soufre", []),
    # but a table of people is one, also below a payslip or beside a word of a payslip
    ("Rubrique;Organisme;Taux\nMaladie;CNAM;6,75\n\nNom;Diagnostic;Jours\nAli;glossodynie;3", ["glossodynie"]),
    ("Rubrique;Organisme;Taux\nMaladie;CNAM;6,75\nNom;Diagnostic;Jours\nAli;glossodynie;3", ["glossodynie"]),
    ("Ticket;Symptoms;Owner\n44;login blank;Dan\n\nPatient;Diagnosis;Doctor\nJohn;glossodynia;Dr Lee", ["glossodynia"]),
    ("Rubrique;Organisme;Taux\nMaladie;CNAM;6,75\n\nNom du salarié;Pathologie;Traitement\nSalma;glossodynie;Tanganil", ["glossodynie", "Tanganil"]),
    ("Rubrique;Organisme;Taux\nMaladie;CNAM;6,75\nDossier;Pathologie;Traitement\nA17;glossodynie;Tanganil", ["glossodynie", "Tanganil"]),
    ("Matricule;Pathologie;Taux d'invalidité\nA17;glossodynie;40", ["glossodynie"]),
    ("Patient;Pathologie;Traitement\nSalma;glossodynie;Tanganil\nRubrique;Organisme;Taux\nMaladie;CNAM;6,75", ["glossodynie", "Tanganil"]),
    ("Ticket;Name;Symptoms\n81;Omar;screen flickers", []),
    ("Maladie : taux salarial 2,75 %", []),
    ("Patient;Diagnostic;Ticket modérateur\nAli;glossodynie;12", ["glossodynie"]),
    ("Nom;Pathologie;Taux d'incapacité\nAli;glossodynie;12", ["glossodynie"]),
    ("Patient;Culture;Diagnostic\nAli;positive;glossodynie", ["glossodynie"]),
    ("Player,Diagnosis,Days out\nSam,glossodynia,12", ["glossodynia"]),
    ("اللاعب;التشخيص;الأيام\nسامي;عرق لاصق;12", ["عرق لاصق"]),
    ("Nom;Traitement;Prix\nAli;Tanganil;12", ["Tanganil"]),
    ("Patient : Ali\nDiagnostic : taux de ferritine effondré", ["taux de ferritine effondré"]),
    ("Nom : Ali\nSymptômes : essoufflement au repos", ["essoufflement au repos"]),
    ("Nom;Diagnostic\nAli;pleurésie\nProduit;Prix", ["pleurésie"]),
    ("Patient Ali\nDiagnostic : " + "douleurs diffuses " * 20 + "sans cause", ["douleurs diffuses " * 20 + "sans cause"]),
    # what was hidden before stays as it is
    ("Nom;Diagnostic\n[PER_1];[ILLNESS_1] chronique", ["chronique"]),
    ("Patient : [PER_1]\nDiagnostic : vertiges chez [PER_2]", ["vertiges chez"]),
    ("Allergies : [ILLNESS_1], arachide", ["arachide"]),
    # four titles are no pairs; words that look like titles in a row of values end no table; nor does a remark, nor empty lines
    ("Nom;Atelier;Pathologie;Reprise\nPaul;Fonderie;glossodynie;12/06", ["glossodynie"]),
    ("الاسم;الفرع;التشخيص;العودة\nسامي;سوسة;عرق لاصق;12/06", ["عرق لاصق"]),
    ("Nom | Ali | Diagnostic | glossodynie\nAge | 40 | Traitement | pommade", ["glossodynie", "pommade"]),
    ("Nom | Ali | Diagnostic | Traitement", []),
    ("Name,Job,Department,Illness\nPaul,Field engineer,Department B,sore foot\nRuth,Nurse,ICU,bad knee", ["sore foot", "bad knee"]),
    ("Nom;Service;Remarque;Diagnostic\nPaul;Cultures et vergers;voir ticket 12;glossodynie", ["glossodynie"]),
    ("Nom;Diagnostic;Ville\nPaul;glossodynie;Sfax\nNote : liste à mettre à jour avant vendredi par le service\nRuth;vertiges;Tunis", ["glossodynie", "vertiges"]),
    ("Nom,Diagnostic,Ville\n\nPaul,glossodynie,Sfax\n\nRuth,vertiges,Tunis", ["glossodynie", "vertiges"]),
    ("Nom;Pathologie;2026\nPaul;glossodynie;3", ["glossodynie"]),
    ("Nom | Paul\nDiagnostic | glossodynie\nTraitement | pommade", ["glossodynie", "pommade"]),
    ("Nom;Diagnostic;Ville\nPaul;glossodynie;Sfax;rechute", ["glossodynie", "Sfax"]),   # a cell too many: it can be the one before or behind
    ("Player | Injury | Treatment\nDean | sore calf | ice", ["sore calf", "ice"]),
    ("Joueur;Handicap;Club\nPaul;douze;Sfax", []),
    ("Nom;السبب;Jours\nسامي;انهيار عصبي;3", ["انهيار عصبي"]),
    # bugs and goods have a diagnosis and a treatment too, and a list of kinds of leave is of nobody
    ("Ticket;Diagnosis;Status\n201;null pointer;open", []),
    ("Bug,Diagnosis\n201,null pointer", []),
    ("التذكرة\tالتشخيص\tالحالة\n91\tانقطاع الشبكة\tمفتوحة", []),
    ("ID;Diagnosis;Assignee\n201;null pointer;Paul", []),
    ("Ticket;Diagnostic;Statut\n4411;fuite mémoire;ouvert\nPatient;Diagnostic;Statut\nPaul;glossodynie;sorti", ["glossodynie"]),
    ("Ticket;Patient;Diagnostic\n12;Paul;glossodynie", ["glossodynie"]),
    ("Machine;Diagnostic;Date\nPresse 3;roulement usé;12/03", []),
    ("المنتج;العلاج;اللون\nلوح خشب;ضد الرطوبة;بني", []),
    ("Type de congé,Jours max\nMaladie,360\nMaternité,112", []),
    ("Nom,Type de congé\nSalma,Maternité", ["Maternité"]),
    # a diagnosis in the same record says that the treatment is one
    ('{"nom": "Ruth", "diagnostic": "asthme", "traitement": "Zolgensma"}', ["asthme", "Zolgensma"]),
    ("Nom : Ruth\nTraitement : Zolgensma\nDiagnostic : asthme", ["Zolgensma", "asthme"]),
    ("owner: Dan\ndiagnosis: disk full on the server\ntreatment: restart", []),
    # written inside a string of JSON or of a program
    (r'{"note": "RAS\nhépatite C"}', ["hépatite C"]),
    (r'{"note": "ligne\nasthme", "b": "RAS\népilepsie"}', ["asthme", "épilepsie"]),
    (r'{"csv": "Nom;Allergies\nSami;lait\nEva;noix", "to": "billing queue"}', ["lait", "noix"]),
    (r'{"body": "{\"nom\": \"Ruth\", \"diagnostic\": \"glossodynie\"}"}', ["glossodynie"]),
    (r'{"note": "Diagnostic du patient :\tvertiges graves\r\nRAS"}', ["vertiges graves"]),
    ("Nom;;Ali Ben;Diagnostic;;glossodynie", ["glossodynie"]),
    ("1. Nom;2. Diagnostic\nAli;glossodynie", ["glossodynie"]),
    ("رقم التذكرة,التشخيص,الحل\n12,انقطاع الشبكة,إعادة التشغيل", []),
    # titles that name no illness here
    ("Produit;Motif;Prix\nVis;rouille;5", []),
    ("Date;Traitement;Statut\n01/02;import clients;ok", []),
])
def test_a_title_says_what_its_value_is(text, values):
    assert [e.value for e in illnesses(text)] == values


def test_off_unless_asked(monkeypatch):
    text = "Mme Ines Mabrouk (tél. 98 452 117) souffre d'une hépatite C."
    monkeypatch.delenv("HIDE_ILLNESS", raising=False)
    before = detect(text)
    assert "ILLNESS" not in {e.type for e in before}
    monkeypatch.setenv("HIDE_ILLNESS", "1")
    found = detect(text)
    assert [e.value for e in found if e.type == "ILLNESS"] == ["hépatite C"] and [e for e in found if e.type != "ILLNESS"] == before
    monkeypatch.setenv("HIDE_ILLNESS", "non")
    assert detect(text) == before


def test_the_switch_uncovers_nothing(monkeypatch):
    """An illness takes what nothing else hid, with the name that is a part of it; what else stands there keeps its own tag."""
    for text in ("Il a la maladie de Karim Haddad", "Patient : Karim Haddad, Diagnostic : grippe, tél. 98 452 117", "Nom;Diagnostic\nKarim Haddad;voir Dr Ines Mabrouk 98 452 117"):
        monkeypatch.setenv("HIDE_ILLNESS", "0")
        before = {i for e in detect(text) for i in range(e.start, e.end) if text[i].isalnum()}
        monkeypatch.setenv("HIDE_ILLNESS", "1")
        found = detect(text)
        assert before < {i for e in found for i in range(e.start, e.end)}, text
        assert all(a.end <= b.start for a, b in zip(found, found[1:]))
    assert redact("Karim Haddad est atteint de la maladie de Crohn.")[0] == "[PER_1] est atteint de la [ILLNESS_1]."


@pytest.mark.parametrize("text", [" " * 50000, "diagnostic : " * 4000, "diagnosis:\n- a\n" * 3000, ',"a' * 16000, '"\t' * 25000, "مصاب ب" * 8000, "allergies: [" * 4000, "maladie de " * 4500, "a-" * 25000])
def test_a_long_hostile_text_is_read_in_time(text):
    began = time.perf_counter()
    illnesses(text)
    assert time.perf_counter() - began < 10


@pytest.mark.parametrize("text, shown", [
    ("Le patient 12 :\nTraitement : mot de passe Tunis2026!xK", "Le patient 12 :\nTraitement : [ILLNESS_1] [SECRET_1]"),
    ("Patient: demo\nDiagnosis: see key sk-live-4f9aKq27LmZx81Qe for details", "Patient: demo\nDiagnosis: [ILLNESS_1] [SECRET_1] [ILLNESS_2]"),
    ("Le patient 12 :\nDiagnostic : suivi tel 98 452 117 le soir", "Le patient 12 :\nDiagnostic : [ILLNESS_1] [PHONE_1] [ILLNESS_2]"),
    ("Le patient 12 :\nAllergies : voir Mme Ines Mabrouk", "Le patient 12 :\nAllergies : [ILLNESS_1] [PER_1]"),
    ("Le patient 12 :\nDiagnostic : maladie de Parkinson", "Le patient 12 :\nDiagnostic : [ILLNESS_1]"),
    ("Le patient 12 :\nDiagnostic : maladie de Parkinson Mr John Whitfield", "Le patient 12 :\nDiagnostic : [ILLNESS_1] [PER_1]"),
    ("التشخيص: داء السكري من النوع الثاني", "التشخيص: [ILLNESS_1]"),
])
def test_a_password_in_a_medical_field_stays_a_password(monkeypatch, text, shown):
    """The gateway takes only secrets and terms out of an answer, and a coding session looks for a password again, not for an illness."""
    monkeypatch.setenv("HIDE_ILLNESS", "1")
    safe, values = redact(text)
    assert safe == shown
    for tag, value in values.items():
        safe = safe.replace(tag, value)
    assert safe == text


def test_many_columns_take_no_time():
    started = time.perf_counter()
    illnesses("maladie;" * 1100 + "\n" + ("ab;" * 6000 + "\n") * 5)
    illnesses("maladie;" * 2400 + "\n" + ("ab;" * 2400 + "\n") * 11)
    assert time.perf_counter() - started < 15   # one of these took a minute and four gigabytes
