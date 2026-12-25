# Auto-test sur notre propre activité (Neapolis Delivery) — échantillon FICTIF

**Qui a écrit l'échantillon :** nous (Claude, pour Hakim), pas un client. 20 messages réalistes en dialecte tunisien, français et arabizi (commandes, adresses à Nabeul / Hammamet, chats clients).
Tous les noms, téléphones (`99 000 1xx`, plage factice), adresses et le RIB sont inventés ; seul le livreur « Hakim » est réel (son prénom, offert par lui).
**Limites :** 20 messages, écrits par l'équipe qui connaît le détecteur, donc **non indépendants** ; un seul passage, sans réglage du détecteur après coup ; règles seules, sans modèle privé. Éléments de preuve, pas une certification.

Commande : `python demo/client_audit/run_audit.py --client "Neapolis Delivery (échantillon fictif)" --input demo/neapolis_selftest/echantillon.txt --watch demo/neapolis_selftest/valeurs.txt --out audit_neapolis`
Rapport généré le 18 décembre 2026 : `rapport_audit_fr.md` / `.html` (l'échantillon, le journal, la clé et la capture de sortie ne sont pas versionnés). Il cite le
chiffre public de l'époque (environ 59 %) ; la mesure actuelle est dans [`BENCHMARK.md`](../../BENCHMARK.md) : 52 % en arabe, 32 % en français, règles seules.

## Chiffres (règles seules)

| Mesure | Résultat |
|---|---|
| Messages avec données personnelles (13) où **rien** n'est détecté | **0 / 13** (fuite par message : 0 %) |
| Valeurs sensibles connues (36) entièrement couvertes par une détection | **33 / 36** (92 %) |
| Valeurs manquées ou partielles | 3 (voir ci-dessous) |
| Messages sans donnée personnelle (7) avec une fausse alerte | 3 / 7 (des noms de villes : Dar Chaabane, Nabeul, Korba) |
| Messages réellement sans donnée, correctement laissés | 4 / 4 hors villes (8, 12, 15, 17) |

**Manqué ou partiel :**
1. `hay Errihab` (quartier, message 13) : non détecté.
2. `yassine ghribi` (nom écrit en minuscules, message 16) : seul « yassine » détecté, « ghribi » manque.
3. RIB `08 006 0123456789 12` (message 10) : seule la partie `0123456789` est vue comme téléphone ; le reste du RIB n'est pas couvert.

## À lire avec prudence
- « 20 requêtes gardées en privé, 0 vers l'extérieur, 0/36 valeurs retrouvées dehors » est vrai mais **ne mesure pas la détection** : la configuration par défaut garde tout en local quand la couche modèle est absente (échec fermé). Le chiffre qui compte est la couverture ci-dessus.
- Ces nombres valent pour cet échantillon fictif et cette version seulement. Pour de vraies conversations, l'audit complet (modèle privé, sur le serveur) est nécessaire ; son chiffre n'est pas encore mesuré.
