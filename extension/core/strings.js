// SPDX-License-Identifier: MIT
// Every word the user reads, in English, French and Arabic. {site}, {n} and {file} are filled in by t().
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};

const STRINGS = {
  // the pill next to the message box
  "pill.on": ["Protected", "Protégé", "محميّ"],
  "pill.toHide": ["{n} to hide", "À masquer : {n}", "سيُخفى: {n}"],
  "pill.hidden": ["{n} hidden", "Masqués : {n}", "أُخفي: {n}"],
  "pill.off": ["Off", "Désactivé", "متوقّف"],
  "pill.none": ["No message box here", "Pas de zone de message ici", "لا يوجد مربّع كتابة هنا"],
  "pill.blind": ["Not protected", "Non protégé", "غير محميّ"],
  "pill.selection": ["Hide selection", "Masquer la sélection", "إخفاء المحدّد"],
  "pill.read": ["Read with real values", "Lire avec les vraies valeurs", "القراءة بالقيم الحقيقية"],
  "pill.open": ["DataMuzzle: see what is hidden", "DataMuzzle : voir ce qui est masqué", "DataMuzzle: عرض ما أُخفي"],

  // alerts drawn on the page: they never contain a real value
  "alert.blind.title": ["You are not protected here", "Vous n'êtes pas protégé ici", "أنت غير محميّ هنا"],
  "alert.blind.body": [
    "DataMuzzle can't read the box you are typing in. Nothing you type there is hidden from {site}.",
    "DataMuzzle ne peut pas lire la zone où vous écrivez. Rien de ce que vous y tapez n'est masqué pour {site}.",
    "لا يستطيع DataMuzzle قراءة المربّع الذي تكتب فيه. لا شيء ممّا تكتبه هناك مخفيّ عن {site}."],
  "alert.stopped.title": ["Message stopped", "Message arrêté", "أُوقفت الرسالة"],
  "alert.stopped.body": [
    "DataMuzzle could not hide everything, so it did not let the message go. Nothing was sent.",
    "DataMuzzle n'a pas pu tout masquer et a retenu le message. Rien n'a été envoyé.",
    "لم يتمكّن DataMuzzle من إخفاء كلّ شيء، فأوقف الرسالة. لم يُرسَل أيّ شيء."],
  "alert.leak.title": ["A hidden value shows on the page", "Une valeur masquée apparaît sur la page", "ظهرت قيمة مخفيّة على الصفحة"],
  "alert.leak.body": [
    "DataMuzzle hid it, but {site} shows it in the conversation. Treat it as sent, and please report it.",
    "DataMuzzle l'avait masquée, mais {site} l'affiche dans la conversation. Considérez-la comme envoyée et signalez-le nous.",
    "أخفاها DataMuzzle، لكنّ {site} يعرضها في المحادثة. اعتبرها قد أُرسلت، ونرجو الإبلاغ عن ذلك."],
  "alert.missed.title": ["This message went out unmasked", "Ce message est parti sans masquage", "أُرسلت هذه الرسالة من دون إخفاء"],
  "alert.missed.body": [
    "{site} sent it in a way DataMuzzle did not catch. Treat its private values as seen, and please report it.",
    "{site} l'a envoyé d'une façon que DataMuzzle n'a pas interceptée. Considérez ses valeurs privées comme vues et signalez-le nous.",
    "أرسلها {site} بطريقة لم يلتقطها DataMuzzle. اعتبر قيمها الخاصّة قد كُشفت، ونرجو الإبلاغ عن ذلك."],
  "alert.retry": ["Try again", "Réessayer", "إعادة المحاولة"],
  "alert.sendAnyway": ["Send as it is", "Envoyer tel quel", "إرسال كما هي"],
  "alert.close": ["Close", "Fermer", "إغلاق"],
  "alert.ready.title": ["Hidden. Press Enter again to send.", "Masqué. Appuyez encore sur Entrée pour envoyer.", "أُخفي. اضغط Enter مرّة أخرى للإرسال."],
  "alert.review.title": ["Hidden. Check it, then send.", "Masqué. Vérifiez, puis envoyez.", "أُخفي. راجِع الرسالة ثم أرسلها."],
  "alert.reload.title": ["DataMuzzle was updated", "DataMuzzle a été mis à jour", "جرى تحديث DataMuzzle"],
  "alert.reload.body": ["Reload this page to finish. Your messages are still being masked.", "Rechargez la page pour terminer. Vos messages restent masqués.", "أعد تحميل الصفحة لإكمال التحديث. ما زالت رسائلك تُخفى."],
  "alert.long.title": ["Long text: look it over", "Texte long : relisez-le", "نصّ طويل: راجِعه"],
  "alert.long.body": [
    "Private values in it are hidden as usual, but one you hid earlier is not recognised here unless its name stands beside it.",
    "Les valeurs privées y sont masquées comme d'habitude, mais une valeur masquée plus tôt n'y est pas reconnue sans son nom à côté.",
    "أُخفيت القيم الخاصة فيه كالعادة، لكن قيمة أخفيتها سابقا لا تُعرف هنا إلا إذا كان اسمها بجانبها."],
  "alert.unread.title": ["{file} was not checked", "{file} n'a pas été vérifié", "لم يُفحص {file}"],
  "alert.unread.body": [
    "DataMuzzle reads text files only. This one goes to {site} as it is.",
    "DataMuzzle ne lit que les fichiers texte. Celui-ci part vers {site} tel quel.",
    "يقرأ DataMuzzle الملفّات النصّية فقط. سيصل هذا الملفّ إلى {site} كما هو."],

  // the panel
  "panel.title": ["Hidden from {site}", "Masqué pour {site}", "مخفيّ عن {site}"],
  "panel.lead": ["{site} gets the tag. Only you see the real value.", "{site} reçoit l'étiquette. Vous seul voyez la vraie valeur.", "يستلم {site} الرمز فقط، والقيمة الحقيقية تراها أنت وحدك."],
  "panel.empty": ["Nothing to hide in this message.", "Rien à masquer dans ce message.", "لا شيء يحتاج إلى إخفاء في هذه الرسالة."],
  "panel.pending": ["These are hidden when you send.", "Ils seront masqués à l'envoi.", "ستُخفى هذه القيم عند الإرسال."],
  "panel.show": ["Let {site} see it", "Laisser {site} le voir", "السماح لـ {site} برؤيتها"],
  "panel.hide": ["Hide", "Masquer", "إخفاء"],
  "panel.hideNow": ["Hide now", "Masquer maintenant", "إخفاء الآن"],
  "panel.visible": ["Visible by your choice", "Visible par votre choix", "ظاهرة باختيارك"],
  "panel.preview": ["What {site} gets", "Ce que {site} reçoit", "ما يستلمه {site}"],
  "panel.reply": ["Last answer, with your real values", "Dernière réponse, avec vos vraies valeurs", "آخر إجابة، بقيمك الحقيقية"],
  "panel.kept": ["Tags inside links stay hidden: opening the link would give the real value to that site.", "Les étiquettes dans les liens restent masquées : ouvrir le lien donnerait la vraie valeur à ce site.", "تبقى الرموز داخل الروابط مخفية، لأن فتح الرابط يسلّم القيمة الحقيقية إلى ذلك الموقع."],
  "panel.copy": ["Copy", "Copier", "نسخ"],
  "panel.copied": ["Copied", "Copié", "نُسخ"],
  "panel.private": ["Only you can see this window. The page can't read it.", "Vous seul voyez cette fenêtre. La page ne peut pas la lire.", "هذه النافذة تراها أنت وحدك، ولا تستطيع الصفحة قراءتها."],
  "panel.missed": ["Rules miss some names. Select anything left in the box and press Hide selection.", "Les règles manquent certains noms. Sélectionnez ce qui reste dans la zone, puis Masquer la sélection.", "قد تفوت القواعدَ بعضُ الأسماء. حدّد ما بقي في المربّع ثم اضغط «إخفاء المحدّد»."],
  "panel.protect": ["Protect me on {site}", "Me protéger sur {site}", "احمِني على {site}"],
  "panel.offLead": ["DataMuzzle is off on {site}. Nothing is hidden.", "DataMuzzle est désactivé sur {site}. Rien n'est masqué.", "DataMuzzle متوقّف على {site}. لا يُخفى أيّ شيء."],
  "panel.again": ["That window was not fully visible. Click once more.", "Cette fenêtre n'était pas entièrement visible. Cliquez encore.", "لم تكن النافذة ظاهرة بالكامل. انقر مرّة أخرى."],
  "panel.settings": ["Settings", "Réglages", "الإعدادات"],
  "panel.close": ["Close", "Fermer", "إغلاق"],
  "panel.elsewhere": ["DataMuzzle is not running on this page. It works on these sites:", "DataMuzzle n'est pas actif sur cette page. Il fonctionne sur ces sites :", "لا يعمل DataMuzzle في هذه الصفحة. يعمل على هذه المواقع:"],
  "panel.reload": ["Already on one of them? Reload the page.", "Vous êtes déjà sur l'un d'eux ? Rechargez la page.", "أنت على أحدها بالفعل؟ أعد تحميل الصفحة."],

  // files
  "file.title": ["{file} holds {n} private values", "{file} contient {n} valeurs privées", "يحتوي {file} على {n} من القيم الخاصّة"],
  "file.masked": ["Upload a masked copy", "Envoyer une copie masquée", "رفع نسخة مُخفاة"],
  "file.asIs": ["Upload as it is", "Envoyer tel quel", "رفع كما هو"],
  "file.cancel": ["Don't upload", "Ne pas envoyer", "عدم الرفع"],

  // categories
  "cat.name": ["Name", "Nom", "اسم"], "cat.phone": ["Phone", "Téléphone", "هاتف"], "cat.email": ["Email", "E-mail", "بريد إلكتروني"],
  "cat.id": ["ID number", "Pièce d'identité", "رقم هوية"], "cat.bank": ["Bank or card", "Banque ou carte", "بنك أو بطاقة"],
  "cat.secret": ["Password or key", "Mot de passe ou clé", "كلمة سرّ أو مفتاح"], "cat.birth": ["Date of birth", "Date de naissance", "تاريخ ميلاد"],
  "cat.address": ["Address", "Adresse", "عنوان"], "cat.place": ["City or country", "Ville ou pays", "مدينة أو بلد"],
  "cat.number": ["Long number", "Long numéro", "رقم طويل"], "cat.word": ["Your word", "Votre mot", "كلمتك الخاصّة"],

  // settings
  "opt.title": ["DataMuzzle settings", "Réglages de DataMuzzle", "إعدادات DataMuzzle"],
  "opt.what": ["What to hide", "Ce qu'il faut masquer", "ما الذي يُخفى"],
  "opt.place": ["Off by default: \"restaurants in Tunis\" stays a useful question.", "Désactivé par défaut : « restaurants à Tunis » reste une question utile.", "متوقّف افتراضيًا كي يبقى سؤال مثل «مطاعم في تونس» مفيدًا."],
  "opt.words": ["Always hide these words", "Toujours masquer ces mots", "إخفاء هذه الكلمات دائمًا"],
  "opt.wordsHelp": ["One per line: a client, a project, a street. Saved in this browser only, on this device, not encrypted.", "Un par ligne : un client, un projet, une rue. Enregistrés dans ce navigateur, sur cet appareil, sans chiffrement.", "كلمة في كلّ سطر: عميل أو مشروع أو شارع. تُحفظ في هذا المتصفّح على هذا الجهاز فقط، من دون تشفير."],
  "opt.send": ["When you press Send", "Quand vous envoyez", "عندما تضغط إرسال"],
  "opt.auto": ["Hide and send in one step", "Masquer et envoyer en une fois", "إخفاء وإرسال في خطوة واحدة"],
  "opt.review": ["Hide, then wait for me to check", "Masquer, puis attendre ma vérification", "إخفاء ثم انتظار مراجعتي"],
  "opt.language": ["Language", "Langue", "اللغة"],
  "opt.auto.lang": ["Same as the browser", "Celle du navigateur", "لغة المتصفّح"],
  "opt.forget": ["Forget all real values now", "Oublier toutes les vraies valeurs", "نسيان كلّ القيم الحقيقية الآن"],
  "opt.forgetHelp": ["They are kept in memory only and vanish when you close the browser. After this, old answers keep their tags.", "Elles restent en mémoire et disparaissent à la fermeture du navigateur. Ensuite, les anciennes réponses gardent leurs étiquettes.", "تبقى في الذاكرة فقط وتختفي عند إغلاق المتصفّح. بعد ذلك تحتفظ الإجابات القديمة برموزها."],
  "opt.forgotten": ["Forgotten", "Oublié", "نُسيت"],
  "opt.saved": ["Saved", "Enregistré", "حُفظ"],
  "opt.sites": ["Where it works", "Où il fonctionne", "أين يعمل"],

  // first page after installing
  "hi.title": ["Your data stays with you", "Vos données restent chez vous", "بياناتك تبقى عندك"],
  "hi.lead": ["Write as usual. When you send, the fox swaps private details for tags. The AI answers with the tags, and you read the real values.", "Écrivez comme d'habitude. À l'envoi, le renard remplace les détails privés par des étiquettes. L'IA répond avec les étiquettes, et vous lisez les vraies valeurs.", "اكتب كالمعتاد. عند الإرسال يستبدل الثعلب التفاصيل الخاصّة برموز. يجيب الذكاء الاصطناعي بالرموز، وأنت تقرأ القيم الحقيقية."],
  "hi.you": ["You write", "Vous écrivez", "أنت تكتب"],
  "hi.ai": ["The AI gets", "L'IA reçoit", "الذكاء الاصطناعي يستلم"],
  "hi.try": ["Try it here. This box works without internet.", "Essayez ici. Cette zone fonctionne sans internet.", "جرّب هنا. يعمل هذا المربّع بلا إنترنت."],
  "hi.limits": ["Know its limits", "Connaître ses limites", "اعرف حدوده"],
  "hi.limit1": ["It misses some names, mostly rare ones. Numbers, emails, bank details and keys are caught far more reliably.", "Il manque certains noms, surtout les plus rares. Les numéros, e-mails, comptes et clés sont bien mieux détectés.", "تفوته بعض الأسماء، خصوصًا النادرة. أمّا الأرقام والبريد والحسابات والمفاتيح فيلتقطها بدقّة أعلى بكثير."],
  "hi.limit2": ["While you type, the site can already see its own box. Hiding happens when you paste or send.", "Pendant que vous tapez, le site voit déjà sa propre zone. Le masquage a lieu au collage et à l'envoi.", "أثناء الكتابة يستطيع الموقع رؤية مربّعه. يحدث الإخفاء عند اللصق أو الإرسال."],
  "hi.limit3": ["Pictures, PDFs and voice are not checked.", "Les images, les PDF et la voix ne sont pas vérifiés.", "لا تُفحص الصور وملفّات PDF والصوت."],
  "hi.local": ["No account, no server, no tracking. It never connects to the internet.", "Ni compte, ni serveur, ni suivi. Il ne se connecte jamais à internet.", "بلا حساب ولا خادم ولا تتبّع. لا يتّصل بالإنترنت أبدًا."],
};

const LANGS = ["en", "fr", "ar"];
let lang = "en";
function setLanguage(choice) {
  const ui = choice && choice !== "auto" ? choice : (globalThis.chrome?.i18n?.getUILanguage?.() ?? navigator.language ?? "en");
  lang = LANGS.includes(ui.slice(0, 2)) ? ui.slice(0, 2) : "en";
  return lang;
}
function t(key, vars = {}) {
  const s = STRINGS[key]?.[LANGS.indexOf(lang)] ?? STRINGS[key]?.[0] ?? key;
  return s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? String(vars[k]) : m));
}

DM.strings = { STRINGS, LANGS, setLanguage, t, get lang() { return lang; }, get dir() { return lang === "ar" ? "rtl" : "ltr"; } };
})();
