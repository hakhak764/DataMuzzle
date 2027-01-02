"""Names in Latin letters that names.py does not know: in capitals, as payroll files, bank transfers and official forms write them ("MZOUGHI NADIA",
"EL FASSI Ghita"), and a given name with a family name after it ("Étienne Dumont", "Loubna Ben Salah").

A word in capitals can be anything ("VIR SALAIRE", "NET A PAYER"), so a run of them is a name only with one of two proofs:
  1. a given name beside a word that is not an everyday one: "AVANCE MZOUGHI HOUDA 200,000", "MEJRI Nabil", "Nabil MEJRI";
  2. a title or a label before it: "Mme KOWALSKI", "Nom : GUERFI", "S21.G00.30.002,'MOREL'" (the French payroll declaration).
The given names are a list written for this project (Arabic names in Latin letters, French ones), not taken from any person's data.
"""
import re

ARABIC = set("""
abdallah abdelaziz abdelhamid abdelkader abdelkarim abdellah abdelmajid abdelouahed abderrahim abderrahman abderrahmane abderrazak abdessalem abdou
abdoulaye abdulaziz abdullah abdulrahman abir achraf adam adel adil adnane afef ahlem ahmad ahmed aicha aida aissa aissatou ala alaa ali alia alya amal
amani amar amel amin amina amine amir amira ammar amor anas anass anis anissa anouar anwar arij arwa asma assia atef awatef aya aziz ayman aymen ayoub azza
azzedine bachir badr badreddine bahija baraka basma bassam bassem bechir belgacem besma bilal bilel bochra boubacar bouchra brahim chadia chafik chaima
chakib charfeddine chawki chedly cherifa chiheb chokri choukri cyrine dalal dalila dhafer dhia djamel djamila djibril donia dorra driss emna fadel fadhel fadi
fadila fadoua fahd fahmi faical faisal faiza fakhri faouzi faouzia farid farida farouk fatemeh faten fathi fathia fatiha fatima fares faris fatma fatou faycal faysal
fayza fedi ferid feriel fethi fodil fouad foued ghada ghazi ghita ghofrane habib habiba habiballah hafedh hafida hafsa hajar hajer hakim hakima halima
hamadi hamdi hamed hamida hamza hanaa hanan hanane hanen hanene hani hania hasna hassan hassen hassiba hatem hayat haydar hayet haythem hedi hedia hela henda
hiba hicham hichem hind hisham houcine houda houria houssam houssem houssein hussain hussein ibrahim ibtissem idir idriss iheb ihsan ikram ilham ilyes iman imane
imed imen ines ismael ismail issa issam iyad jalel jalila jamal jamel jamila jasser jaouad jawad jawher jihad jihen jihene kadija kaddour kais kamal kamel
kamilia kaouthar kaouther karim karima kenza khadija khadidja khaled khalid khalifa khalil khawla kheireddine khouloud lahcen lakhdar lamia lamine lamya larbi
lassaad lassad latifa leila leyla lilia lina linda loubna lobna lotfi lounes lyes maher mahfoudh mahmoud mahrez maissa majda majdi majid malak malek malika mamadou
manel mansour marouane marouen marwa marwan maryam mariam mariama mariem maysa mehdi mehrez mejdi meriem merouane miloud mohamed mohammad mohammed mohsen mokhtar
moncef mondher mongi monia monir moez mostafa mouad moufida mouhamed mouloud mouna mounir mounira mourad moussa moustapha muhammad mustafa mustapha nabil nabila
nacer naceur nacera nada nader nadia nadir nadjia nahed naima najah najat najet najib najoua najwa naoual naoufel narjes nasreddine nasser nassim nassima nawal nawel
nayla nazih nedra neila nejib nesrine nezha nidhal nizar noha nora nouha noura noureddine nourhane olfa omar oumaima oumar oumayma oumnia oussama ouassim
rabah rabeb rabia rachid rachida radhia radhouane radia radwan rafik raouf raoudha rania rasha rashid raoua rayan rayen rebah refka riad riadh ridha rihab rim rima
rochdi rym saad saadia sabah saber sabiha sabri sabrina sabrine sadek sadok safa safia said saida saif sakina salah saleh salem salha salim salima salma saloua salwa
samah samar sami samia samir samira samy sana sanaa sanae sarra seif seifeddine selim selma selmi senda siham sihem sirine skander slaheddine slimane
sofia sofiane sofien soraya souad soufiane soufien souhail souheil souhila soukaina soulef soumaya sondes sonia taha tahar taieb taoufik tarek tarik taslim tayeb
thameur thouraya toufik wael wafa wahib wahid wahiba wajdi walid wassim wassila widad wided wissal wissam wissem yacine yacoub yahia yahya yamina yasmin
yasmina yasmine yasser yassin yassine yassir yazid yesmine younes youness yosra yousra youssef yusuf zahia zahra zakaria zakia zaki zeineb zied ziad zineb zinedine zohra
zoubeir zouhair zouheir zoulikha kader zine abidine moustafa fattah bakr charbel hala rabih mohamud abdi isse shamma aissata khady fatouma raja sofiene eddine eddin fahad fahd haider nesma slim seif moncer ezzahra ezzahraa zohour
elie georgette joumana maroun nayla rita tony samer rami ramy ramzi tamer hossam sherif amr aisha hessa khalfan rashed sultan saoud naif nayef turki talal
abdulmalik abdulkarim abdulrahim abdulla abdulmohsen abdulhadi abdulwahab abeer afnan ahlam alanoud alya ameera amnah arwa asala aseel ashwaq awad badriya bandar bashar
bader bashayer budoor buthaina dalia dana deema dhari dina duaa eman fadwa faris fawaz fawzia feras ghadeer ghada ghaida ghanem ghanim hadeel haifa haitham hamad hanin hassah
hayfa hazza hazzaa hessah huda humaid jaber jamila jassim jasem jawaher jawahir jumana khawla khulood lamees layan lolwa lujain lulwa maha maitha majed manal maram mashael mansoor maryam
maysoon meshal mishaal mishal mohsin moza moudhi mubarak munira muneera musaed mutaz nawaf nahla najla nouf noura nasser omaima othman qasim qusai rabab raghad rawan reem
reema rouqaya ruba saad sahar saif salman salwa samira sara shadi shahad shaikha sharifa shatha shaima sheikha sumaya suhail suhaila tahani taghreed thani wadha waleed yaqoub yazeed yousef
yousif yusra zainab zayed zaid ziyad
abdelfattah abdelrahman abdelhakim abdelmoneim abdelnasser alaaeldin amany ashraf assem dalia doaa ehab ehsan emad essam fady gamal gehan hany hazem heba hoda hosny iman inas islam karam khairy lobna magdy
maged mahitab medhat menna mervat mina mokhtar mona nagwa nahed naglaa nermeen nevine nevin nihal osama ragab rasha reda sabry safaa sahar said samah sanaa sayed shaimaa sherine shereen
shahinaz soad sohair tarek wael yasser yomna zeinab
adnan akram anwar areej ayham basel bashir bisan carole elham enas ezzedine firas ghassan hadi hassane hiyam ibtisam israa jamil jihad joudi kanaan khalil lama laith layal lubna louay luay maher mazen maysa mays
mireille muhannad mutasem nabih nidal nour omaya rana ranya rayan riham rima roula rula saja sawsan suhad suha taha tala tamara wasim yara yazan ziad zuhair
abbas ali ammar hayder haidar hussain karrar mahdi mustafa muntadhar qais sajjad saadoun shahad thamer tiba zahraa zainab
abdelmagid amna babiker eltayeb elfatih elsadig hiba idris ihsan intisar khalda mutaz nagla nimeiri omer osman rihab salma siddig tayseer widad yassir
abdiaziz abdifatah abdihakim abdinasir abdirahman abdirashid abdullahi abdulkadir abukar aadan aden asha ayaan bashiir cabdi cabdullaahi cali caasha cumar dahir deeqa faadumo faarax fadumo farah farhiya guled guuleed
habibo hassan hawa hodan ifrah ilhan jaamac jama khadra liban liibaan mahad maryan maxamed maxamuud mukhtaar nimco nimo sagal sahra samatar shukri warsame xaawo xaliimo xasan yuusuf yusuf zamzam
abdourahman ismail daher djama djibril fathouma goumaneh hodane houmed kadra mahamoud mohamoud moumina neima omar robleh saada souad waiss
abdou ahamada attoumane bourhane fahami halidi hadidja housseine issouf maoulida mariame moinaecha moinafatima mzé said said-ali salim sitti soilihi soule toilha youssouf zainaba
abdallahi aminetou ahmedou beyrouk brahim cheikh cheikhna dahane elhadj fatimetou khadijetou khadijettou lalla lehbib mariem mohameden moctar moulaye mounina nebghouha oumoukelthoum sidati tekber vatimetou yahdhih zeinabou
abdenour abdelghani abdelhak abdelhafid abdelhalim abdelilah abdeljalil abdellatif abdelmalek abdelmounim abderrazzak abdessamad achour adlene aghiles amayas amazigh anissa assil azedine belaid boualem boudjemaa chahinez cherif dihia
djamila djaouida djelloul fella ferhat feriel ghania ghizlane habiba hadjer hafid hassna hassiba houari ikhlas ilyas ismahane izem jaafar jamaa kahina kamelia karima keltoum khaled lahouari lakhdar larbi latifa lhoucine lounis
lyazid malha mansouria massinissa mbarek messaoud messaouda mohand mouad mounia mounim naima nabahat nassira nora nouria omayma ouiam ouidad rachida rkia redouane safae said salah saliha samia sihem slimane tassadit tinhinane yacine yamna yasmina youcef
younes zahra zakia zohra zoubida zoulikha
abdelhafidh abdelbasset adnene aicha aida ameur amira arbi awatef beya boubaker chedlia dorsaf emna essia ezzeddine fraj ghaith hadhemi haifa hedia houcem houaida ilhem jamila jilani kaouthar khemais kmar leila maamoun mabrouk mabrouka
mahbouba makram malek mbarka mehrzia mejda mohieddine moncer mourad nejia nejma nouri ouided rafika ramla raouia rebeh salwa samiha sassi selma senda souhir tahar tijani wajih yathreb yosr zeineb zouhour
""".split())
GIVEN = ARABIC | set("""
adele adeline adrien agathe agnes alain albert alexandra alexandre alexia alexis alfred alice aline alix amandine amelie anais andre andrea ange angelique anne
annick annie anthony antoine antoinette antonin antonio arlette armand arnaud arthur astrid aude audrey augustin aurelie aurelien aurore axel baptiste bastien
beatrice benedicte benjamin benoit bernadette bernard bertrand blandine boris brigitte bruno camille carine carla carlos caroline catherine cecile cedric celia celine
chantal charlene charles charlotte chloe christelle christian christiane christine christophe claire claude claudette claudia claudine clemence clement cloe colette
coralie corentin corinne cyril damien daniel daniela daniele danielle david deborah delphine denis denise dennis didier dimitri dominique dorothee dylan edith edouard
elena eliane elias eliott elisa elisabeth elise ella elodie emeline emile emilie emma emmanuel emmanuelle enzo eric erwan esther estelle ethan etienne eugene eva evelyne
fabien fabienne fabrice fanny felix fernand fernando flavie florence florent florian francine francis francisco franck francois francoise frederic frederique gabriel
gabrielle gael gaelle gaetan genevieve georges georgette gerald geraldine gerard germaine ghislaine gilbert gilles ginette gisele gregory guillaume gustave guy gwenaelle
helena helene henri henriette herve hubert hugo hugues ingrid irene isabelle isabel ivan jacqueline jacques jean jeanne jeannine jennifer jeremie jeremy jerome jessica jessie
joan joel joelle johan johanna john jonathan jorge jose joseph josette josiane josselin joyce juan jules julia julie julien juliette justine karen karine
katia kevin laetitia lara laura laure laurence laurent laurie lea leo leon leonard leonie leticia lionel lisa loic lola lorenzo louane louis louise luc lucas lucie lucien
lucienne ludovic luis lydia lydie mael maelle maeva magali manon manuel marc marcel marcelle margaux margot marguerite maria marianne marie marielle marine marion marius marjorie marlene martha marthe martine maryse mateo matheo mathias mathieu mathilde mathis matteo matthias matthieu maud maurice max maxence maxime
megane melanie melissa michael michel michele micheline mickael mireille miguel monique morgane myriam nadege nadine nancy natacha nathalie nathan nelly nicolas nicole
nina noah noel noelle noemie oceane octave odette odile olga olivia olivier oriane oscar pascal pascale patrice patricia patrick paul paula paulette pauline pedro
perrine peter philippe pierre pierrette quentin rachel raphael raymond raymonde regine regis remi remy rene renee richard robert robin rodolphe roger roland rolande romain
romane romeo ronan rosalie roxane sabine sacha salome samuel sandra sandrine sarah sebastien serge severine simon simone solange solene sophia sophie stefan stephane
stephanie steve steven suzanne sylvain sylvette sylvia sylviane sylvie tatiana teddy teo theo theodore theophile therese thibault thibaut thierry thomas tiffany tim timothee
titouan tom tristan ugo valentin valentine valerie vanessa veronique vincent virginie viviane wendy wilfried william xavier yann yannick yoann yohan yolande yves yvette
yvon yvonne zoe
""".split())
# Everyday words in capitals: none of them is part of a name.
WORDS = set("""
absence absences accord achat achats acompte acomptes acte action activite adjoint administration adresse affaire agence agent agents agricole air allocation
allocations allocataire allocataires amortissement an ancien anciennete annee annexe annual annuel annuelle appoint approval assistant association assurance assurances at
atelier attestation attn august aout au aucun audit autre autres aux avance avances avant avec avis avoir avril bail balance bank banque base basic beneficiaire beneficiaires benefit
benefits bilan bill boite bon bonus bordereau boulangerie boutique branch brut brute budget bulletin bureau cabinet caisse cadre cadres carte cash categorie centre certificat cession cessions
charge charges chef cheque cheques cin city civil classe clerk client cliente clients clinique cnam cnas cnss cnrps code cojoint colis comite commande commerce commercial commission
commune communes company compta comptabilite comptable compte comptes conge conges conseil conseiller contact contrat contribution contributions copie corporate cost cotisation cotisations courrier
credit csg cse ctr cumul date dates dba de debit decembre december declaration deduction deductions delegue departement depart dept des designation destinataire detail details dette devis dimanche direct directeur
direction directrice div divers dont dossier douane droit droits du due duplicata echeance echelon ech ecole ecriture effectif effet eleve email embauche emetteur employe employee employees
employer employeur employes en encaissement entree entreprise et etablissement etat etats etranger etudiant euro euros exercice expert expertise export facture factures famille fax fevrier february federal
femme feuille fevrier fiche fichier fin finance financial finances fiscal fixe fonction fonds forfait formation fournisseur fournisseurs frais france friday from full gerant gerante general generale
gestion global gmbh grade grand gratification grille gross group groupe hajj head heure heures holding home hopital horaire hors hors hotel hours hr human ile impot impots imposable import imputation
indemnite indemnites industrie industrielle info information informations international inter invoice irpp irg is januar janvier january jeudi jour journal journee jours juillet juin july june justificatif kasbah la laboratoire
lait le legal les lettre libelle lieu ligne liquidation liste livraison livre local locale location logement loyer ltd lundi lycee lyon magasin mai mairie maison maintenance maladie mandat march mardi marche
mariage marketing mars maternite matin matricule medecin medical member mensuel mensuelle mensualite mercredi merci message ministere ministre mission mode mois monday monsieur madame mademoiselle montant month monthly
motif mouvement municipalite mutuelle mutuel mr mrs mme mlle ms name nationale national naissance nature net nette no nom noms nombre note notes nouveau nouvelle novembre november num numero objet obligatoire octobre october off office officiel op operation operations option
ordre ordres organisme original ou outil overtime oui non page paie paiement paiements paye payer payes payment payroll payslip panier par paris part partie patente patient patiente patron patronal patronale pause penalite pension per
percu periode personnel personnels pharmacie piece pieces place plafond plan plus point polyclinique port portable position poste prelevement prelevements prenom prenoms presence president presidente prestation prestations pret prets prevoyance prime primes prise prix
production produit produits professionnel profession projet provision provisions public qualification quantite quart quinzaine quittance rappel rapport ras ref reference refus region registre reglement regularisation relance release releve
remboursement remboursements remise rendement renouvellement report repos representant republique reseau reste resultat retenue retenues retard retraite retraites revenu revenus rib riyadh rubrique rue sa saad sage saint sainte salaire salaires salarial salariale salary salarie salariee salaries
samedi sante sarl sas saturday sci secretaire section securite semaine sept septembre september service services session siege sign signataire signature site situation sn societe social sociale sociales solde solidarite somme sous staff stage
stagiaire stagiaires station statut stc street sud nord est ouest suite sunday suite sup supplement supplementaire supplementaires sur syndicat table tarif taux taxe taxes technicien technique technologies tel telephone temps thursday titre titulaire total totale totaux trading tranche transfert
transport transports travail travaux tresor tresorerie trimestre tuesday tva type union unit unite universite un une urgent urssaf usine valeur validation vacation vendredi vente ventes verse versement versements vers ville vir virement virements virt visa vos votre vu wednesday week weekly
year yearly your zone
bonjour bonsoir salut hello cher chere chers voici voila merci objet ep epoux epouse veuf veuve ne nee
cdi cdd rtt smic smig sivp ste sarl suarl eurl sasu gie ong bl bc siret siren vat ttc ht dsn dads pdf xls xlsx csv json xml html sql http https url usb cpu gpu ram ssd iban bic swift mastercard sepa
dab tpe edf gdf steg sonede biat bna stb bh uib atb btk amen attijari zitouna baraka monoprix carrefour geant auchan leclerc orange ooredoo telecom iphone samsung cafe salle hotel restaurant patisserie
pizzeria superette epicerie garage parfumerie boucherie imprimerie menuiserie pressing coiffure inst inconnu passeport passport delivre delivree nir cin nif siren gerant neant idem ditto unknown none null true path
bleu bleue rouge vert verte noir noire blanc blanche gris grise jaune orange rose marron beige violet dore argent taille pointure couleur modele marque lot colis carton palette unite metre litre kilo gramme
acier aluminium inox galvanise fer cuivre bois ciment beton brique sable gravier peinture vis tube tuyau plaque cable fil cuir coton laine tissu plastique verre papier stylo cahier classeur encre toner cartouche
eau lait pain huile sucre sel cafe the riz pates farine viande poulet boeuf poisson thon tomate tomates pomme pommes orange oranges dattes legumes fruits fromage beurre yaourt jus savon shampoing lessive parfum creme
robe chemise pantalon chaussure chaussures jupe veste costume sac montre bijou bijoux tapis meuble meubles chaise lit armoire lampe television ordinateur imprimante clavier souris ecran batterie chargeur
voiture camion moto pneu pneus essence gasoil gazole carburant peage parking autoroute train taxi bus avion billet voyage repas restauration ticket tickets cadeau cadeaux noel fete ramadan aid pro mini maxi super
cpam caf msa cipav agirc arrco opco pole emploi cnas casnos cnr amo cimr cnops dgi dgfip insee ires cea mutualite dentiste ophtalmologue radiologie analyse analyses laboratoires ordonnance consultation chirurgie
diagnostic diagnostics diagnosis traitement traitements treatment pathologie pathologies antecedents allergie allergies medicament medicaments medication symptome symptomes
detache detachee permanent permanente temporaire occasionnel saisonnier contractuel contractuelle interimaire cadre ouvrier ouvriere apprenti apprentie chauffeur gardien vendeur vendeuse caissier caissiere serveur serveuse cuisinier
magasinier mecanicien electricien plombier macon menuisier peintre soudeur infirmier infirmiere ingenieur architecte avocat notaire professeur enseignant enseignante secretaires assistante commerciale responsable superviseur manager
inventory revenue revenues expense expenses payable payables receivable receivables equity asset assets liability liabilities depreciation supplies wages tax taxes sales purchase purchases goods freight utilities insurance interest dividend dividends
honoraires honoraire recu recus emis emise caution cautions remb rgt rglt regl reglt vrst vrt chq chqs cheq prlv retrait especes numeraire apport apports quittance indemnisation dommages amende amendes majoration ristourne escompte agios interets
loyers fermage redevance abonnement abonnements vignette timbre timbres enregistrement deplacement deplacements hebergement restauration carburants fournitures materiel outillage mobilier entretien reparation reparations telephonie internet
comptables auditeur juriste consultant consultante analyste developpeur technicienne ouvriers chef cheffe adjointe assistante coordinateur coordinatrice animateur animatrice educateur formateur formatrice livreur coursier nettoyage menage securite
pilote steward hotesse docteur docteure maitre gerance directeurs cadres mecanique electricite plomberie nettoyeur manutentionnaire operateur operatrice conducteur conductrice receptionniste standardiste
male female masculin feminin homme hommes garcon garcons fille filles bebe adulte adultes senior junior mariee maries celibataire celibataires divorce divorcee divorces concubin pacse pacsee sexe
tunisien tunisienne algerien algerienne marocain marocaine libyen libyenne mauritanien mauritanienne egyptien egyptienne francais francaise syrien syrienne libanais libanaise jordanien jordanienne palestinien palestinienne irakien irakienne saoudien saoudienne
tunisian algerian moroccan libyan mauritanian egyptian sudanese french syrian lebanese jordanian palestinian iraqi saudi kuwaiti qatari emirati bahraini omani yemeni somali comorian djiboutian british american german italian spanish indian
polo tshirt shirt sweat pull gilet short bermuda jogging legging basket baskets sandale sandales ceinture foulard casquette chapeau slip boxer pyjama manteau blouson denim
desktop tokens token threads thread allowed packet connections connection memory workers worker cache queue buffer pool capacity concurrency depth
ii iii iv vi vii viii ix xi xii xiii xiv xl xxl
repasseuse coupeur coupeuse controleur controleuse qualite tourneur fraiseur gouvernante gouvernant grutier couturier couturiere brodeur brodeuse coiffeur coiffeuse boulanger patissier boucher jardinier concierge surveillant surveillante
veterinaire dentaire pharmacien pharmacienne kine logisticien statisticien informaticien webmaster graphiste acheteur acheteuse vendeurs chargee charge chargé demarcheur ouvrage oeuvre
acpte restitue restituee epargne kilometre kilometres annule annulee valide validee rejete rejetee demissionnaire demission licencie licenciee logistique engin engins gsm iqama emirates dob ssn chambre appartement marbre villa studio terrain local
required optional facultatif facultative obligatoires mandatory absent absente malade reporte reportee paye payee payes impaye impayee impayes solde soldee regle reglee encaisse encaissee verse versee retenu retenue
opus sonnet haiku docs gpt gemini copilot signs rise rises offers talks announced minister traffic resumes nominations river corps committee
coupe droite droit delave manche manches court courte courtes longue longues long jetable transparent dalle naturel naturelle anthracite anis etoile sachet planche olivier massif imprime uni raye brode
senegalais senegalaise malien malienne ivoirien ivoirienne camerounais camerounaise nigerien nigerienne belge suisse espagnol espagnole italien italienne allemand allemande turc turque sudanais soudanais soudanaise koweitien qatarien emirien omanais yemenite somalien comorien djiboutien
enfant enfants fraise fraises vanille chocolat basmati carrelage muret seche fourre porte cle cles pratique cas filet terre etui housse gant gants
rdv planning soir ouverture fermeture arrivee tardive signed jacket oversize rope coiffure seminaire atelier reunion trio
maire receveur procureur prefet gouverneur inspecteur inspectrice commissaire juge greffier huissier percepteur doyen recteur proviseur principal censeur consul ambassadeur colonel commandant capitaine lieutenant adjudant caporal
sergent omda wali caid cadi cure imam conservateur tresorier tresoriere payeur ordonnateur liquidateur syndic mandataire administrateur administratrice rapporteur batonnier depute senateur chancelier intendant travaille scheduling
accountant buyer driver cleaner nurse teacher engineer technician secretary receptionist guard waiter cashier supervisor foreman welder electrician plumber mechanic storekeeper salesman salesperson analyst auditor operator officer chief executive
director cariste depot nuit admis admise ajourne regles greffiere proviseure hospitalise boursier beneficie nageur sauveteur ferie separation conferences chien ceremonie deglet recycle storage trash waste dust garbage linux fresh folder tea
apres quotidien sourate surah verset mosque esplanade district faculte campus phenomene role diplome commentaire extension missing voir expedition mur dallage dalle calcaire marbre granit reconstituee carrelage parement moellon enduit teinte couleur coloris satinee mate brillante peinture jante alu pouces jupe plissee plisse bootcut stretch denim
delave ourlet manche manches chemise pantalon robe pull veste ceinture chaussure chaussures semelle cachet tampon signature approuve yyyy aaaa sans avec enfant enfants celibataire divorce divorcee veuf veuve pacse familiale familial matrimoniale matrimonial conjugale conjugal deux trois quatre cinq six huit neuf dix pose depose fourniture pierres apprentissage decede decedee wheel vivant
army terminal retries retry timeout length width height limits rate biology science studies orders server host port version branch build release staging production
tunis ariana manouba sfax sousse nabeul hammamet bizerte gabes gafsa kairouan kasserine kebili medenine monastir mahdia siliana tataouine tozeur zaghouan beja jendouba djerba tunisie
alger oran constantine annaba blida setif batna tlemcen bejaia algerie casablanca rabat fes marrakech tanger agadir meknes oujda kenitra tetouan maroc tripoli benghazi misrata libye nouakchott nouadhibou mauritanie
caire alexandrie gizeh egypte khartoum soudan beyrouth saida liban damas alep homs syrie amman irbid jordanie jerusalem gaza ramallah palestine bagdad bassorah erbil mossoul irak koweit doha qatar dubai sharjah
emirats manama bahrein mascate oman sanaa yemen djeddah medine mecque dammam arabie moroni comores djibouti mogadiscio somalie
marseille toulouse nice nantes montpellier strasbourg bordeaux lille rennes reims toulon grenoble dijon angers nimes villeurbanne etienne-du belgique suisse canada espagne italie allemagne londres bruxelles geneve
hassi medinaceli zone industrielle nord-sud
a about above accept access account accounts act add address after again against all allow also always am and announcement any api app apply april are area as ask attached attention available away back bad be because been before best better big black blue board body book both box brand break bring building built business but buy by call
can cannot car care carefully change changed changes check children christmas class clean clear click close code color come comment coming communications complete conference confidential confirm continue control cool copy corp could country county course cover create customer data database day days dear default delete department description design desk development
did different directly do does dollar done down dream drive drop early east easy edit else end energy enjoy enough enter error even event ever every everyone everything example excellent exit extra face fact false family far fast feature field file files fill final find fire first flight food for forever found free fun further future game get gift give global go god good got government great green
had half hand happy hard has have he health hear heart hello help her here high him his history hold holiday hope hot house how i if important in inc include index input insert inside instead interest interested into it item its job join just keep key kids kind know large last late law learn leave left less let letter level life light like limit line link list little live long look love low made mail main make man management manager
many market may me mean meeting men menu met midnight mind minutes mobile model modern money more morning most move movie much music must my need network never new news next nice night nor not nothing now number of often oh ok old on once one online only open or order other our out outside over own package paid paper party pass password past people perfect performance personal phone photo picture plan play please
post power practice present press price print private problem process product products program project property provide purpose put quality question quick quite radio read ready real really reason receive red remember remove rent reply request require research resource responsible restaurant result results return right road room rows rule run safe safety sale sales same save say school science score screen search season second section security see select self sell send server set several shall share she ship shop short should show side simple since single size small
so soft software some someone something soon sorry sort sound source south space special sport staff standard star start state states statement stay step still stock stop store story strong student studio stupid subject such summer super supply support sure system systems take taken talk task tax team tell terms test text than thank thanks that the their them then there these they thing things think this those three through time tip title to today together told tomorrow tonight too tool top totally touch town track trade training travel trip true try turn two under understand united until up update upon us use used user using value vary very via video view visit voice volume vote wait walk
want war warning was watch water way we web website weekend welcome well west what when where whether which while white who whole why will win window winter with within without woman women wonderful word words work working world worst would write wrong yes yet you young zip
""".split())
# Before a street, a school or a saint the given name is a place: "RUE PIERRE CURIE", "SAINT DENIS".
PLACE_BEFORE = set("rue avenue av boulevard bd bvd place square allee impasse route quai cite cité residence immeuble lycee ecole college stade hopital mosquee gare eid aid laylat "
                   "hassi saint sainte st san santa port ile lac institut universite université aeroport oued djebel jebel hay dar bab ras army souk souq jabal mount wadi umm ain sidi masjid burj port rabi dhu dhul jumada".split())
