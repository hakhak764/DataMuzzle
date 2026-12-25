# Pré-audit gratuit : ce que vos équipes envoient à l'IA

**Pour les centres d'appels, cabinets et services clients qui utilisent (ou veulent utiliser) ChatGPT, Claude ou un autre modèle externe sur des demandes de clients.**

## La question à laquelle nous répondons
Si vos téléconseillers collaient leurs demandes réelles dans un modèle d'IA externe, **quelles données de vos clients sortiraient de l'entreprise ?** Noms, téléphones, numéros de carte, IBAN, identifiants nationaux, termes confidentiels de vos donneurs d'ordre.

## Comment ça se passe
1. Vous écrivez environ **20 demandes représentatives avec des données inventées** : noms, numéros, entreprises et situations. **N'envoyez aucune vraie demande ni aucun vrai fichier**, même en changeant les noms. Une demande par bloc, séparées par une ligne `---`.
2. En option : une liste des valeurs fictives que vous avez glissées (pour vérifier qu'aucune ne sort) et des **termes à protéger**, inventés eux aussi (nom d'un donneur d'ordre, d'un projet).
3. Nous passons l'échantillon dans notre passerelle, **en mode règles seules**. Le modèle externe est remplacé par un enregistreur : le test ne l'appelle pas. L'échantillon, lui, nous arrive par e-mail et passe par un environnement cloud où des outils d'IA nous assistent. Il quitte donc votre entreprise, et c'est pour cela qu'il doit être inventé.
4. Vous recevez un **rapport en français** : ce qui serait resté privé, ce qui serait sorti (texte exact), les types de données détectés, et les limites de la détection écrites noir sur blanc. Le journal est signé (HMAC) : vous pouvez vérifier vous-même qu'il n'a pas changé depuis que nous vous l'avons remis.

Délai : 48 heures ouvrées après réception de l'échantillon. Gratuit, sans engagement.

## Exemple de résultat (données entièrement fictives)
Échantillon de 24 demandes de centre d'appels écrit par nous : [rapport complet](exemple-pre-audit/rapport_audit_fr.md).

- 11 demandes contenaient des données détectées (téléphone, IBAN, carte, identifiant national, e-mail, nom avec formule d'appel, terme confidentiel) : **aucune ne serait sortie**.
- 4 demandes sans donnée détectée, jugées complexes, seraient parties vers le modèle externe.
- **Une de ces 4 contenait un nom de famille seul et sans majuscule (« brevik »), sans « Monsieur » ni prénom : les règles l'ont manqué et il serait sorti.** Le rapport le signale en tête.

C'est le point faible connu des règles seules, et c'est pour cela que l'audit complet ajoute une couche de modèle privé. L'effet de cette couche n'est pas encore mesuré : le pilote sert aussi à cela.

## Ce que le pré-audit ne fait pas
- Le modèle privé et la couche de contexte noms/lieux ne sont pas actifs. Sur des textes de presse publics, les règles seules ne détectent rien dans 52 % des phrases arabes et 32 % des phrases françaises qui contiennent un nom de personne ou de lieu ([BENCHMARK.md](../../BENCHMARK.md), 22 décembre 2026).
- Pour un cabinet comptable : sur nos textes de paie inventés, environ la moitié des valeurs sont entièrement masquées. Les salaires, la maladie et les noms d'entreprises restent visibles ([docs/28](../28-office-numbers.md)). **L'outil n'est pas encore prêt pour de vraies données de paie.**
- DataMuzzle aide à respecter le RGPD, mais ne suffit pas à lui seul. Un texte masqué est **pseudonymisé, pas anonymisé** : il reste une donnée personnelle. Il faut aussi, entre autres, l'accord écrit de votre client et un contrat avec le service d'IA.
- Ce n'est ni un certificat de conformité ni un avis juridique. La mise en regard avec la loi organique n° 2004-63 (Tunisie), la loi 09-08 (Maroc) ou le RGPD est à faire valider par un juriste avant de s'appuyer sur l'outil pour un client.
- Le résultat vaut pour l'échantillon envoyé et la version testée, pas pour tous vos usages de l'IA.

## Et ensuite, si le résultat vous intéresse
| Étape | Contenu | Prix (HT) |
|---|---|---|
| Pré-audit | Ce document | Gratuit |
| Pilote 2 semaines | Passerelle installée sur **votre** serveur, avec le modèle privé et la couche noms/lieux ; audit complet sur 100 à 300 demandes inventées dans vos formats ; rapport de preuve. De vraies données seulement après les [conditions écrites](02-pilot-scope.md#before-any-real-personal-data) | 350 USD, déduits de l'installation si signée sous 30 jours |
| Installation | Déploiement durci, documentation, formation courte | 1 000 USD |
| Suivi mensuel | Rapport de preuve mensuel, re-mesure de la détection, mises à jour, support aux heures ouvrées | 150 USD / mois, 3 mois minimum |

## Ce que nous pouvons prouver aujourd'hui
Chaque chiffre de cette page vient du registre des affirmations du projet ([05-claims-register.md](05-claims-register.md)). Nous n'annonçons jamais 100 % de détection. Le code de la passerelle est public : [github.com/hakhak764/DataMuzzle](https://github.com/hakhak764/DataMuzzle).
