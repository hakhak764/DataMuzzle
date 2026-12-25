"""Realistic example prompts for the playground, docs/EXAMPLES.md and the README image.

Every value is invented (test card numbers, IBANs with valid check digits, made-up people). The masked output shown anywhere
in the repo is produced by gateway.pii.redact from these texts; tests/test_examples.py fails if the docs drift from it.
`visible` says, honestly, what the rules layer leaves in the text and why. Arabic examples are in Modern Standard Arabic.
"""

SCENARIOS = [
    {"id": "bank-refund", "sector": "Bank support", "lang": "EN",
     "text": "Support ticket #8812: customer Sarah Okonkwo says her Visa card 4111 1111 1111 1111 was charged twice for "
             "$1,240. Please refund to GB29 NWBK 6016 1331 9268 19 and reply to sarah.okonkwo@example.co.uk.",
     "visible": "The ticket number and the amount stay: the model needs them to draft the reply, and they do not identify her."},
    {"id": "bank-complaint-ar", "sector": "Bank support", "lang": "AR",
     "text": "شكوى عميل: السيد خالد بن عمر يطلب استرداد مبلغ 3,500 دينار إلى حسابه TN59 1000 6035 1835 9847 8831، "
             "ويمكن التواصل معه على 98123456 أو khaled.benomar@example.tn.",
     "visible": "The amount stays, as above."},
    {"id": "card-blocked-mixed", "sector": "Bank support", "lang": "FR/AR/EN",
     "text": "Salut, c'est Omar. اتصل بي على 98 765 432 please, ma carte 5555 5555 5555 4444 a été bloquée et mon email est "
             "omar.t@example.com.",
     "visible": "Nothing personal. One message in three languages, masked in one pass."},
    {"id": "clinic-fr", "sector": "Clinic", "lang": "FR",
     "text": "Compte rendu: la patiente Leïla Mansouri, née le 12/03/1987, CIN 08123456, suivie pour un diabète de type 2. "
             "Contacter le Dr Youssef Gharbi au 71 234 567 avant le renouvellement.",
     "visible": "The diagnosis stays. DataMuzzle hides who the patient is, not the medical content; if the diagnosis itself "
                "must not leave, the router keeps the whole request on your private model."},
    {"id": "clinic-ar", "sector": "Clinic", "lang": "AR",
     "text": "تقرير طبي: المريضة فاطمة الزهراء العلوي، رقم الهوية الوطنية 784-1987-1234567-1، تعاني من ارتفاع ضغط الدم. "
             "هاتف الطبيب المعالج: +971 50 123 4567.",
     "visible": "The diagnosis stays, as above. The three-word name and the full UAE Emirates ID are masked."},
    {"id": "law-fr", "sector": "Law firm", "lang": "FR",
     "text": "Dossier n° 2024/1187: notre client M. Karim Haddad conteste le licenciement prononcé par la société Atlas "
             "Logistique. Adresse du client: 14 rue de Marseille, Tunis. Tél: +216 22 345 678.",
     "visible": "The case number stays. The company name is masked too, labelled as a person: over-masking, not a leak."},
    {"id": "contract-en", "sector": "Law firm", "lang": "EN",
     "text": "Please summarise this contract between Northwind Trading LLC and Hamad Al-Thani (QID 28763412345), signed in Doha.",
     "visible": "Company names are not masked by default. Add your clients' and partners' names to the term list "
                "(TERMS_DIR, docs/15) to hide them."},
    {"id": "hr-salary", "sector": "HR", "lang": "EN",
     "text": "HR note: employee Ahmed Al-Mansoori (ID EMP-20931) asks to change his salary account to "
             "AE94 0260 0010 1555 5555 555. Personal email: ahmed.m@gmail.com. Passport number: N1234567.",
     "visible": "Nothing personal. An employee number is masked when a word such as \"employee number\" or the prefix EMP stands beside it; other "
                "internal formats are company-specific, so add a pattern or the term list."},
    {"id": "hr-egypt-ar", "sector": "HR", "lang": "AR",
     "text": "بيانات الموظف: محمود عبد الفتاح، الرقم القومي 28901011234567، الهاتف 01012345678، البريد mahmoud.af@example.com.eg.",
     "visible": "Nothing personal. The compound family name is masked whole."},
    {"id": "dev-logs", "sector": "Developer", "lang": "EN",
     "text": "Prod is down. Logs: connecting to postgres://admin:S3cr3tPass!@db.internal:5432/app failed. Our key is "
             "sk-proj-abcdEFGH1234ijklMNOP5678qrstUVWX and the AWS key AKIAIOSFODNN7EXAMPLE.",
     "visible": "The user name admin and the internal host name stay; the password and both keys are masked."},
    {"id": "dev-env-fr", "sector": "Developer", "lang": "FR",
     "text": "Voici mon .env: STRIPE_KEY=sk_live_51HxYzAbCdEfGhIjKlMnOp, DB_PASSWORD=Tunis2026!, et le token GitHub "
             "ghp_aBcDeFgHiJkLmNoPqRsTuVwXyZ0123456789.",
     "visible": "Nothing secret. Variable names stay so the model can still help with the config."},
    {"id": "qatar-quote", "sector": "Gulf", "lang": "EN",
     "text": "The client Karim Haddad, QID 28763412345, asks for a quote by email: k.haddad@example.qa, mobile +974 5512 3456. "
             "Pay to QA85 QNBA 0000 0000 1234 5678 9012 3.",
     "visible": "Nothing personal."},
    {"id": "saudi-support-ar", "sector": "Gulf", "lang": "AR",
     "text": "عزيزي فريق الدعم، أنا عبدالله القحطاني، رقم الهوية 1012345678، وجوالي 0551234567. "
             "أرجو تحويل المبلغ إلى SA03 8000 0000 6080 1016 7519.",
     "visible": "Nothing personal."},
    {"id": "dubai-delivery-ar", "sector": "Gulf", "lang": "AR",
     "text": "يرجى توصيل الطلب إلى السيدة مريم الحمادي، شارع الشيخ زايد، دبي، هاتف 0501234567.",
     "visible": "Nothing personal. The street and the city are masked as places."},
    {"id": "libya-file-ar", "sector": "Libya", "lang": "AR",
     "text": "طلب فتح ملف: المواطن علي المبروك، الرقم الوطني 119850123456، هاتف 0912345678، "
             "والحساب المصرفي LY83 0020 4800 0020 1001 2036 1.",
     "visible": "Nothing personal."},
    {"id": "passport-ar", "sector": "Libya", "lang": "AR",
     "text": "رقم جواز السفر: P7654321، تاريخ الميلاد: 1990-05-14، الاسم: يوسف المصراتي.",
     "visible": "Nothing personal."},
    {"id": "morocco-fr", "sector": "Maghreb", "lang": "FR",
     "text": "Bonjour, je suis Nadia Benjelloun, CIN BE123456, RIB MA64 0115 1900 0001 2050 0053 4921. Mon numéro: 06 12 34 56 78.",
     "visible": "Nothing personal."},
    {"id": "sousse-address-fr", "sector": "Maghreb", "lang": "FR",
     "text": "Bonjour, je m'appelle Inès Bouzid, mon adresse est 22 avenue Habib Bourguiba, Sousse, et mon numéro est le 55 123 456.",
     "visible": "Nothing personal."},
    {"id": "call-transcript", "sector": "Call centre", "lang": "EN",
     "text": "Call transcript: my number is nine eight one two three four five six, and my name is Peter Lindqvist.",
     "visible": "Nothing personal. A number spelled out in words is masked as a spoken number."},
    {"id": "meeting-ar", "sector": "Office", "lang": "AR",
     "text": "ناقش المدير مع رنيم الكبيسي خطة الربع القادم، وأرسلت تقريرها إلى أمل.",
     "visible": "MISSED: أمل. A lone first name that is an everyday word too (hope), with no cue word around it, gets through "
                "the rules layer. The optional tagger (docs/18) or the private model is the fix; see BENCHMARK.md."},
]

# The README image: one row per sector, chosen to show breadth. Misses are listed under the image, not hidden.
IMAGE_IDS = ["bank-refund", "clinic-ar", "dev-logs", "libya-file-ar", "law-fr"]
