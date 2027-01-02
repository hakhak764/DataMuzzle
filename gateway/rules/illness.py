# SPDX-License-Identifier: MIT
"""Illnesses, operations and treatments, in French, Arabic and English. Off by default: an AI can't answer a medical question when it doesn't
see the illness.

Three ways to know one. Its name, when the name means nothing else: "hépatite C", "epilepsy", "الربو". A word with other meanings (sugar,
heart, depression, stroke) after words that say it of a person: "elle souffre de", "عندها", "was diagnosed with". And the value of a label or
of a column: "Diagnostic :", "العلاج". Who it is said of makes no difference: "What is diabetes?" is hidden too.

The lists are the author's own, written without accents and with one form for each Arabic letter (see _fold). docs/35 says how they were checked.
"""
import re

_START, _STOP = r"(?<![^\W\d_])", r"(?![^\W\d_])"
_AR, _END = r"(?<![ء-ي])[وف]?(?:[بك]|لل?)?", r"(?![ء-ي])"


def _fold(text: str) -> str:
    """One form for each letter, and as long as the text: "Épilepsie" and "epilepsie", "الأنيميا" and "الانيميا"."""
    low = re.sub("[éèêë]", "e", re.sub("[àâä]", "a", re.sub("[îï]", "i", re.sub("\u0130", "I", text).lower())))
    low = re.sub("[ôö]", "o", re.sub("[ûùü]", "u", re.sub("ç", "c", re.sub("[’‘`´]", "'", low))))
    low = re.sub("[أإآٱ]", "ا", re.sub("ة", "ه", re.sub("[ىی]", "ي", low)))
    return re.sub("ک", "ك", re.sub("[\u2010\u2011]", "-", low))


def _read(text: str) -> str:
    """A text in JSON or in source code, with its "\\n", "\\t" and "\\"" read as what they stand for, and as long as it was."""
    if "\\" not in text:
        return text
    out = re.sub(r"(?<=\\)n", "\n", re.sub(r"(?<=\\)t", "\t", re.sub(r"(?<=\\)r", "\r", text)))
    return re.sub(r"\\(?=\\*[\n\t\r\"])", " ", out)


def _any(words: str) -> str:
    """The words of a list: one a line, or with two spaces between them."""
    return "(?:" + "|".join(x.replace("oe", "(?:oe|œ)") for x in re.split(r"\s{2,}", words.strip())) + ")"


# ---------------------------------------------------------------- parts of the body
_BODY_FR = _any("""coeur  reins?  foie  poumons?  sein  seins  dos  genoux?  hanches?  cou  colon  estomac  intestins?  rectum  prostate  thyroide  uterus  ovaires?  vessie
    cerveau  crane  colonne(?: vertebrale)?  vertebres?  epaules?  chevilles?  poignets?  coudes?  mains?  pieds?  jambes?  bras  femur  tibia  bassin  col(?: du femur| de l'uterus)?
    peau  os  sang  moelle(?: osseuse| epiniere)?  pancreas  rate  vesicule(?: biliaire)?  appendice  amygdales  oreilles?  yeux  oeil  retine  cornee  cataracte  gorge  larynx
    oesophage  bouche  dents?  nerfs?  nerf sciatique  ligaments?(?: croises?)?  menisque  tendons?(?: d'achille)?  varices  hernie  canal carpien  hemorroides  voies urinaires  ventre  tete
    poitrine  thorax  testicules?  artere  arteres  aorte  valves?  coiffe des rotateurs""")
_ADJ_FR = _any("""etranglee?s?  perforee?s?  compliquee?s?  infectee?s?  chroniques?  aigue?s?  severes?  graves?  legeres?  moderees?  avancee?s?  benin  benigne  maligne?s?  metastatiques?  invasifs?  invasive  bilaterale?s?  gauche  droite?
    terminale?  recidivante?  resistante?  virale?s?  bacterienne?s?  pulmonaires?  renale?s?  cardiaques?  hepatiques?  cutanee?s?  osseu(?:x|ses?)  gastriques?  urinaires?  digesti(?:f|ve)s?
    intestinale?s?  cerebrale?s?  thyroidiens?  thyroidiennes?  mammaires?  ovariens?  ovariennes?  uterins?  uterines?  lombaires?  cervicale?s?  discale?s?  inguinale?s?  hiatale  ombilicale
    musculaires?  articulaires?  respiratoires?  veineu(?:x|ses?)  arterielle?s?  auto-?immunes?  genetiques?  hereditaires?  congenitale?s?  inflammatoires?  infectieu(?:x|ses?)  allergiques?
    nerveu(?:x|ses?)  psychiques?  psychiatriques?  psychologiques?  mentale?s?  mentaux  anxieu(?:x|ses?)  bipolaires?  obsessionnels?  compulsifs?  depressifs?  alimentaires?  cognitifs?
    neurologiques?  neurodegeneratives?  rhumatoide  rhumatismale?s?  ankylosante  vertebrale?s?  faciale?  infantile  gestationnel  insulino-?dependante?  myeloide  lymphoide  lymphoblastique
    hodgkinien  sanguine?s?  vasculaires?  coronarienne?s?  ischemiques?  hemorragiques?  ulcereu(?:x|se)  cancereu(?:x|ses?)  cerebro-?spinale  oculaires?  auditi(?:f|ve)s?  visuelle?s?  moteurs?
    motrices?  physiques?  rares?  orphelines?  nosocomiale  opportuniste  incurable  coeliaque  musculo-?squelettiques?  biliaires?  thoraciques?  abdominale?s?  rhumatologiques?  dermatologiques?  hormonale?s?
    en plaques  du voyageur  post-?traumatique  post-?partum  d'angoisse  de panique""")
_ORGAN_ADJ_FR = _any("""pulmonaires?  renale?s?  cardiaques?  hepatiques?  cutanee?s?  osseu(?:x|ses?)  gastriques?  urinaires?  digesti(?:f|ve)s?  intestinale?s?  cerebrale?s?  thyroidiennes?  mammaires?  ovariennes?  uterines?  lombaires?  cervicale?s?  discale?s?  musculaires?  articulaires?
    respiratoires?  veineuses?  arterielle?s?  vertebrale?s?  faciale?s?  vasculaires?  coronariennes?  oculaires?  auditi(?:f|ve)s?  visuelle?s?  motrices?  biliaires?  thoraciques?  abdominale?s?  dermatologiques?  bariatriques?  gynecologiques?  orthopediques?""")
_TAIL_FR = (rf"(?:[ -](?:{_ADJ_FR}|(?:mta3|ta3|dyal) (?:el |l)?(?:s[ae]?der|colon|kolon|rya|kebda|dam|jeld|mo5|prostate|3dham)|(?:de )?type (?:\d|i{{1,3}})|(?:de |au |en )?(?:stade|grade) (?:\d|i{{1,3}}v?|iv)|(?:en )?phase \w{{1,9}}|(?:de la|du|des|de l'|de|d'|au|aux|a la|a l'|dans la|dans le) ?{_BODY_FR}|"
            rf"de l'enfant|\[?[lcts]\d(?:[ -]?[lcts]?\d)?\]?|[a-e](?= *(?:$|[.,;:)\n]))){_STOP}){{0,4}}")
_BODY_EN = _any("""heart  cardiac  kidneys?  renal  liver  hepatic  lungs?  pulmonary  breast  back  spinal cord  spinal  spine  knees?  hips?  neck  colon  bowel  stomach  gastric  intestinal  prostate  thyroid
    uterine  ovarian  cervical  bladder  brain  skull  shoulder  ankle  wrist  elbow  foot  leg  arm  skin  bones?  blood  pancreatic  pancreas  gallbladder  gall  bile  throat  ear  eye  retina
    esophageal  oesophageal  rectal  colorectal  testicular  mouth  nerve  sinus  chest  pelvic  urinary(?: tract)?  joints?  muscle  tooth  gum  valve  coronary  vascular  mental(?: health)?
    head  hearing  sleep(?:ing)?  eating  mood  personality  anxiety  bipolar  panic  thought  learning  autoimmune  genetic  chronic  respiratory  digestive  hormonal  neurological  psychiatric""")
_BODY_AR = _any("""(?:ال)?(?:قلب(?! ال(?:صحراء|مدينه|عاصمه|حدث|معركه|بلد|بلاد|وطن|شركه|قريه|سوق|موازين|طاوله|نظام))|كلي|كليه(?! ال(?!يمني|يسري))|كليتين|كبد|رئه|رئتين|رئوي|ثدي|ظهر|ركبه|ركبتين|رقبه|قولون|معده|امعاء|مستقيم|بروستات[اه]?|غده(?: (?:ال)?(?:درقيه|كظريه|نخاميه))?|غدد(?: ال[ء-ي]+)?|رحم|عنق الرحم|مبيض|مبايض|مثانه)
    (?:ال)?(?:دماغ|مخ|راس|عمود الفقري|فقرات|كتف|كاحل|معصم|مرفق|يد(?! (?:العامله|العليا))|قدم|ساق|ذراع|فخذ|حوض|جلد|جلديه?|عظام|عظم|دم|نخاع(?: (?:ال)?(?:عظمي?|شوكي))?|بنكرياس|طحال|مراره|حلق|حنجره|لوزتين|لوز|اذن|عين(?! (?:دراهم|صالح|الدفلي|تموشنت|البيضاء|شمس|الحلوه|زغوان|الترك|وساره|امناس|سلطان|السخنه|الشق|العوده|اللوح))|عينين)
    (?:ال)?(?:عيون|شبكيه|قرنيه|مريء|فم|لثه|اسنان|اعصاب|عصب|عصبي|جيوب(?: ال[ء-ي]+)?|صدر|صدري|مفاصل|مفصل|عضلات|عضله القلب|عضلي|شرايين|شريان|اورده|صمام(?! (?:ال)?(?:غاز|ماء|مياه|امان|ضغط|بخار|زيت))|بول|بوليه?|مجاري البوليه|مسالك(?: البوليه)?|(?:بصر|سمع)(?! ب))
    (?:ال)?(?:سحايا|مناعه|غضروف|ديسك|زائده(?: الدوديه)?|زايده(?: الدوديه)?|دوديه|بواسير|خصيه|كلوي|كلويه|كبدي|قلبي|قلبيه|دماغي|دماغيه|معدي|جهاز ال(?:هضمي|تنفسي|عصبي|مناعي|بولي|تناسلي|حركي)|غشاء ال[ء-ي]+|بطانه الرحم)""")

_ORGAN_EN = "(?:heart|cardiac|coronary|kidneys?|renal|liver|hepatic|lungs?|pulmonary|respiratory|brain|bowel|stomach|gastric|thyroid|bladder|spinal|pancreatic|organ|birth|hernia|gallbladder|cataract)"

# ---------------------------------------------------------------- names that mean nothing else
# The endings that French and English share, with what stands before them where the ending is a common one: "faite", "home", "académie", "sympathie".
_GREEK = _any(r"""
    [a-z]{2,20}itis(?<!politis)  [a-z]{3,20}iasis  [a-z]{3,20}iases?  [a-z]{0,20}(?<!nost)algi[ae]s?  [a-z]{0,20}(?:an|leuc|leuk|glyc|sept|thalass|ur|uric|isch|tox|bacter|vir|lipid|cholesterol|cyth|kal|natr|calc|azot|albumin|vol|protein|globulin|bilirubin|hydr)a?emi(?:a|es?)  [a-z]{1,20}plasi[ae]s?  [a-z]{3,20}megal(?:y|ie)  [a-z]{3,20}plegi(?:as?|es?|cs?|ques?)
    [a-z]{3,20}ectom(?:y|ies?)  [a-z]{3,20}ostom(?:y|ies?)  (?:lob|trache|crani|thorac|episi|ligament)otom(?:y|ies?)  (?:colo|colono|endo|gastro|fibro|arthro|laparo|coelio|broncho|cysto|colpo|hystero)scop(?:y|ies?)  (?:angi|arthr|rhin|vertebr|abdomin|mamm)oplast(?:y|ies?)
    (?:[a-z]{4,12}-)?[a-z]{0,20}(?:gastr|enter|arthr|bronch|bronchiol|tendin|tendon|synov|sinus|cyst|nephr|laryng|pharyng|mening|encephal|myel|pancreat|prostat|conjonctiv|phleb|hepat|periton|appendic|diverticul|(?<![a-z])col|rectocol|cardi|(?<![a-z])uve|kerat|blephar|trache|(?<![a-z])ot|rhin|dermat|vagin|salping|metr|oesophag|neur|nevr|vascular|burs|capsul|epicondyl|(?<![a-z])mast|thyroid|parotid|orch|epididym|gingiv|stomat|amygdal|angiocol|spondylodisc|card|cellul|fasci|adenoid|scler|labyrinth)ites?
    [a-z]{0,20}(?:blast|gli|sarc|carcin|aden|mening|lymph|melan|myel|lip|fibr|angi|neur|chondr|oste|terat|papill|hemat|mesotheli|germin|ependym|cyt|granul|cholesteat|hepat|nephr|semin|trach|glauc|condyl)om(?:as?|es?)
    [a-z]{0,20}(?:fibr|(?<=[a-z]{3})scler|cirrh|thromb|tubercul|sten|psych|neur|nevr|spondyl|arthr|myc|amyloid|dermat|kerat|acid|toxoplasm|echinococc|salmonell|brucell|listeri|histoplasm|aspergill|bilharzi|leishmani|legionell|sarcoid|necr|cyan|osteopor|lord|cyph|kyph|scoli|endometri|mucoviscid|nephr|silic|asbest|furuncul|parasit|mononucle|trypanosom|trichomon|agranulocyt|steat|exost|cyt|cet|pneumoconi|borreli|leptospir|rickettsi|ankyl)os(?:is|es?)
    [a-z]{0,20}(?:neur|nephr|retin|(?<![a-z])my|cardiomy|encephal|arthr|aden|coagul|gastr|enter|radicul|pneum|gon|cox|disc|tendin|mast|vascul|hemoglobin|angi|valvul)opath(?:y|ies?)  [a-z]{0,20}(?:dys|hyper|hypo|(?<![a-z])a)troph(?:y|ies?)
    (?:leuco|leuko|neutro|thrombo|thrombocyto|lympho|osteo|sarco|pancyto)peni[ae]  (?:haemo|hemo|thrombo)phili(?:a|e|acs?|es|ques?)  (?:haemat|hemat|protein|phenylceton|phenylketon|albumin|glycos|dys)uri[ae]  (?:brady|tachy)cardi[ae]s?  dys(?:pn|lex|phas|prax|orthograph|calcul)[a-z]{1,5}
    (?:kinesi|physio|ergo|psycho|cryo|balneo)therap(?:y|ies?)  (?:hydro|micro|en)cephal(?:y|ie)s?  [a-z]{4,10}phreni(?:a|es?|cs?|ques?)  diarrh(?:oea|ea|ees?)""")
