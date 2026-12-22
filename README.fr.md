<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo/datamuzzle-logo-on-dark.png">
    <img src="docs/assets/logo/datamuzzle-logo-transparent.png" alt="DataMuzzle logo: a fox with a padlock muzzle" width="220">
  </picture>
</p>

# DataMuzzle

🇬🇧 [English version](README.md)

**Passerelle de confidentialité auto-hébergée pour les LLM.** DataMuzzle retire les données personnelles des requêtes avant qu'elles n'atteignent un modèle externe. Le projet a été construit étape par étape pendant mon apprentissage du DevOps et de la cybersécurité.

**Le problème :** les entreprises veulent une IA de pointe, mais ne peuvent pas envoyer leurs données sensibles (clients, contrats, santé, finance) à des API externes. Les outils d'anonymisation génériques sont surtout conçus pour l'anglais et ratent noms, numéros et adresses en arabe, en dialecte tunisien/maghrébin et dans les textes mêlant arabe et français.

**L'approche :** une passerelle qui garde les requêtes sensibles sur un modèle privé contrôlé par l'entreprise, n'envoie aux modèles de pointe que du travail anonymisé et non sensible, et journalise chaque décision dans une piste d'audit infalsifiable.

## Feuille de route
- [x] Phase 1 — Poste de travail + premier LLM local (Ollama) ; comparaison petit vs moyen modèle
- [x] Phase 2 — Serveur cloud durci : SSH par clé uniquement, pas de root, ufw, fail2ban, mises à jour de sécurité automatiques
- [x] Phase 3 — API d'IA privée derrière un reverse proxy avec TLS + authentification
- [ ] Phase 4 — **Passerelle hybride** : chaque requête vers le modèle privé ou une API de pointe ; journal d'audit infalsifiable
- [ ] Phase 5 — **Détection de données personnelles en arabe / darija / français**, avec un benchmark chiffré face à un outil générique
- [ ] Phase 6 — Supervision, sauvegardes, démo client et offre « audit de fuite de données IA »

## Journal
Voir [`docs/`](docs/) — un fichier par étape (en anglais), avec les problèmes rencontrés et leurs solutions.

## Licence

- **Passerelle et moteur de détection :** [GNU AGPL-3.0](LICENSE). Vous pouvez utiliser, modifier et partager le code. Si vous
  proposez une version modifiée comme service en ligne, vous devez en fournir le code source à ses utilisateurs. Une licence
  commerciale est possible sur demande auprès de Private AI Lab, qui développe le projet (ouvrez une issue).
- **Packs de règles de détection** dans [`gateway/rules/`](gateway/rules/) (formats d'identifiants et de téléphones, avec leurs
  sommes de contrôle) : [MIT](gateway/rules/LICENSE), réutilisables librement dans tout projet.