# "HOTEL YASMINE", but "FRAIS HOTEL ROUSSEL SOPHIE"
SHOP_BEFORE = set("deglet ste sté societe société ets etablissement etablissements établissements entreprise eau clinique boutique hotel cafe salle pharmacie restaurant patisserie complexe centre "
                  "fondation theatre cinema maison banque plage".split())
PARTICLES = set("abd abdel abdul mint ben bin ibn abou abu aboul bou bel el al ait ould oum abi beni da de del della des di dos du la le van von der mc mac o d l san bint bent haj hadj hajj sidi cheikh dar".split())
SHORT = set("ba sy ly ka aw".split())   # family names of two letters: "BA MAMADOU"
NOT_IN_CAPITALS = {"max", "liban", "basel", "nancy"}   # maximum, Lebanon, two towns
BEFORE_AL = {"selon", "via", "canal", "chaine", "radio"}   # "Selon Al-Jazeera"; "VIREMENT VIA KARIM ZOUARBI" has a name
NOT_ALONE = {"said", "slim", "mabrouk", "mouloud", "ramadan", "islam"}   # a word, a cut of trousers, a feast
LITTLE = set("de da del della des di dos du la le van von der d l si".split())
_ACCENTS = dict(zip("àáâãäåçèéêëìíîïñòóôõöùúûüýÿ", "aaaaaaceeeeiiiinooooouuuuyy")) | {"œ": "oe"}
# "CHERNOUFI.pdf" ends a name, "MZOUGHI.nadia@" does not
_END = r"(?![\w@]|['’]\w|\.(?!(?:pdf|docx?|odt|xlsx?|ods|csv|txt|jpe?g|png|zip|PDF|DOCX?|ODT|XLSX?|ODS|CSV|TXT|JPE?G|PNG|ZIP)(?!\w))\w)"
_UP = r"[A-ZÀ-ÖØ-ÞŒŸ](?:['’\-]?[A-ZÀ-ÖØ-ÞŒŸ])*" + _END
_TITLE = r"(?:[A-ZÀ-ÖØ-ÞŒŸ][a-zà-ÿœ]+|[A-Z]['’][A-ZÀ-Ý]?[a-zà-ÿœ]{2,})(?:['’\-][A-ZÀ-ÖØ-ÞŒŸ]?[a-zà-ÿœ]{2,}|-[A-ZÀ-ÖØ-ÞŒŸ]?[a-zà-ÿœ])*" + _END
_CELL = rf"(?:{_UP}|{_TITLE})(?: (?:{_UP}|{_TITLE})){{0,2}}"
_RUN = re.compile(rf"(?<![^\W\d])(?<![&'’@.#\-])(?:{_UP}|{_TITLE})(?:[ \u00a0]{{1,2}}(?:{_UP}|{_TITLE}))*")
_AFTER_CUE = re.compile(rf"(?:(?:de la|de|du|al|el|ben|bin|van|von)[ \u00a0]|d['’]|(?:al|el)-)?(?:{_UP}|{_TITLE})(?:[ \u00a0]{{1,2}}(?:{_UP}|{_TITLE}))*")
_NEXT_CELL = r"(?:[\"']?[ \u00a0]?[,;|\t/][ \u00a0]?[\"']?|[ \u00a0]{2,20}|[ \u00a0]\(|</t[dh]>\s{0,9}<t[dh][^<>]{0,40}>)"
_COLUMNS = re.compile(rf"(?<![^\W\d])(?<![&’@./#\-])(?<!\w')(?=({_CELL}){_NEXT_CELL}({_CELL})(?:[\"']?[ \u00a0]?(?:[,;|\t\n()]|$)|[ \u00a0]{{2}}|</t| (?:MR|MRS|MS|MISS|MME|MLLE)(?!\w)))")
_FULL = re.compile(rf"(?<![\w&'’@.#\-])(?=({_TITLE})((?:[ \u00a0](?:(?:de|du|la|le|La|Le|De|Abdel|Abdul|Abu|Abou|Ben|Bin|Bou|Bel|El|Al|Ould|Ait|Aït|ben|el|al|bin|van|von|der|den|di|ould|mint) ){{0,2}}{_TITLE}){{1,2}}))")
# "Dalal bint Hazza Al-Fadhli", "Cheikh Ould El Bechir"; "Kanaan Al-Shawwa"
_AL = r"(?:(?:Al|El|AL|EL|al|el)(?:-|[ \u00a0]))"
_SON_OF = re.compile(rf"(?<![\w&'’@./#\-])({_TITLE})((?:[ \u00a0]{_TITLE}){{0,2}})(?:[ \u00a0](?:bin|bint|ibn|ould|mint|wuld|Bin|Bint|Ibn|Ould|Mint|Wuld)[ \u00a0]{_AL}?{_TITLE}(?:[ \u00a0]{_AL}?{_TITLE}){{0,2}})+")
_AL_NAME = re.compile(rf"(?<![\w&'’@./#\-])({_TITLE})((?:[ \u00a0]{_TITLE}){{0,3}})[ \u00a0](?:Al-|El-|Al[ \u00a0]|El[ \u00a0]|al-|el-){_TITLE}(?!-)")
# "Bonjour Virginie,", "Merci, Sophie"; "rib de samia ben salah"
_HELLO = re.compile(rf"(?<![^\W_])(?i:hi|hello|dear|hey|bonjour|bonsoir|salut|slt|coucou|ch[eè]re?|salam|merci|cordialement|thanks|thank you|(?:best |kind )?regards|cdt|bien [àa] vous)(?:[ \u00a0]|,[ \u00a0]?\n?|\n)({_TITLE})(?=[ \u00a0]?(?:[,!.?\n]|$))")
_OF = re.compile(r"(?<![^\W_])(?i:rib|iban|compte|paie|salaire|cin|num[ée]ro|n°|num|tel|t[ée]l|gsm|adresse|matricule|dossier) (?:de|d') ?([a-zà-ÿœ\-]{3,})((?: (?:ben|bin|bint|ould|el|al|bel))?) ([a-zà-ÿœ\-]{3,})(?!\w)")
_SIDI = re.compile(rf"(?<!\w)SIDI[ \u00a0](?:OULD|MINT)[ \u00a0](?:(?:EL|AL)[ \u00a0\-])?{_UP}")   # Mauritania; "SIDI BOUZID" is a town
_WORD = re.compile(r"[^\s]+")
_ELIDED = re.compile(r"^[dl]['’]")
_PART = re.compile(r"[^\-]+")
_SELF = r"(?:(?:du|de la|de l.) ?(?:candidate?|agent|demandeur|d[ée]clarante?|assur[ée]e?|locataire|propri[ée]taire|vendeur|acheteur|acqu[ée]reur|stagiaire|[ée]tudiante?|passager|abonn[ée]e?|adh[ée]rente?|porteur|m[ée]decin|directeur|signataire|p[èe]re|m[èe]re|conjointe?|enfant|tuteur|tutrice|g[ée]rante?|responsable|patiente?|[ée]l[èe]ve|contact|salari[ée]e?|employ[ée]e?|titulaire|cliente?|b[ée]n[ée]ficiaire))"
_IS = r"[\"']?[ \u00a0\t]{0,30}[:=][ \u00a0\t]{0,12}(?:\n[ \u00a0\t]{0,12})?[\"']?"
# "Mme ", "M. ", "née ": a name follows, a single word too. "M" and "DR" without a full stop are a size and a debit: "TUBE 20 MM ACIER"
_TITLED = re.compile(
    r"(?<!\w)(?:(?:(?<!\.)(?:M|MM|MR|MME|MLLE|DR|ME|PR|Mr|Mme|Mlle|Dr)\.(?=[^\W\d_][^\W\d_])|(?:M\.|MM\.|DR\.|ME\.|PR\.|(?:Mr|Mrs|Ms|Mme|Mlle|Melle|Dr|Pr|MME|MLLE|MELLE|MR|MRS|Mmes|MMES)\.?|(?:VIR(?:EMENT)?|INST|RECU|PAR|DE|CHEZ|ORDRE|LOYER|SALAIRE) M)[ \u00a0]{1,2}(?:[A-Z]\.[ \-]?){0,2})|"
    r"(?:(?i:n[ée]e|[ée]pouse|[ée]p\.|veuve|vve)|EP|Ep)[ \u00a0]{1,2}|(?:salari[ée]e?|employ[ée]e?)[ \u00a0]|S21\.G00\.30\.00[1-4],')")