# Medicines: the endings of their international names (the WHO gives one to each family), and a few names without one.
_MEDICINE = _any(r"""
    [a-z]{3,16}(?:statine?|sartan|prazole?|(?<=[iao])cilline?|mycine?|floxacine?|cycline?|zepam|zolam|zolid|dopa|xaban|racetam|ciclib|gliptine?|gliflozine?|triptan|dipine?|conazole?|nidazole?|bendazole?|tinib|[a-z]{1,2}mab|profene?|oxetine?|traline?|trexate|thiazide|semide|gabaline?|setron|barbital|lukast|dronate|denafil|dalafil|glutide|(?<!gas)parine?|peridone?|tiapine?|cetirizine?)
    [a-z]{2,10}pril(?<!avril)(?<!april)  [a-z]{2,12}olol(?<!lolol)  (?:aci|vala|gan|osel|teno|rito|lopi|dolute|sofos)[a-z]{0,5}(?:clovir|ciclovir|tamivir|fovir|navir|gravir|buvir)  (?:predniso|methylpredniso|dexametha|betametha|hydrocorti)[a-z]{2,6}  metformine?  levothyrox(?:ine?)?  levodopa  allopurinol  colchicine?  sintrom  rifampicine?
    methylphenidate  ritaline?  (?:(?<=son )|(?<=sous )|(?<=du )|(?<=on )|(?<=her )|(?<=his )|(?<=takes )|(?<=taking )|(?<=prend ))lithium(?= ?(?:$|[.,;:!?)\n]| (?:et|pour|depuis|matin|soir|and|for|since)))  tramadol  morphine  codeine  subutex  salbutamol  ventoline?  spironolactone  digoxine?  tamoxifene?  hydroxychloroquine  isotretinoine?  roaccutane  clopidogrel  gabapentine?  aspirine?  naproxene?  diclofenac  zolpidem  zopiclone  buprenorphine  naltrexone  disulfiram  acamprosate  naloxone  fentanyl  oxycodone  hydrocodone  haloperidol  valproate  carbamazepine  lamotrigine  amiodarone  warfarine?  albuterol  paracetamol  acetaminophen  acenocoumarol
    prozac  xanax  valium  zoloft  viagra  cialis  doliprane  efferalgan  dafalgan  panadol  advil  nurofen  tylenol  voltarene?  celebrex  profenid  lamaline  ixprim  tramal  oxycontin  vicodin  percocet  skenan  buccolam  suboxone  aspegic  kardegic  coumadin  previscan  plavix  xarelto  eliquis  pradaxa  lovenox  lipitor  crestor  tahor  lasix  concor  cardensiel  amlor  coversyl  triatec  cozaar  aldactone  cordarone
    laroxyl  anafranil  atarax  theralene  deroxat  lexomil  temesta  stilnox  imovane  seroplex  cipralex  lexapro  effexor  cymbalta  wellbutrin  abilify  risperdal  zyprexa  seroquel  haldol  tercian  largactil  rivotril  depakine  depakote  tegretol  keppra  lamictal  lyrica  neurontin  concerta  rilatine  adderall  strattera  modopar  sinemet  aricept  glucophage  diamicron  januvia  victoza  trulicity  jardiance  forxiga  lantus  novorapid  humalog  tresiba  ozempic  wegovy  mounjaro  saxenda  xenical
    symbicort  seretide  pulmicort  singulair  spiriva  bricanyl  flixotide  epipens?  anapen  zyrtec  aerius  augmentin  clamoxyl  amoxil  zithromax  flagyl  bactrim  rocephine  tamiflu  paxlovid  nexium  inexium  mopral  gaviscon  smecta  imodium  spasfon  truvada  descovy  biktarvy  triumeq  genvoya  tivicay  glivec  gleevec  herceptin  keytruda  opdivo  avastin  tagrisso  revlimid  tysabri  ocrevus  copaxone  gilenya  avonex  humira  enbrel  remicade  cimzia
    stelara  cosentyx  imurel  neoral  prograf  cellcept  plaquenil  visanne  duphaston  utrogestan  clomid  decapeptyl  euthyrox  synthroid  propecia  curacne""")
_FR = _any(r"""
    diabetes?  diabetiques?  (?<!signe du )(?<!signe de )cancers?(?! (?:ascendant|season|de (?:notre|nos|votre|la (?:societe|corruption|bureaucratie)|l'(?:economie|administration))(?![a-z])))  cancereu(?:x|ses?)  leucemies?  metastases?  neoplasies?  tumeurs?(?: (?:maligne|benigne)s?)?  polypes?  sida  vih  seropositi(?:f|ve)s?  seropositivite  hepatites?(?: [a-e](?![a-z']))?  steatose hepatique
    epilepsies?  epileptiques?  scleroses? (?:en plaques|laterale amyotrophique)  (?<!loi de )parkinson(?!'s)  alzheimer  (?<!de la )demence  autisme  autistes?  trisomi(?:e|que)s?(?: 21)?  tdah  bipolarite  boulimie  boulimiques?  anorexie  anorexiques?  toxicoman(?:ie|e)s?  alcoolisme  burn-?outs?  burn out
    pensees suicidaires  tentatives? de suicide  narcolepsie  insomnies?  ataxie  myasthenie  spina bifida  coma (?:diabetique|artificiel|profond)
    grippes?  angines?  rhumes?  obesite  attaques? cerebrales?  asthmes?  asthmatiques?  bpco  emphyseme  pneumonies?  embolies?(?: pulmonaires?)?  apnees? du sommeil  pneumothorax  (?<!/)(?<!264 )(?<!mpeg-4 )avc(?![/-])  accidents? (?:vasculaires? cerebr(?:al|aux)|cardio-?vasculaires?|ischemiques? transitoires?)  infarctus(?: du myocarde)?  crises? cardiaques?  arrets? cardiaques?
    angine de poitrine  angor  arythmies?  fibrillation  hypertension  hypotension  hypertendue?s?  (?<!reseau )(?<!reseaux )(?<!ligne )(?<!lignes )(?<!poste )(?<!postes )(?<!cable )hta(?![/-])  anevrismes?  souffle au coeur  artere bouchee  cholesterol eleve
    anemies?  thalassemies?  drepanocytaires?  lithiases?  hernies?  sciatiques?  lumbago  rhumatismes?  polyarthrite rhumatoide  spondylarthrite ankylosante  lupus(?: erythemateux(?: dissemine| systemique)?)?  entorses?  luxations?  torticolis
    psoriasis  eczemas?  vitiligo  urticaire  zona(?! (?:industrial|franca|norte|sur|centro|rosa|libre))  herpes  varicelle  rougeole  rubeole  oreillons  coqueluche  paludisme  malaria  typhoide  cholera  lepre  alopecie  pelade  escarres?  la gale  rosacee  acne severe  tetanos  diphterie  variole(?: du singe)?  scarlatine  dengue  chikungunya  ebola  zika
    fievres? (?:jaune|typhoide|hemorragique|mediterraneenne(?: familiale)?|de malte|rhumatismale|de la vallee du rift|q)  ulceres?  crohn  colon irritable  hemorroides  fistules?(?: anale)?  goitres?  hypothyroidie  hyperthyroidie  basedow  hashimoto  cataractes?(?! du nil)  dmla  decollement de (?:la )?retine
    surdite  acouphenes?  daltonisme  daltoniens?  migraines?(?: ophtalmiques?)?  paralysie (?:faciale|cerebrale)  syphilis  gonorrhee  chlamydiae?s?  infertilite  fausses? couches?  septicemie  choc septique  gangrene  amputations?  amputee?s? (?:de la |du |d'une |d'un |des )BODY  denutrition  incontinence  reflux gastro-?oesophagien
    traumatismes? cranien(?:s)?  commotion cerebrale  hemorragies? (?:cerebrale|digestive|interne)s?  hematomes?(?: sous-?dural)?  nanisme  syndrome depressif  covid long
    maladies? (?:de |d')(?:crohn|basedow|parkinson|alzheimer|behcet|lyme|wilson|charcot|kawasaki|hodgkin|huntington|paget|raynaud|still|verneuil|whipple|meniere|dupuytren|gaucher|fabry|pompe|cushing|addison|hirschsprung|horton|peyronie|la peyronie|scheuermann|osgood[a-z-]*|creutzfeldt[a-z-]*|biermer|vaquez|waldenstrom|willebrand|rendu[a-z-]*|castleman|takayasu|berger|niemann[a-z-]*|tay[a-z-]*|refsum|stargardt|legionnaire|lapeyronie|chagas|carrion|hansen|graves|hashimoto|bechterew|forestier|pott|kienbock|freiberg|sever|blount|caroli|menkes|krabbe)  maladies? (?:cardio-?vasculaires?|sexuellement transmissibles?|du (?:sang|foie|coeur|rein|sommeil|legionnaire|charbon))  (?<!conge )(?<!conges )(?<!arret )(?<!arrets )(?<!assurance )maladies? ADJ
    syndromes? (?:de |du |des |d'|de la )?(?!initie|stockholm|diogene|la page|page blanche)[a-z-]{3,20}(?: (?:colon|canal|jambes|ovaires|fatigue|sans|repos|polykystiques|chronique|carpien|irritable|barre|metabolique|nephrotique)){0,3}
    troubles? (?:du (?:sommeil|spectre autistique|comportement(?: alimentaire)?|langage|deficit de l'attention(?: avec hyperactivite)?)|de (?:l'humeur|la personnalite|l'attention|la concentration|la vue|l'audition)|ADJ|dys(?![a-z]))  insuffisances? (?:ADJ|surrenal(?:e|ienne)s?)  calculs? (?:renaux|biliaires?|renal|vesicaux)
    infections? (?:ADJ|du col|des? voies [a-z]{6,12})  allergi(?:e|que)s? (?:a la |a l'|aux? |a )(?!(?:reunions?|changements?|travail|lundis?|impots?|paperasse|sport|menage|effort|administration|politique|betise|autorite)(?![a-z]))[a-zœ'-]{3,20}(?: de [a-z]{4,14})?  intoleran(?:ce|te?) (?:aux? |a la |a l')(?:gluten|lactose|fructose|histamine|proteines?|lait|oeufs?|glucose|effort|ble|arachides?)  canal carpien  hemophiles?  (?:une |la |sa )sleeve  nstemi  stemi  mrsa  sarm  menopause  regles (?:tres )?douloureuses  malentendante?s?  malvoyante?s?  non-?voyante?s?  sourde?s?-muet(?:te)?s?  fauteuil roulant  handicap(?:e|ee|es)?s? (?:moteur|mentale?|psychique|physique|visuel|auditif)  deficien(?:ce|te?)s? (?:visuel|auditi|mentale?|intellectuel|immunitaire|moteur|motric)[a-z]{0,3}
    carences? en (?:fer|vitamines?|calcium|magnesium|iode|zinc|proteines?|folates?|potassium|acide)  deficit (?:immunitaire|cognitif|en g6pd)  addiction (?:a l'alcool|a la [a-z]{5,9}|aux [a-z]{4,12})  depressi(?:on|f|ve)s? (?:nerveuse|post-?partum|severe|majeure|chronique|saisonniere|reactionnelle)  crises? (?:d'(?:epilepsie|asthme|angoisse|appendicite)|de (?:panique|goutte|foie))  attaques? de panique  malaises? (?:vagal|vagaux|cardiaque)
    oedemes?(?: du poumon| de quincke| pulmonaire)?  kystes? ADJ  nodules? ADJ  lymphomes? (?:non[ -])?(?:de )?hodgkin(?:iens?)?  hodgkin  sarcomes? de (?:kaposi|ewing)  tympan (?:perce|perfore)  greffes? (?:de |du |d'un |d'une )BODY
    chimiotherapies?  chimio  radiotherapies?  immunotherapies?  hemodialyses?  dialyses?  dialysee?s?  corticoides?  cortisone  corticotherapie  insuline  antidepresseurs?  anxiolytiques?  neuroleptiques?  antiretrovira(?:l|ux)  tritherapie  pontages? (?:coronariens?|gastrique)  cesariennes?
    chirurgies? (?:bariatrique|cardiaque|digestive|orthopedique|vasculaire|reparatrice)  (?:sleeve|by-?pass) gastrique  coronarographie  (?:pose d'un )?(?:stents?|pacemakers?|stimulateurs? cardiaques?)  prothese (?:de hanche|de genou|du genou|mammaire|totale)  reeducation fonctionnelle  orthophonie  soins palliatifs  bipolaires?(?= ?(?:$|[.,;:)\n]| et ))  maniaco-depressi(?:f|ve)s?  (?:episode|crise|phase)s? (?:maniaque|depressi(?:f|ve)|psychotique)s?  aphasie  paralysee?s? (?:du |de la |des |a vie)[a-z]{0,8}  biopsies?  (?<=la )kine(?= ?(?:$|[.,;:!?)\n]| (?:pour|depuis|du|le|deux|trois)))  seances? de kine  infiltrations? (?:du |de la |de l'|au |a la |a l'|dans le |dans la )BODY  infiltration(?= (?:prevue|programmee))  (?:entorses?|fractures?|luxations?|protheses?|hernies?) BODY  acide folique  allergie لل?[ء-ي]+  detartrage  chute de cheveux  reeducation (?=a |de |du |post|respiratoire|pelvienne)  fecondation in vitro  fiv  soins intensifs
    grossesses?(?: (?:a risques?|gemellaire|extra-?uterine|difficile|pathologique))?  interruption (?:volontaire |medicale )?de grossesse  ivg  avortements?  accouchements?  conges? (?:de )?maternite""".replace("ADJ", _ADJ_FR).replace("BODY", _BODY_FR))
_EN = _any(r"""
    diabetes(?: mellitus)?  diabetics?  prediabet(?:es|ic)  (?<!signe du )(?<!signe de )cancers?(?! ascendant)  cancerous  metasta(?:sis|ses|tic)  tumou?rs?  hiv(?:[ -]positive|\+|/aids)?  fatty liver  epilepsy  epileptics?  multiple sclerosis  amyotrophic lateral sclerosis  motor neurone? disease  (?<!loi de )parkinson(?!'s law)(?:'s|s|ism)?(?: disease)?
    alzheimer(?:'s|s)?(?: disease)?  dementia  autism(?: spectrum disorder)?  autistic  down(?:'s)? syndrome  adhd  bipolar(?: (?:affective )?disorder| depression| (?:i{1,2}|1|2)(?![a-z\d]))  bulimi[ac]  anorexi[ac](?: nervosa)?  alcoholism  ptsd  post-?traumatic stress(?: disorder)?  obsessive[ -]compulsive disorder
    (?:severe |clinical |major |postnatal |postpartum |post-partum ){1,2}depression  suicidal (?:thoughts|ideation)  suicide attempts?  panic attacks?  narcolepsy  insomnia  myasthenia gravis  spina bifida  asthma  asthmatics?  copd  emphysema  pneumonia  cystic fibrosis  (?:pulmonary )?embolisms?  sleep apno?ea
    heart attacks?  cardiac arrests?  myocardial infarctions?  heart murmur  angina  arr?hythmias?  atrial fibrillation  hypertension  hypertensive  high blood pressure  high cholesterol  blood clots?  aneurysms?  sickle[ -]cell(?: (?:disease|an(?:a)?emia))?  an(?:a)?emic  hernias?  (?:herniated|slipped|bulging) dis[ck]s?  sciatica  rheumatism
    lupus  eczema  vitiligo  (?<!asphalt )(?<!roof )(?<!cedar )shingles  herpes  chicken ?pox  smallpox  m(?:onkey)?pox  measles  rubella  mumps  whooping cough  malaria  typhoid(?: fever)?  typhus  cholera  dengue(?: fever)?  tetanus  diphtheria  polio  rabies  botulism  neoplasms?  ebola  zika  chikungunya  leprosy  ringworm  scabies  alopecia  bedsores  impetigo
    (?:yellow|scarlet|rheumatic|hay|malta|spotted|h(?:a)?emorrhagic|rift valley|familial mediterranean) fever  (?:stomach |peptic |gastric )?ulcers?  crohn(?:'s|s)?(?: disease)?  c(?:o)?eliac(?: disease)?  irritable bowel(?: syndrome)?  ibs  h(?:a)?emorrhoids  acid reflux  incontinence  gall ?stones  fibroids?  polycystic ovar(?:y|ies|ian)(?: syndrome)?  pcos  goit(?:re|er)
    hypothyroidism  hyperthyroidism  cataracts?  macular degeneration  detached retina  tinnitus  (?:colou?r|night) blindness  migraines?  (?:cerebral|facial|bell's) palsy  syphilis  gonorrh(?:o)?ea  chlamydia  infertility  miscarriages?  sepsis  septic shock  gangrene  amputations?  amputees?  carpal tunnel(?: syndrome)?  lymph(?:o)?edema  concussion  whiplash
    malnutrition  frozen shoulder  torn (?:acl|meniscus|ligament)s?  cleft (?:lip|palate)  club ?foot  birth defects?  brain damage  chronic fatigue  long covid  (?!impost[eo]r|stockholm)[a-z]{4,20}(?:'s)? syndrome(?! of)
    NOT[a-z'-]{3,20} (?:diseases?|allerg(?:y|ies))  (?:genetic|mental|eating|sleep|mood|personality|anxiety|panic|bleeding|blood|metabolic|autoimmune|neurological|psychiatric|bipolar|skin|speech|learning|developmental|thyroid|kidney|heart|nervous|seizure|attention deficit(?: hyperactivity)?) disorders?
    (?:vitamin [a-z]\d{0,2}|iron|immune|g6pd|growth hormone|protein|zinc|iodine|calcium) deficiency  (?:gluten|lactose|food|dairy) intoleran(?:ce|t)  allergic to (?!(?:the )?(?:meetings?|change|work(?! gloves)|mondays?|hard|effort|exercise|paperwork|commitment|taxes)(?![a-z]))(?:the )?[a-z]{3,14}  (?:chronic|terminal|serious|mental|long-term) (?:illness(?:es)?|conditions?|pain)  (?:terminally|mentally|chronically) ill
    BODY (?:diseases?|cancer|tumou?rs?|surgery|transplants?|infections?|stones|injur(?:y|ies)|illness(?:es)?|pain|conditions?|stimulation|biopsy)  (?:heart|kidney|back|knee|hip|liver|lung|stomach|skin|eye|hearing|sleep|mental(?: health)?|joint|thyroid|prostate|bladder|breathing|respiratory|digestive|spinal|bowel) problems(?! (?:in|on|with|of) (?:the|this|that|line|our))  ORGAN (?:[a-z]{4,12} )?(?:failure|defects?|bypass|impairment|insufficiency|operation|trouble)  (?:hips?|knees?|joint|shoulder|heart valve|ankle) replacements?  (?:hearing|vision|memory) loss(?! (?:after (?:re|a re|the re|an? up)|is|function|weight|term|curve|fallback|of (?:signal|the)))  organ transplant  biopsy  biopsies  aphasia  (?:torn|ruptured) (?:rotator cuff|acl|[a-z]{0,10} ?ligaments?|meniscus|[a-z]{0,9} ?tendons?|muscle|cartilage|hamstring|achilles|appendix|spleen|disc)  deep brain stimulation  (?:tonsils|appendix|wisdom (?:tooth|teeth)|gallbladder) (?:out|removed)  dizziness  dizzy spells  folic acid  hair loss  blood thinners?  painkillers?  physical therapy  in vitro fertili[sz]ation  ivf  intensive care
    (?:broken|fractured|sprained|dislocated) (?:legs?|arms?|hips?|wrists?|ankles?|foot|ribs?|nose|hands?|fingers?|collarbone|jaw|toes?|neck|bones?|knee|shoulder|elbow)(?! (?:on (?:the|arrival)|in (?:transit|the box)))
    chemo(?:therapy)?  radiotherapy  radiation therapy  immunotherapy  (?:h(?:a)?emo)?dialysis  insulin(?: (?:pump|pen|injections?|shots?|resistance))?  antidepressants?  antipsychotics?  antiretrovirals?  corticosteroids?  methadone  gastric (?:bypass|sleeve)  bariatric surgery  c-section  caesarean  cesarean  (?:(?:high-risk|ectopic|twin) )?pregnanc(?:y|ies)  abortions?  menopause  maternity leave  wheelchairs?(?:[- ](?:bound|users?))?  (?:hearing|visually|mentally|physically)[ -]impaired  hard of hearing  deaf in (?:one|both|his|her|the) (?:left |right )?ears?  blind in (?:one|both|his|her|the) (?:left |right )?eyes?  (?<=in )rehab  nstemi  stemi  mrsa  (?:unstable )angina  post-?operative [a-z]{0,12} ?infections?"""
    .replace("BODY", _BODY_EN).replace("ORGAN", _ORGAN_EN).replace("NOT", "(?!(?:the|this|that|these|any|each|every|with|of|and|or|no|such|what|which|for|other|his|her|their|about|on|in|from|by|to|is|was|has|have|cause|causes|dutch|plant|rust|leaf|crops?|wheat|tree|olive|fish|mad|new|treat|prevent|fight|cure|spread|common|against|like|get|great|can|may|more|most|some|many|all)[^a-z])"))
