# Démo « rapport de preuve IA » — centres d'appels (Tunisie / Maroc → clients français)

**But.** Montrer, en 5 minutes, à un centre d'appels qui utilise l'IA sur des appels de clients français : (1) ce qui reste en privé, (2) ce qui est sorti, mot pour mot, (3) un rapport de preuve de 2 pages dont l'intégrité se vérifie. **100 % de données synthétiques** (noms, numéros, adresses, IBAN, santé : inventés ; les IBAN ont une clé de contrôle valide pour être réalistes).

**Contenu.** `demo/callcentre/calls_fr.py` : 10 conversations (télécom, assurance santé, banque, énergie, recouvrement, voyage, presse, santé, e-commerce, banque) × 3 demandes (résumé, suivi client = données personnelles ; question générale difficile = sans donnée) + 2 « cas pièges » (nom du client dans une question générale). `run_callcentre.py` passe tout dans le VRAI gateway ; `report_fr.py` écrit le rapport en français (md + html A4, 2 pages) depuis le journal d'audit et la capture de sortie.

## Commandes sur VOTRE ordinateur (la démo n'appelle aucun modèle externe, aucune clé API)
Prérequis : Python 3.11+, Ollama installé.
```
git clone https://github.com/hakhak764/DataMuzzle.git && cd DataMuzzle
```
```
python -m venv .venv && source .venv/bin/activate
```
```
pip install -r requirements.txt
```
Voir le rapport tout de suite (modèles simulés, 5 secondes) :
```
python demo/callcentre/run_callcentre.py
```
Version réelle (modèle privé = votre Ollama ; la détection des noms/lieux passe aussi par ce modèle) :
```
ollama pull qwen3:8b
```
```
python demo/callcentre/run_callcentre.py --live
```
Avec le tagger appris (optionnel, voir `docs/18`) : `TAGGER_MODEL=chemin/modele.json.gz python demo/callcentre/run_callcentre.py --live`.

Sorties dans `demo/callcentre/out/` : `rapport_preuve_fr.html` (ouvrir dans le navigateur → Imprimer → PDF), `rapport_preuve_fr.md`, `egress_capture.txt` (tout ce qui serait parti vers le modèle externe, mot pour mot), `audit.jsonl` + `anchor.txt`. En mode `--live`, le modèle externe est un **enregistreur** : rien ne part, même si une clé existait. Un exemple du mode simulé est dans `demo/callcentre/sample/`.

## Comment présenter (et ce qu'il ne faut pas dire)
- Dire : « sur 32 requêtes de test, voici ce qui est resté privé, voici ce qui est sorti, voici la preuve que le journal n'a pas été modifié ».
- Ne pas dire : « conforme », « anonymisé », « 100 % protégé ». Le rapport le dit lui-même : il fournit des éléments de preuve, pas une qualification juridique ; la mise en regard avec les exigences (démarchage téléphonique, règlement européen sur l'IA, protection des données) est à faire valider par un juriste. Aucun texte juridique n'est inclus.
- Le mode `--live` n'a pas été exécuté par l'auteur du code (pas d'Ollama dans son environnement) : lancez-le avant toute démonstration et lisez les chiffres tels qu'ils sortent ; s'ils sont moins beaux que le mode simulé, c'est le résultat à montrer.
- Limites mesurées de la détection : `BENCHMARK.md` (règles seules, sur la presse publique : rien de détecté dans 52 % des phrases arabes et 32 % des phrases françaises avec un nom ou un lieu ; tagger appris 13 % et 9 % ; modèle local de contexte non mesuré).
- Mode simulé : aucune réponse de modèle n'est réelle ; seules la détection, le routage, le journal et la capture de sortie sont vraies.