_LAWYER = re.compile(r"(?<!\w)Me\.?[ \u00a0]")
_LINE_END = re.compile(r"[ \u00a0\t]{0,30}(?:\n|$)")
_AND = re.compile(rf"[ \u00a0]?(?:,|et|ET|&)[ \u00a0]({_UP}|{_TITLE})")
_MAIDEN = re.compile(rf"(?<![\w&'’@./#\-])({_UP})[ \u00a0](?:(?i:[ée]p\.|[ée]pouse|n[ée]e|veuve|vve)|EP)[ \u00a0]{{1,2}}(?={_UP}|{_TITLE})")
_FILE = re.compile(r"(?<![\w.@\-])(?=[^_\-]{1,40}[_\-])([^\W_][\w\-]{3,100})(?=\.(?:pdf|docx?|odt|xlsx?|ods|csv|txt|jpe?g|png|zip|PDF|DOCX?|ODT|XLSX?|ODS|CSV|TXT|JPE?G|PNG|ZIP)(?!\w))")   # "Contrat_MARZELLE_Julie.docx"
_LONG_TITLE = re.compile(r"(?<!\w)(?i:madame|monsieur|mademoiselle|docteur|ma[iî]tre)[ \u00a0]{1,2}")
# "Nom : ", "Prénom      : ", "nom": "
_NAMED = re.compile(r"(?<!\w)(?i:(?:noms?(?:\(s\))?(?:[ ,]{1,2}(?:et )?pr[ée]noms?(?:\(s\))?| de famille| de jeune fille| de naissance| marital| patronymique| d'usage| d'[ée]pouse| complet)?|pr[ée]noms?(?:\(s\))?(?:[ ,]{1,2}(?:et )?noms?)?)(?: " + _SELF + r")?|"
                    r"(?:full|last|first|given|sur|family|employee|customer|patient|student)[ _\-]?names?)" + _IS)