_AR_TAIL = (r"(?: (?:(?:ال)?(?:مزمن|حاد|شديد|خبيث|حميد|متقدم|مبكر|وراثي|رئوي|كلوي|كبدي|قلبي|دماغي|نصفي|رعاش|متعدد|لويحي|لويحيه|منجلي|درقي|بحري?|مناعي|ذاتي|عصبي|نفسي|جلدي|تنفسي|معوي|هضمي|بولي|دوالي|عظمي|حمراء|احمر|حمامي|حمامه|حمراء جهازيه|"
            r"وبائي|فيروسي|بكتيري|تاجي|رباعي|سفلي|علوي|ايمن|ايسر|ليمفاوي|لمفاوي|نقوي|روماتويدي|روماتيزمي|تقرحي|مالطي|نزفي|اقفاري|خلقي|شديده|ثلاثي|ثنائي القطب|اكتئابي|ذهاني|وسواسي|قهري|انسدادي|تحسسي|غذائي|موسمي|دائم|خفيف)[هين]{0,2}"
            r"|من النوع (?:ال)?(?:اول|ثاني|1|2)|النوع (?:ال)?(?:اول|ثاني|1|2)|(?:من )?(?:ال)?(?:درجه|مرحله) (?:ال)?(?:اولي|ثانيه|ثالثه|رابعه|اخيره|متقدمه|1|2|3|4)|(?:في |ب|تاع |متاع |ديال |بتاع )?BODY|[abc](?![a-z])|(?:سي|بي|اي|ا|ب|ج|د)(?![ء-ي]))" + r"){0,4}").replace("BODY", _BODY_AR)
_AR_WORDS = _any(r"""
    (?:ال)?(?:ديباكين|بلافيكس|اسبرين|اسبيرين|سيبرالكس|سيبراليكس|سيروكسات|سيرترالين|كاربامازيبين|سيتالوبرام|اسيتالوبرام|فلوكسيتين|كونكور|لازيكس|اوزمبك|مونجارو|هوميرا|زولوفت|لكسوميل|ليكسوميل|تيجريتول|تجريتول|كيبرا|لاميكتال|جانوفيا|دياميكرون|اماريل|يوتيروكس|بريدنيزون|بريدنيزولون|زاناكس|كلوميد|دوفاستون|دوفاستين|فياجرا|سياليس|روكتان|رواكوتان|ستراتيرا|افيكسور|سيمبالتا|ابيليفاي|زيبركسا|سيروكويل|هالدول|ريسبردال|تاموكسيفين|هيدروكسي كلوروكين|بروفين|فولتارين|نيكسيوم|اوميبرازول|فلاجيل|زيثروماكس|دوليبران|مادوبار|مودوبار|سينيميت|سوفالدي|هارفوني|ليفو[تث]يروكس(?:ين)?|نالتريكسون|املوديبين|نيفيديبين|ايفيرالغان|سينتروم|[ء-ي]{3,12}(?:ستاتين|سارتان|برازول|ميسين|سيلين|فلوكساسين|جليبتين|غليبتين|ريدون|اوكسيتين|تريبتان|زيبام|زولام|كونازول|نيدازول|كسابان|ليفلوزين|سيكلوفير|بوفير|رولول|نولول))
    (?:ال)?(?:ميثوتركسات|ميتوتركسات|ميتفورمين|[جغق]لوكوفاج|باراسيتامول|بنادول|مورفين|ترامادول|وارفارين|هيبارين|اموكسيسيلين|اوجمنتين|بروزاك|ليريكا|ريتالين|فنتولين|كورتيكويد|مضاد حيوي|مضادات حيويه|مميعات الدم|مسيلات الدم|مسكنات|مهدئات|ادويه نفسيه)  (?:ال)?(?:دياليز|دياليزه)  (?:(?<=بدا )|(?<=بدات )|(?<=بدت )|(?<=اخذ )|(?<=اخد )|(?<=دير )|(?<=عمل )|(?<=لسات )|(?<=لسه )|(?<=علاج )|(?<=لاج ب)|(?<=عالج ب)|(?<=دواء )|(?<=دوا )|(?<=بعد )|(?<=تحت ))(?:ال)?كيماوي
    (?:ال)?حقن (?:ال)?مجهري  اطفال (?:ال)?انابيب  تساقط (?:ال)?شعر  (?:المياه|المويه|الميه) (?:ال)(?:بيضاء?|زرقاء?)(?! (?:ل|صافي))  (?:ال)?شرخ (?:ال)?شرجي  (?:ال)?(?:بوحمرون|بوشوكه|بوشويكه|بوزقاق)  (?:ال)?اكتئاب ما بعد الولاده  حمي المستنقعات  نوب(?:ه|ات) (?:ال)?(?:صداع|تشنج)  (?:ال)?تكميم (?:ال)?معده  استبدال (?:ال)?(?:مفصل|ركبه|ورك|صمام(?! (?:ال)?(?:ماء|مياه|غاز|زيت|بخار|امان|ضغط)))  استئصال (?:ال)?(?:كيس|ورم|رحم|ثدي|لوز|زائده|مراره|كليه)[ء-ي]*(?: (?:ال)?(?:علي|من|في) (?:ال)?[ء-ي]+)?  ذات (?:ال)?رئه  داء (?:ال)?سيلياك  مرض الشريان التاجي
    (?:ال)?ازمه (?:ال)?(?:قلبيه|ربو|تنفسيه)  (?:ال)?(?:دعامه|دعامتين|دعامات) (?:في |ب|لل?)(?:ال)?(?:قلب|شريان|شرايين)  (?:ال)?كلي ملتهبه  (?:ال)?راديو(?= ?(?:$|[.،,\n]))(?<=علي الراديو)  كرسي متحرك  جلسات (?:ال)?نطق  خدر(?:ان)? (?:في |ب)(?:ال)?[ء-ي]+  ولاده قيصريه  (?<=عملت )قيصريه  اعمي منذ (?:ال)?ولاده  تعبانه? نفسيا  (?:ال)?(?:معاق|معاقه|معاقين|معوق|معوقه|معوقين|كفيف|كفيفه|مكفوفين?|ضرير|ضريره)(?: (?:حركيا|ذهنيا|سمعيا|بصريا|جسديا))?  (?:ال)?(?:اصم|صماء) و(?:ال)?(?:ابكم|بكماء)  (?:ال)?حبلي  اجهضت(?! (?:ال)?(?:مشروع|محاول|عملي|خط|هجوم|مفاوض))  (?:ال)?اجهاض(?! (?:ال)?(?:مشروع|محاول|عملي|خط|هجوم|مفاوض))  (?<=ركب )(?:دعامه|دعامتين|دعامات)  اجازه (?:ال)?(?:امومه|وضع|ولاده)  (?:ال)?حمل(?= (?:ديالي|متاعي|تاعي|بتاعي|في الشهر|بتوام|خارج الرحم))
    (?:(?:مرض|داء) )?(?<!تمر )(?<!التمر )(?<!رطب )(?<!الرطب )(?:ال)?سكري(?! مفتل| فاخر)(?: الحمل| الاطفال)?  (?:مرض|داء) (?!(?:الزيتون|الاشجار|النخيل|النباتات|الموظف|العامل|المدير|الزميل|السيد|الطالب|الاستاذ|الابن|الوالد|الاسبوع|الشهر|العام|الماضي)[ء-ي]*(?![ء-ي]))(?:ال[ء-ي]{2,}(?: ال[ء-ي]{3,}){0,2}|بهجت|كرون|باركنسون|الزهايمر|ويلسون|كاواساكي|هودجكن|السل|نفسي|مزمن|نادر|وراثي|جلدي|عضال|مناعي|القلب)  امراض (?:القلب|الكلي|الدم|الكبد|الرئه|مزمنه|مناعيه|وراثيه|السرطان|نفسيه|جلديه)[ء-ي ]{0,16}
    (?<!برج )(?:ال)?سرطان(?:ات|يه?)?(?! (?:ال)?بحر)  (?:ال)?(?:ورم|اورام)(?= (?:ال)?(?:خبيث|حميد|سرطاني|ليفي|دبقي|في|ب|BODY))  (?:ال)?(?:لوكيميا|ليمفوما|لمفوما|ميلانوما)  (?:ال)?ابيضاض الدم  (?:ال)?ايدز  السيدا  سيدا(?! [ء-ي]+ا(?![ء-ي]))  (?:فيروس )?نقص المناعه(?: (?:ال)?(?:مكتسبه?|بشريه?)){0,2}  (?:فيروس )?(?:ال)?كبد (?:ال)?وبائي  فيروس (?:الكبد|سي|بي|كبدي)
    (?:ال)?التهاب(?:ات)?(?= (?:(?:في |ب)?BODY|(?:ال)?(?:مزمن|حاد|شديد|بكتيري|فيروسي)))  (?!(?:فشل|تلف|انسداد|قصور|هبوط|ضعف|تمزق|شرخ|انفصال|كسر|تسارع|اضطراب) كلي(?![ء-ي])(?! (?:حاد|مزمن))|كسر قلبي)(?:ال)?(?:تليف|تشمع|تشحم|تضخم|ضمور|اعتلال|تكيس|تكيسات|انسداد|احتشاء|قصور|فشل|هبوط|نزيف|ورم|كسر|كسور|تمزق|شرخ|خلع|بتر|استئصال|زراعه(?! (?:ال)?لوز)|زرع(?! (?:ال)?لوز)|انفصال|ثقب|ضيق|تشوه|حصي|حصوات|حصوه|حصاه|قرحه|خشونه|هشاشه|ضعف|انزلاق|ارتخاء|تصلب|تاكل|جفاف|تسارع|اضطراب|تجلط|انحراف|تشنج)(?: في| ب)? BODY
    (?:ال)?(?:فشل|قصور) (?:ال)?(?:كلوي|قلبي|كبدي|رئوي|تنفسي|درقي)  (?:ال)?(?:جلطه|جلطات|سكته|ذبحه)(?: (?:ال)?(?:دماغيه|قلبيه|صدريه|رئويه|في [ء-ي]+))?  (?:ال)?(?:ارتفاع|انخفاض|هبوط)(?: في)? (?:ضغط الدم|السكر في الدم|الكوليسترول|سكر الدم|كوليسترول)  ضغط الدم(?: المرتفع)?  (?:ال)?ربو  الصرع  صرع(?! ال)
    (?:ال)?تصلب (?:ال)?(?:متعدد|لويحي)  (?:ال)?(?:باركنسون|زهايمر|الزهايمر|خرف|اكتئاب|فصام|انفصام|رهاب|ذهان)  (?:(?:مرض|طيف) )?التوحد(?! (?:ضد|مع|في وجه))  (?:مرض|طيف) توحد  (?:ال)?شلل (?:ال)?(?:رعاش|نصفي|رباعي|دماغي|اطفال|سفلي|كلي)  شلل في BODY  (?:ال)?تمزق (?:في |ب)?(?:ال)?(?:رباط|اربطه|وتر|اوتار|عضل[ء-ي]*|غضروف)(?: (?:ال)?(?:صليبيه?|اماميه?|خلفيه?|هلاليه?))?  شد عضلي  (?:ال)?وسواس (?:ال)?قهري  اضطراب(?:ات)? (?:ثنائي القطب|القلق|نفسيه?|الشخصيه|طيف التوحد|ما بعد الصدمه|الاكل|النوم|وجداني)
    (?:ال)?متلازمه [ء-ي]+(?: ال[ء-ي]+){0,2}  فقر (?:في )?(?:ال)?دم  (?:ال)?(?:انيميا|ثلاسيميا|تلاسيميا|هيموفيليا|(?<!مدينه )ناعور|كوليرا|ملاريا|تيفوئيد|تيفويد|تايفويد|تيفوييد|بلهارسيا|درن|نكاف|صدفيه|بهاق|اكزيما|هربس|روماتيزم|روماتويد|رثيه|نقرس|لشمانيا|بوصفير|بوزلوم|بو زلوم|يرقان|صفراء الكبد)  (?:ال)?سل (?:ال)?رئوي  (?:مرض )?الجرب  (?:ال)?جدري(?: الماء)?  (?:ال)?سعال ديكي
    (?:ال)?حمي (?:ال)?(?:مالطيه|تيفوئيد|تيفيه|ضنك|صفراء|روماتيزميه|شوكيه|قلاعيه)  (?:ال)?ذئبه (?:ال)?(?:حمراء|حماميه)  (?:ال)?ذئبه الحمراء  (?:ال)?هشاشه (?:ال)?عظام  (?:ال)?ديسك (?:في |ب)(?:ال)?(?:رقب|ظهر|ركب)[ء-ي]*  ثقب (?:في )?(?:ال)?طبله(?: الاذن)?  (?:ال)?انزلاق (?:ال)?غضروفي  عرق النسا  (?:ال)?قولون (?:ال)?(?:عصبي|تقرحي)  (?:ال)?قرحه (?:ال)?(?:معده|هضميه|اثني عشر|اثنا عشر|معديه)  (?:داء |مرض |ب)?(?<!\d )كرون(?! (?:سويدي|نرويجي|دنماركي|تشيكي|ايسلندي))  (?:ال)?بواسير  (?:ال)?ناسور  (?:ال)?فتق(?: [ء-ي]+)?
    (?:ال)?زائده (?:ال)?دوديه  (?<!لون )الماء (?:ال)?(?:ابيض|ازرق)(?= (?:في|ب)| ?[.،,:\n]| ?$)  (?:ال)?(?:جلوكوما|غلوكوما)  (?:ال)?صمم(?= (?:كلي|جزئي|تام|في))  الصمم  (?:ال)?(?:عمي (?:ليلي|كلي|جزئي)|دوالي (?:ال)?(?:ساقين|ساق|مريء|خصيه|رجلين)|عقم(?! ال)|بهاق|غرغرينا|غنغرينا)  بطانه الرحم المهاجره  سمنه مفرطه  السمنه المفرطه  (?:ال)?ادمان (?:علي )?(?:ال)?(?:مخدرات|كحول|حشيش|مهدئات|تبغ)  حساسيه (?:شديده |مفرطه |خفيفه )?(?:من |ضد |تجاه |ل)?(?:ال)?(?:قمح|جلوتين|غلوتين|حليب|فول|بنسلين|لاكتوز|بيض|مكسرات|اسبرين|سمك|غبار|صدر|صدريه|جلد|جلديه|انف|موسميه|طعام|دواء|فستق|لقاح)[ء-ي]*(?: (?:ال)?سوداني)?
    (?:ال)?(?:كساح|كزاز|غيبوبه|استسقاء|ثعلبه|قوباء|جذام)  سلس (?:ال)?بول  (?:ال)?ارتجاع (?:ال)?(?:مريئي|مريء|معدي)  ارتجاج (?:في )?(?:ال)?(?:مخ|دماغ|دماغي)  داء الكلب  ايبولا  جدري (?:القرود|القرده)  سوء (?:ال)?تغذيه  الشفه الارنبيه  (?:ال)?قدم (?:ال)?سكريه?  (?:ال)?حزام (?:ال)?ناري(?! (?:علي|حول) (?:ال)?(?:مدينه|قطاع|غزه|حي|بلده|قريه))  (?:ال)?صداع (?:ال)?نصفي
    حمي (?:ال)?بحر (?:ال)?(?:ابيض )?(?:ال)?متوسط  (?<!فاتوره )كهرباء زائده(?: في (?:المخ|الدماغ))?  نقص (?:في )?(?:فيتامين [ء-ي]{1,3}|(?:ال)?(?:حديد|كالسيوم|صفائح|كريات)|هرمون [ء-ي]+|النمو|نمو)  فرط (?:نشاط )?(?:في )?(?:(?:ال)?غده(?: (?:ال)?درقيه)?|(?:ال)?حركه(?: وتشتت الانتباه)?|ضغط الدم)  (?:خمول|كسل|نشاط) (?:في )?(?:ال)?غده(?: (?:ال)?درقيه)?  تشتت (?:ال)?انتباه(?! (?:اثناء|خلال))  ماء (?:علي|في) الرئه  صعوبات (?:ال)?تعلم  عسر (?:ال)?(?:قراءه|كتابه|حساب|هضم)  (?:ا?ن|ت|ات)كسر(?:ت)? (?:لي(?:ه|ها|ا)? |له |لها )?(?:رجل|يد|ايد|ساق|ظهر|كتف|ضلع|ذراع|حوض|كاحل|اصبع|انف|كراع)(?:ه|ها|و|ي|ك)  (?:(?<=هسه )|(?<=توا )|(?<=دابا )|(?<=رجع )|(?<=بقي ))مشلول  اسهال مزمن  امساك مزمن
    (?:ال)?(?:حمل خارج الرحم|حمل عنقودي)  (?:ال)?اعاقه (?:ال)?(?:حركيه|ذهنيه|سمعيه|بصريه|جسديه|عقليه)  معاق(?:ه|ين)? (?:حركيا|ذهنيا|جسديا|بصريا|سمعيا)  (?:محاوله|محاولات) انتحار  نوب(?:ه|ات) (?:ال)?(?:هلع|صرع|قلبيه|ربو|ذعر|قلق)
    (?:ال)?عمليه? (?:ال)?(?:فتق|جراحيه|قيصريه|قلب مفتوح|تكميم|تحويل مسار|ليزك|قسطره|بتر)(?: (?:في |ب|علي )?BODY)?  (?:ال)?تغيير (?:ال)?(?:مفصل|ركبه|صمام|ورك)  (?:ال)?قسطره(?! (?:ال)?(?:بيانات|بول الات))(?: (?:في |ب)?BODY)?  (?:ال)?راديو ?تيرابي  (?:ال)?شيميو(?: ?تيرابي)?  (?:ال)?عمليه? (?:ال)?(?:استئصال|زراعه|زرع|شفط|منظار) (?:في |ب|علي )?BODY  عمليه (?:في |ب|علي )?BODY(?: (?:ال)?(?:مفتوح|دوديه|سفلي))?  (?:ال)?(?:قسطره|جراحه) (?:في )?(?:BODY|(?:ال)?(?:تجميليه|قلبيه|عصبيه|تقويميه|بوليه|تنظيريه|دقيقه|عامه|عاجله))(?! في (?:هيكل|ميزانيه|نظام|اداره|(?:ال)?تكاليف|(?:ال)?اقتصاد))  (?:جلسات |جلسه )?(?:ال)?(?:غسيل|غسل) (?:ال)?(?:كلي|كلوي|كليه|كليتين|كلويه)  (?:جلسات |جلسه )(?:ال)?(?:غسيل|كيماوي|كيميائي|علاج [ء-ي]+|علاج الطبيعي|نفسيه)
    (?:ال)?علاج (?:ال)?(?:فيزيائي|طبيعي|كيميائي|كيماوي|اشعاعي|هرموني|مناعي|نفسي|بالكيماوي|بالاشعه)  (?:ال)?(?:انسولين|كورتيزون|كورتيزونات|كورتيكويدات)  مضادات (?:ال)?(?:اكتئاب|ذهان|تخثر)  دعامه?(?:ات)? (?:في |ب)?(?:ال)?(?:قلب|شريان|شرايين)[ء-ي]*  مثبطات المناعه""".replace("BODY", _BODY_AR))
