"""Synthetic Tunisian-style chat training sentences (weak supervision) for gateway/tagger.py.
Names/places are drawn from our lexicons (half) and from random syllable pseudo-names (half) so the model learns the
*context* around a name, not the list. Generic templates written once, before measuring; they are in the same style as our
own test sets, so numbers on those sets are optimistic for this model (documented in docs/18).
    python bench/synth_tn.py N SEED > synth.txt      (CoNLL: 'token TAG', blank line between sentences)"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway import names as N  # noqa: E402

AR_SYL = ["مه", "سا", "لي", "رن", "خا", "بو", "زي", "طا", "فا", "عد", "نو", "ري", "ما", "جو", "حب", "قا", "دي", "شك", "غا", "وا", "را", "تي", "من", "فر", "كا"]
LAT_SYL = ["cha", "me", "ra", "ou", "ben", "sla", "ha", "kri", "zo", "ly", "mon", "dha", "fe", "ga", "ba", "sa", "ti", "lo", "ne", "jem", "bou", "mi", "kha", "ri", "wa"]
SUR_AR_SUFFIX = ["ي", "اني", "وي", "ي"]

TPL_AR = [
    "كلم {P} على {PH}", "عيطلي ع {P} نهار الأحد", "الكليان {P} يحب يبدل العنوان", "{P} ما جاوبش على الميساج", "الدار في {L} قريب من المحطة",
    "نحب نحجز موعد لـ {P} يوم الأربعاء", "أخي {P} يخدم في {L}", "خالتي {P1} عايشة في {L}", "السيد {P} طلب تقرير على {L}", "باعثلي الفاتورة على {L} بالجديدة",
    "مدام {P} قالت الطلبية ناقصة", "أنا {P} من {L} نحب نسأل على الملف", "نحب نسجل بنتي {P} في المدرسة بـ {L}", "سلم الطرد لـ {P} في {L}",
    "اسمي {P} وساكن في {L}", "الدكتور {P} عندو عيادة في {L}", "المهندس {P} حاضر في {L}", "زميلي {P} ساكن في {L}", "بنتي {P1} تقرا في {L}",
    "ساكنة في {L} مع بنتها {P1}", "شنوة الفرق بين الحساب الجاري وحساب الادخار", "اشرح لي الاقتصاد الوطني التونسي", "كيفاش نستعمل برنامج الجداول في الشغل",
    "ما هي مميزات الذكاء الاصطناعي التوليدي", "المطعم في {L} يفتح على الساعة الثامنة", "وصلتني رسالة من {P} اليوم", "الأستاذ {P} عندو درس في {L}",
    "رقم بطاقة التعريف متاع {P} هو {ID}", "زبوننا {P} يطلب تحويل إلى {L}", "الموظفة {P} نقلوها إلى {L}",
]
TPL_LAT = [
    "3ayetli {P1} 3la {PH}", "el client {P} mouch raDya 3al service", "famma moushkla m3a el commande mta3 {P} fi {L}", "nheb nbaddel adresse mta3 {P}, taw sakna fi {L}",
    "ya {P1}, jib el dossier mta3 {P} men {L}", "khoya {P} 7ab ya3ref wa9tech yousel", "Bonjour, je suis {P}, mon CIN est {ID}", "Livrer à {L} avant vendredi",
    "Merci d'appeler Mme {P} au {PH}", "Le patient {P} est suivi à l'hôpital de {L}", "Contactez M. {P} chez {L} demain", "Je m'appelle {P} et j'habite à {L}",
    "La commande de {P} est bloquée à {L}", "Appelle {P1} sur le {PH} stp", "Cher Monsieur {P}, votre dossier à {L} est complet", "Envoyez le colis à {P}, {L}",
    "Ma collègue {P} sera absente jusqu'à lundi", "Rendez-vous chez le Dr {P} à {L}", "Le client {P} demande un remboursement", "J'ai croisé {P} à {L} hier",
    "Quelle est la différence entre un index et une clé primaire", "Explique-moi comment fonctionne une API REST", "Peux-tu résumer l'histoire de Carthage",
    "Write a short email to {P} about the meeting in {L}", "Please send the invoice to {P} at {L}", "My name is {P} and I live in {L}", "nheb nfahem chnowa el far9 bin deux systèmes",
]


def pseudo_ar(rnd, n=None):
    return "".join(rnd.choice(AR_SYL) for _ in range(n or rnd.choice((2, 2, 3))))


def pseudo_lat(rnd):
    return "".join(rnd.choice(LAT_SYL) for _ in range(rnd.choice((2, 2, 3)))).capitalize()


def make(n, seed):
    rnd = random.Random(seed)
    fa, fl = sorted(N.FIRST_AR), sorted(N.FIRST_LAT)
    sa, sl = sorted(N.SURNAMES_AR), sorted(N.SURNAMES_LAT)
    pa = [x for x in N.TN_PLACES_AR if " " not in x] or fa
    pl = [x.title() for x in N.TN_PLACES_LAT] or fl
    out = []
    for _ in range(n):
        lat = rnd.random() < 0.5
        tpl = rnd.choice(TPL_LAT if lat else TPL_AR)
        use_pseudo = rnd.random() < 0.5

        def first():
            return (pseudo_lat(rnd) if lat else pseudo_ar(rnd)) if use_pseudo else rnd.choice(fl if lat else fa)

        def sur():
            if use_pseudo:
                return pseudo_lat(rnd) if lat else "ال" + pseudo_ar(rnd) + rnd.choice(SUR_AR_SUFFIX)
            return (rnd.choice(sl).capitalize() if lat else rnd.choice(sa))
        name1 = first()
        if lat:
            name1 = name1.capitalize()
        full = name1 + " " + sur() if rnd.random() < 0.7 else name1
        if lat and tpl.startswith("3ayetli"):
            full = name1
        place = (pseudo_lat(rnd) if lat else pseudo_ar(rnd)) if rnd.random() < 0.4 else rnd.choice(pl if lat else pa)
        if lat:
            place = place.title() if place.islower() else place
        ph = "+216 %d %03d %03d" % (rnd.choice((20, 21, 22, 50, 55, 96, 98)), rnd.randrange(1000), rnd.randrange(1000))
        idn = "".join(rnd.choice("0123456789") for _ in range(8))
        toks = []
        for piece in tpl.split(" "):
            core = piece.strip(",")
            tail = "," if piece.endswith(",") and piece != core else ""
            if core == "{P}":
                words = full.split()
                toks += [(w, "PER") for w in words]
            elif core == "{P1}":
                toks.append((name1, "PER"))
            elif core == "{L}":
                toks += [(w, "LOC") for w in place.split()]
            elif core == "{PH}":
                toks += [(ph, "O")]
            elif core == "{ID}":
                toks += [(idn, "O")]
            else:
                toks.append((piece.strip(","), "O"))
            if tail:
                toks.append((",", "O"))
        out.append(toks)
    return out


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    for s in make(n, seed):
        for w, t in s:
            print(f"{w} {t if t == 'O' else 'B-' + ('PERS' if t == 'PER' else 'LOC')}")
        print()