_LABELLED = re.compile(r"(?<!\w)(?i:(?<![^\W\d_] )names?(?=[\"']?[ \t]{0,30}:)|(?:salari|employ|assur)[ée](?:e|\(e\)|[.·]e)?|employee|[ée]poux|[ée]pouse|conjointe?|patiente?|[ée]l[èe]ve|[ée]tudiante?)" + _IS)
_NAMED_ROW = re.compile(rf"(?<![^\n])(?i:noms?|pr[ée]noms?)[ \u00a0]?\t({_CELL})(?=[ \u00a0]?(?:\n|$))")   # a table of two columns
# "Titulaire : ", "Client : ": a person or a company, so one word is not enough
_PARTY = re.compile(r"(?<![^\W_])(?i:titulaire(?: du compte| de la carte)?|b[ée]n[ée]ficiaire|beneficiary|account name|g[ée]rante?|signataire|signature(?: (?:du|de) [\w']{3,12})?|"
                    r"visa (?:du|de la) [\w']{3,12}|locataire|cliente?)" + _IS)


def _fold(word: str) -> str:
    return "".join(_ACCENTS.get(c, c) for c in word.lower())


def _given(word: str) -> bool:
    """ "NADIA", "JEAN-PIERRE", "Jérôme"."""
    return any(m.group() in GIVEN for m in _PART.finditer(_fold(word)))