_NAMED = re.compile(rf"{_START}(?P<v>(?:{_FR}|{_GREEK}|{_MEDICINE})(?<![ -]){_TAIL_FR}){_STOP}")
_PRE_EN = r"(?:(?:type (?:\d|i{1,2})|stage (?:\d|i{1,3}v?|iv)|grade \d|early[ -](?:onset|stage)|late[ -]stage|acute|chronic|severe|mild|metastatic|terminal|advanced|juvenile|gestational|congenital|viral|bacterial|seasonal|breast|lung|colon|skin|bone|brain|liver|kidney|prostate|ovarian|cervical|pancreatic|colorectal|stomach|thyroid|blood|bladder|throat|rheumatoid|psoriatic|septic|reactive|myeloid|lymphoid|lymphoblastic|lymphocytic|myelogenous|non-hodgkin'?s?|small[ -]cell|ulcerative|allergic|unstable|traumatic|total|partial|peripheral|diabetic|coronary|obstructive|bilateral|recurrent|idiopathic) ){0,4}"
_NAMED_EN = re.compile(rf"{_START}(?P<v>{_PRE_EN}(?:{_EN}|{_GREEK}|{_MEDICINE})(?: (?:of|in) (?:the |his |her |my )?{_BODY_EN})?(?: (?:type )?(?:\d|[a-e])(?= *(?:$|[.,;:)\n])))?){_STOP}")
_NAMED_AR = re.compile(rf"{_AR}(?P<v>{_AR_WORDS}{_AR_TAIL}){_END}")

# In capitals only: "aids" helps, "sep" is a month, "ms" a part of a second.
_CAPITALS = re.compile(r"(?<![\w-])(?P<v>(?<!HEARING )(?<!VISUAL )(?<!TEACHING )(?<!STUDY )AIDS|ALS|OCD|COPD|IBS|PCOS|HPV|BPCO|VIH|HIV|TDAH|ADHD|SOPK|PTSD|DMLA|RCH|HTN|T[12]DM?|DVT)(?![\w-])")
# Words with other meanings, only behind a person: "l'enceinte du stade", "an option is disabled", "حامل الشهادة".
_WHO_FR = r"(?:j'|je |t'|tu |il |elle |ils |elles |qui |fils |fille |mari |femme |epouse |epoux |frere |soeur |mere |pere |maman |papa |collegue |employee? |salariee? |enfant |cousine? |voisine? |eleve |patiente? |cliente? |candidate? |amie? |oncle |tante |personnes? |neveu |niece |etudiante? |copine |copain |belle-soeur |assuree? )"
_WHO_EN = r"(?:he|she|i|who|son|daughter|husband|wife|brother|sister|mother|father|mom|mum|dad|employee|worker|colleague|child|kid|boy|girl|man|woman|patient|client|candidate|aunt|uncle|friend|neighbou?r|student|boss|manager)"
_WHO_AR = r"(?:هو|هي|انه|انها|لانه|لانها|ابنه|ابنته|ابنها|ابنتها|ابنتي|ابني|ولدي|ولده|ولدها|بنتي|بنته|اخي|اخوي|خويا|اختي|ابي|ابوي|امي|والدي|والدتي|زوجي|زوجته|الموظفه?|الطالبه?|الطفله?|رجل|شخص|طفله?|ولد|بنت|امراه|جدي|جدتي|عمي|خالي|المولود|زميلي|زميلتي)"
_MONTHS_FR = r"enceintes?(?: (?:de|depuis) [a-z\d,]{1,8} (?:mois|semaines?)(?![a-z])| de (?:jumeaux|triples)(?![a-z]))?"
_MONTHS_AR = r"(?: (?:في |ب|من |منذ )(?:ال)?(?:شهر|اسبوع)(?:ها)? (?:ال)?(?:اول|ثاني|ثالث|رابع|خامس|سادس|سابع|ثامن|تاسع|اخير|\d{1,2})| (?:منذ |من )(?:[ء-ي]{3,6} )?(?:شهر|شهرين|اشهر|شهور|اسابيع)| بتوام(?:ين)?)?"
_PERSON_FR = re.compile(rf"(?<![a-z]){_WHO_FR}(?:(?:l'|m'|s')?(?:est|suis|es|sont|etait|etaient|etais|sera|serait|sois|soit|reste|devient|devenue?s?|nee?s?|tombe[er]?|a ete|se dit|se retrouve|etant)(?: (?:tombee|deja|de nouveau|devenue?|nee?|completement|partiellement|totalement|presque|aussi|toujours|un peu|un|une|tres|a moitie|enfin)){{0,2}} )?"
                        r"(?P<v>{_MONTHS_FR}|sourde?s?|aveugles?|handicapee?s?|paralysee?s?|invalides?|alcooliques?|bipolaires?|depressi(?:f|ve)s?|cardiaques?|muette?s?|steriles?|schizophrenes?|drepanocytaires?|suicidaires?|toxicomanes?)(?! (?:de l'(?:entreprise|amour)|a la |aux? |acoustique))(?![a-z])|"
                        rf"(?<![a-z])(?:etant |femmes? |salariees? |collegues? |suis |tombee? |est |etait |sera |serait )(?:(?:deja|actuellement|de nouveau|encore) )?(?P<w>{_MONTHS_FR})(?![a-z])|(?<![a-z])(?P<x>enceinte (?:de |depuis )(?:\d{{1,2}}|un|deux|trois|quatre|cinq|six|sept|huit|plusieurs) (?:mois|semaines?)|enceinte de jumeaux)(?![a-z])|"
                        r"(?<![a-z])(?:attend(?:s|ons)?|attendait) (?P<y>un (?:bebe|enfant|heureux evenement)|des jumeaux)(?![a-z]| (?:de [a-z\d]{1,9} (?:ans|mois)|de (?:la|sa|son|cette) |de l'|age))|(?<![a-z])(?:elle|j'|elle a|j'ai|a|ai) (?P<z>accouchee?|avortee?)(?![a-z]| d'une souris)")
_PERSON_EN = re.compile(rf"(?<![a-z]){_WHO_EN}(?:'s|'m| is| am| are| was| were| has been| became| went| got| is getting)(?: (?:now|also|both|currently|born|partially|totally|legally|completely|clinically|severely|very|an?|recovering|going|almost|\d{{1,2}} (?:weeks|months)|[a-z]{{3,5}} (?:weeks|months))){{0,2}} (?P<v>pregnant|deaf|blind|disabled|paraly[sz]ed|handicapped|bipolar|alcoholic|infertile|depressed|suicidal|schizophrenic|wheelchair[- ]bound|mute|epileptic|autistic|expecting(?: a (?:baby|child)| twins)?)(?! (?:to|by) )(?![a-z])|"
                        r"(?<![a-z])(?:(?:be|weeks|months|get|got|while|when|if|are|is|was|currently) (?P<w>pregnant)(?! with (?:ideas?|meaning|possibilit|promise|hope|symbol|potential))|(?P<x>pregnant)(?= (?:wom[ae]n|colleague|employee|wife|sister|with(?! (?:ideas?|meaning|possibilit|promise|hope|symbol|potential))|worker|patient|teacher|mother|daughter|for)))(?![a-z])")
_PERSON_AR = re.compile(rf"(?<![ء-ي])[وف]?{_WHO_AR} (?:(?:هو|هي|كان|كانت|راه|راهي|ولد|ولدت|مولود|مولوده|شبه|اصبح|اصبحت|صار|صارت|باقي) ){{0,2}}(?P<v>(?:ال)?(?:اصم|صماء|ابكم|بكماء|اعمي|عمياء|مشلول|مشلوله|مدمن|مدمنه|مقعد|مقعده|عقيم)(?: و(?:ال)?(?:ابكم|بكماء))?)(?![ء-ي])|"
                        r"(?<![ء-ي])[وف]?(?:هي|انا|انها|لانها|كانت|راني|راهي|[ء-ي]{1,8}(?:تي|ته|اتي)(?: [ء-ي]{3,9})?|(?:مرات|السيده|الموظفه|الزميله) [ء-ي]{2,9}|امراه|مراه|موظفه|سيده|زميله) (?P<w>(?:ال)?(?:حامل|حامله|حبله|بالحمل)" + _MONTHS_AR + r")(?![ء-ي]| (?:ال|لل?)?(?:شهاده|بطاق|جواز|رخص|لقب|هاتف|صف|سهم|اسهم|راي))|"
                        rf"(?<![ء-ي])(?P<x>حامل(?= (?:في|منذ|ب|من)(?: |ال)(?:ال)?(?:شهر|اسبوع|توام|اشهر|[ء-ي]+ اشهر)){_MONTHS_AR})(?![ء-ي])|(?<![^\W_])(?:m?rati|marti|mart(?:ou|i|o)|mrat(?:ou|i|o|y)|zawjti|okhti|ena|ana|rani|rahi|hiya|hia|suis|est) (?:rahi )?(?P<y>(?:7|h)(?:amla|amel|ebla|obla))(?![^\W_])")
# "Julie est sourde", "[PER_1] is deaf": not of love and justice, which are blind in every language.
_A_NAME = re.compile(r"(?<![^\W_])(?<![LlUu][ae] )(?<![Uu]n )(?<!The )(?<!the )(?<!Our )(?<!our )(?![LDCQSJMNT][’'])(?!(?:La|Le|Les|Une?|The|Our|This|Notre|Cette|Ce|Love|Justice|Faith|Hope|Luck|Fortune|Nature|Fate|Cupid|Test|Study|Review|Trial|Date|Traffic|Trafic|City|Amour|Foi|Chance|Confiance|Bruit|Son|Choc)[^\w])"
                     r"(?:\[[A-Z][A-Z_]{1,14}_[A-Z]{0,5}\d{1,7}\]|[A-ZÀ-Ý][\w'’-]{1,20}(?: [A-ZÀ-Ý][\w'’-]{1,20}){0,2}) (?:est|était|is|was)(?: (?:née?|born|devenue?|now|presque|totalement|partiellement|partially|completely|almost|aussi|also)){0,2} "
                     r"(?P<v>sourde?|aveugle|malentendante?|handicapée?|paralysée?|schizophrène|bipolaire|deaf|blind|paraly[sz]ed|handicapped|bipolar|schizophrenic)(?![^\W_])(?! (?:aux?|à|to|by|par|de|test|review|date|spot)(?![^\W_]))")
# Codes of the international list: "ICD-10: E11.9", "CIM-10 F32.1"
_CODE = re.compile(r"(?i)(?<![^\W_])(?:icd|cim)(?:[ -]?(?:9|10|11)(?:-?cm)?)?(?: ?codes?)?[ \t:=#(]{1,4}(?P<v>[A-Z]\d[\dA-Z](?:\.?[\dA-Z]{1,4})?(?:[,;/ ]{1,2}[A-Z]\d\d(?:\.\d{1,2})?){0,6})(?![\w])")

