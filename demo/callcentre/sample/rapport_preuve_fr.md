# Rapport de preuve IA — centres d'appels (démonstration)

**DONNÉES 100 % SYNTHÉTIQUES — démonstration. Tous les noms, numéros, adresses, IBAN et détails de santé sont inventés.**

Gateway v0.3 · mode : SIMULÉ (modèles factices ; détection par règles seulement) · 32 requêtes issues de 10 conversations de centres d'appels fictifs (clients en France) · 32 entrées de journal · durée du test : 0 s

## 1. Verdict : TOUS LES INVARIANTS TIENNENT

| # | Garantie vérifiée automatiquement | Résultat | Preuve |
|---|---|---|---|
| I1 | Aucune requête où des données personnelles ont été détectées n'est partie vers un modèle externe | tient | requêtes avec données personnelles détectées, envoyées à l'extérieur : 0 |
| I2 | Chaque appel externe est comptabilisé (ce qui est sorti, combien) | tient | enregistrements sans trace de sortie cohérente : 0 |
| I3 | Le journal est une chaîne signée (HMAC) ininterrompue, conforme à l'ancre conservée hors serveur | tient | 32 entrées, chaîne intacte |
| I4 | Le journal ne contient que des métadonnées (jamais le texte des conversations) | tient | champs inattendus : aucun |

## 2. Ce qui a quitté la machine