def _free(word: str) -> bool:
    """A word that can be a family name: not an everyday one, not an abbreviation of two letters."""
    folded = _ELIDED.sub("", _fold(word))   # "D'OUVRAGE"
    return (len(folded) > 2 or folded in SHORT) and folded not in WORDS and folded not in PARTICLES


def _family(cell: list[str]) -> int:
    """How many words of a cell can be a family name of four letters or more."""
    return sum(len(w) > 3 and w.isupper() and _free(w) for w in cell)


def _words(text: str, start: int, end: int) -> list[tuple[int, int, str]]:
    return [(start + m.start(), start + m.end(), m.group()) for m in _WORD.finditer(text[start:end])]


def _given_at(words: list[tuple[int, int, str]], k: int) -> bool:
    """A given name, the second half of one, or the father's: "ABDEL RAHMAN", "MOHAMED OULD SIDI"."""
    if _given(words[k][2]):
        return True
    before = _fold(words[k - 1][2]) if k > 0 else ""
    return (before in ("abdel", "abdul") and _free(words[k][2])) or (before in ("ould", "mint") and _fold(words[k][2]) == "sidi")


def _beside(words: list[tuple[int, int, str]], i: int) -> tuple[int, int]:
    """The family name around the given name words[i]: (first, last) word. One before it, "HONORAIRES GABSI MONCEF" has a label
    too, and one after it if there is none before."""
    first = last = i
    k, family = i - 1, False
    while k >= 0 and i - k <= 4 and words[k][2].isupper():
        given = _given_at(words, k)
        if given or (_free(words[k][2]) and not family):
            first = k
            family = family or not (given or _fold(words[k][2]) in ("med", "mhd", "mohd"))   # "MED ALI BEN ROMDHANE"
        elif _fold(words[k][2]) not in PARTICLES:
            break
        k -= 1
    before = first < i
    # its particles: "BEN AMOR ZIED", "DE LA ROCHE HUGO"; "SALAIRE DE NADIA" has none
    k = first - 1
    while k >= 0 and first - k <= 3 and words[k][2].isupper() and _fold(words[k][2]) in PARTICLES and (before or _fold(words[k][2]) not in LITTLE):
        k -= 1
    first = k + 1
    k = i + 1
    whole = i == 0 and len(words) == 3   # "MOHAMED SLAHEDDINE GHARSALLAH", not "WALID TRABELSI VALIDE LE 12/11"
    while k < len(words) and k - i <= 9:   # "FAISAL BIN TURKI BIN FAHD AL OTAIBI"
        given = _given_at(words, k)
        if given or (_free(words[k][2]) and words[k][2].isupper() and (not family or whole)):
            last = k
            family = family or not given
        elif _free(words[k][2]) and not family and k + 1 < len(words) and words[k + 1][2].isupper() and _free(words[k + 1][2]):   # "Mohamed Slaheddine GHARSALLAH"
            last = k + 1
            break
        elif _fold(words[k][2]) not in PARTICLES:
            break
        k += 1
    return first, last