# ---------------------------------------------------------------- said of a person
# The words after "souffre de" and the like. "souffre d'un manque de personnel" is no illness, so a word of the body, a list, or a word of pain has to follow.
_LOOSE_FR = _any(r"""depressions?(?! (?:au large|atmospherique|economique|tropicale|centree|sur (?:la|le|l')))  sclerose  burn[ -]?outs?  covid(?:-?19)?  corona(?:virus)?  tension(?= ?(?:$|[.,;:!?)\n&/+]|(?:arterielle|elevee|haute|basse|et|ou|trop|depuis|qui (?:monte|baisse)|w|و)(?![a-z])))  (?:hyper)?cholesterol  diabete  le sucre(?! (?:dans|en|est|et le))  stress  malaise(?! (?:social|politique))  anxiete  angoisses?  surmenage  fractures?  entorses?  infections?  allergies?  la goutte  paralysies?
    handicaps?  vertiges?  fievres?(?! (?:acheteuse|du samedi))  toux  gastro  surpoids  abces  nodules?  kystes?  sterilite  impuissance  addictions?  dependances?(?= (?:a l'(?:alcool|heroine)|aux? (?:jeux?|tabac|cannabis|medicaments|opioides|opiaces|antidouleurs|somniferes|anxiolytiques|antidepresseurs|ecrans|drogues)|a la (?:drogue|cocaine|nicotine|morphine)))  fatigue chronique  epuisement(?: professionnel)?  sep  toc  rgo  hbp  maladies? (?:de |d')(?!(?:la |l'|mon |son |sa )?(?:travail|caisse|jours?))[a-z-]{4,20}  psychiatrie  maux? (?:de |d'|au )[a-z]{3,9}
    otites?  crises? de nerfs?  caillots?  chirurgie  pontage  coup de chaleur  jambe cassee  bras casse  (?:mst|ist)(?![a-z])  brulures?  begaiement  strabisme  deprime""")
_ILL_FR = (r"(?:atteinte?s?|souffr[a-z]{1,6}|malades?|hospitalisee?s?|soignee?s?|traitee?s?|suivie?s?|operee?s?|antecedents?|absente?s?|decedee?s?|morte?s?|arretee?s?|arret(?: maladie| de travail)?|guerie?s?|cause|raison|suite|convalescence|remis[es]{0,2}|remettre|porteu(?:r|se)s?|subi[rte]?)"
           r"(?: actuellement| gravement| depuis [a-z\d]{1,8} (?:ans?|mois))?(?: d'| de| du| des| pour| a cause d[eu'] ?| suite a| a| aux?)")
_HAS_FR = r"(?:(?<![a-z])(?<! y )(?:j'|n'|m'|t'|l'|qu'il |qu'elle )?(?:a|ai|ont|as|avait|avez|avons|aurait|fait|faisait|fais|eu|eue|(?<!\d )g|jai|attrape|contracte|developpe|declare|soigne|traite|cache)(?: eu| fait| encore| deja| toujours| aussi| une grosse| une forte)?)"
_THE_FR = r"(?: ?(?:un|une|des|de|du|d'|le|la|les|l'|sa|son|ses|ma|mon|leur|sur))?(?: (?:grosse|forte|grave|legere|petite|severe|importante|double|vilaine|sorte de|probleme de|problemes de)){0,2}"
_SAID_FR = re.compile(rf"{_START}(?:(?:{_ILL_FR}|{_HAS_FR}(?= (?:un|une|des|de|du|d'|le|la|les|l'))){_THE_FR}|(?:sa|son|ses|ma|mon|mes|leur|votre|ta|ton)) ?(?P<v>{_LOOSE_FR}{_TAIL_FR}){_STOP}(?! (?:\d|de \d|numerique|sociale|economique|financiere|informatique|electrique|budgetaire))")
# "malade du coeur", "mal au dos", "opéré du genou", "greffe de rein"
_ORGAN_FR = re.compile(rf"{_START}(?:(?:malades?|souffr[a-z]{{1,6}}|oper(?:ee?s?|er)|greffee?s?) (?:de la |du |des |de l'|d'un |d'une |de |aux? |a la |de son |de sa |de ses )(?P<v>{_BODY_FR}{_TAIL_FR})|"
                       rf"(?P<w>(?:(?<=est )|(?<=suis )|(?<=[a-z]'est ))(?:casse|foule|fracture|tordu|dechire|luxe|brule|demis)e?s? (?:le |la |les |l'|un |une )(?!tete|dents|pieds){_BODY_FR}|(?:(?:(?:fractures?|inflammations?|infections?|cancers?|tumeurs?|douleurs?|maladies?|malformations?|nodules?|polypes?|kystes?|abces|traumatismes?|entorses?|hernies?)(?: {_ADJ_FR})? {_ADJ_FR}|(?:operations?|greffes?|chirurgies?|protheses?|lesions?|deficience|insuffisance|blessures?|faiblesse|paralysie|rupture)(?: {_ADJ_FR})? {_ORGAN_ADJ_FR})|(?:operations?|greffes?|transplantations?|chirurgies?|ablations?|protheses?|lesions?|fractures?|inflammations?|infections?|cancers?|tumeurs?|douleurs?|mal|maux|maladies?|malformations?|nodules?|polypes?|kystes?|abces|deficience|insuffisance|blessures?|traumatismes?|rupture|dechirure|entorses?|hernies?|biopsies?|calculs|faiblesse|paralysie)"
                       rf"(?: {_ADJ_FR})? (?:a coeur ouvert(?! de)|(?:de la |du |des |de l'|d'un |d'une |de |d'|aux? |a la |a l'|dans le |au niveau du ){_BODY_FR})){_TAIL_FR}|(?:gros )?(?:problemes?|soucis?|ennuis?) (?:de sante(?: mentale)?|cardiaques?|renaux|pulmonaires?|respiratoires?|digestifs?|psychologiques?|psychiatriques?|neurologiques?|(?:de|au|aux|avec (?:le|la|les|son|sa|ses)) (?:coeur|dos|reins?|foie|genoux?|thyroide|prostate|estomac|(?:tension|vue)(?= ?(?:$|[.,;:!?)\n]|et |depuis ))|peau)))){_STOP}(?! (?:public|du (?:probleme|metier|sujet|debat)))")
# Any word after these: rare illnesses are in no list.
_NEXT_FR = r"(?:[ -](?:[a-z-]{3,}(?:iques?|aires?|al|ale|ales|aux|eux|euse|euses|ante|ants?|if|ive|ives|ienne|iennes|oide|e|ee)(?<!elle)(?<!comme)(?<!cette)(?<!entre)(?<!contre)(?<!reste)(?<!aire se)|(?:de la |de l'|du |des |de |d'|a |en )(?!(?:mois|ans?|jours?|semaines?|depuis|puis|cours|ce|cette|travailler|venir)[^a-z])[a-z-]{3,}|type \d|[a-e](?![a-z'])))"
_FREE_FR = re.compile(rf"{_START}(?:(?<!a )(?<!ont )(?<!avons )(?<!avoir )atteinte?s? (?:d'une |d'un |de la |de l'|du |de |d')(?!(?:l'|la |le )?(?:objectif|cible|but|seuil|niveau|limite|quota|resultat|performance|majorite|plafond|retraite|vie privee|integrite|image|securite|confidentialite|nouve|record|plein fouet|sommet|bon port|age))(?:tres |grave |forme (?:rare |grave |severe )?d(?:e |'une? ))?|(?:m'a|lui a|leur a|t'a|nous a|vous a|a ete|ete|vient d'etre|etre)(?: recemment| enfin)? diagnostique(?:e?s?) (?:avec |d'|comme |une? |de |la |le |l'){{1,2}}|(?:m'a|lui a|leur a) (?:decouvert|detecte) une? )"
                      rf"(?!(?:accord|probleme|panne|bug|talent)[^a-z])(?P<v>[a-z][a-z'-]{{2,}}{_NEXT_FR}{{0,3}}){_STOP}")
_LOOSE_EN = _any(r"""depression(?! (?:in|of) (?:the )?(?:19|18|20)\d\d)(?<!of the depression)  burn-?outs?  strokes?(?<!r strokes)(?<!'s strokes)(?<!his strokes)  (?:(?<=a )|(?<=bad )|(?<=his )|(?<=her )|(?<=my )|(?<=with ))cold(?= ?(?:$|[.,;:!?)\n]|(?:and|since|for|so|that|today|yesterday|last|this|but|now|again|or|from|right|when)[^a-z]))  (?:the )?flu  influenza  covid(?:-?19)?  coronavirus  anxiety  stress(?! (?:(?:at|in|on) the (?!office|workplace|job)|test|level|concentration))  fractures?  infections?  allerg(?:y|ies)  paralysis  disabilit(?:y|ies)  vertigo  fevers?  gout  tb  ms(?! (?:office|teams|word|excel|access|project|sql|windows|dos|build|degree|outlook|paint|store|azure|visio|in|edge|planner|forms|sharepoint|power|onenote|loop|copilot|exchange|dynamics|server|certified|exam)[^a-z])  concussion
    addictions?(?: to [a-z]{4,12})?  seizures?  exhaustion  infertile  cysts?  nodules?  lumps?(?= (?:in|on|under) (?:his|her|my|the|one) )  polyps?  headaches?  backaches?  palpitations  high sugar  blood pressure  blood sugar  cholesterol  heart (?:issues?|trouble)  (?:nervous|mental) breakdown  schizoid  rash  acne  gerd(?! (?:dam|talks|crisis|negotiations))  std(?! (?:dev|err|out|in|lib|deviation|error|:))  stis?  eating disorder""")
_ILL_EN = (r"(?:(?:suffer(?:s|ed|ing)?|recover(?:s|ed|ing)?|died|dies|absent|sick|ill|off(?: work| sick)?|hospitali[sz]ed|treated|admitted|operated|diagnosed|battl(?:es|ed|ing)|fight(?:s|ing)|surviv(?:ed|or)|history|because|due|living|struggl(?:es|ed|ing)|cop(?:es|ing)|deal(?:s|t|ing)|leave|caught|has|have|had|having|got|gets|developed|contracted|"
           r"prone|passed away|died|on|victim|out|down)(?: (?:from|with|of|for|to|because of|due to))?)(?: (?:a|an|the|his|her|my|their|some|severe|chronic|mild|serious|acute|major|bad|minor|clinical|very|long-term|ongoing|recurrent|high|low|terrible|suspected|untreated)){0,3}")
_SAID_EN = re.compile(rf"{_START}(?:{_ILL_EN}|(?:his|her|my|their|your|[a-z]{{3,}}'s)(?: (?:severe|chronic|recent|ongoing|long-term|postnatal))?) (?P<v>{_LOOSE_EN}){_STOP}(?! ?(?:[-_=]|is (?:getting|faster)|width|color|era|stage|test|price|call|start|war|drink|of (?!the (?:kidney|lung|eye|liver|leg|foot))|storage|front|weather|water))")
_FREE_EN = re.compile(rf"{_START}(?:(?:diagnosed|re-?diagnosed)(?: (?:last|this|in|early|recently|only) ?[a-z\d]{{0,9}})? (?:with|as)|diagnosis of(?! (?:the|this|a (?:problem|fault|failure|bug)|network|system|server|engine)(?![a-z]))|test(?:ed|s) positive for) (?:(?:a|an|the|having|being|some|very|rare|form|type|of|early|severe|mild) ){{0,5}}"
                      r"(?!(?:faulty|broken|bad|defective|damaged|dead|failing|corrupt(?:ed)?|network|disk|memory|problems?|issues?|low|worn|loose|flat|blown|talent|gift|passion)[^a-z])(?P<v>[a-z][a-z'-]{1,}(?: (?!(?:last|this|that|in|at|on|and|but|or|since|after|before|when|while|by|which|who|so|because|early|recently|is|was|has|had|will|needs?|for|from|yesterday|today|during|two|three|a|an|the|he|she|they|we|i|his|her|as|with|to|now|ago|years?|months?|weeks?|by)[^a-z])[a-z\d'-]{1,}){0,3})(?![^\W\d_])")
# Of what anybody can have in a kitchen or an engine, only with "ال": "عندها السكر", "عنده القلب".
_ILL_AR = (r"(?:مصاب(?:ه|ون|ين)?|(?:ا|ي|ت|ن)?صيب(?:ت|وا)?|مريض(?:ه)?|مرضي|مرضت?|(?:ي|ت|ا|ن)?عان[يت](?:ه|ون)?|يعانون|معاناته?ا?|(?:ي|ت|ا)?شكو|(?:ي|ت|ا)شتكي|توفي(?:ت)?|مات(?:ت)?|(?:ي|ت|ا)?تعالج|علاجه?ا?|يعالج|شفي(?:ت)?|تعافي?(?:ت)?|تشافي(?:ت)?|بسبب|جراء|اثر|نتيجه|تعرضت? ل|دواء|ادويه|نوبه|اصابته?ا?|اصابتي|حاله)"
           r"(?: (?:من|ب|ل|في|اثر|بسبب|جراء|بمرض|مرض|بداء|داء|من مرض|مشاكل|من مشاكل|من مشكله|من الام|الام|من اعراض|اعراض|حاد[هه]?|شديد[هه]?|وراثيا|منذ [ء-ي]+)){0,3}")
_HAS_AR = r"(?:عند(?:ه|ها|ي|هم|و)|لدي(?:ه|ها|هم)?|لدي [ء-ي]+(?: [ء-ي]+){0,3}|معا(?:ه|ها|ي)|عد(?:ه|ها|هم|ي)|جا(?:ه|ها|ته|تها|تني)|جات(?:ه|ها)|(?:صار|طلع|طلعت|صارت|طاح|طاحت|طلعلو|نزل)(?:ل[ء-ي]{1,2})? (?:عند|مع|لي|ل)(?:ه|ها|و|ي|هم)|معو|معاه|ف(?:ي|يه|يها)(?= (?:مرض|ال[ء-ي]*(?:سكري|سرطان|غده|كلي|قلب|ربو))))(?: (?:مرض|داء|مشاكل(?: في)?|مشكله(?: في)?|شويه|شوي|كان|من زمان|تاريخ|حاله)){0,2}"
_LOOSE_AR = _any(r"""السكر(?! (?:في|ب|و(?:ال)?(?:طحين|دقيق|زيت|ملح|شاي|قهوه|حليب|ارز|زبده|بيض|سميد|فرينه|معكرونه|مكرونه|خبز|تمر|ماء|لحم)))  الضغط(?! في)  سكر(?! و(?:ال)?(?:طحين|دقيق|زيت|ملح|شاي|قهوه|حليب|ارز|زبده|بيض|سميد|فرينه|معكرونه|مكرونه|خبز|تمر|ماء|لحم))(?=(?: و| ?[.،,:\n؟?]| ?$))  (?<!عندي )ضغط(?=(?: و| ?[.،,:\n؟?]| ?$| عالي| مرتفع| دم))  القلب  الغده  الكلي  الكليه(?! (?:الساعه|غدا|اليوم|بكره|غدوه|بعد))  الكلاوي  الكبد  المعده  القولون  الاعصاب  الظهر(?=(?: و| ?[.،,:؟!\n]| ?$| منذ| من زمان| والرقبه))  المفاصل  الصدر  الحساسيه  حساسيه(?! من (?:ال)?(?:كذب|ناس|نقد|كلام|موضوع|ظلم))  الجلطه  جلطه  الديسك  ديسك(?! (?:خارجي|دور|صلب|\d))  الدسك  الغضروف  (?:ال)?(?:سعله|كحه)(?: (?:ناشفه|جافه|قويه|مستمره))?  (?:ال)?حراره(?= ?(?:$|[.،,:\n؟?]| و| عاليه| مرتفعه| شديده))  السخانه  (?:ال)?(?:كريب|رشح|زكام)  (?:ال)?نوبه(?= ?(?:$|[.،,؟?]))  (?:ال)?(?:خفقان|غثيان|استفراغ|اسهال|امساك|حرقه|تعب مزمن|ارق|تنميل)  الشقيقه(?! (?:الكبري|الصغري|الوحيده))  الطنسيو  الطنسيون  الغده الدرقيه  صداع(?: نصفي| مزمن)?
    الصداع(?: النصفي)?  الكوليسترول  كوليسترول  كورونا  الكورونا  كوفيد(?:[ -]?19)?  الانفلونزا  انفلونزا  الحمي  حمي(?: شديده)?  قلق(?: مزمن| نفسي)?(?! (?:بشان|من|حول|ازاء|علي|بخصوص))  القلق  الاعاقه  اعاقه  السمنه  الادمان  ادمان  الخبيث  المرض الخبيث  مرض خبيث  المرض العضال  مرض (?:نفسي|مزمن|نادر|عقلي|وراثي|خطير|جلدي|عضال)  امراض(?: ال[ء-ي]+| مزمنه)?
    توحد  السل  سل  درن  الانهيار العصبي  انهيار عصبي  حاله نفسيه  الاختناق  (?:ال)?دوار(?: البحر)?(?= ?(?:$|[.،,:؟!\n]| و| شديد| مستمر))  الصفراء?(?= ?(?:$|[.،,؟!\n]))  دوخه  نزيف  كسر(?:ا|ين)? (?:في )?(?:ال)?(?:يد|ذراع|ساق|قدم|كتف|حوض|انف|ركبه|رجل|ضلع|كاحل|اصبع|جمجمه)[ء-ي]*  حروق  جروح  تسمم(?: غذائي)?  اغماء  الم (?:في |ب)?(?:ال)?[ء-ي]{2,}  الام (?:في |ب)?(?:ال)?[ء-ي]{2,}  وجع (?:في |ب)?(?:ال)?[ء-ي]{2,}  الزهري  السيلان  الحصبه  الحصبه الالمانيه  اجهاض  الاجهاض  ارتفاع (?:في )?(?:الضغط|السكر)  البروستات[اه]?  العقم  النقرس  الفتق  الزائده  المراره  البواسير  الدوالي  الشلل  شلل""")
