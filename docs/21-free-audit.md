# Audit gratuit sur un échantillon client — tout reste sur l'ordinateur de l'auditeur

`demo/client_audit/run_audit.py` fait passer l'échantillon d'un client (ses vraies demandes à l'IA) dans le gateway, exactement comme la
démo centres d'appels (`docs/19`), et écrit `rapport_audit_fr.html/.md` avec les chiffres réels du journal. Le modèle externe est
un enregistreur : rien ne part sur Internet, aucune clé API.

## Fichiers à préparer (exemples dans `demo/client_audit/`)
- `echantillon.txt` : une demande par bloc, blocs séparés par une ligne `---` (20 à 50 demandes, anonymisées ou non selon l'accord du client).
- `valeurs.txt` (optionnel) : valeurs sensibles connues de l'échantillon, une par ligne — on vérifie qu'aucune ne sort.
- `termes.txt` (optionnel) : noms de projets / clients confidentiels, un par ligne.

## Commandes (depuis le dossier du dépôt, venv activé, Ollama lancé)
Essai (règles seules, 5 s) — vérifie le fichier, ne pas remettre au client :
```
python demo/client_audit/run_audit.py --client "Nom" --input echantillon.txt --watch valeurs.txt --terms termes.txt --out audit_nom
```
Audit réel (modèle privé local, couche noms/lieux active) :
```
python demo/client_audit/run_audit.py --client "Nom" --input echantillon.txt --watch valeurs.txt --terms termes.txt --out audit_nom --live
```
Vérifier le journal (ce que le client peut refaire lui-même) :
```
python -m gateway.verify_audit audit_nom/audit.jsonl --key-hex "$(cat audit_nom/audit_key.hex)" --anchor "$(cat audit_nom/anchor.txt)"
```

## Règles
- Le rapport fournit des éléments de preuve techniques, pas un certificat de conformité. Ne jamais dire « conforme » ni « 100 % ».
- Chiffres de détection à citer : ceux de `docs/16`–`18` et ceux que le rapport imprime, rien d'autre.
- `egress_capture.txt`, `audit_key.hex` et l'échantillon sont remis au client puis supprimés de la machine de l'auditeur.
- `--live` n'a pas été exécuté par l'auteur du code (pas d'Ollama dans son environnement) : faire un essai complet avant le premier client.