def _name_end(text: str, start: int, end: int, least: int, capitals: bool) -> int:
    """After a label: where the name ends, 0 if the words are none. capitals: it must have a word in capitals."""
    last = count = titles = families = 0
    for _, e, w in _words(text, start, end)[:10]:
        if _fold(w) in PARTICLES and not _given(w):
            continue
        if _fold(w) in WORDS or not (_free(w) or _given(w)) or (capitals and titles and not _given(w)) or (families > 1 and not _given(w)):
            break
        last, count, titles, families = e, count + 1, titles + (not w.isupper()), families + (not _given(w))
    if count < least or capitals and not any(len(w) > 1 and w.isupper() for w in text[start:last].split()):
        return 0
    return last


def find_latin_names(text: str) -> list[tuple[int, int, bool]]:
    """(start, end, strong) of each name."""
    out = []
    for m in _RUN.finditer(text):
        words = _words(text, m.start(), m.end())
        if not any(len(w[2]) > 1 and w[2].isupper() for w in words):
            continue
        done = -1
        for i in range(len(words)):
            w = _fold(words[i][2])
            if i <= done or not _given_at(words, i) or w in WORDS or (w in NOT_IN_CAPITALS and words[i][2].isupper()):
                continue
            after = _fold(words[i + 1][2]) if i + 1 < len(words) else ""
            if (w == "jean" and after == "slim") or (w == "slim" and (after == "fit" or i > 0 and _fold(words[i - 1][2]) in ("chemise", "pantalon", "coupe"))):   # clothes
                done = i + 1
                continue
            first, last = _beside(words, i)
            before = _fold(words[first - 1][2]) if first else ""
            others = [_fold(words[k][2]) for k in range(first, last + 1) if k != i]
            if all(o in LITTLE or o in ("el", "al") for o in others) or before in PLACE_BEFORE or (before in SHOP_BEFORE and first == i) or _fold(words[first][2]) in PLACE_BEFORE:
                continue
            if not any(words[k][2].isupper() for k in range(first, last + 1)):   # "Nadia Mzoughi": names.py
                continue
            out.append((words[first][0], words[last][1], True))
            done = last
        # "AVANCE NADIA 200"
        place = done >= 0
        for start, end, word in words:
            w = _fold(word)
            place = place or w in PLACE_BEFORE or w in SHOP_BEFORE
            if not place and word.isupper() and len(w) > 3 and w in ARABIC and w not in WORDS and w not in NOT_ALONE and w not in NOT_IN_CAPITALS:
                out.append((start, end, False))
    for m in _MAIDEN.finditer(text):   # "BELKADHIRA ép. HAMZOUI Nassima"
        if len(m.group(1)) > 2 and _free(m.group(1)):
            out.append((m.start(1), m.end(1), True))
    for m in _FILE.finditer(text):
        for start, end, strong in find_latin_names(re.sub(r"[_\-]", " ", m.group(1))):
            out.append((m.start(1) + start, m.start(1) + end, strong))
    for m in _FULL.finditer(text):   # "Étienne Dumont", "Loubna Ben Salah", "Audrey de La Roche"
        given = _fold(m.group(1))
        if given not in WORDS and given not in ("badr", "jihad") and all(p.group() in GIVEN for p in _PART.finditer(given)) and all(_fold(w) in PARTICLES or _free(w) for w in m.group(2).split()):
            out.append((m.start(1), m.end(2), True))
    for m in _HELLO.finditer(text):
        if _given(m.group(1)) and _fold(m.group(1)) not in WORDS:
            out.append((m.start(1), m.end(1), True))
    for m in _OF.finditer(text):
        if _given(m.group(1)) and _fold(m.group(1)) not in WORDS:
            out.append((m.start(1), m.end() if _free(m.group(3)) else m.end(1), True))
    for m in _SIDI.finditer(text):
        out.append((m.start(), m.end(), True))
    for rx in (_SON_OF, _AL_NAME):
        for m in rx.finditer(text):
            before = [_fold(w) for w in (m.group(1) + m.group(2)).split()]
            if all(w not in WORDS and w not in PLACE_BEFORE and w not in SHOP_BEFORE and (rx is _SON_OF or w not in PARTICLES and w not in BEFORE_AL) and w[:3] != "al-" and w[:4] != "ash-" for w in before):
                out.append((m.start(), m.end(), True))
    for m in _COLUMNS.finditer(text):   # "MZOUGHI;NADIA;1200", "MZOUGHI, Nadia", "NADIA","MZOUGHI"
        one, two = m.group(1).split(), [w for w in m.group(2).split() if _fold(w) not in ("mr", "mrs", "ms", "miss", "mme", "mlle")]   # "TAZI/LOUBNA MRS"
        if not any(len(w) > 1 and w.isupper() for w in one + two) or any(_fold(w) in WORDS and _fold(w) not in PARTICLES for w in one + two):
            continue
        if any(_given(w) for w in one + two) and _family(one) + _family(two) > 0:
            out.append((m.start(1), m.end(1), True))
            out.append((m.start(2), m.end(2), True))
    for m in _NAMED_ROW.finditer(text):
        if not any(_fold(w) in WORDS and _fold(w) not in PARTICLES for w in m.group(1).split()):
            out.append((m.start(1), m.end(1), True))
    for cue, least, capitals in ((_TITLED, 1, False), (_LAWYER, 1, True), (_LONG_TITLE, 1, False), (_NAMED, 1, False), (_LABELLED, 1, True), (_PARTY, 2, True)):
        for m in cue.finditer(text):
            run = _AFTER_CUE.match(text[m.end():m.end() + 120])
            end = _name_end(text, m.end(), m.end() + run.end(), least, capitals) if run else 0
            if end and "\n" in m.group() and not _LINE_END.match(text[end:end + 40]):   # an empty form: "Nom :\nFonction :", "Nom :\nCachet et signature"
                end = 0
            if end:
                out.append((m.end(), end, True))
            several = end > 0 and (m.group()[:3] in ("MM.", "MM ") or m.group()[:4].lower() == "mmes")
            while several:   # "MM. KOWALSKI, NOWAK et PERRIN"
                more = _AND.match(text[end:end + 60])
                several = more is not None and _free(more.group(1))
                if several:
                    out.append((end + more.start(1), end + more.end(1), True))
                    end += more.end(1)
    return out