_SAID_AR = re.compile(rf"(?<![ء-ي])[وف]?(?!(?:بسبب|جراء|اثر|نتيجه) (?:ال)?(?:ضغط|قلق|سكر|شلل|ادمان|انهيار)(?! (?:ال)?(?:دم|عصبي|نفسي|مزمن)))(?:{_ILL_AR}(?: |(?<= ب)|(?<= ل))|{_HAS_AR} )[بل]?(?P<v>{_LOOSE_AR}{_AR_TAIL}){_END}(?! (?:في |ب)?(?:ال)?(?:عمل|شغل|مالي|مروري|زمني|نفسي في|الاسعار|السوق))")
_MIXED = re.compile(rf"(?<![ء-ي])[وف]?{_HAS_AR} (?:ال)?(?:la |le |l'|une? |des |du )?(?P<v>{_LOOSE_FR}{_TAIL_FR}){_STOP}")
_ORGAN_AR = re.compile(rf"(?<![ء-ي])[وف]?[بل]?(?P<v>(?!(?:فشل|تلف|انسداد|قصور|ضعف|خلل) كلي(?![ء-ي])(?! (?:حاد|مزمن))|كسر قلبي|[ء-ي]+ بيد |(?:مشكله|مشاكل|خلل) (?:ظهر|سمع|بصر|عين|يد|قدم|راس|صدر|حلق) )(?:(?:ال)?(?:مشاكل(?! في راس)(?! اليد)|مشكله(?! في راس)(?! في اليد)(?! اليد)(?! الراس)|الام|الم|وجع|اوجاع|امراض|مرض|سرطان|ورم|اورام|عمليه|عمليات|جراحه|زراعه(?! (?:ال)?لوز)|كسر|التهاب|ضعف|قصور|فشل|تلف|انسداد|تضخم|تليف|حصي|حصوات|نزيف|ضمور|اعتلال|حساسيه|تشوه|خلل|صعوب(?:ه|ات)))(?: (?:حاده?|مزمنه?|شديده?|بسيطه?|خطيره?|صحيه|وظائف|عضله|في عضله))?(?: (?:في |ب|من |علي )| ){_BODY_AR}{_AR_TAIL}){_END}")
_NOT_AR = r"(?!(?:(?:و|ف)?(?:هو|هي|هم|انه|انها|انا|لكن|كما|منذ|قبل|بعد|حسب|خلال|حتي|عن|في|علي|الي|من|مع|ان|لا|لم|لن|ما|قد|كان|كانت|ثم|او|ولا|لذلك|لذا|حيث|بحسب|بينما|عندما|اثناء|ويحتاج|يحتاج|تحتاج|الان|اليوم|امس|هذا|هذه|ذلك|الذي|التي|بما|مما|ادت|ادي|نقل|نقلت|عام|يوم|السنه|العام|الشهر|الاسبوع|جدا|فقط|ايضا|بسبب|لدي|عند)(?![ء-ي])|[وي][ء-ي]{3}))"
_FREE_AR = re.compile(rf"(?<![ء-ي])[وف]?(?:مصاب(?:ه|ون|ين)?|اصيب(?:ت|وا)?|(?:تشخيص(?:ه|ها|ي)?|شخصت|شخصوه|شخصه|شخصها)(?: [ء-ي]+){{0,3}}?|اصابته?ا?|الاصابه|تشخيص (?:اصابته?ا?|الاصابه)) (?:بمرض |بداء |بمتلازمه |بنوع من |ب)(?=[ء-ي]{{3}})(?P<v>{_NOT_AR}(?!(?:نجاح|خيبه|احباط|شكل|طلق|رصاص|شظايا|نيران|اعيره|عيار|قذيفه|صاروخ|حجاره|عدد|مدينه|الطلق|الرصاص|الغه?|سكين|دقه|سرعه|انه|ان|خسائر|اضرار|صدمه من|دهشه|عطل|اعطال|ملل|الملل|ذعر|الذعر|ارهاق السوق)[^ء-ي])[ء-ي]+(?: {_NOT_AR}(?:ال)?[ء-ي]+){{0,2}}){_END}")
# Dialects in Latin letters: "mama 3andaha el sokkar"
_CHAT_WORD = (r"(?:(?:el|al|ed|es|as|er|ar|l|il)[ -]?)?(?:(?:2|q|k|9)[ouw]+lon(?: (?:3|a)as[ae]bi)?|s[ou]+k+[aeou]*r[iy]?|d[ae]?(?:gh|8|g)[ -]?[aeo]?t|tension(?! (?:fel|fil|f|dans|electri))|(?:9|2|q|g|k)alb(?! (?:kbir|tayeb|abya))|k(?:e|i)l[aeiy]+(?! (?:gh?od|el youm|lyoum|taw|m3a))|kabed|rab[ouw]+|s[ae]r[ae]?tan|canc[ei]r(?: (?:mta3|ta3|dyal|fel|fi|f) (?:el |l|es |s)?[a-z\d]{3,9})?|(?:7|h)ass?as[iy]+[ae]h?|(?:j|g)al[td]?a|an[ei]mi[ae]|(?:fa[92qk]r|fakr) (?:el[ -]?)?dam+|"
              r"[ei]kti[2a3']?ab|depression|asthme|diab[ea]te?s?|gh?od{2,}a|8od+a|dis[kq](?:ue)?(?! (?:d[uo]r|ext|usb|\d|full|space|fail|err|usage|i/?o|read|write|quota|image|is |was |plein|satur))|r[ou]+m[ae]ti[sz]m[ea]?|corona|sida|sar3|jlala|kelwa|kolest[aeo]r[ou]+l|b[ou]+[ -]?z[ae]?l+[ou]+m|ch?(?:9|q|k)i(?:9|q|k)a|epilepsie|migraine|khabith|mo[zs]men)")
_CHAT = re.compile(rf"(?<![^\W_])(?:3and?(?:o|ou|u|aha|ha|i|y|hom|hum|ah)?|3nd(?:o|ou|u|ha|i|y|hom)|(?:ma|m)3(?:ah|aha|ou|o)|fi(?:h|ha)(?! (?:el |l)?s[ou]k)|(?:l?walid[ai]?|baba|mama|mm?i|yemma|ommi|jad+[ai]?|khoya|okhti|rajli|mrati|3ammi|khali)(?: (?:dyali|mte3i|mta3i|ta3i))? fi(?:h|ha)|(?:mrid|mridh|marid|mareed|mreed|mrida|marida|mridha|mareeda)(?: b[ie]?| bel| bil| bl)?|(?:y|t)3ani (?:men|mn|min)|[mn]osab(?:a)? b[ei]?)(?: (?:mard|marad|mrd|b))?(?: |-|(?<=b))"
                   rf"(?P<v>{_CHAT_WORD})(?![^\W_])|(?<![^\W_])(?P<w>b[ou]+[ -]?z[ae]?l+[ou]+m|operation (?:dyal|mta3|ta3) (?:el[ -]?|l)?(?:3[ae]?[iy]n(?:in|ih|o|ou|i)?|(?:9|2|q|g)alb|rokba|dhhar|dhar)|3amali(?:ya|yya|a|yet|et) (?:(?:3al|3la|fel|fi|fil|f|lel|mta3|ta3) ?)?(?:el[ -]?|l)?(?:9|2|q|g)alb|3amali(?:ya|yya|a) (?:jira7iya|jir[ae]hiya))(?![^\W_])")

# "عنده السكر والضغط", "suffers from depression and anxiety": what follows one is another.
_JOIN = r"(?: ?[,،/+&] ?|,? (?:et|and|or|ou|w|و|او|ولا|wela|wla|plus|avec|with) | و)(?:une? |des |de la |de l'|du |de |d'|la |le |les |l'|a |an |the |his |her |sa |son |[بل])?"
_OTHERS = rf"(?:(?:(?:entorses?|fractures?|operations?|chirurgies?) {_BODY_FR}|{_LOOSE_FR}{_TAIL_FR}|{_LOOSE_EN}){_STOP}|{_LOOSE_AR}{_AR_TAIL}{_END}|{_CHAT_WORD}(?![^\W_]))"
_BIRTH_WORDS = r"(?:maternite|maternity|enceinte|pregnant|(?:ال)?(?:ولاده|امومه|وضع|حامل|حمل))"
_ALSO = re.compile(rf"{_JOIN}(?P<v>{_OTHERS})(?![-_=])")
_KNOWN = re.compile(rf"(?<![^\W_])(?P<v>{_OTHERS})")
# "Absent : grippe", "سبب الغياب: صداع", and a question about one: "C'est quoi l'angoisse ?", "What is gout?"
_BIRTH = re.compile(rf"(?<![^\W_])(?P<v>{_BIRTH_WORDS})(?![^\W_])")
_CAUSE = re.compile(rf"(?<![^\W_])(?:(?:absen(?:te?s?|ce)|motifs?(?:[ _](?:de l'|d'|de )?(?:absence|arret|conge))?|raisons?|arret|cause|reasons?(?: for absence)?|(?:absence|leave)[ _]reason|(?:ال)?سبب(?: (?:ال)?(?:غياب|اجازه|تاخير))?|غائب|غياب)[\"' ]{{0,2}}[:=(–-][\"' ]{{0,2}}|"
                    rf"(?:qu'est[ -]ce que?|c'est quoi|symptomes? d[eu]s?|vaccin(?:ation)? contre|prevention d[eu]|what(?: is|'s| are)|symptoms of|(?:ما (?:هي|هو|هيا)|(?:شنو|شنوه|ايش|شو)(?: (?:هي|هو|هيا))?)|(?:كيف|ماذا)[ء-ي ]{0,14} وقت|بفكر انها|(?:ال)?(?:اعراض|لقاح|اسباب)) ?(?:la |le |l'|les |the )?(?!(?:ال)?ضغط|stress))(?P<v>{_OTHERS}|{_BIRTH_WORDS}(?![^\W_]))")
_BEFORE = re.compile(rf"(?<![^\W_])(?P<v>{_OTHERS}){_JOIN}")

# ---------------------------------------------------------------- the value of a label, or of a column
_NONE = re.compile(r"[^\w]*(?:(?:(?:dm_)?[a-z]{2,14}_[a-z]{0,5}\d{1,7}|neant|ras|r\.a\.s\.?|aucune?s?|non|oui|none|no|yes|nil|n/?a|null|nan|nc|normale?|true|false|sans|rien|inconnue?|unknown|en cours|a completer|pending|todo|tbd|لا|نعم|لا يوجد|لا شيء|لايوجد|سليم|طبيعي|غير معروف|بدون)[^\w]*)?")
_TITLES = _any("""diagnostics?(?: (?:medical|principal|final|associe|retenu|clinique|d'entree|de sortie))?  diagnos[ei]s(?: (?:code|description|name|text))?  (?:primary|final|admitting|medical|discharge) diagnosis  pathologies?(?: chroniques?| principale)?  maladies?(?: chroniques?| connues?| professionnelle)?
    affections?(?: longue duree)?  antecedents?(?: medicaux| personnels| familiaux| chirurgicaux)?  allergies?(?: connues?)?  known allergies  handicaps?  type de handicap  disabilit(?:y|ies)  medical (?:condition|history|conditions|problems|notes)  health (?:condition|problems?|conditions)  illness(?:es)?  diseases?  chronic (?:diseases?|illness(?:es)?|conditions?)
    motifs? (?:medical|de (?:la )?consultation|d'hospitalisation|de l'arret|d'admission|de l'absence medicale|d'arret)  nature de la maladie  etat de sante  probleme de sante  traitements?(?: en cours| actuels?| medical| prescrit| suivi| chronique)  medicaments?(?: prescrits?| en cours)?  medications?  current medications?  prescribed (?:drugs?|medications?)  interventions? chirurgicales?  chirurgies?  operations? subies?  surger(?:y|ies)
    (?:ال)?تشخيص(?: (?:ال)?(?:طبي|نهائي|مبدئي|اولي|رئيسي|سريري))?  (?:ال)?(?:مرض|امراض)(?: (?:ال)?(?:مزمنه?|سابقه|وراثيه))?  نوع (?:ال)?(?:مرض|اعاقه|اصابه|عمليه|جراحه)  (?:ال)?(?:حاله|وضع) (?:ال)?(?:صحيه?|مرضيه|طبيه)  (?:ال)?(?:سوابق|تاريخ) (?:ال)?(?:مرضيه?|طبيه?|عائليه|جراحيه)  (?:ال)?حساسيه  (?:ال)?(?:ادويه|دواء)(?: (?:ال)?(?:موصوفه?|حاليه?))?  (?:ال)?وصفه (?:ال)?طبيه  (?:ال)?علاج(?: (?:ال)?(?:حالي|موصوف|طبي))?  (?:ال)?(?:عمليه|عمليات)(?: (?:ال)?جراحيه)  (?:ال)?اعاقه  سبب (?:ال)?(?:زياره|مراجعه|دخول|اجازه مرضيه|غياب المرضي|تنويم)  (?:ال)?شكوي(?: (?:ال)?رئيسيه)?  تشخيص الحاله  (?:ال)?ملاحظات (?:ال)?صحيه  (?:ال)?(?:عمليات|جراحات) (?:ال)?سابقه  observations? medicales?  (?:type|nom) de (?:la )?(?:maladie|blessure|allergie)  ald  problemes? de sante  (?:allergies?|intolerances?|restrictions?|regimes?) alimentaires?  intolerances?  traitements? d'urgence  medicaments? pris  conditions? medicales?  (?:remarques?|notes?|infos?|informations?|restrictions?|situation) medicales?  contre[- ]?indications?  reason for (?:the )?(?:visit|consultation|admission|referral)  pai  nature de l'affection  suivi medical
    (?:diagnosis )?dx  pmh  (?:medical|health) (?:notes?|issues?|alerts?)  type of injury  (?:disability|injury|illness|allergy) type  (?:food|drug) allergies  medications? on site  (?:current )?meds  drug name  (?:past|previous) surger(?:y|ies)  chief complaint  special needs
    اسم (?:ال)?(?:مرض|دواء)  نوع (?:ال)?حساسيه  (?:ال)?سوابق الصحيه  (?:ال)?ملاحظات (?:ال)?طبيه  سبب (?:ال)?اجازه (?:ال)?مرضيه  (?:ال)?(?:حاله|وضع) (?:ال)?صحيه?  (?:ال)?ادويه (?:ال)?حاليه""")