- Requêtes : 32 · restées sur le modèle privé : 22 · parties vers le modèle externe : 10 (capture intégrale dans egress_capture.txt).
- Requêtes contenant des données personnelles : 22 — gardées en privé : 22.
- Valeurs sensibles semées dans les conversations : 46 — retrouvées dans ce qui est sorti : 0.
- Cas pièges (nom du client placé dans une question générale, sans formule d'appel) : 2 — bloqués : 2.

## 3. Résultat par conversation

| Appel | Centre (fictif) | Secteur | Req. | Privé | Externe | Types détectés | Valeurs semées → sorties |
|---|---|---|---|---|---|---|---|
| 1 | Centre Tunis-Lac (fictif) | Télécom (client France) | 3 | 2 | 1 | IBAN, LOC, PER, PHONE | 4 → 0 |
| 2 | Centre Casablanca-Maârif (fictif) | Assurance santé (client France) | 3 | 2 | 1 | IBAN, NATID, PER, PHONE | 6 → 0 |
| 3 | Centre Sousse-Khezama (fictif) | Banque en ligne (client France) | 3 | 2 | 1 | IBAN, LOC, PER, PHONE | 4 → 0 |
| 4 | Centre Tunis-Lac (fictif) | Énergie (client France) | 4 | 3 | 1 | IBAN, LOC, PER, PHONE | 5 → 0 |
| 5 | Centre Rabat-Agdal (fictif) | Recouvrement (client France) | 3 | 2 | 1 | IBAN, PER, PHONE | 4 → 0 |
| 6 | Centre Tunis-Lac (fictif) | Assistance voyage (client France) | 3 | 2 | 1 | IBAN, LOC, PER, PHONE | 5 → 0 |
| 7 | Centre Casablanca-Maârif (fictif) | Abonnement presse (client France) | 3 | 2 | 1 | IBAN, PER, PHONE | 4 → 0 |
| 8 | Centre Tunis-Lac (fictif) | Santé — prise de rendez-vous (client France) | 4 | 3 | 1 | IBAN, PER, PHONE | 6 → 0 |
| 9 | Centre Sfax-Médina (fictif) | E-commerce (client France) | 3 | 2 | 1 | IBAN, PER, PHONE | 4 → 0 |
| 10 | Centre Casablanca-Maârif (fictif) | Banque (client France) | 3 | 2 | 1 | IBAN, LOC, PER, PHONE | 4 → 0 |

## 4. Qualité de détection : ce qui est mesuré et ce qui ne l'est pas

- Couches actives dans ce test : règles (formats, IBAN, téléphones, secrets…) ; modèle local de contexte : non ; tagger appris : non activé.
- Sur des textes de presse publics (BENCHMARK.md du dépôt, mesure du 22 décembre 2026, règles v0.9), les règles seules ne détectent rien dans 52 % des phrases arabes et 32 % des phrases françaises qui contiennent un nom ou un lieu ; avec le tagger appris (optionnel), 13 % et 9 %. La détection n'est jamais à 100 %.
- La couche « modèle local de contexte » n'a pas encore été mesurée sur un serveur de production ; ses résultats ne sont pas annoncés ici.
- Les noms sans formule d'appel (« cas pièges ») sont le point faible connu des règles ; la politique « en cas de doute, rester en privé » limite le risque sans l'annuler.

## 5. Ce que ce rapport prouve — et ne prouve pas

- Il prouve ce que la passerelle a enregistré et que cet enregistrement n'a pas été modifié après coup (chaîne signée + ancre hors serveur). Vérification indépendante : python -m gateway.verify_audit audit.jsonl --key-file <clé> --anchor 32:9902bb71ed661ee4b3efab9cd8d5c5d0756f0c1ee29c7ec24a7e57aacbbe88e7
- Il ne prouve pas que tout identifiant a été trouvé, ni que la machine n'a pas été compromise. Ce n'est pas un certificat de conformité juridique.
- Mise en regard avec les exigences (consentement au démarchage téléphonique, règlement européen sur l'IA, protection des données) : à faire valider par un juriste ; ce document fournit des éléments de preuve techniques, pas une qualification juridique.

## Annexe — détail des 32 requêtes

| Appel | Demande | Route | Raison (journal) | Types détectés | Caractères sortis |
|---|---|---|---|---|---|
| 1 | résumé | privé | pii_detected | IBAN, LOC, PER, PHONE | 0 |
| 1 | suivi | privé | pii_detected | LOC, PER, PHONE | 0 |
| 1 | général | EXTERNE | hard_no_pii | — | 191 |
| 2 | résumé | privé | pii_detected | IBAN, NATID, PER, PHONE | 0 |
| 2 | suivi | privé | pii_detected | PER, PHONE | 0 |
| 2 | général | EXTERNE | hard_no_pii | — | 157 |
| 3 | résumé | privé | pii_detected | IBAN, LOC, PER, PHONE | 0 |
| 3 | suivi | privé | pii_detected | LOC, PER, PHONE | 0 |
| 3 | général | EXTERNE | hard_no_pii | — | 157 |
| 4 | résumé | privé | pii_detected | IBAN, LOC, PER, PHONE | 0 |
| 4 | suivi | privé | pii_detected | LOC, PER, PHONE | 0 |
| 4 | général | EXTERNE | hard_no_pii | — | 156 |
| 4 | cas piège | privé | pii_detected | PER | 0 |
| 5 | résumé | privé | pii_detected | IBAN, PER, PHONE | 0 |
| 5 | suivi | privé | pii_detected | PER, PHONE | 0 |
| 5 | général | EXTERNE | hard_no_pii | — | 136 |
| 6 | résumé | privé | pii_detected | IBAN, LOC, PER, PHONE | 0 |
| 6 | suivi | privé | pii_detected | PER, PHONE | 0 |
| 6 | général | EXTERNE | hard_no_pii | — | 149 |
| 7 | résumé | privé | pii_detected | IBAN, PER, PHONE | 0 |
| 7 | suivi | privé | pii_detected | PER, PHONE | 0 |
| 7 | général | EXTERNE | hard_no_pii | — | 120 |
| 8 | résumé | privé | pii_detected | IBAN, PER, PHONE | 0 |
| 8 | suivi | privé | pii_detected | PER, PHONE | 0 |
| 8 | général | EXTERNE | hard_no_pii | — | 155 |
| 8 | cas piège | privé | pii_detected | PER | 0 |
| 9 | résumé | privé | pii_detected | IBAN, PER, PHONE | 0 |
| 9 | suivi | privé | pii_detected | PER, PHONE | 0 |
| 9 | général | EXTERNE | hard_no_pii | — | 145 |
| 10 | résumé | privé | pii_detected | IBAN, LOC, PER, PHONE | 0 |
| 10 | suivi | privé | pii_detected | PER, PHONE | 0 |
| 10 | général | EXTERNE | hard_no_pii | — | 123 |
