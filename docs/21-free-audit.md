# Audit gratuit sur un échantillon inventé par le client

`demo/client_audit/run_audit.py` fait passer un échantillon de demandes à l'IA, **écrites avec des données inventées**, dans le gateway,
exactement comme la démo centres d'appels (`docs/19`), et écrit `rapport_audit_fr.html/.md` avec les chiffres réels du journal. Le modèle
externe est remplacé par un enregistreur : le test n'appelle aucun modèle externe et n'utilise aucune clé API.

## Données fictives uniquement, pour l'instant
- **Aucun vrai fichier et aucune vraie demande d'un client**, même avec son accord, même après avoir changé les noms : le reste du texte peut
  encore désigner quelqu'un.
- **Pourquoi.** Recevoir de vraies données ferait de nous un sous-traitant au sens du RGPD (article 28), avec un contrat à signer avant. Et les
  règles laissent encore passer des noms, les salaires et la santé (`BENCHMARK.md`, `docs/28`).
- **Où passe l'échantillon.** Il nous arrive par e-mail et reste sur la machine qui lance le script. Aujourd'hui c'est un environnement cloud, où
  des outils d'IA nous assistent, pas un ordinateur isolé. Le dire au client, et ne jamais écrire « rien ne quitte votre ordinateur ».
- **Si de vraies données arrivent quand même :** ne pas les traiter, les supprimer, prévenir le client et lui demander un échantillon inventé.
- Les conditions pour passer un jour à de vraies données sont dans [`offer/02-pilot-scope.md`](offer/02-pilot-scope.md#before-any-real-personal-data).

## Fichiers à préparer (exemples dans `demo/client_audit/`)
- `echantillon.txt` : une demande par bloc, blocs séparés par une ligne `---` (20 à 50 demandes inventées, écrites comme les équipes les écriraient).
- `valeurs.txt` (optionnel) : valeurs sensibles fictives glissées dans l'échantillon, une par ligne — on vérifie qu'aucune ne sort.
- `termes.txt` (optionnel) : noms de projets / clients à protéger, inventés eux aussi, un par ligne.

## Commandes (depuis le dossier du dépôt, venv activé, Ollama lancé)
Pré-audit gratuit (règles seules, quelques secondes, sans Ollama — peut tourner sur une machine sans GPU ni modèle) :
le rapport s'intitule « Pré-audit gratuit … (règles seules) » et écrit ses limites en tête. Il peut être remis au client.
```
python demo/client_audit/run_audit.py --client "Nom" --input echantillon.txt --watch valeurs.txt --terms termes.txt --out audit_nom
```
Audit complet (modèle privé local, couche noms/lieux active) — pendant le pilote payant, sur le serveur du client, avec des données fictives tant que
les conditions ci-dessus ne sont pas réunies :
```
python demo/client_audit/run_audit.py --client "Nom" --input echantillon.txt --watch valeurs.txt --terms termes.txt --out audit_nom --live
```
Vérifier le journal (ce que le client peut refaire lui-même) :
```
python -m gateway.verify_audit audit_nom/audit.jsonl --key-hex "$(cat audit_nom/audit_key.hex)" --anchor "$(cat audit_nom/anchor.txt)"
```

## Règles
- Le rapport fournit des éléments de preuve techniques, pas un certificat de conformité. Ne jamais dire « conforme » ni « 100 % ».
- Un texte masqué est **pseudonymisé**, jamais « anonymisé ». L'outil aide à respecter le RGPD, il ne suffit pas, et un juriste doit confirmer avant
  qu'un client s'appuie dessus.
- Le pré-audit gratuit (sans `--live`) ne doit jamais être présenté comme l'audit complet : il ne voit pas bien les noms et lieux.
  Le dire au client et proposer l'audit complet dans le pilote.
- Chiffres de détection à citer : ceux de `BENCHMARK.md`, du [registre des affirmations](offer/05-claims-register.md) et ceux que le rapport imprime, rien d'autre.
- `egress_capture.txt`, `audit_key.hex` et l'échantillon sont remis au client puis supprimés de la machine de l'auditeur.
- `--live` n'a pas été exécuté par l'auteur du code (pas d'Ollama dans son environnement) : faire un essai complet avant le premier client.