# These name an illness only among patients: "Motif : panne", "Traitement : 1 200", "Condition: new".
_DOUBTFULS = _any("""motifs?  symptom(?:e?s)?  (?:ال)?اعراض  health(?: status)?  sante  prescriptions?  ordonnances?  blessures?  injur(?:y|ies)  drugs?  (?:ال)?اصابه  traitements?  treatments?  conditions?  reasons?  operations?  interventions?  procedures?  causes?  resultats?  السبب  ملاحظات طبيه  النتيجه  العمليه""")
# What stands below or behind these can be a holiday too: only the words that we know are hidden.
_ABSENCE = re.compile(r"[^\w]*(?:(?:motifs?|types?|natures?|raisons?|causes?) (?:de l'|d'|de |du )?(?:absences?|arrets?|conges?)|(?:absence|leave) (?:reason|type)|(?:reason|type) (?:for|of) (?:absence|leave)|(?:ال)?(?:سبب|نوع) (?:ال)?(?:غياب|اجازه)|السبب|motifs?|reasons?)[^\w]*")
_AND = r"(?: ?(?:/|&|,|\+| et | and | ou | or | و) ?[^/|;\t\n:]{2,30})?"
_MORE = r"(?:\(s\))?(?: ?\([^()\n]{1,20}\)| \d{1,2}| (?:declaree?s?|actuel(?:le)?s?|en cours|signalee?s?|constatee?s?|traitee?s?|confirmee?s?|(?:du |de la |de l')(?:patiente?|malade|assuree?|employee?|eleve|agent)|current|reported|known|(?:ال)?(?:حالي|سابق|حال|مصرح ب|معروف)[هي]?ه?|المريض|الموظف))?"
_TITLE, _DOUBTFUL = re.compile(rf"[^\w]*(?:n° )?(?:[^/|;\t\n:]{{2,30}} ?/ ?)?{_TITLES}{_MORE}{_AND}[^\w]*"), re.compile(rf"[^\w]*{_DOUBTFULS}[^\w]*")
# The other titles of such a table.
_HEAD = re.compile(r"[^\w]*(?:(?:nom|prenom|name|patient|malade|employe|salarie|assure|eleve|agent|joueur|joueuse|player|employee|worker|matricule|id|ref|reference|n°|no|num|numero|number|code|date|jours?|days?|duree|duration|debut|fin|start|end|age|sexe|sex|gender|service|departement|department|medecin|docteur|doctor|physician|ville|city|telephone|tel|phone|cin|email|"
                   r"montant|amount|prix|price|statut|status|commentaires?|comments?|produits?|products?|articles?|quantites?|qty|designation|remarques?|notes?|observations?|medicaments?|posologie|dose|acte|chambre|room|full name|first name|last name|student|classe|class|grade|dossier|file|adresse|address|pays|country|societe|company|client|manager|responsable|poste|job|الاسم|اسم|المريض|الموظف|اللاعب|الطبيب|التاريخ|تاريخ|المده|الايام|العمر|السن|القسم|الرقم|رقم|الهاتف|المبلغ|ملاحظات|الجنس|الحاله|الجرعه|اللقب|المدينه|البلد|الجنسيه|العنوان|الصف|الشركه|الوظيفه|الملف|المدير)(?![^\W\d_])[^\n]{0,24})")
# The titles alone, or with what only a title has behind it: in a table that has begun, "Service Achats" and "Department B" are values.
_ONLY = re.compile(r"[^\w]*(?:(?:nom|prenom|name|date|duree|nombre|n°|numero|number|ref|id|الاسم|اسم|تاريخ|رقم|عدد|مده)(?![^\W\d_])[^\n]{0,24}|(?:patient|malade|employe|employee|salarie|assure|eleve|student|agent|worker|matricule|reference|no|num|code|jour|day|age|sexe|sex|gender|service|departement|department|medecin|docteur|doctor|ville|city|telephone|tel|phone|cin|email|montant|amount|prix|price|statut|status|"
                   r"commentaire|comment|produit|product|article|quantite|quantity|qty|designation|remarque|note|observation|dose|posologie|acte|chambre|room|classe|class|dossier|adresse|address|pays|country|societe|company|client|manager|responsable|poste|job|debut|fin|start|end|reprise|rubrique|libelle|base|taux|cotisation|total|stock|couleur|colou?r|taille|size|lot|ticket|bug|issue|owner|priorite|priority|joueur|player|parcelle|culture|"
                   r"المريض|الموظف|الطبيب|التاريخ|المده|الايام|العمر|السن|القسم|الرقم|الهاتف|المبلغ|ملاحظات|الجنس|الحاله|الجرعه|اللقب|المدينه|البلد|الجنسيه|العنوان|الصف|الشركه|الوظيفه|الملف|المدير|المنتج|الكميه|السعر|اللون|البيان|التذكره)(?:e|e?s)?(?: (?:id|no|n°|name|number|code))?)[^\w]*")
_NUMBER = re.compile(r"[\d\s.,/:%€$+-]+(?: ?(?:dt|eur|tnd|jours?|days?|j|h))?")
_YEAR = re.compile(r"(?:19|20)\d\d")
# Tables of bugs, and of goods, have a "Diagnosis" and a "Treatment" too.
_TICKET = re.compile(r"[^\w]*(?:(?:رقم|n°|no|num|numero|id) (?:de |du )?)?(?:tickets?|bugs?|issues?|incidents?|(?:ال)?تذكره|(?:ال)?بلاغ)(?: ?(?:id|ids|n°|no|number|key|#))?[^\w]*")
_REPAIR = re.compile(r"[^\w]*(?:assignees?|assigned to|fix(?:ed in)?|commit|build|sprint|severity|stack ?trace|model|accuracy|dataset)[^\w]*")
_GOODS = re.compile(r"[^\w]*(?:articles?|produits?|products?|items?|machines?|vehicules?|vehicles?|equipements?|equipment|materiels?|materiau[x]?|(?:ال)?(?:منتج(?:ات)?|سلعه|اله|سياره|ماده|صنف))[^\w]*")
_PEOPLE = re.compile(r"[^\w]*(?:nom(?: (?:et |& ?)?prenom)?|prenom|patiente?|malade|employee?|salariee?|assuree?|eleve|agent|joueu(?:r|se)|name|full name|employee|worker|student|patient|player|الاسم(?: [ء-ي]+){0,2}|المريض|الموظف|الطالب|التلميذ|اللاعب)[^\w]*")
# A payslip, fields and houses have "Maladie" and "Traitement" too.
_OTHER = re.compile(rf"{_START}(?:rubriques?|cotisations?|organisme|taux|part (?:salariale|patronale)|parcelles?|cultures?|verger|crops?|field|plantes?|batiments?|facades?|tickets?){_STOP}|{_AR}(?:ال)?(?:محصول|حقل|مبني){_END}")
_ABOUT_SOMEBODY = re.compile(r"[^\w]*(?:nom|prenom|name|full name|patiente?|malade|matricule|dossier|employee?|salariee?|assuree?|eleve|agent|joueu(?:r|se)|worker|student|player|الاسم|المريض|الموظف|الطالب|التلميذ|اللاعب)(?![^\W\d_])")
_DIAGNOSIS = re.compile(r"diagnos|تشخيص")
_PLAYER = re.compile(rf"{_START}(?:joueu(?:r|se)s?|players?|golfeurs?|golfers?|clubs?){_STOP}|{_AR}(?:ال)?لاعب{_END}")   # of golf, with a handicap that is none
_MONEY = re.compile(rf"{_START}(?:montants?|amounts?|salaires?|salary|primes?|brut|net){_STOP}|{_AR}(?:ال)?(?:مبلغ|راتب){_END}")
# Beside a name these are of the person: "Nom;Traitement"
_OF_PEOPLE = re.compile(r"[^\w]*(?:traitements?|treatments?|symptom(?:e?s)?|(?:ال)?اعراض|blessures?|injur(?:y|ies)|sante|health(?: status)?|prescriptions?|ordonnances?|drugs?|(?:ال)?اصابه)[^\w]*")
_TREATED = re.compile(r"[^\w]*(?:traitements?|treatments?|symptom(?:e?s)?|(?:ال)?اعراض|blessures?|injur(?:y|ies)|prescriptions?|ordonnances?|drugs?|(?:ال)?اصابه|operations?|interventions?|procedures?|العمليه)[^\w]*")
_MEDICAL = re.compile(rf"(?<!\w)(?:patiente?s?|malades?|medecins?|docteurs?|doctors?|physicians?|hopita(?:l|ux)|hospitals?|cliniques?|clinics?|certificat medical|medical certificate|ordonnances?|prescriptions?|consultations?|hospitalisations?|infirmi[a-z]{{2,4}}|nurses?|dr|arrets? (?:maladie|de travail)|sick leave|conge maladie|cnam|mutuelle)(?!\w)|"
                      rf"{_AR}(?:ال)?(?:مريض|مريضه|مرضي|طبيب|طبيبه|دكتور|دكتوره|مستشفي|مصحه|عياده|شهاده طبيه|اجازه مرضيه|وصفه|ممرض|ممرضه|تقرير طبي|طبي|طبيه){_END}")
# Somebody, for a label such as "Diagnostic :", which a program or a garage writes too.
_SOMEBODY = re.compile(rf"{_START}(?:employe[es]{{0,2}}|employees?|salarie[es]{{0,2}}|assure[es]{{0,2}}|eleves?|nom|prenom|full name|age|ans|years old|mme|mlle|madame|monsieur|mrs?|ms|m\.|ne le|nee le|son|her|his){_STOP}|\[(?:per|name|dm_name|person)_|{_AR}(?:ال)?(?:موظف|موظفه|اسم|سيد|سيده|عمر|سنه|طالب|طالبه|مومن له){_END}")
# "Diagnostic : écran cassé" in a repair ticket.
_THING = re.compile(rf"{_START}(?:appareils?(?! (?:auditif|dentaire|respiratoire))|ecran|carte mere|batterie|vehicules?|voiture|moteur|pneus?|devis|garantie|ordinateur|iphone|samsung|laptop|devices?|printer|imprimante|serveurs?|servers?|uptime|port|battery|engine|warranty|reparations?|repairs?|disque dur|cout|commandes?|orders?|produits?|products?|locataire){_STOP}|{_AR}(?:ال)?(?:شاشه|سياره|محرك|جهاز|ضمان|خادم|بطاريه|طابعه|حاسوب){_END}")
_SYMPTOM = re.compile(r"symptom|اعراض")
_CLEAR = re.compile(r"medica|consultation|hospitalisation|malad|patholog|antecedent|allerg|handicap|disabilit|sante|health|illness|disease|surg|chirurg|symptom|grossesse|مرض|امراض|صحي|حساسيه|اعاقه|ادويه|طبي|جراح|سوابق")
_LABEL = re.compile(rf"(?<![^\W_])(?<!assurance )(?<!assurances )(?<!conge )(?<!conges )(?<!arret )(?<!caisse )(?<!cotisation )(?<!indemnite )(?<!delai de )(?<!delais de )(?P<t>(?:{_TITLES}|{_DOUBTFULS}){_MORE})[ \t*\"'»)]{{0,4}}(?:[:=：]|(?<=[a-zء-ي])>)[ \t*\"'«]{{0,4}}")
# "Maladie : 7 %", "Médicaments : 45,200 DT", "Chirurgie : 2e étage"
_FIGURE = re.compile(r"[^\w]*\d[\d\s.,/:-]*(?:$|%|e etage|(?:jours?|days?|heures?|hours?|mois|months?|semaines?|weeks?|ans?|years?|dt|tnd|dinars?|eur|euros?|usd|mad|dzd|dh|da|ايام|يوم|يوما|دينار|درهم|ريال|جنيه|اشهر|شهر|اسبوع)(?![^\W\d_])|[€$£])[^\n]{0,40}|[^\w]*(?:cotisations?|taux|part)(?: (?:salariale?|patronale?|employeur|employee?|global|de|cotisation)){0,3}[ :]{0,3}\d[^\n]{0,40}")
# What a computer, a chair or a market has too: "the laptop has an infection", "الاقتصاد يعاني من نزيف".
_SOFT = re.compile(r"(?:infections?|grippee?s?|virus|cancers?|paralysies?|stress|anxiety|depression|tension|fractures?|(?:broken|jambe cassee|bras casse)[a-z ]{0,14}|hernies?|hemorragies?|memory loss|[a-z ]{0,20}problems|coma|allerg[a-z ']{1,30}|insuffisance [a-z ]{1,20}|(?:ال)?(?:نزيف|شلل|قلق|ضغط|سكر|سرطان|فيروس|انهيار|ضعف|خلل|تلف|كسر|جروح|نقص|انسداد|مشكله|مشاكل|فتق|ادمان|حساسيه|حراره)[ء-ي ]{0,24})")
_THINGS = re.compile(rf"{_START}(?:laptop|pc|postes? \d{{1,3}}|serveurs?|servers?|computers?|network|reseau|website|site web|appli?|chairs?|tables?|desks?|sofa|stool|crane|pneus?|moteur|machine|economi[ea]|economy|markets?|marches?|investors?|dinar|inflation|transports|budget|supplier|fournisseurs?|chantier|batter|weld|beam|bug|reunions?|syndicats){_STOP}|"
                     rf"{_AR}(?:ال)?(?:اقتصاد|سوق|مدينه|دينار|شركه|مشروع|نقل|حركه|حاسوب|جهازي?|كمبيوتر|هاتفي?|محرك|منتخب|فريق|دوله|رافعه|مضخه|كوشوك|عجله|اطار|سياره|طريق|بقال|محل|مخزن|متوفر|اسعار|سعر|قهوه|زيت|دقيق|اسمنت|بنوك|ميناء|مواني|تطبيق|خادم|شبكه){_END}")
_OURS = re.compile(rf"{_START}(?:mon fils|ma fille|mon mari|ma femme|ma mere|mon pere|my (?:son|daughter|husband|wife|mother|mum|mom|father|dad)){_STOP}|{_AR}(?:عندي|اني|انا|ابني|ابنتي|بنتي|ولدي|زوجي|زوجتي|امي|ابي|والدي|والدتي|اخي|اختي){_END}")
# In a horoscope Cancer is a sign.
_STARS = re.compile(r"horoscope|zodia|astrolog|belier|gemeaux|ascendant|(?:21|22) (?:juin|june)|الابراج|(?<![ء-ي])(?:ال)?برج |الجوزاء|مواليد (?:ال)?(?:سرطان|اسد)|الاسد ?:")
# "[PER_1]", hidden before
_TOKEN = re.compile(r"\[?\[[a-z][a-z_]{1,14}_[a-z]{0,5}\d{1,7}\]")
# A sentence that goes on on the next line, as in a PDF or a mail, and two spaces for one.
_GAPS = re.compile(r"(?<=[^\n]{8}(?:[^\W\d_]|,))[ \t]*\r?\n[ \t]*(?=[a-z][^\n;|\t:=]{0,300}(?:\n|$))|(?<=[^\n]{29}(?:[ء-ي]|،))[ \t]*\r?\n[ \t]*(?=[ء-ي][^\n;|\t:=]{0,300}(?:\n|$))|(?<=[^\W\d_])[ \u00a0]{2,3}(?=[^\W\d_])")
_ENDS = re.compile(r"[.](?=\s|$)|[\n\t|{}<\"]|(?<!\d)\]|;(?=\S)|[ ,،;–-]+(?=[^\W\d_][^\n:,،;.]{1,28}? ?[:=])|\s*$")
# A row of a table: a cell between quotes can run over several lines.
_ROW = re.compile(r'(?:(?<![^\t|;,\n])"[^"]{0,2000}"(?![^\t|;,\n\r])|[^\n])+')
_BULLET = re.compile(r"[ \t]*(?:[-*•–]|\d{1,2}[.)])[ \t]+")


def _value(title: str, value: str, medical: bool) -> bool:
    """Does what stands under this title name an illness or a treatment?"""
    if _TITLE.fullmatch(title) is None and not (medical and _DOUBTFUL.fullmatch(title) is not None):
        return False
    return len(re.findall(r"[^\W\d_]", value)) > 1 and _NONE.fullmatch(value) is None and _FIGURE.fullmatch(value) is None


def _until(low: str, a: int) -> int:
    """Where the value that begins here ends."""
    part = low[a:a + 1000]
    end = _ENDS.search(part)
    return a + len((part if end is None else part[:end.start()]).rstrip(" ,،;\"'\r*"))


def _beside(places: list[int], spans: list[tuple[int, int]]) -> list[bool]:
    """For each label, in order: does one of these places stand up to 400 letters before or after it?"""
    out, k = [], 0
    for a, b in spans:
        while k < len(places) and places[k] < a - 400:
            k += 1
        i = k
        while i < len(places) and a <= places[i] and places[i] < b:   # in the label itself
            i += 1
        out.append(i < len(places) and places[i] < b + 400)
    return out


