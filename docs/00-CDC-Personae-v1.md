# CDC Personae v1 — Cahier des charges

> **Mission PERSONAE-001** · Rédigé par le Général (armée NSG) · 19/08/2026
> **Révision v1.1 — PERSONAE-002 (19/08/2026), décisions de Kévin intégrées** :
> **cible = PRÉ-PROD / DÉMO PRÉSENTABLE** (« juste une version démo pour la présenter, la prod se fera plus tard ensuite »), PAS un service exploité ·
> domaines réduits à **Films/Séries + Livres**, personnes **auteurs + acteurs** (tranche l'ex-Q-03 : Livres, pas Musique) ·
> **débats confirmés hors périmètre** · timing : Kévin ne souhaite pas attendre le 21/09 (acté, mise en garde DS-009 maintenue au dossier sans re-plaidoirie).
> Nouveautés v1.1 : **§6bis exigences DÉMO vs PRODUCTION** (rien ne s'efface, tout report est rattaché au GATE PRODUCTION) · scénario de démonstration dans `06-perimetre-DEMO.md`.
> **Statut : CDC v1.2 — GELÉ le 30/08/2026.** Périmètre démo **validé par Kévin**, GO de construction donné (D-7).
> Décisions du 30/08 intégrées : **PI à NSG** (D-8) · **jeu de données figé hybride** (D-9) · **identité visuelle
> à décider avec le commanditaire** (D-10) · défauts appliqués sur les questions restées ouvertes
> (`07-plan-execution-demo.md` §6 : notation /10 au pas de 0,1 · lecture A de la section « API » · suppression
> dure pour l'Art. 17 · super admin seul pour l'éditorial et les corrections de métadonnées).
> **Toute évolution du périmètre passe désormais par la règle 1 pour 1** (`01-perimetre-V1.md` §5) : rien n'entre
> sans que quelque chose sorte. Le gel porte sur le périmètre, pas sur les corrections d'erreurs.
> *Statut d'origine : PROPOSITION RÉVISÉE, en attente de validation.* [PROUVÉ 19/08 : `NSG/Personae/` ne contient que du contexte, des maquettes HTML statiques et ce dossier `docs/` — zéro ligne de code applicatif]
> Source de vérité fonctionnelle : `contexte/ex.txt` (brief manuscrit de Kévin) **et `contexte/00-brief-personae.md`, consolidé le 30/08/2026** (le gabarit était resté vide alors que les réponses existaient, dispersées).
> Documents liés : `01-perimetre-V1.md` (coupe V1/backlog) · `02-architecture-proposee.md` (ADR) · `03-plan-de-production.md` · `04-questions-arbitrage-kevin.md` · `05-analyse-maquettes-et-DA.md`.
> **Aucune date de livraison n'est promise dans ce document** (P-VERITE).

---

## 1. Vision

**Personae, « l'application de culture par défaut »** : une plateforme unique qui regroupe le contenu culturel consommé au quotidien — films/séries, vidéos, musique, livres, documentaires, podcasts — et les personnes qui le créent. L'utilisateur y cherche, note, critique, collectionne, et à terme partage et débat.

Ce que Personae veut être à terme [DÉCLARÉ — brief Kévin] : le point de convergence entre un Letterboxd (films), un Goodreads (livres), un RateYourMusic (musique) — mais **transversal** : une seule identité culturelle par utilisateur, des liens entre domaines (un livre → son adaptation film → la BO → le podcast qui en parle), et une couche sociale (amis, amis proches, débats publics et privés).

Ce que la **V1 est réellement** [révisé 19/08 — décision Kévin] : une **DÉMO présentable en pré-prod** — application locale (Docker Desktop, PC de Kévin), mono-instance, données de démonstration, destinée à **être montrée à quelqu'un**, pas à être exploitée. Elle prouve le cœur du produit — catalogue transversal **Films/Séries + Livres**, noter/critiquer/collectionner, chercher/explorer — sur un parcours de démonstration maîtrisé (`06-perimetre-DEMO.md`). Trajectoire annoncée par Kévin [DÉCLARÉ] : démo → production « plus tard ensuite ». Chaque étape est conditionnée par la précédente ; **aucune n'est promise**. Le passage démo → production est verrouillé par le **GATE PRODUCTION** et par le registre de reports du §6bis.

### Ce que Personae n'est PAS (dès le CDC)
- Pas un service de streaming ni un agrégateur de liens de visionnage.
- Pas un réseau social générique : le social est au service des œuvres, pas l'inverse.
- Pas une encyclopédie éditoriale : les métadonnées viennent de sources tierces et de la communauté, pas d'une rédaction.

---

## 2. Personas

| # | Persona | Besoin principal | Ce que la V1 lui donne |
|---|---|---|---|
| P1 | **Le curateur** (Kévin lui-même, premier utilisateur) | Centraliser tout ce qu'il consomme (films, musique, livres…) en un seul profil, arrêter de jongler entre 4 apps | Catalogue transversal, collection à statuts, notes/avis, fiches riches |
| P2 | **L'explorateur** | Trouver quoi regarder/écouter/lire ensuite, par genre, par personne, par similarité | Recherche, page Explorer, reco par similarité, fiches Personne (filmographie croisée) |
| P3 | **Le débatteur social** | Partager ses coups de cœur, suivre les avis de ses proches, débattre | **Partiellement servi en V1** (follow + lecture des avis d'autres comptes). Débats, MP, amis proches : backlog — assumé, voir `01-perimetre-V1.md` |

Persona d'exploitation : **le super admin** (Kévin) — administre les comptes, retire un contenu problématique, déclenche les imports.

---

## 3. Périmètre fonctionnel V1 — numéroté

> Périmètre **proposé** — la coupe complète et ses justifications sont dans `01-perimetre-V1.md`. Tout ce qui n'est pas listé ici est HORS V1.

### Socle
- **F-01 — Comptes & authentification locale.** Inscription (pseudo + email + mot de passe), connexion JWT, déconnexion. Multi-comptes sur l'instance locale (pour tester la dimension sociale). Pas d'OAuth tiers en V1.
- **F-02 — Profil utilisateur.** Pseudo, avatar, bio courte, visibilité des statistiques de base (nb d'avis, nb d'œuvres en collection). Correspond à la maquette `Profil`.
- **F-03 — Administration minimale (super admin).** Gestion des comptes (désactivation), retrait d'un avis, déclenchement/suivi des imports. Interface sobre, pas de back-office complet. **[AMENDÉ le 23/12/2026 par Kévin : console d'administration complète, site séparé — `docs/ADMIN.md`.]**

### Catalogue
- **F-04 — Catalogue d'œuvres polymorphe.** Entité Œuvre à types : **`film`, `serie`, `livre`** [TRANCHÉ par Kévin le 19/08 — le 2e domaine est Livres]. Le modèle accueille les futurs types (musique, vidéo, documentaire, podcast…) **sans refonte**, mais seuls ces domaines existent dans la démo.
- **F-05 — Métadonnées depuis sources tierces.** Films/séries : TMDB · Livres : OpenLibrary — usage non-commercial, **attribution due DÈS LA DÉMO** (condition de licence, pas exigence de prod — voir §8). Pour la démo : **jeu de données figé recommandé** (origine à arbitrer — Q-12, `06-perimetre-DEMO.md`) ; l'import à la demande + cache + `ExternalRef` reste le mécanisme cible de production (ADR D-15).
- **F-06 — Fiche Œuvre.** Miniature/couverture, résumé, catégories/genres, dates, crédits (réalisateur, studio, acteurs / auteur, éditeur / artiste, album selon type), note moyenne communautaire, avis, œuvres similaires. Correspond à la maquette `Fiche Oeuvre`.
- **F-07 — Fiche Personne.** Biographie légère, historique de création (œuvres liées, tous domaines confondus — c'est LA promesse transversale du produit), personnes liées. Types de personnes mis en avant : **acteurs et auteurs** [décision Kévin 19/08]. Les autres crédits livrés par l'import (réalisateur, studio, éditeur) restent affichés sur la fiche Œuvre comme métadonnées, sans fiche Personne dédiée dans la démo. Correspond à la maquette `Fiche Personne`.

### Découverte
- **F-08 — Recherche.** Par titre d'œuvre, nom de personne, genre/catégorie. Restitution mixte (œuvres + personnes). La recherche « par description, thème ou idée » du brief (recherche sémantique) est HORS V1.
- **F-09 — Explorer.** Navigation par domaine puis genre (arborescence du brief : films par genre, musique par style, livres par genre…), avec **tris de sous-facettes légers** (note du brief : ex. albums live vs studio) sans créer de sous-catégories en dur. Correspond à la maquette `Explorer`.
- **F-10 — Recommandations par similarité (simple).** Sur une fiche Œuvre : œuvres similaires (mêmes genres/crédits + endpoint « similar » de la source tierce). Sur une fiche Personne : œuvres et personnes liées. **Aucun moteur autonome, aucune IA en V1** — voir §4 RG-20 et Q-04.

### Contribution & social minimal
- **F-11 — Notes & avis.** Note sur échelle unique (voir RG-10) + avis écrit optionnel. Un avis par œuvre par utilisateur, modifiable, supprimable. Note moyenne + distribution affichées sur la fiche.
- **F-12 — Collection personnelle.** Statuts par œuvre : `vu/lu/écouté`, `à voir/lire/écouter`, `coup de cœur`. Vue Collection filtrable par domaine et statut. Correspond à la maquette `Collection`.
- **F-13 — Follow de comptes.** Suivi unidirectionnel d'un compte public. Le profil d'un compte suivi est consultable ; l'Accueil affiche les avis récents des comptes suivis. Les systèmes « amis » (réciprocité), « amis proches » (notifications + mise en avant), partage par message : HORS V1.

### Conformité
- **F-14 — RGPD self-service.** Export de ses données (JSON) + **effacement de compte en self-service avec purge réelle en cascade** (Art. 17) — exigence P-SEC-DATA, gate bloquant, détail §7.
- **F-15 — Signalement d'avis.** Bouton « signaler » sur tout avis → file de traitement super admin (retrait ou rejet motivé). Fondation minimale de la modération, dimensionnée pour l'exposition future (voir §8 DSA).

---

## 4. Règles de gestion

### Comptes et profils
- **RG-01** — Un compte = un email unique + un pseudo unique. Mot de passe haché (algorithme moderne — argon2/bcrypt, choix en ADR).
- **RG-02** — Tout compte est public en V1 (lecture du profil et des avis par les autres comptes de l'instance). Pas de compte privé en V1 [coupe assumée — le brief mentionne « suivi compte publique », la granularité privé/public est backlog].
- **RG-03** — La désactivation d'un compte par le super admin masque ses contenus sans les purger ; seul l'effacement RGPD purge (RG-31).

### Notes et avis
- **RG-10** — Échelle de notation unique pour tous les domaines : les maquettes affichent des notes **sur 10 avec une décimale** (9.2, 9.0, 8.9 constatées) [PROUVÉ 19/08 — analyse HUMAN, `05-analyse-maquettes-et-DA.md`]. Hypothèse de travail : **/10 au pas de 0,1**. Confirmation Kévin en Q-06.
- **RG-11** — Un utilisateur a **au plus un avis par œuvre** (note seule, ou note + texte). Modifiable et supprimable par son auteur à tout moment ; la date de dernière modification est visible.
- **RG-12** — La note moyenne d'une œuvre est calculée uniquement à partir des notes des comptes actifs (les comptes désactivés/effacés en sortent).
- **RG-13** — Un avis retiré par le super admin (signalement) est masqué avec motif visible par son auteur — jamais réécrit silencieusement.

### Catalogue et imports
- **RG-20** — **Aucun processus automatique ne modifie ni ne supprime un contenu utilisateur** (avis, note, collection). **[Dérogation du 23/12/2026, Kévin : une œuvre mise à la corbeille par un admin est effacée au bout de 30 jours, avec ses avis et entrées de collection. L'admin voit ce nombre et la date limite avant de confirmer.]** Les imports n'écrivent QUE des métadonnées d'œuvres/personnes. C'est la traduction opérationnelle de la règle du brief « l'API n'a pas le droit de contredire la communauté ni de réécrire son contenu » — voir la désambiguïsation complète en Q-04 (`04-questions-arbitrage-kevin.md`).
- **RG-21** — Toute œuvre/personne importée porte sa source (`ExternalRef` : source, id externe, date de synchro). Une œuvre = au plus une référence par source.
- **RG-22** — Un refresh de métadonnées met à jour les champs importés mais ne touche jamais les données communautaires attachées (avis, notes, statuts de collection).
- **RG-23** — L'attribution de la source (TMDB notamment) est affichée conformément à ses conditions (mention + logo non modifié, écran « À propos » + fiche). Voir §8.
- **RG-24** — La saisie manuelle d'une œuvre absente des sources tierces est possible par le super admin uniquement en V1 (champ `source = manuel`).

### Social minimal
- **RG-25** — Le follow est unidirectionnel, sans acceptation (comptes publics, RG-02). Se désabonner est immédiat et sans trace.
- **RG-26** — L'Accueil n'affiche que les avis des comptes suivis + les entrées de mise en avant du catalogue. Aucun algorithme de tri engageant (chronologique inverse simple) en V1.

### RGPD et sécurité (détaillées §7)
- **RG-30** — Minimisation : aucune donnée collectée sans usage fonctionnel immédiat. Pas de tracking, pas de télémétrie, pas d'analytics tiers en V1.
- **RG-31** — Effacement self-service : suppression du compte → purge réelle et immédiate de : profil, avis, notes, collection, follows (émis et reçus), signalements émis, exports générés. Les moyennes des œuvres sont recalculées. Une preuve de purge est journalisée (sans données personnelles).
- **RG-32** — Export self-service : l'utilisateur télécharge l'intégralité de ses données (JSON) sans intervention admin.

---

## 5. Modèle de données conceptuel

> Version conceptuelle du CDC. Le schéma physique détaillé (index, unicités, types) relève de l'ADR `02-architecture-proposee.md`.

```mermaid
erDiagram
    USER ||--o{ REVIEW : "écrit"
    USER ||--o{ COLLECTION_ENTRY : "possède"
    USER ||--o{ FOLLOW : "suit (émetteur)"
    USER ||--o{ FOLLOW : "est suivi (cible)"
    USER ||--o{ REPORT : "signale"
    WORK ||--o{ REVIEW : "reçoit"
    WORK ||--o{ COLLECTION_ENTRY : "figure dans"
    WORK ||--o{ CREDIT : "a pour crédit"
    PERSON ||--o{ CREDIT : "participe via"
    WORK }o--o{ GENRE : "classée dans"
    WORK ||--o{ EXTERNAL_REF : "provient de"
    PERSON ||--o{ EXTERNAL_REF : "provient de"
    WORK }o--o{ WORK : "similaire à (dérivé)"
    REVIEW ||--o{ REPORT : "peut être signalé"

    USER {
        uuid id PK
        string email UK
        string pseudo UK
        string password_hash
        string bio
        string avatar
        bool is_active
        bool is_superadmin
        datetime consent_at
        datetime created_at
    }
    WORK {
        uuid id PK
        enum type "film|serie|musique|livre|... (extensible)"
        string titre
        text resume
        date date_sortie
        string image_ref
        json champs_par_type "album, editeur, studio..."
        enum source "import|manuel"
    }
    PERSON {
        uuid id PK
        string nom
        text bio_legere
        string photo_ref
    }
    CREDIT {
        uuid id PK
        enum role "realisateur|acteur|auteur|artiste|studio|editeur|..."
        int ordre
    }
    REVIEW {
        uuid id PK
        decimal note
        text texte
        enum statut "publie|retire"
        string motif_retrait
        datetime updated_at
    }
    COLLECTION_ENTRY {
        uuid id PK
        enum statut "consomme|a_consommer|coup_de_coeur"
        datetime added_at
    }
    FOLLOW {
        datetime created_at
    }
    EXTERNAL_REF {
        enum source "tmdb|musicbrainz|openlibrary|manuel"
        string external_id
        datetime synced_at
    }
    GENRE {
        uuid id PK
        string nom
        enum domaine
    }
    REPORT {
        uuid id PK
        string motif
        enum statut "ouvert|retire|rejete"
        datetime traite_at
    }
```

Notes de modèle :
- `WORK.type` est le pivot de l'extensibilité : ajouter « podcast » plus tard = un type + un mapping d'import + des variantes d'affichage, pas une refonte.
- La similarité (`WORK ↔ WORK`) est **dérivée** (calculée depuis genres/crédits/endpoint source), pas éditée à la main — cohérent avec RG-20.
- L'effacement RGPD (RG-31) suit les flèches partant de `USER` : tout ce qui en dépend se purge en cascade ; `WORK`/`PERSON`/`GENRE` (données non personnelles) restent.

---

## 6. Exigences non-fonctionnelles

| # | Exigence | Cible V1 | Statut |
|---|---|---|---|
| NF-01 | **Exécution** | Docker Desktop Windows, PC local de Kévin, binding loopback strict (127.0.0.1). Pas de homelab, pas d'exposition réseau. | [DÉCLARÉ — ordre de mission] |
| NF-02 | **Performance locale** | API p95 < 300 ms hors import ; pages < 1 s au premier rendu en local. Pas d'objectif de charge (mono-instance, < 10 comptes). | Proposition |
| NF-03 | **Accessibilité** | WCAG 2.2 AA = blocage dur (doctrine P-DA v2/P-SEC-DATA). Contrastes, ARIA, clavier, reduced-motion. | Doctrine armée |
| NF-04 | **Design** | DA complète standard P-DA v2 (10 points) AVANT tout code front, dérivée des 9 maquettes (voir `05-analyse-maquettes-et-DA.md`). Typo constatée dans les maquettes : Playfair Display + Inter [PROUVÉ 19/08 — code des maquettes]. En V1 locale : polices auto-hébergées, pas de CDN Google Fonts (RGPD, voir §7). | Doctrine armée |
| NF-05 | **Fiabilité imports** | Un import échoué ne corrompt jamais le catalogue : transactionnel, reprise possible, états dégradés spécifiés dans l'ADR (LL-006). | Proposition |
| NF-06 | **Sauvegarde** | Procédure de sauvegarde + **restauration testée au moins une fois** de la DB locale, documentée en runbook. (Doctrine v4 : une sauvegarde jamais restaurée n'existe pas.) | Doctrine armée |
| NF-07 | **Réversibilité** | Migrations Alembic avec downgrade fonctionnel. Export complet des données possible (pas de lock-in, même vis-à-vis de soi-même). | Doctrine armée |
| NF-08 | **Traçabilité** | Logs applicatifs sans PII ; journal des actions admin (retrait d'avis, désactivation). | P-SEC-DATA |
| NF-09 | **Langue** | Interface en français uniquement en V1. i18n **préparée** (chaînes externalisées) mais aucune traduction livrée. | Coupe assumée |
| NF-10 | **Tests** | Backend : tests pytest sur auth, RGPD (purge !), imports, avis. Frontend : exécution réelle prouvée (doctrine LL-009 — jsdom a minima). CI locale : décision en ADR. | Doctrine armée |

---

## 6bis. Exigences DÉMO vs PRODUCTION [ajouté v1.1 — 19/08]

> **Le mécanisme anti-LL-005.** Le statut démo (local, loopback, données fictives, aucun utilisateur tiers réel) allège légitimement certaines exigences. Mais un report silencieux est une dette qui resurgit à la mise en ligne. Règle : **tout ce qui est reporté est nommé ici et rattaché au GATE PRODUCTION — rien ne s'efface.** Ce tableau est le registre de dette officiel du projet.

| Exigence | Exigé pour la DÉMO | Exigé pour la PRODUCTION |
|---|---|---|
| **Images importées : photo d'avatar (lot U) et bannière (lot U2), 18/12/2026 — renverse « aucune image téléversée » du lot P** — une bannière de 1500 px peut porter du texte, des visages de tiers ou une œuvre protégée | Livré : réencodage WebP 256 px sans métadonnées, visibilité du profil, suppression, retrait motivé et journalisé par le super admin, corps bornés (Caddy + API) | **BLOQUANT avant que la photo d'un compte soit visible par une personne réelle autre que lui** : signalement d'une photo accessible à tous et file de modération (LCEN art. 6, DSA art. 16), information du titulaire en cas de retrait (DSA art. 17), clause CGU « sa propre image ou une image dont on a les droits » + procédure de retrait à la demande d'un tiers (art. 9 C. civ., droit d'auteur), registre des traitements et politique de confidentialité (finalité, base = exécution du service, durée = jusqu'au retrait ou à l'effacement, sauvegardes comprises), photo et bannière incluses dans l'export art. 15/20, compteur d'imports partagé si plusieurs workers |
| **Badges étendus (lot W, 20/12/2026)** — compteurs anti-abus en mémoire, nouvelle donnée `vitrine.created_at`, badge Cercle | Livré : quota de 10 œuvres comptées par jour (calculé, rien n'est stocké), 30 créations d'avis par heure par compte (compteur **en mémoire**, un seul worker, remis à zéro au redémarrage), date d'épinglage de la vitrine | **BLOQUANT avant ouverture** : compteur d'avis partagé entre workers (même condition que la connexion, ADR §0.4) ; `vitrine.created_at` inclus dans l'export art. 15/20 ; **arbitrer le badge Cercle** : sur un profil public il publie le NOMBRE d'amis mutuels (comptes privés compris) et le jour où chaque palier a été atteint — à inscrire au traitement « badges et classement » (lot K, reste pour H) |
| **RGPD self-service** (F-14, CA-13/14 — export + purge Art. 17) | **Reportable, SOUS CONDITION STRICTE : 100 % des comptes sont fictifs, créés par Kévin.** ⚠️ **Condition de bascule : dès qu'UNE personne réelle crée un compte — y compris pendant une présentation — l'exigence redevient due immédiatement.** Le schéma de purge est conçu dès maintenant (ADR, cascades) pour que l'activer ne coûte pas une refonte | **BLOQUANT** (GATE PRODUCTION + P-SEC-DATA) : purge prouvée par test (CA-14), export (CA-13), consentement à valeur juridique |
| **Signalement / modération** (F-15, CA-15) | **Non requis** — aucun contenu public de tiers dans une démo à comptes fictifs, le DSA ne se déclenche pas | **BLOQUANT** dès le premier contenu de tiers exposé, et a fortiori avec les débats (obligations DSA de base, non exemptées) |
| **Attribution TMDB / OpenLibrary** (RG-23, CA-16) | **DUE DÈS LA DÉMO** — c'est une condition de licence, pas une exigence de prod. Mention + logo conformes, écran À propos + fiches | Due, identique |
| **Accord commercial TMDB** | Sans objet (démo non commerciale) | **BLOQUANT avant tout revenu** — préalable structurant (§8) |
| **Auth sécurisée** (SEC-01, SEC-03 — hachage, JWT, validation entrées, anti-XSS) | **Due dès la démo** — hygiène de base, coût marginal nul, et une démo qui affiche du texte libre doit déjà échapper correctement | Due, renforcée (rate-limit partagé, etc. — GATE PRODUCTION) |
| **Loopback + zéro secret committé** (SEC-02) | **Due dès la démo** (P-B2, non négociable) | Due + TLS/DNS/CORS réels |
| **Consentement inscription** (SEC-07) | Texte présent mais valeur juridique sans objet sur comptes fictifs | **BLOQUANT** : consentement réel horodaté |
| **Accessibilité AA** (NF-03, CA-18) | Exigée **sur les écrans du parcours de démonstration** (ceux qu'on montre) | Exigée partout |
| **Tests + CI** (NF-10) | **Maintenus** : CI verte, tests cœur (auth, seed/imports, avis), smoke P-HTTP — c'est précisément ce qui évite la démo qui plante en direct | Couverture complète, régression |
| **Sauvegarde restaurée** (NF-06, CA-20) | Remplacée par un **script de reset/reseed prouvé** (rejouer la démo à l'identique en une commande) | **BLOQUANT** : sauvegarde + restauration testée au moins une fois |
| **États dégradés source tierce** (NF-05, CA-07) | Si jeu de données figé (Q-12) : l'exigence devient « **la démo fonctionne 100 % hors ligne** » | États dégradés complets (ADR §5) |
| **Audit Viktor** (SEC-09) | Gate sur le périmètre démo, **verdict avec périmètre de validité nommé : « démo locale, loopback, données fictives » (LL-005)** — colonne `exposé` = NON AUDITÉ | Audit complet sur cible exposée |
| **TLS, DNS, CGU/mentions légales, DPA, rate-limit, monitoring d'alerte** | Sans objet | **GATE PRODUCTION** (15 exigences, titulaires nommés) |

**Redevient bloquant quand ?** Trois déclencheurs, dans cet ordre de probabilité : (1) un compte réel est créé → RGPD self-service immédiat ; (2) une exposition réseau, même LAN → GATE PRODUCTION entier ; (3) un revenu envisagé → accord TMDB préalable.

---

## 7. Sécurité & RGPD (P-SEC-DATA — gate bloquant)

### Nature des données — lucidité d'abord
Personae manipule des **données personnelles au sens plein** dès la V1 : identifiants, avis et notes (opinions), collections et follows (**les goûts culturels sont des données dont peuvent se déduire opinions, croyances, orientations** — le graphe social + les œuvres notées est un profil psychologique en creux). Les futurs messages privés et groupes de débat aggraveront ce niveau. Le RGPD s'applique dès la V1 locale multi-comptes, et surtout : **ce qui n'est pas conçu privacy-by-design en V1 coûtera une refonte avant toute exposition.**

### Exigences V1
- **SEC-01** — Auth : mots de passe hachés (argon2/bcrypt), JWT à expiration courte, pas de session persistante non choisie. **[Console admin (AD1) : session opaque en base, révocable, 8 h au plus, et non un JWT.]**
- **SEC-02** — Binding loopback strict. Aucun port exposé hors 127.0.0.1. Aucun secret committé (P-B2), `.env` hors dépôt.
- **SEC-03** — Validation systématique des entrées (avis, bio, recherche) côté API ; échappement en sortie (XSS) prouvé par test (doctrine dev-frontend).
- **SEC-04** — **Effacement Art. 17 self-service** : bouton « Supprimer mon compte » → confirmation → purge réelle (RG-31) → **test automatisé qui prouve la purge** (aucune ligne résiduelle portant l'id utilisateur hors journal anonymisé). Critère d'acceptation CA-14.
- **SEC-05** — **Export Art. 20 self-service** (RG-32), JSON téléchargeable, sans intervention admin.
- **SEC-06** — Minimisation (RG-30) : pas d'analytics, pas de télémétrie, pas de police ni asset chargé depuis un CDN tiers en production locale (Google Fonts auto-hébergées — l'appel CDN des maquettes ne doit pas passer en prod).
- **SEC-07** — Consentement explicite à l'inscription (finalités écrites en français clair) ; horodaté en base.
- **SEC-08** — Logs sans PII ; rétention minimale définie ; journal admin séparé.
- **SEC-09** — Le gate d'audit (Viktor) est **complet dès la V1 loopback** (doctrine DS-004 — pas de « CONFORME loopback » qui repousse le durcissement). Le verdict portera ses deux colonnes `loopback` / `exposé`, la seconde restant « NON AUDITÉ » tant qu'aucune exposition n'est décidée.

### Ce que la V1 n'a PAS à faire (mais que le CDC acte pour la suite)
Rate-limit partagé, CORS réel, TLS, DNS, mentions légales/CGU/DPA, DPO, registre des traitements formalisé : exigés par le **GATE PRODUCTION** (15 points, titulaires nommés) le jour où une exposition est envisagée. Aucun de ces points ne conditionne la V1 locale ; **tous conditionnent la moindre mise en ligne**.

---

## 8. Conformité contenu : licences des métadonnées et DSA

### Licences des sources tierces [PROUVÉ 19/08 — recherche P-INTEL, sources tracées ci-dessous]
| Source | Domaine | Conditions constatées | Impact Personae |
|---|---|---|---|
| **TMDB** | Films/séries | API gratuite pour usage **non-commercial** avec attribution obligatoire (mention « This product uses the TMDb API but is not endorsed or certified by TMDb » + logo non modifié, section À propos). **Usage commercial = accord écrit avec TMDB.** | V1 locale : conforme avec attribution. **Trajectoire SaaS : accord commercial à négocier AVANT tout revenu** — risque structurant n°1. |
| **OpenLibrary** | Livres [ACTIF — décision Kévin 19/08] | API ouverte mais **pas conçue comme backend bulk/commercial** ; dumps mensuels pour le volume ; blocage en cas d'abus. | Démo : usage borné (jeu figé) = conforme. ⚠️ **Point de vigilance conservé au dossier : au passage commercial, basculer sur les dumps + infra propre et re-vérifier les conditions** — redevient actif à la trajectoire SaaS. |
| **MusicBrainz** | Musique [BACKLOG — décision Kévin 19/08] | Données cœur en **CC0** (libre, usage commercial inclus). Données annexes contributeurs en CC BY-NC-SA. | Hors démo. Reste la source la plus sûre juridiquement le jour où la musique entre au périmètre. |
| **iTunes Search API** | Podcasts | Contenu promotionnel uniquement, contraintes d'usage des assets. | Hors V1 (podcasts coupés). À réévaluer au moment voulu. |

Sources : [TMDB API Terms of Use](https://www.themoviedb.org/api-terms-of-use) · [TMDB FAQ](https://developer.themoviedb.org/docs/faq) · [MusicBrainz (licences)](https://en.wikipedia.org/wiki/MusicBrainz) · [Open Library APIs](https://openlibrary.org/developers/api) · [iTunes Search API](https://developer.apple.com/library/archive/documentation/AudioVideo/Conceptual/iTuneSearchAPI/index.html)

**Règle CDC** : aucun scraping, aucune source sans conditions vérifiées, attribution affichée (RG-23), et **la question commerciale TMDB est un préalable à toute étape SaaS** — pas un détail à régler « plus tard ».

### Droits sur les contenus affichés — couche DISTINCTE des conditions d'API [ajouté v1.1 — complément PERSONAE-002, 19/08]

> ⚠️ **Ceci est du cadrage de risque, PAS un avis juridique.** Avant toute exploitation commerciale ou communication au public, consultation d'un professionnel du droit requise (exigence à inscrire au GATE PRODUCTION).

Les conditions d'usage de TMDB/OpenLibrary régissent l'**accès au service** — elles ne confèrent **aucun droit sur les œuvres redistribuées**. TMDB n'est pas titulaire des affiches qu'il sert : il les redistribue. Quatre couches, quatre régimes :

| Contenu | Régime [PROUVÉ 19/08 — recherche P-INTEL, sources ci-dessous] | Conséquence pour Personae |
|---|---|---|
| **Métadonnées factuelles** (titre, dates, casting, genres, durée) | Les faits ne sont pas protégeables par le droit d'auteur. Le vrai sujet est le **droit sui generis du producteur de base de données** (dir. 96/9/CE, art. L341-1 s. CPI) : interdiction d'extraire/réutiliser une **partie substantielle** d'une base (qualitativement ou quantitativement) | Import borné et non substantiel = risque faible. Un miroir massif d'une base tierce = violation. Le jeu de démo (quelques dizaines d'œuvres) est très en deçà du substantiel |
| **Textes rédigés** (synopsis TMDB, résumés d'éditeur, biographies) | Œuvres de l'esprit protégées par le droit d'auteur | **Interdiction de copier-coller.** Les résumés et bios de Personae sont **réécrits maison** ou réduits au factuel — règle dès la démo (RG-27) |
| **Affiches de films, couvertures de livres** | Œuvres graphiques protégées ; l'affichage sur un service est un acte de **reproduction/représentation** soumis à autorisation des ayants droit (sociétés de production, éditeurs/illustrateurs). Tolérance d'usage constatée en pratique (format réduit, but d'information) mais ce n'est **pas un droit** | Voir la politique visuels de démo ci-dessous (V-A/V-B/V-C) et le GATE PRODUCTION |
| **Photographies de personnes** (acteurs, auteurs) | **Double couche** : droit d'auteur du photographe **+** droit à l'image de la personne (art. 9 C. civ.) — y compris pour les personnalités publiques hors exercice de leurs fonctions | **Aucune photo réelle de personne en démo** : avatar/monogramme à la DA Personae. En production : couche à instruire spécifiquement |

**Déclencheur réel du risque : communication au public + exploitation commerciale.** Une démo privée montrée à une personne impliquée dans le projet n'est **pas** une communication au public — le risque y est faible. Il change de nature à la première exposition publique (même une capture d'écran publiée) et encore à la première monétisation.

**Politique visuels pour la DÉMO — 3 options, chiffrées en risque** (contrainte de Kévin [DÉCLARÉ 19/08] : données « fictives ou réelles mais libres de droit ») :

| Option | Contenu | Risque | Devient insuffisante quand |
|---|---|---|---|
| **V-A** — Vrais visuels récents copiés localement | Affiches/couvertures actuelles dans le jeu figé | FAIBLE en démo strictement privée, mais actes de reproduction sans autorisation, et **ne respecte pas la contrainte « libres de droit » posée par Kévin** → écartée | Immédiatement en cas de communication au public (capture, post, présentation ouverte) |
| **V-B** — Visuels réellement libres | Domaine public (éditions anciennes via OpenLibrary, affiches DP) + licences permissives vérifiées (Wikimedia Commons CC) | TRÈS FAIBLE, licence à vérifier visuel par visuel | Si le jeu de démo exige des œuvres récentes (couverture DP inégale) ; en prod : re-vérification systématique |
| **V-C** — Jaquettes maison à la DA Personae | Visuels typographiques générés (titre + palette nuit/cuivre), zéro reproduction d'œuvre tierce | **NUL** — et esthétiquement contrôlé | Jamais insuffisante juridiquement ; insuffisante commercialement le jour où le produit public exigera les vraies affiches → ce jour-là : accords ou API licenciée |
**Ma recommandation : V-C par défaut + V-B en renfort quand un visuel libre existe et sert le réalisme.** Cohérente avec la contrainte de Kévin, robuste à un changement de public de la démo. Le sujet « vraies affiches » est reporté nominativement au GATE PRODUCTION (avec la consultation juridique).

- **RG-27** [nouveau, v1.1] — Aucun texte rédigé tiers (synopsis, bio) n'est copié dans Personae : réécriture maison ou factuel brut, dès la démo. Aucune photo réelle de personne en démo. *[Révisé 18/12/2026, décision Kévin, lot U : un compte peut importer sa propre photo d'avatar ; le jeu de démo n'en contient toujours aucune. Conditions avant ouverture au §6bis.]* *[Révisé 28/12/2026, décision Kévin, lot F1 : le résumé d'une œuvre importée peut être un extrait de Wikipédia (CC BY-SA 4.0), avec article, licence et modifications cités sous le texte. La réécriture maison reste la règle pour toute autre source et pour les biographies.]*

Sources : [Légifrance — CPI art. L341-1 s.](https://www.legifrance.gouv.fr/codes/section_lc/LEGITEXT000006069414/LEGISCTA000006146357/) · [APP — droit sui generis](https://www.app.asso.fr/centre-information/base-de-connaissances/code-bases-de-donnees/la-protection-du-contenu-par-le-droit-sui-generis/description-des-droits-sui-generis) · [Occitanie Livre & Lecture — reproduire une couverture](https://www.occitanielivre.fr/lassistance-juridique/fiches-juridiques/puis-je-reproduire-la-couverture-dun-livre-dans-un-journal) · [Enssib — publier une affiche de film](https://www.enssib.fr/services-et-ressources/questions-reponses/publier-une-affiche-de-film-sur-mes-reseaux-sociaux) · [economie.gouv.fr — droit à l'image](https://www.economie.gouv.fr/apie/propriete-intellectuelle-publications/droit-image-des-personnes-et-des-biens)

### DSA — contenu généré par les utilisateurs [PROUVÉ 19/08 — recherche P-INTEL]
Le DSA s'applique aux plateformes **fournissant un service dans l'UE** ; l'exemption micro-entreprise (< 50 salariés, < 10 M€) est **ciblée** (rapports de transparence, art. 15(2)/19/29) et **ne couvre PAS les obligations de base** : point de signalement, retrait des contenus illicites notifiés, motivation des décisions de modération (art. 9-14, 16-18).
Sources : [La Robe Numérique — DSA obligations](https://www.larobenumerique.com/articles/dsa-quelles-nouvelles-obligations-pour-le-plateformes) · [donneespersonnelles.fr — DSA 2026](https://www.donneespersonnelles.fr/dsa-obligations-plateformes) · [economie.gouv.fr — DSA](https://www.economie.gouv.fr/legislation-services-numeriques-dsa-adoption-definitive-texte)

Conséquences CDC :
- **V1 locale non exposée : le DSA ne s'applique pas** (pas de service fourni au public). Mais F-15 (signalement + traitement admin) pose la fondation minimale exigée le jour de l'exposition.
- **Le chat public par œuvre et les groupes de débat sont coupés de la V1 aussi pour cette raison** : chaque espace de discussion exposé = obligation de modération réelle, en charge humaine récurrente, pas seulement en code. Chiffrage en `01-perimetre-V1.md` §Backlog.

---

## 9. Critères d'acceptation V1 — testables

> Chaque critère est vérifiable par une action ou commande précise sur l'instance locale. La matrice complète de vérification (par route, doctrine LL-008) sera déroulée par la QA au build.
>
> **Applicabilité DÉMO [v1.1 — 19/08]** — en cohérence avec §6bis :
> - **Exigés en démo** : CA-01→CA-05, CA-08→CA-12, CA-16, CA-17, CA-18 (sur le parcours de démo), CA-19.
> - **Adaptés si jeu de données figé (Q-12)** : CA-06 → « le seed produit un catalogue intègre avec `ExternalRef` complets » · CA-07 → « le scénario de démo se déroule intégralement hors ligne » · CA-20 → « reset/reseed en une commande, prouvé deux fois de suite ».
> - **Reportés au GATE PRODUCTION** : CA-13, CA-14 (⚠️ redeviennent dus immédiatement si un compte réel est créé), CA-15.
> - **Critères propres à la démo** (CA-D1→CA-D4) : définis dans `06-perimetre-DEMO.md` §5 — dont la cohérence inter-écrans des chiffres affichés (anti-leçon des maquettes).

| # | Critère | Vérification |
|---|---|---|
| CA-01 | La stack démarre sur Docker Desktop et tous les conteneurs sont `healthy` | `docker ps` + healthchecks |
| CA-02 | Toutes les pages répondent en loopback avec **contenu réel** (code 200 ET corps non vide ET marqueur attendu — doctrine P-HTTP/LL-017) | curl + contrôle taille/marqueur, par route |
| CA-03 | Aucun port n'est joignable depuis une autre machine du LAN | scan depuis un second poste ou vérif binding |
| CA-04 | Inscription, connexion, déconnexion fonctionnent ; un JWT expiré est rejeté | scénario QA + test auto |
| CA-05 | Recherche « [titre connu] » → la fiche Œuvre s'affiche avec résumé, genres, crédits, image | scénario QA |
| CA-06 | Une œuvre jamais consultée est importée à la demande depuis la source tierce et porte son `ExternalRef` | scénario QA + inspection DB |
| CA-07 | Source tierce coupée (réseau off) → l'app reste utilisable sur le catalogue local, message dégradé propre, zéro stacktrace utilisateur | test en coupant le réseau |
| CA-08 | Fiche Personne : historique de création listant des œuvres des 2 domaines V1 | scénario QA |
| CA-09 | Poser une note + avis ; le modifier ; le supprimer ; la moyenne de l'œuvre se recalcule à chaque fois | scénario QA + test auto |
| CA-10 | Un compte B voit l'avis du compte A ; B suit A ; l'avis de A apparaît sur l'Accueil de B ; B se désabonne, il disparaît | scénario QA multi-comptes |
| CA-11 | Collection : ajouter/retirer une œuvre, changer son statut, filtrer par domaine et statut | scénario QA |
| CA-12 | Reco : une fiche Œuvre affiche des similaires cohérents (au moins un genre ou crédit partagé, ou « similar » source) | scénario QA |
| CA-13 | Export RGPD : le JSON téléchargé contient profil + avis + collection + follows du compte, et rien d'un autre compte | test auto |
| CA-14 | **Effacement RGPD : suppression du compte → plus aucune ligne portant l'id utilisateur en base (hors journal anonymisé), moyennes recalculées** | **test automatisé obligatoire** |
| CA-15 | Signalement : signaler un avis → il apparaît dans la file admin → retrait → l'avis est masqué avec motif visible par l'auteur | scénario QA |
| CA-16 | Attribution TMDB présente (mention + logo conforme) sur l'écran À propos et les fiches concernées | contrôle visuel + grep |
| CA-17 | Aucune requête sortante vers un CDN tiers (fonts, analytics) au chargement des pages | inspection réseau |
| CA-18 | Contrastes AA sur les écrans clés, navigation clavier complète du parcours principal | audit hum-accessibilite |
| CA-19 | `alembic downgrade` d'un cran fonctionne sans perte sur les données de seed | test auto |
| CA-20 | Sauvegarde DB puis **restauration effective** sur instance vierge : les données reviennent | procédure runbook exécutée une fois |

---

## 10. Hors périmètre V1

La liste exhaustive de ce qui est coupé, avec justification et conditions de réouverture, est dans **`01-perimetre-V1.md`**. Résumé : débats publics/privés [confirmé hors périmètre par Kévin le 19/08], messages privés, amis/amis proches/notifications, épingles 48 h, quiz hebdomadaire, badges, traduction, recherche sémantique, moteur de reco autonome, **musique, podcasts, vidéos, documentaires** [décision Kévin 19/08], jeux vidéo, toute exposition réseau, toute monétisation.

---

*Général — armée NSG. Ce CDC est une proposition : Kévin tranche les questions de `04-questions-arbitrage-kevin.md` avant tout gel définitif.*
