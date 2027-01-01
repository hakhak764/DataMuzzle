<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo/datamuzzle-logo-on-dark.png">
    <img src="docs/assets/logo/datamuzzle-logo-transparent.png" alt="DataMuzzle logo: a fox with a padlock muzzle" width="220">
  </picture>
</p>

# DataMuzzle

[![Licence : AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Tests](https://github.com/hakhak764/DataMuzzle/actions/workflows/tests.yml/badge.svg)](https://github.com/hakhak764/DataMuzzle/actions/workflows/tests.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)

🇬🇧 [English version](README.md)

**Passerelle de confidentialité auto-hébergée pour les LLM. Elle retire les données personnelles des requêtes avant qu'elles
n'atteignent OpenAI, Anthropic ou tout autre modèle externe, garde les requêtes sensibles sur un modèle privé, et consigne ce qui
est sorti dans un journal d'audit dont les modifications se détectent. Conçue pour l'arabe, les dialectes maghrébins et du Golfe, le français, l'anglais
et les textes mélangés, et mesurée en public, échecs compris.**

<p align="center">
  <a href="https://github.com/hakhak764/DataMuzzle/releases/latest/download/datamuzzle-chrome.zip"><img src="docs/assets/download/button-fr.svg" alt="Télécharger l'extension DataMuzzle pour Chrome, Edge et Brave (version d'essai, fichier ZIP)" width="400"></a><br>
  <b>Version d'essai, à utiliser avec des données inventées seulement.</b> Certains noms lui échappent encore, et elle n'a pas été essayée sur les vrais sites.<br>
  Pour ordinateur. <a href="#linstaller-en-quatre-étapes">L'installer en quatre étapes</a>
</p>

![Cinq cas réels, banque, clinique, développeur, Libye et cabinet d'avocats : ce que l'utilisateur a tapé, et ce que reçoit le LLM externe](docs/assets/datamuzzle-examples.png)

Plus : [20 exemples réalistes](docs/EXAMPLES.md) (banques, cliniques, cabinets d'avocats, RH, développeurs) en arabe, en français
et en anglais, avec ce que chacun laisse visible et les deux cas que le filtre rate.

## L'essayer en 60 secondes

Aucun modèle, aucune clé d'API, rien ne quitte votre machine. Ouvrez la page, collez un texte, voyez ce qui est masqué.

Avec Docker :

```bash
git clone https://github.com/hakhak764/DataMuzzle && cd DataMuzzle
docker compose up            # puis ouvrez http://127.0.0.1:8000
```

Sans Docker (Python 3.13) :

```bash
git clone https://github.com/hakhak764/DataMuzzle && cd DataMuzzle
pip install -r requirements.txt
uvicorn demo.playground.app:app --port 8000          # puis ouvrez http://127.0.0.1:8000
python demo/playground/redact.py "Appelez Karim Haddad au +216 22 345 678"   # ou directement dans le terminal
```

La page de démo n'utilise que la couche de règles, le même détecteur que la passerelle. C'est une page locale sans
authentification : ne l'exposez pas sur Internet.

## Dans votre navigateur

Écrivez à ChatGPT, Claude, Gemini ou douze autres IA comme d'habitude. À l'envoi, l'extension DataMuzzle remplace noms, téléphones,
pièces d'identité, comptes et mots de passe par des étiquettes. L'IA répond avec les étiquettes, et vous lisez la réponse avec les
vraies valeurs, dans une fenêtre que le site ne peut pas lire. Ni compte, ni serveur, ni accès au réseau.

![Un message est écrit puis envoyé ; l'IA reçoit des étiquettes ; la réponse se lit avec les vraies valeurs](docs/assets/extension/demo.gif)

### L'installer en quatre étapes

Sur un ordinateur, avec Chrome, Edge ou Brave, version 125 ou plus récente. C'est une **version d'essai : données inventées seulement.**

1. Téléchargez [datamuzzle-chrome.zip](https://github.com/hakhak764/DataMuzzle/releases/latest/download/datamuzzle-chrome.zip) et
   décompressez-le (Windows : clic droit, **Extraire tout** ; Mac : double-clic). Placez le dossier dans un endroit durable, comme
   Documents, et n'y touchez plus : le navigateur fait tourner l'extension depuis ce dossier.
2. Tapez `chrome://extensions` dans la barre d'adresse (dans Edge `edge://extensions`, dans Brave `brave://extensions`), appuyez sur
   Entrée et activez le **Mode développeur**. Le navigateur le demande parce que l'extension n'est pas encore dans une boutique.
   Laissez-le activé : sans lui, le navigateur désactive DataMuzzle et plus rien n'est masqué.
3. Cliquez sur **Charger l'extension non empaquetée** (Edge dit « décompressée ») et choisissez le dossier décompressé,
   `datamuzzle-chrome`. Une page d'accueil s'ouvre, avec une zone pour l'essayer sans aucun site d'IA.
4. Ouvrez l'une des IA, ou rechargez sa page si elle était ouverte, écrivez `Appelez M. Karim Haddad au +216 22 345 678` (une personne
   inventée) et envoyez. L'IA doit recevoir `[NAME_…]` et `[PHONE_…]` à la place. Si elle reçoit le nom ou le numéro, arrêtez-vous là
   et [dites-nous sur quel site](https://github.com/hakhak764/DataMuzzle/issues).

Elle ne se met pas à jour toute seule : pour une version plus récente, téléchargez de nouveau le ZIP, mettez ses fichiers dans le même
dossier, cliquez sur la flèche ronde de la fiche de l'extension, puis rechargez les pages d'IA ouvertes. Firefox est réservé aux
développeurs pour l'instant : [comment, en anglais](docs/BROWSER_EXTENSION.md#install-it).

**À quoi s'attendre.** Nos tests la font tourner dans Chromium, la base de Chrome, Edge et Brave, sur des pages d'essai munies des mêmes
types d'éditeur, pas encore sur les vrais sites. Des noms lui échappent : sur des textes de presse publics, les règles seules ne trouvent
rien dans 52 % des phrases arabes et 32 % des phrases françaises qui contiennent une personne ou un lieu
([BENCHMARK.md](BENCHMARK.md)). Les salaires, les maladies et les images partent tels quels. Choisissez donc **Masquer, puis attendre ma
vérification** dans ses réglages, et relisez chaque message avant qu'il parte. Les 15 sites, les chiffres, les limites, la conception de
sécurité et une comparaison avec des extensions semblables (en anglais) : [docs/BROWSER_EXTENSION.md](docs/BROWSER_EXTENSION.md).

## Dans Claude Code et OpenCode

Votre agent de code lit des fichiers `.env`, des CSV clients et des logs, et les envoie à un fournisseur de modèle. Le
plugin DataMuzzle masque les clés, mots de passe et données personnelles sur votre machine d'abord, puis remet les vraies
valeurs dans les fichiers que l'agent écrit. Python 3 seul, aucun modèle à télécharger, environ 80 ms par vérification.

```bash
claude plugin install datamuzzle --marketplace hakhak764/DataMuzzle   # Claude Code 2.1.275+
opencode plugin add github:hakhak764/DataMuzzle                         # OpenCode 2.6+
```

D'autres outils protègent déjà les agents de code, surtout pour des données en anglais et des secrets. L'avantage de
DataMuzzle : le texte arabe et français, et les identifiants, téléphones et IBAN du Maghreb, d'Égypte, du Levant et du
Golfe. Sur un jeu que nous avons écrit nous-mêmes (donc optimiste), il attrape les 52 valeurs, ce qui protège seulement contre un recul. Comparaison,
chiffres et limites (en anglais) : [docs/CODING_AGENTS.md](docs/CODING_AGENTS.md).

## Dans Claude Desktop, Cursor et les autres applications MCP

Le serveur MCP de DataMuzzle permet à une application d'IA de lire un fichier local dont les secrets et les données personnelles sont
déjà masqués, ou d'en enregistrer une copie masquée. Aucun outil ne rend au modèle les valeurs trouvées.

```bash
claude mcp add datamuzzle -- uvx --from git+https://github.com/hakhak764/DataMuzzle datamuzzle-mcp --allow-dir .
```

Il ne protège pas ce que vous collez dans la conversation : le modèle l'a lu avant de pouvoir appeler un outil. Un agent de code peut
aussi ouvrir l'original avec son propre lecteur de fichiers ; pour une protection automatique, utilisez alors le plugin ci-dessus. Comme
partout avec les règles, certaines valeurs lui échappent, surtout des noms. Réglages, conception et limites (en anglais) :
[docs/MCP.md](docs/MCP.md).

## Avant et après

Sortie réelle de la couche de règles (`gateway.pii.redact`), sans modèle. Toutes les valeurs sont inventées.

| cas | ce que l'utilisateur a tapé | ce que reçoit le modèle externe |
|---|---|---|
| Clinique | Compte rendu: la patiente Leïla Mansouri, née le 12/03/1987, CIN 08123456, suivie pour un diabète de type 2. Contacter le Dr Youssef Gharbi au 71 234 567 avant le renouvellement. | Compte rendu: la patiente `[PER_1]`, née le `[DOB_1]`, CIN `[NATID_1]`, suivie pour un diabète de type 2. Contacter le `[PER_2]` au `[PHONE_1]` avant le renouvellement. |
| RH | HR note: employee Ahmed Al-Mansoori (ID EMP-20931) asks to change his salary account to AE94 0260 0010 1555 5555 555. Personal email: ahmed.m@gmail.com. Passport number: N1234567. | HR note: employee `[PER_1]` (ID `[STAFFID_1]`) asks to change his salary account to `[IBAN_1]`. Personal email: `[EMAIL_1]`. Passport number: `[PASSPORT_1]`. |
| Développeur | Voici mon .env: STRIPE_KEY=sk_live_51HxYzAbCdEfGhIjKlMnOp, DB_PASSWORD=Tunis2026!, et le token GitHub ghp_aBcDeFgHiJkLmNoPqRsTuVwXyZ0123456789. | Voici mon .env: STRIPE_KEY=`[SECRET_1]`, DB_PASSWORD=`[SECRET_2]`, et le token GitHub `[SECRET_3]`. |
| Golfe | عزيزي فريق الدعم، أنا عبدالله القحطاني، رقم الهوية 1012345678، وجوالي 0551234567. أرجو تحويل المبلغ إلى SA03 8000 0000 6080 1016 7519. | عزيزي فريق الدعم، أنا `[PER_1]`، رقم الهوية `[NATID_1]`، وجوالي `[PHONE_1]`. أرجو تحويل المبلغ إلى `[IBAN_1]`. |
| Maghreb | Bonjour, je suis Nadia Benjelloun, CIN BE123456, RIB MA64 0115 1900 0001 2050 0053 4921. Mon numéro: 06 12 34 56 78. | Bonjour, je suis `[PER_1]`, CIN `[NATID_1]`, RIB `[IBAN_1]`. Mon numéro: `[PHONE_1]`. |
| Bureau | ناقش المدير مع رنيم الكبيسي خطة الربع القادم، وأرسلت تقريرها إلى أمل. | ناقش المدير مع `[PER_1]` خطة الربع القادم، وأرسلت تقريرها إلى أمل. |

Laissés visibles volontairement : le diagnostic et la demande sur le salaire, dont le modèle a besoin (le routeur peut garder une
telle requête sur votre modèle privé). **Raté** par la couche de règles, et montré comme tel : le prénom
seul أمل, qui est aussi le mot « espoir ». Tous les cas, avec leurs notes : [docs/EXAMPLES.md](docs/EXAMPLES.md).

La correspondance (`[PER_1]` → le vrai nom) ne quitte jamais la passerelle. Avec le routage par défaut, une requête contenant des
données personnelles ne sort pas du tout : c'est le modèle privé qui répond. Le masquage protège ce qui peut sortir.

## Des chiffres honnêtes

**Fuite** = phrases contenant une personne ou un lieu où rien n'a été détecté : la phrase partirait sans protection.
**Fausses alertes** = phrases propres signalées à tort. Jeux de test publics, annotés par des humains, que nous n'avons pas écrits.
Méthode complète et commandes : [`BENCHMARK.md`](BENCHMARK.md).

| jeu de test public | Microsoft Presidio (par défaut) | DataMuzzle, règles seules | DataMuzzle, règles + tagger appris |
|---|---|---|---|
| Presse arabe, CLEANANERCorp (677 phrases avec données, 101 propres) : fuite / fausses alertes | 12 % / 80 % | 52 % / 9 % | 13 % / 12 % |
| Presse française, Europeana (1 517 / 1 483) : fuite / fausses alertes | 6 % / 24 % | 32 % / 6 % | 9 % / 7 % |

Ce que cela veut dire :

- **Les règles seules ne suffisent pas à détecter les noms dans un texte libre.** Elles ratent la moitié des phrases de presse
  arabe qui contiennent un nom ou un lieu.
- En arabe, la faible fuite de Presidio vient de ce qu'il signale 4 phrases propres sur 5. Le tagger optionnel atteint la même
  fuite avec sept fois moins de fausses alertes. En français, Presidio fuit moins que nous.
- Téléphones, e-mails, IBAN, cartes et identifiants nationaux sont repérés par motifs et sommes de contrôle, bien plus fiablement
  que les noms. Les noms et les lieux sont la partie difficile, pour tous les outils.
- Le dialecte (darija tunisienne, arabizi, mélange arabe-français) n'a pas de corpus public annoté. Nos propres jeux dialectaux
  donnent de bien meilleurs scores, mais nous les avons écrits : [`BENCHMARK.md`](BENCHMARK.md) les donne en effectifs et les
  marque comme optimistes.
- Le rejeu d'attaques tourne à chaque pull request (données inventées) : 1 valeur déguisée sur 59 passe, 13 injections de prompt
  sur 16 sont signalées, 0 phrase sur 30 contenant un secret passe inaperçue.

## Démarrage rapide

Python 3.13. Pas de serveur, pas de clé d'API, quelques secondes :

```bash
git clone https://github.com/hakhak764/DataMuzzle
cd DataMuzzle
pip install -r requirements-dev.txt
python demo/run_demo.py        # démo complète : routage, ce qui sortirait, contrôles de falsification du journal
pytest -q                      # toute la suite de tests
```

Utiliser le détecteur directement :

```python
from gateway.pii import redact
texte_sur, correspondance = redact("Appelez Karim Haddad au +216 22 345 678")
# texte_sur == "Appelez [PER_1] au [PHONE_1]"
```

Lancer la passerelle :

```bash
python -m gateway.add_key mon-app            # affiche une clé client une seule fois ; seule son empreinte est stockée
export ANTHROPIC_API_KEY=...                 # optionnel : sans elle, tout reste sur le modèle privé
uvicorn gateway.app:app --port 8080          # modèle privé : Ollama en local par défaut (LOCAL_BACKEND=ollama|openai)
```

## Comment ça marche

Chaque requête passe par la détection (règles, sommes de contrôle, et en option un tagger appris ou un modèle local), puis par le
routage. Premier cas qui s'applique, la confidentialité toujours avant le coût ou la qualité :

1. Données personnelles trouvées, ou une couche de détection configurée n'a pas répondu : **modèle privé**. Le client ne peut pas
   passer outre.
2. Le client a demandé le local : modèle privé.
3. Aucune clé de modèle de pointe configurée : modèle privé.
4. Tâche difficile sans données personnelles, ou le client a demandé le modèle de pointe : masquage, puis modèle de pointe.
5. Tâche facile sans données personnelles : modèle privé.

Chaque décision est écrite dans un journal d'audit chaîné par HMAC, avec une empreinte et la taille de ce qui est sorti, pas le
texte lui-même. `python -m gateway.verify_audit` détecte les entrées modifiées, supprimées ou forgées. Schéma complet et
configuration : [version anglaise](README.md#how-it-works).

## Ce que c'est, et ce que ce n'est pas

- **C'est** une passerelle et une bibliothèque de détection que vous hébergez vous-même, avec clés par client, limites de débit,
  quota quotidien vers le modèle de pointe, contrôles d'injection de prompt et de sortie, et des benchmarks reproductibles.
- **Ce n'est pas** un certificat de conformité, un service hébergé, ni une garantie que rien ne fuit. Les chiffres ci-dessus disent
  à quelle fréquence il échoue.
- **Pas encore fait :** aucun déploiement en production, aucun client payant, aucune évaluation indépendante sur de vrais messages
  clients, adresses trouvées par des règles : une ville citée en passant reste lisible, et environ la moitié des lieux dans une phrase aussi ([`docs/32`](docs/32-addresses.md)).

## Couverture

| type | exemples |
|---|---|
| Téléphones | Golfe, Égypte, Levant, Maghreb (Libye comprise), Sénégal, UE, Royaume-Uni, États-Unis, Brésil ; chiffres de toute écriture, espacés ou écrits en lettres |
| Banque et carte | IBAN de 88 pays (mod-97), RIB tunisien, numéros de carte (Luhn) |
| Identifiants nationaux | Emirates ID, identité saoudienne, égyptienne, CIN tunisienne, CIN/CNIE marocaine (après son libellé), NIR français, SSN, NINO, DNI et NIE, codice fiscale, Aadhaar, CPF et CNPJ ; QID qatari, ID civil koweïtien, CPR bahreïni, numéros nationaux libyen et jordanien après leur libellé |
| Entreprise et paie | numéros fiscaux, TVA, registre du commerce, sécurité sociale, matricules et comptes bancaires, après un libellé en français, arabe ou anglais ([`docs/28`](docs/28-office-numbers.md)) ; les salaires et autres montants de paie si vous le demandez ([`docs/29`](docs/29-salaries.md)) |
| Adresses | rues avec numéro, blocs, appartements, boîtes postales et quartiers comme on les écrit dans les 22 pays arabes, la ville après « j'habite à », les liens vers une carte ; dans notre test, environ sept sur dix, cinq sur dix dans une phrase ([`docs/32`](docs/32-addresses.md)) |
| Clients d'une banque | numéros de client et soldes de compte, numéro de la feuille ou du livret de famille libyen, à côté d'un mot qui les nomme ou sous le titre d'une colonne ; 40 sur 50 dans des textes nouveaux écrits par un relecteur ([`docs/34`](docs/34-bank-data.md)) |
| Papiers et véhicules | cartes d'identité, titres de séjour, passeports, permis de conduire et plaques des 22 pays arabes, à côté d'un mot qui les nomme ; dans notre test, environ sept plaques sur dix, quatre sur dix dans une phrase ([`docs/31`](docs/31-identity-papers.md)) |
| Autres identifiants | dates de naissance (après un libellé), matricule fiscal tunisien, e-mails, blocs encodés (base64, hex) |
| Noms et lieux | arabe, dialecte, arabizi, français, anglais : règles et listes, plus un tagger appris optionnel ([`docs/18`](docs/18-learned-tagger.md)) et une couche de modèle local optionnelle |
| Secrets | clés d'API, jetons, mots de passe, clés privées, et les termes confidentiels propres à chaque client ; codes PIN, les trois chiffres d'une carte, codes de porte et codes reçus par SMS, à côté d'un mot qui les nomme ; plus de la moitié des mots de passe et codes de notre test ([`docs/33`](docs/33-codes-and-medical-files.md)) |
| Dossiers médicaux | numéros de dossier patient et de police d'assurance santé, à côté d'un mot qui les nomme ; environ deux sur trois dans notre test ([`docs/33`](docs/33-codes-and-medical-files.md)) |

## Contribuer

Les contributions les plus utiles :

1. **Données dialectales annotées.** Un échantillon consenti et anonymisé de vrais messages en tunisien, libyen, dialecte du Golfe
   ou autre est le plus grand manque du benchmark. Ouvrez d'abord une issue, et ne collez jamais de vraies données personnelles
   dans une issue.
2. **Packs pays.** De nouveaux formats d'identifiants avec somme de contrôle, ajoutés aux packs de règles MIT dans
   `gateway/rules/`, chacun avec des valeurs de test valides et invalides.
3. **Contournements.** Vous avez trouvé un moyen de faire passer une donnée personnelle ? Signalez-le en privé comme l'indique
   [`SECURITY.md`](SECURITY.md).

Détails dans [`CONTRIBUTING.md`](CONTRIBUTING.md). Règle pour toute modification du détecteur : écrire d'abord le jeu de test,
figer son empreinte dans `bench/FROZEN_*.sha256`, puis modifier les règles et publier les chiffres avant et après.

## Journal du projet

Construit étape par étape pendant mon apprentissage du DevOps et de la cybersécurité. Un fichier par étape dans [`docs/`](docs/)
(en anglais), avec les problèmes rencontrés et leurs solutions.

- [x] Poste de travail et premier LLM local (Ollama) ; comparaison petit et moyen modèle
- [x] Serveur cloud durci : SSH par clé uniquement, pas de root, ufw, fail2ban, mises à jour de sécurité automatiques
- [x] API d'IA privée derrière un reverse proxy avec TLS et authentification
- [x] Passerelle hybride avec routage et journal d'audit dont les modifications se détectent
- [x] Détection en arabe, en dialecte et en français, mesurée face à un outil générique ([`BENCHMARK.md`](BENCHMARK.md))
- [~] Démo client et rapport de preuve ; déploiement, supervision et sauvegardes encore à faire

## Licence

- **Passerelle et moteur de détection :** [GNU AGPL-3.0](LICENSE). Vous pouvez utiliser, modifier et partager le code. Si vous
  proposez une version modifiée comme service en ligne, vous devez en fournir le code source à ses utilisateurs. Une licence
  commerciale est possible sur demande auprès de Private AI Lab, qui développe le projet (ouvrez une issue).
- **Extension de navigateur** dans [`extension/`](extension/) : AGPL-3.0 dans son ensemble, car elle contient le moteur de détection ; le code
  qui l'entoure est réutilisable sous MIT ([détails, en anglais](extension/LICENSE.md)).
- **Packs de règles de détection** dans [`gateway/rules/`](gateway/rules/) (formats d'identifiants et de téléphones, avec leurs
  sommes de contrôle) : [MIT](gateway/rules/LICENSE), réutilisables librement dans tout projet.
- **Plugins pour agents de code** dans [`integrations/`](integrations/) (hooks Claude Code, plugin OpenCode) : [MIT](integrations/LICENSE).
  Ils appellent le détecteur AGPL ; les utiliser sur votre machine ne vous impose rien.