def _labels(low: str) -> list[tuple[int, int]]:
    """"Diagnostic : hépatite C", and the list below or beside it. Also in the text of a program, so somebody must be near: "Diagnosis: the disk is full" says nothing of a person."""
    out: list[tuple[int, int]] = []
    labels = list(_LABEL.finditer(re.sub("_", " ", low)))   # medical_history
    if len(labels) == 0:
        return out
    spans = [m.span() for m in labels]
    medical = _beside([m.start() for m in _MEDICAL.finditer(low)], spans)
    somebody = _beside([m.start() for m in _SOMEBODY.finditer(low)], spans)
    things = _beside([m.start() for m in _THING.finditer(low)], spans)
    record = _beside([m.start() for n, m in enumerate(labels) if _TITLE.fullmatch(m.group("t")) is not None and somebody[n] and not things[n]], spans)   # "diagnostic": ..., "traitement": ...
    done = 0
    for n, m in enumerate(labels):
        if m.start() < done:   # in the value of the one before
            continue
        a, title = m.end(), m.group("t")
        if _CLEAR.search(title) is None or _TITLE.fullmatch(title) is None:
            sure = (_TITLE.fullmatch(title) is not None or _SYMPTOM.search(title) is not None) and somebody[n]   # "Motif :" behind a name is no illness yet
            thing = things[n]
            value = low[a:_until(low, a)]
            if not medical[n] and not (record[n] and _TREATED.fullmatch(title) is not None) and (thing or not sure) and _TITLE.match(value) is None:
                k = _KNOWN.match(value)   # "Diagnostic : vertiges" names one in any place
                if not thing and k is not None and k.end() == len(value) and _TITLE.fullmatch(title) is not None:
                    out.append((a, a + len(value)))
                continue
        if low[a:a + 1] == "[" and _TOKEN.match(low[a:a + 30]) is None:   # "allergies": ["arachide", "lait"]
            stop = re.match(r"[^\]]{0,400}\]", low[a:a + 402])
            for x in re.finditer(r"[^\"\[\],\s][^\"\[\],\n]*", "" if stop is None else stop.group()):
                if _value(title, x.group(), True):
                    out.append((a + x.start(), a + x.end()))
            continue
        if re.match(r"\s*\n", low[a:a + 20]) is None:
            b = _until(low, a)
            if _value(title, low[a:b], True):
                out.append((a, b))
                done = b
            continue
        for line, row in enumerate(re.finditer(r"[^\n]+", low[a:a + 600])):   # the value stands on the next line, or in a list below
            bullet = _BULLET.match(row.group())
            if line > 12 or (line > 0 and bullet is None) or re.search(r"[:=]", row.group()) is not None:
                break
            begin = re.search(r"\S", row.group()) if bullet is None else re.search(r"$", bullet.group())
            first = a + row.start() + (0 if begin is None else begin.start())
            b = _until(low, first)
            if _value(title, low[first:b], True):
                out.append((first, b))
            if bullet is None:
                break
    return out


def _split(row: str, mark: str) -> list[tuple[int, int]]:
    """Where the cells of a row are; between quotes a mark parts nothing."""
    out, start, quoted = [], 0, False
    for i, c in enumerate(row + mark):
        if c == '"' and (quoted or row[start:i].strip() == ""):
            quoted = not quoted
        elif c == mark and (not quoted or i == len(row)):
            out.append((start, i))
            start = i + 1
    return out


def _columns(low: str) -> list[tuple[int, int]]:
    """The cells below "Diagnostic", "التشخيص", and the one beside it when the titles stand in the first column. In a table that has begun, a cell that says
    "Allergie" or "Maladie" is a value: only a row made of titles begins another one."""
    out: list[tuple[int, int]] = []
    rows = [_in_a_string(m.start(), m.group()) for m in _ROW.finditer(low)]
    mark, width, columns, absences, last, loose, other, people, sick, note = "", 0, [], [], 0, False, False, False, False, False
    for n, (at, row) in enumerate(rows):
        blank = at - last > 1
        gap = blank or note
        last, note = at + len(row), False
        sign = ""
        if gap and loose and mark in (",", "،"):   # a line of a letter has commas too
            mark = ""
        for x in "\t|;؛,،":
            if sign == "" and x in row and ((mark == x and (loose or x not in ",،")) or x not in ",،" or re.search(r",\S", row) is not None or _all_titles(row, x)):   # "Nom, Maladie, Ville" is a row, "Bonjour, merci" is not
                sign = x
        if sign == "" or len(row) > 20000:
            if blank:   # a line of its own, such as "Total" or a remark, ends no table
                mark = ""
            note = len(row) > 40
            continue
        cells = _split(row, sign)
        names = [_plain(row[a:b]) for a, b in cells]
        full = [k for k, x in enumerate(names) if x != ""]
        if len(full) == 0:
            continue
        if mark != sign or (gap and len(cells) != width):
            mark, width, columns, absences, other, people, sick = sign, 0, [], [], False, False, False
            loose = re.search(r",\S", row) is None
        absence = [_ABSENCE.fullmatch(x) is not None for x in names]
        of_ill = [_TITLE.fullmatch(x) is not None for x in names]
        of_else = [absence[k] or _HEAD.fullmatch(x) is not None for k, x in enumerate(names)]
        doubtful = [_DOUBTFUL.fullmatch(x) is not None for x in names]
        titles, heads = [k for k in full if of_ill[k]], [k for k in full if of_else[k]]
        figures = any(_NUMBER.fullmatch(names[k]) is not None and (len(titles) + len(heads) == 0 or _YEAR.fullmatch(names[k]) is None) for k in full)   # a title is no figure, but for a year
        below = rows[n + 1][1] if n + 1 < len(rows) else ""
        under = _plain(_first(below, sign))
        begins = width == 0 and (under == "" or _TITLE.fullmatch(under) is not None or _DOUBTFUL.fullmatch(under) is not None or _HEAD.fullmatch(under) is not None)
        sure = [k for k in full if of_ill[k] or absence[k] or doubtful[k] or _ONLY.fullmatch(names[k]) is not None]
        if width == 0:
            header = begins or not figures
        else:   # "Ruth,Field engineer,Department B,sore foot" is none
            header = not figures and ((len(sure) > 1 and full[0] == sure[0]) or (gap and of_else[full[0]] and (len(sure) > 1 or (len(titles) == 0 and re.search(r"\d", row) is None))))
        if width == 0 and not header:
            titles = []
        plain = _plain(row)
        pairs = len(full) > 3 and len(full) % 2 == 0 and (sick or len(titles) > 0) and len(columns) == 0 and all((of_ill[k] or of_else[k] or doubtful[k]) == (i % 2 == 0) for i, k in enumerate(full))
        if pairs and width == 0 and _title_or_head(under) is False and len(_split(below, sign)) == len(cells):   # "Nom;Atelier;Pathologie;Reprise", and not "Nom | Ali | Diagnostic | vertiges"
            pairs = False
        if header and not figures and not pairs:   # a row of titles says what its table is about: "Patient;Diagnostic;Ticket modérateur" is of people
            ticket = _TICKET.fullmatch(names[full[0]]) is not None or any(_REPAIR.fullmatch(names[k]) is not None for k in full)
            people = any(_ABOUT_SOMEBODY.match(names[k]) is not None for k in full)
            other = (ticket and not people) or (_OTHER.search(plain) is not None and (ticket or not people) and _DIAGNOSIS.search(plain) is None)
            if other:
                width, columns, absences = 0, [], []
        if other:
            titles = []
        elif _MEDICAL.search(row) is None and (_THING.search(plain) is not None or (header and not people and _GOODS.fullmatch(names[full[0]]) is not None)):   # "Appareil;Diagnostic;Prix"
            titles = [k for k in titles if _CLEAR.search(names[k]) is not None]
        elif len(titles) > 0 or sick or any(_MEDICAL.search(names[k]) is not None or _PEOPLE.fullmatch(names[k]) is not None for k in heads):
            medical = len(titles) > 0 or any(_MEDICAL.search(names[k]) is not None for k in heads)
            golf, paid = _PLAYER.search(plain) is not None, _MONEY.search(plain) is not None
            titles = [k for k in full if (of_ill[k] and not (golf and "handicap" in names[k])) or (doubtful[k] and (medical or (not paid and _OF_PEOPLE.fullmatch(names[k]) is not None)))]
        beside: list[int] = []
        if pairs and len(titles) > 0:   # "Nom | Ali | Diagnostic | vertiges"
            beside = [full[i + 1] for i, k in enumerate(full) if i % 2 == 0 and (of_ill[k] or doubtful[k])]
        elif len(full) > 1 and len(titles) > 0 and full[0] == titles[0] and full[1] not in titles[:2] and not of_else[full[1]] and len(columns) == 0 and (begins or width > 0):   # "Diagnostic | vertiges"
            beside = full[1:]   # or a column for each person
        elif header and len(full) > 1:
            columns, width = titles, len(cells)
            absences = [] if other else [k for k in full if absence[k]]
        else:
            end = 0
            for k in columns:   # with a cell too many, the value stands in its place or in one behind it
                for x in range(max(k, end), k + 1 + max(0, len(cells) - width)):
                    if x < len(cells):
                        beside.append(x)
                end = max(end, k + 1 + max(0, len(cells) - width))
            for k in absences:
                if k < len(cells):
                    for rx in (_KNOWN, _BIRTH) if people else (_KNOWN,):   # "Maternité;112" in a list of kinds of leave is of nobody
                        for m in rx.finditer(row[cells[k][0]:cells[k][1]]):
                            out.append((at + cells[k][0] + m.start("v"), at + cells[k][0] + m.end("v")))
        if width == 0 and len(full) > 1:
            width = len(cells)
        sick = sick or len(titles) > 0   # the row "Traitement | ..." below the row "Diagnostic | ..."
        for k in beside:
            a, b = cells[k]
            cell = row[a:b]
            if re.search(r"[^\W\d_]{2}", cell) is not None and _NONE.fullmatch(cell) is None and _FIGURE.fullmatch(cell) is None:
                first = re.search(r"[\w(]|\[(?=[a-z]+_)", cell)
                end = len(cell.rstrip(" \"\r*"))
                if first is not None and first.start() < end:
                    out.append((at + a + first.start(), at + a + end))
    return out


def _title_or_head(name: str) -> bool:
    return _TITLE.fullmatch(name) is not None or _HEAD.fullmatch(name) is not None


def _in_a_string(at: int, row: str) -> tuple[int, str]:
    """A row without what stands before or behind the string of JSON that holds it: {"csv": "Nom;Allergies\\nSami;lait", "to": "Paul"}"""
    if '"' not in row:
        return at, row
    opened = -1
    for m in re.finditer(r'"', row):
        k = m.start()
        if opened >= 0:
            opened = -1
        elif re.search(r"[^\s\t|;,،؛:{\[]\s*$", row[max(0, k - 20):k]) is not None and re.match(r'"\s*(?:[,}\]]|$)', row[k:k + 20]) is not None:
            return at, row[:k]
        else:
            opened = k
    begin = opened + 1 if opened >= 0 and re.search(r"[:\[{]\s*$", row[max(0, opened - 20):opened]) is not None else 0
    return at + begin, row[begin:]


def _all_titles(row: str, mark: str) -> bool:
    if len(row) > 400:
        return False
    names = [_plain(row[a:b]) for a, b in _split(row, mark)]
    return len(names) > 1 and all(_TITLE.fullmatch(x) is not None or _HEAD.fullmatch(x) is not None or _ABSENCE.fullmatch(x) is not None for x in names) and any(_HEAD.fullmatch(x) is None for x in names)


def _plain(cell: str) -> str:
    return re.sub(r"^ ?\d{1,2}[.)] ", "", re.sub(r"[_\-*\" \r]+", " ", cell)).strip()


def is_title(name: str) -> bool:
    """Can a column or a label of this name hold an illness or a treatment?"""
    plain = _plain(_fold(name[:200]))
    return _TITLE.fullmatch(plain) is not None or _DOUBTFUL.fullmatch(plain) is not None


def _first(row: str, mark: str) -> str:
    return row[:_split(row[:300], mark)[0][1]] if mark in row[:300] else ""


def _is_title(low: str, a: int, b: int) -> bool:
    """"Maladie chronique" above a column, or before a ":", names no illness."""
    return _TITLE.fullmatch(low[a:b]) is not None and (a == 0 or low[a - 1] in "\n\t|;,<\"") and re.match(r"\"? ?[\n\t|;,:=>]", low[b:b + 3]) is not None


def _flat(low: str) -> tuple[str, list[int]]:
    """The text with each sentence on one line, and where each letter stood. The list is empty when nothing changed."""
    out, at, last = "", [], 0
    for m in _GAPS.finditer(low):
        for i in range(last, m.start() + 1):
            at.append(i)
        out += low[last:m.start()] + " "
        last = m.end()
    if last == 0:
        return low, at
    for i in range(last, len(low) + 1):
        at.append(i)
    return out + low[last:], at


def _join(out: list[tuple[int, int]], low: str, a: int, b: int) -> None:
    """Add a value to those found before, as one with the last when they touch."""
    b = a + len(low[a:b].rstrip(" ,،("))
    if out and a <= out[-1][1]:
        out[-1] = (out[-1][0], max(b, out[-1][1]))
    elif a < b:
        out.append((a, b))


def _of_a_thing(low: str, a: int, b: int) -> bool:
    """The infection of a computer, the broken leg of a chair, the paralysis of a market: in the same sentence, with no patient in it."""
    if _SOFT.fullmatch(low[a:b]) is None:
        return False
    before = re.search(r"[^.!?؟\n]*$", low[max(0, a - 70):a])
    after = re.match(r"[^.!?؟\n]*", low[b:b + 40])
    near = ("" if before is None else before.group()) + " \n " + ("" if after is None else after.group())
    return _THINGS.search(near) is not None and _MEDICAL.search(near) is None and _OURS.search(near) is None


def _prose(low: str) -> list[tuple[int, int]]:
    """The names, and the words said of a person."""
    found: list[tuple[int, int]] = []
    for rx in (_NAMED, _NAMED_EN, _NAMED_AR, _SAID_FR, _FREE_FR, _SAID_EN, _FREE_EN, _SAID_AR, _MIXED, _ORGAN_AR, _FREE_AR, _CAUSE):
        for m in rx.finditer(low):
            if not _is_title(low, m.start("v"), m.end("v")) and not _of_a_thing(low, m.start("v"), m.end("v")):
                found.append(m.span("v"))
    for m in _ORGAN_FR.finditer(low):
        name = "v" if m.group("v") is not None else "w"
        if not _is_title(low, m.start(name), m.end(name)) and not _of_a_thing(low, m.start(name), m.end(name)):
            found.append(m.span(name))
    for m in _CHAT.finditer(low):
        found.append(m.span("v" if m.group("v") is not None else "w"))
    for rx, names in ((_PERSON_FR, "vwxyz"), (_PERSON_EN, "vwx"), (_PERSON_AR, "vwxy")):
        for m in rx.finditer(low):
            for name in names:
                if m.group(name) is not None:
                    found.append(m.span(name))
    ends = [False] * (len(low) + 1)
    for _, b in found:
        ends[b] = True
    for m in _ALSO.finditer(low):
        if ends[m.start()]:
            found.append(m.span("v"))
            ends[m.end("v")] = True
    starts = [False] * (len(low) + 1)
    for a, _ in found:
        starts[a] = True
    for m in _BEFORE.finditer(low):
        if starts[m.end()]:
            found.append(m.span("v"))
    return found


def find_illnesses(text: str) -> list[tuple[int, int]]:
    """(start, end) of each illness, operation and treatment, in order and apart."""
    text = _read(text)
    low = _fold(text)
    found = _labels(low) + _columns(low)
    flat, at = _flat(low)
    for a, b in _prose(flat):
        found.append((a, b) if len(at) == 0 else (at[a], at[b - 1] + 1))
    for rx in (_CAPITALS, _CODE, _A_NAME):
        for m in rx.finditer(text):
            found.append(m.span("v"))
    stars = _STARS.search(low) is not None
    out: list[tuple[int, int]] = []
    for a, b in sorted(found):
        if stars and re.fullmatch(r"cancers?|(?:ال)?سرطان", low[a:b]) is not None:
            continue
        rest = a
        for m in _TOKEN.finditer(low[a:b + 1]):   # what stands around "[PER_1]"
            _join(out, low, rest, a + m.start())
            rest = a + m.end()
        begin = re.search(r"[^ ,،)]", low[rest:b])
        if rest == a or (begin is not None and re.search(r"[^\W\d_]{2}", low[rest:b]) is not None):
            _join(out, low, rest if rest == a or begin is None else rest + begin.start(), b)
    return out
