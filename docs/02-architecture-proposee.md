# 02 — Architecture proposée (ADR) — Personae V1

> **Statut : ADR v1.1 — VALIDÉE ET GELÉE le 30/08/2026** (GO de Kévin, D-7). Les décisions D-01→D-21 sont
> actées, à l'exception de **D-15 et D-19 qui sont RÉVISÉES 30/08** (voir les deux encadrés de révision
> dans le corps du document, §4). Motif : la décision **D-9 de Kévin (jeu de données figé, démo 100 %
> hors ligne)** rend ces deux décisions inapplicables. Cette ADR avait été écrite le 19/08 à 14 h 40,
> **vingt minutes avant** les décisions « démo » de Kévin, et n'avait jamais été repassée dessus.
> Détail et justification : `07-plan-execution-demo.md` §2.1 · porte de vérification **V-1**.
>
> *Statut d'origine (19/08/2026) : PROPOSITION — non validée.* Le code, lui, reste à écrire.
> **Date :** 19/08/2026 · **Auteur :** Architecte Logiciel, Division Dev (armée NSG)
> **Mission :** DEV-ARCHI-PERSONAE-01, émise par le Chef Division Dev sur ordre du Général.
> **Périmètre couvert :** stack, modèle de données, contrats d'interface, stratégie d'import/sync,
> états dégradés, migrations, topologie de services, portes laissées ouvertes pour le backlog.
> **Périmètre NON couvert :** direction artistique (souveraineté HUMAN), planning et charge
> (`03-plan-de-production.md`), découpe fonctionnelle V1/backlog (`01-perimetre-V1.md`).
>
> **P-VERITE — état réel du disque au 19/08/2026 :** zéro ligne de code applicatif sur ce projet.
> [PROUVÉ 19/08/2026 : `NSG/Personae/` contient `contexte/`, `logo/`, `page-html/` (9 maquettes HTML
> statiques) et `docs/` ; aucun `backend/`, aucun `frontend/`, aucun `docker-compose`, aucun dépôt git.]
> **Aucune techno décrite ici n'est en place, déployée, installée ou fonctionnelle.** Tout est au
> conditionnel de la validation de Kévin. Aucune date de livraison n'est promise.
>
> **Kévin tranche.** Les décisions numérotées D-XX sont des propositions argumentées, pas des choix
> actés. Les questions de la section de clôture ne peuvent être tranchées ni par l'Architecte, ni par
> le Chef Dev, ni par le Général.
>
> **Documents lus pour produire celui-ci :** `contexte/ex.txt` (brief manuscrit, source de vérité
> fonctionnelle) · `docs/00-CDC-Personae-v1.md` · `ARMEE/DIV-DEV/05-stack-valide.md` ·
> `06-patterns.md` · `07-retours-audit.md` · les maquettes en lecture seule (greps ciblés, sourcés
> dans le texte).
>
> ⚠️ **Écart constaté avec l'ordre de mission :** l'ordre annonçait `docs/` VIDE. Au moment de la
> lecture, `docs/00-CDC-Personae-v1.md` (25 319 o) y était déjà présent [PROUVÉ 19/08 : `ls -la docs`].
> Il a donc été lu et le présent document s'y aligne, avec 3 divergences explicitement signalées
> (échelle de notation, algorithme de hachage, cible des tests d'intégration).

---

## Synthèse d'ouverture

1. **Stack proposée** : FastAPI + SQLAlchemy 2.0 async + PostgreSQL 16 + Alembic + Pydantic v2 côté
   serveur ; Next.js 14 App Router + TS strict + Tailwind + TanStack Query côté client ; Docker
   Desktop, loopback strict. Aucune brique hors de la stack validée de l'armée, sauf 4 points listés
   en §1.9 et soumis au Chef Dev.
2. **Choix structurant n°1 — polymorphie** : une table `work` unique, colonnes communes typées +
   `attributes JSONB` validé par union discriminée Pydantic, avec les types d'œuvres en **table de
   référence** et non en enum PostgreSQL. Ajouter un 7e type = deux INSERT et un mapping, pas un ALTER.
3. **Choix structurant n°2 — frontière SOURCÉ / COMMUNAUTAIRE** (D-10). Traduction architecturale de
   la règle floue « l'API n'a pas le droit de contredire la communauté » : deux ensembles de tables
   disjoints, et une garantie **au niveau du SGBD** (rôle PostgreSQL dédié au sync, sans droit
   d'écriture sur les tables communautaires). Pas une règle de discipline : une permission.
4. **Choix structurant n°3 — le cache de métadonnées EST la base** (D-07). Pas de Redis, pas de
   Celery, pas d'Elasticsearch, pas de pgvector en V1. La recherche est en plein texte PostgreSQL
   + trigram. La conséquence : la base n'est pas jetable, donc `down -v` est interdit et Alembic est
   là dès le premier commit de schéma.
5. **Arbitrages attendus de Kévin** (détail en clôture) : le 2e type de contenu (Livres vs Musique —
   je recommande Livres, avec le critère qui inverserait la réponse), les images TMDB (hotlink vs
   copie locale — je recommande hotlink en V1), la portée de la purge Art. 17 sur les avis publics
   (je recommande la suppression dure), et la question commerciale TMDB qui casse au passage SaaS.
6. **Le risque technique dominant n'est pas la stack, c'est le périmètre.** Le modèle proposé est
   conçu pour rendre l'extension *possible* sans la construire ; §8 dit brutalement ce qu'il ne faut
   surtout pas pré-construire.

---

## 0. RULING DU CHEF DE DIVISION DEV — 19/08/2026

> Bloc ajouté par le Chef Division Dev après relecture du livrable de l'Architecte. Il tranche ce qui
> relève de mon autorité (patterns internes, dépendances, conditions de recevabilité) et **laisse
> intact** ce qui relève de Kévin (Q-01 à Q-09). **Il ne déclenche aucune production.**

### 0.1 Verdict sur le document

**RECEVABLE comme proposition.** Les 8 sections exigées sont présentes et argumentées, les états
dégradés sont écrits (LL-006 satisfaite), les failles déjà payées ailleurs sont adressées nommément
(fail-fast du secret sans exception `dev`, `hide_parameters`, Swagger découplé d'`ENVIRONMENT`,
binding loopback explicite, P-HTTP sur les preuves, P8 CSP-nonce, P9 form POST). Aucune techno n'est
décrite comme en place. **Aucune ligne de code n'est autorisée à ce stade.**

### 0.2 Écarts aux patterns armée — tranchés

| Écart | Verdict | Conditions imposées |
|---|---|---|
| **D-12 — cookie `httpOnly` au lieu du Bearer du pattern P2** | **VALIDÉ** | L'argument est structurel, pas esthétique : Personae affiche du texte libre écrit par d'autres comptes, SoloGrind non. Conditions : (1) le CSRF ne repose **pas** sur le seul en-tête `X-Personae-Client` — contrôle serveur de `Origin`/`Referer` sur toute mutation, en défense en profondeur ; (2) Zustand ne stocke **jamais** le jeton, seulement le profil ; (3) la déconnexion supprime le cookie **et** la validité résiduelle de 30 min (D-14) est écrite comme acceptée, pas passée sous silence. **P2 n'est pas abrogé** : l'amendement est borné à Personae. |
| **D-21 — tests d'intégration sur PostgreSQL jetable au lieu du SQLite in-memory du pattern P4** | **VALIDÉ** | La liste de ce que SQLite ne couvre pas est disqualifiante (JSONB, `tsvector`, `pg_trgm`, `NULLS NOT DISTINCT`, `GRANT`, et surtout `ON DELETE CASCADE` inactif → une purge Art. 17 verte à tort). Conditions : (1) les tests **unitaires purs restent exécutables sans Docker** et portent le volume ; (2) la suite PostgreSQL tourne en CI, pas seulement à la main — un test qui ne tourne qu'à la main n'est pas un test ; (3) les deux tests non négociables (purge Art. 17 **avec contrôle négatif**, permission du rôle de sync) sont écrits **avant** la fonctionnalité correspondante. **P4 reste le défaut armée** pour les projets sans dépendance PostgreSQL forte. |

### 0.3 Dépendances hors stack validée — tranchées

| # | Dépendance | Verdict Chef Dev |
|---|---|---|
| 1 | `httpx` 0.27.2 en runtime | **VALIDÉ.** Ce n'est pas une nouvelle dépendance : version déjà éprouvée par la division, simple reclassement test → runtime. `requests` casserait la boucle asyncio, `aiohttp` serait un acquis à zéro. |
| 2 | Extension `pg_trgm` | **VALIDÉ SOUS CONDITION.** Fournie avec `postgres:16-alpine`, activée par migration réversible. ⚠️ `CREATE EXTENSION` exige un rôle privilégié : elle ne peut pas s'exécuter sous le rôle applicatif restreint de D-10. Ordre imposé — extension créée au bootstrap par le rôle propriétaire, **puis** migrations applicatives. Sinon `alembic upgrade head` échoue au premier démarrage et E-07 transforme l'oubli en refus de démarrage. |
| 3 | Caddy (`caddy:2-alpine`) | **VALIDÉ.** Déjà en service sur le Site Web NSG : patrimoine de la division, pas une nouveauté. Le piège du `Host:`/corps vide est déjà traité en D-13 — il reste opposable à toute preuve de conformité. |
| 4 | `openapi-typescript` | **VALIDÉ SOUS CONDITION.** devDependency stricte, types générés **committés**, jamais de dépendance de build à l'exécution ni d'appel réseau au build. Un contrat unique vaut mieux que deux vérités divergentes. |

**P-VERITE — aucune de ces quatre entrées n'est ajoutée à `ARMEE\DIV-DEV\05-stack-valide.md` aujourd'hui.**
Ce fichier ne liste que des versions **effectivement installées et éprouvées**. Elles y entreront après
un build vert, jamais sur la foi d'une proposition.

### 0.4 Exigences supplémentaires du Chef Dev

1. **`uvicorn --workers 1` en V1, écrit noir sur blanc.** Le rate-limit E-11 en mémoire de processus
   n'est correct **que** mono-worker. Dès 2 workers, c'est un faux contrôle : le seuil est multiplié
   par le nombre de processus sans que rien ne le signale. C'est exactement la condition d'entrée de
   Redis posée en D-08 — elle doit être atteinte consciemment, pas franchie par accident.
2. **Le conteneur `migrate` est un livrable, pas un détail de compose.** C'est lui qui rend D-03
   opérationnel sans migrer dans le lifespan ; son code de sortie fait échouer la chaîne. Titulaire
   désigné le moment venu : `dev-devops`.
3. **Défaut cosmétique relevé, non bloquant** : `FOLLOW` et `WORK_RELATION` sont auto-référentielles ;
   le diagramme Mermaid n'en trace qu'un côté. Les colonnes (`follower_id`/`followee_id`,
   `from_work_id`/`to_work_id`) et les contraintes §2.4 lèvent l'ambiguïté. Correction repoussée à la
   révision post-arbitrage — inutile de retoucher un document qui va bouger.

### 0.5 Ce que ce ruling ne tranche pas

Q-01 à Q-09 restent **entièrement** à Kévin. Q-09 (gel de périmètre DS-009) sort de la Division Dev :
c'est un arbitrage de commandement. Tant qu'il n'est pas rendu, la Division Dev **ne produit aucune
ligne de code sur Personae** — et je souscris à la remarque de l'Architecte : la pire option n'est
aucune des trois, c'est de commencer sans choisir.

*— Colonel Léo, Chef Division Dev.*

---

## 1. Stack proposée et justification

### 1.0 Principe directeur

Aucune techno n'est choisie parce qu'elle est nouvelle. Le point de départ est
`ARMEE/DIV-DEV/05-stack-valide.md` — des versions déjà éprouvées, avec leurs pièges déjà payés. Chaque
écart est nommé, justifié, et signalé comme **nouvelle dépendance à valider par le Chef Dev**.

### D-01 — Socle backend : FastAPI + SQLAlchemy 2.0 async + Pydantic v2

**Contexte.** Le produit est une API de lecture dominante (fiches, listes filtrées, recherche) avec
des appels sortants vers des API tierces potentiellement lents (TMDB/OpenLibrary : 200–900 ms).

**Décision proposée.** Reprendre à l'identique le socle validé :

| Paquet | Version | Rôle |
|---|---|---|
| python | **3.12** | ⚠️ 3.14 casse `pip install` (pas de wheel `cp314` pour `pydantic-core`) — piège déjà payé |
| fastapi | 0.115.0 | framework HTTP |
| uvicorn[standard] | 0.30.6 | serveur ASGI |
| sqlalchemy[asyncio] | 2.0.35 | ORM async |
| asyncpg | 0.29.0 | driver PostgreSQL async |
| alembic | 1.13.2 | migrations |
| pydantic / pydantic-settings | 2.9.2 / 2.5.2 | schémas + config |
| bcrypt | 4.2.0 | hachage **en usage direct** |
| pyjwt | 2.9.0 | JWT HS256 |
| email-validator | 2.2.0 | ⚠️ rejette les TLD réservés → impacte les fixtures (§6.4) |
| pytest / pytest-asyncio | 8.3.3 / 0.24.0 | tests |
| httpx | 0.27.2 | **client HTTP runtime** (écart, voir §1.9) |

**Alternatives écartées.**
- *Django + DRF* : ORM sync, admin gratuit séduisant pour la file de modération, mais le point dur du
  projet est l'I/O sortante concurrente vers des API tierces — un ORM sync impose du threadpool là où
  `asyncio` est natif. Et l'armée n'a aucune version Django éprouvée : on paierait la découverte.
- *Node/NestJS côté serveur* : unifierait le langage avec le front, mais aucune ligne de doctrine
  armée ne le couvre, et les patterns P2/P3/P4 seraient à réécrire.
- *passlib* : **BANNI** (incompatible bcrypt ≥ 4.1, déjà payé sur SoloGrind, ADR corrigé a posteriori).
  Ne doit apparaître nulle part, pas même en commentaire.

**Conséquences.** Toute I/O de la requête est `await`-able ; interdiction d'appel HTTP bloquant
(`requests`) dans un handler. Le hachage bcrypt est CPU-bound → il doit passer par un exécuteur
threadpool sous peine de bloquer la boucle (`await run_in_threadpool(...)`) — piège classique non
mentionné dans P2, je le sors ici.

> **Divergence avec le CDC.** `00-CDC-Personae-v1.md` RG-01/SEC-01 écrit « argon2/bcrypt ». Je propose
> **bcrypt 4.2 natif** sans alternative : c'est la seule brique de hachage éprouvée par l'armée, et
> introduire `argon2-cffi` ajouterait une dépendance non validée pour un gain nul à cette échelle.
> Rappel du piège : bcrypt tronque à 72 octets → la validation applicative doit refuser (ou tronquer
> explicitement) au-delà, sinon deux mots de passe distincts deviennent équivalents.

### D-02 — PostgreSQL 16, pas SQLite, même pour une V1 locale

**Contexte.** V1 mono-poste, un utilisateur réel. La tentation SQLite est légitime : un fichier, zéro
conteneur, démarrage instantané.

**Décision proposée.** **PostgreSQL 16-alpine**, dès la V1.

**Pourquoi, concrètement** (ce ne sont pas des arguments de principe, ce sont les fonctionnalités dont
le modèle de la §2 dépend) :

| Besoin du modèle | PostgreSQL 16 | SQLite |
|---|---|---|
| Attributs polymorphes indexables (D-05) | `JSONB` + index GIN + opérateurs de conteneur | `JSON1` = texte, pas d'index typé, pas de `@>` |
| Recherche titre/personne (D-09) | `tsvector` généré + GIN, `pg_trgm` pour la faute de frappe | FTS5 = table virtuelle séparée, syntaxe et synchronisation manuelles |
| Contraintes d'unicité fonctionnelles | index unique sur expression (`lower(email)`), `UNIQUE NULLS NOT DISTINCT` | index sur expression OK, sémantique NULL différente |
| Migrations réversibles (D-03) | `ALTER TABLE` complet, `DROP COLUMN`, contraintes nommées | `ALTER` très limité → Alembic bascule en *batch mode* (recréation de table + copie) : un `downgrade` devient une réécriture de table, exactement ce qu'on ne veut pas |
| Intégrité en cascade pour la purge Art. 17 | `ON DELETE CASCADE` + `DEFERRABLE` | FK désactivées par défaut (`PRAGMA foreign_keys`) — un oubli et la purge laisse des orphelins |
| Concurrence écriture | MVCC | verrou global à l'écriture |

**Alternatives écartées.** *SQLite* : gagne 300 Mo de RAM et un conteneur, et coûte une réécriture du
modèle au passage web/SaaS — c'est-à-dire au moment précis où on n'aura pas le temps. *MySQL/MariaDB* :
JSON moins bon, pas d'index partiel, aucun acquis armée. *MongoDB* : le modèle est relationnel
(crédits, genres, follows, cascades RGPD) ; le document ne sert que pour `attributes`, ce que JSONB
couvre déjà sans renoncer aux jointures.

**Conséquences.** Un conteneur `db` avec healthcheck et `depends_on: condition: service_healthy`
(P7). Un volume nommé qui **contient des données non reconstructibles gratuitement** (avis de Kévin +
cache de métadonnées payé en quota d'API). Donc : sauvegarde nommée (§6.5) et interdiction absolue de
`docker compose down -v` comme procédure de remédiation.

> **RISQUE — MOYEN.** Docker Desktop Windows + volume PostgreSQL : les I/O sont plus lentes qu'en
> natif, et un volume nommé Docker (pas un bind-mount sur `C:\`) est obligatoire — un bind-mount
> Windows sur `PGDATA` produit des erreurs de permissions et des corruptions connues. À écrire dans le
> runbook DevOps, pas à découvrir au premier `docker compose up`.

### D-03 — Alembic dès le premier commit de schéma, `create_all` interdit

**Contexte.** Sur le Site Web NSG, `Base.metadata.create_all` a produit une **dérive de schéma
silencieuse** : colonne ajoutée au modèle, absente en base sur volume conservé → `500 column does not
exist` en trafic. Verdict d'audit : BLOQUANTE. Le contournement documenté était `docker compose down -v`.

**Décision proposée.**
- `alembic` câblé **avant** la première table. La toute première migration crée le schéma initial —
  il n'existe aucun état du dépôt où une table est créée autrement que par une migration.
- `Base.metadata.create_all` **n'apparaît nulle part**, pas même dans les tests (§6.4).
- Chaque migration a un `downgrade()` **écrit et exécuté** en CI locale. `pass` est un échec de revue.
- Séquence de vérification imposée : `upgrade head` → `downgrade -1` → `upgrade head` rejouable sans
  perte ni erreur. C'est le critère de fin d'une migration, il est vérifiable en une commande.
- Au démarrage de l'API : **pas de migration automatique**. L'API vérifie que la révision en base
  correspond à `head` et **refuse de démarrer** sinon, avec un message clair renvoyant au runbook
  (fail-fast, cf. `check_schema_drift` du Site NSG mais en amont : on ne sert pas puis on 500).

**Alternatives écartées.** *`create_all` + garde-fou de dérive* : c'est le correctif d'urgence du Site
NSG, pas une stratégie — il détecte la dérive sans savoir la corriger, et la seule issue reste la
destruction du volume. Ici la base porte un cache coûteux à reconstruire et des avis d'utilisateur :
inacceptable. *Migration auto au boot* : rend le démarrage non déterministe et transforme un rollback
applicatif en corruption (l'ancienne image ne connaît pas le nouveau schéma).

**Conséquences.** Un `alembic upgrade head` explicite dans le runbook de démarrage/mise à jour, exécuté
par un service compose dédié ou à la main. Un peu plus de friction ; c'est le prix de la réversibilité.

**Rollback possible ?** Oui, c'est précisément l'objet de la décision : `downgrade` testé + sauvegarde
préalable nommée (§6.5).

### D-04 — Monorepo, un seul dépôt git

**Contexte.** Backend + frontend + infra + docs, un seul développeur (plus des agents), un seul cycle
de release, des contrats qui changent des deux côtés en même temps.

**Décision proposée.** Un dépôt unique :

```
Personae/
  backend/      app/, alembic/, tests/, pyproject ou requirements
  frontend/     src/app, src/components, src/lib
  infra/        compose, Caddyfile, runbooks
  docs/         CDC, ADR, DA, runbooks
  contexte/     matière source de Kévin — LECTURE SEULE, jamais modifiée par un agent
  logo/ page-html/   matière source — LECTURE SEULE
```

**Alternatives écartées.** *Deux dépôts* : impose une synchronisation de versions entre un contrat API
et son consommateur, pour zéro bénéfice à un seul développeur. On paierait la coordination sans jamais
encaisser l'indépendance de déploiement. *Sous-modules git* : complexité pure.

**Conséquences.** Le `.gitignore` doit être écrit **avant** le premier commit (`.env`, `node_modules`,
`__pycache__`, `.next`, dumps SQL, cache d'images éventuel). Un secret committé une fois reste dans
l'historique même après suppression — c'est irréversible sans réécriture d'historique.

> **Point à trancher hors ADR** : les 2,2 Mo + 2,1 Mo de PNG de `contexte/` et `logo/` sont déjà sur
> disque. Les committer alourdit le dépôt définitivement. Recommandation : les garder, ce sont les
> sources du produit, mais ne jamais y ajouter de dérivés binaires générés.

### D-05 — Polymorphie des œuvres : table unique + JSONB discriminé

> Décision détaillée, argumentée et tranchée en **§2.1**, parce qu'elle ne se comprend qu'avec le
> schéma sous les yeux. Résumé : **table `work` unique**, colonnes communes typées en dur, colonne
> `attributes JSONB` pour le spécifique, discriminée par `work_type_code`, validée par union
> discriminée Pydantic à l'entrée.

### D-06 — Énumérations : tables de référence, pas d'`ENUM` PostgreSQL

**Contexte.** Cinq ensembles de valeurs : type d'œuvre, rôle de crédit, statut de collection, source
externe, type de relation œuvre↔œuvre. Le brief prévoit 7 types de contenus à terme ; les maquettes en
affichent déjà 8 dans le filtre Explorer [PROUVÉ 19/08 — `page-html/Personae Explorer.html` :
`['Tous','Films','Séries','Musique','Livres','Podcasts','Docs','Vidéos']`].

**Décision proposée.**

| Ensemble | Représentation proposée | Pourquoi |
|---|---|---|
| `work_type` | **table de référence** (`code`, `label`, `sort_order`, `is_enabled`) | s'étend par INSERT, réversible par DELETE ; l'UI lit la table au lieu de coder la liste en dur |
| `credit_role` | **table de référence** (+ `applies_to_type` nullable) | « réalisateur » ne s'applique pas à un livre ; la table porte cette contrainte |
| `work_relation_type` | **table de référence** | suite, adaptation, contient, BO de… : ensemble ouvert par nature |
| `external_source` | **table de référence** | ajouter MusicBrainz plus tard = un INSERT |
| `collection_status` | **contrainte `CHECK`** sur 3 valeurs (`to_consume`, `consumed`, `dropped`) | ensemble court, stable, sémantiquement fermé ; une table de 3 lignes serait de la cérémonie |

**Alternative écartée — `ENUM` PostgreSQL natif.** C'est le piège central : `ALTER TYPE ... ADD VALUE`
est possible, **mais retirer une valeur d'un type énuméré ne l'est pas**. Une migration qui ajoute
`podcast` à un enum est donc **irréversible** : son `downgrade()` ne peut pas être écrit honnêtement,
il ne peut être qu'un `pass` — c'est-à-dire exactement ce que D-03 interdit. Contourner impose de
recréer le type et de réécrire toutes les colonnes qui l'utilisent : une migration destructive pour
ajouter un type de contenu. Inacceptable pour un produit dont la promesse est d'ajouter des types.

**Alternative écartée — `CHECK` sur les ensembles extensibles.** Réversible (contrainte nommée,
`DROP CONSTRAINT` propre) mais chaque ajout de type reste une migration de schéma, et l'UI ne peut pas
lire la liste depuis la base pour construire ses filtres. Retenu uniquement là où l'ensemble est fermé.

**Alternative écartée — colonne texte libre.** Aucune intégrité : une faute de frappe crée un type
fantôme silencieux.

**Conséquences.** Les codes (`film`, `serie`, `book`…) sont des `varchar` avec FK vers la table de
référence, pas des entiers : lisibles en base, lisibles dans les URL de filtre, stables. Le coût est
une jointure triviale (table de 10 lignes, systématiquement en cache PostgreSQL). Les tables de
référence sont peuplées **par migration de données**, avec un `downgrade` qui retire exactement les
lignes qu'elle a insérées.

### D-07 — Le cache de métadonnées vit dans PostgreSQL, nulle part ailleurs

**Contexte.** Les métadonnées TMDB/OpenLibrary sont coûteuses (quota, latence) et doivent survivre à un
redémarrage, être interrogeables par des filtres relationnels (genre + langue + type + tri) et être
jointes aux données communautaires (note moyenne d'une œuvre).

**Décision proposée.** **Les entités importées SONT le cache.** Une œuvre TMDB importée est une ligne
`work` normale, accompagnée d'une ligne `external_ref` qui porte la traçabilité (`source`,
`external_id`, `synced_at`, `stale_after`, `payload_hash`, `raw_payload`, `http_etag`). Il n'y a pas de
couche de cache séparée.

**Alternatives écartées.** *Redis* : un deuxième magasin de vérité, une deuxième politique
d'expiration, et surtout l'impossibilité de filtrer/joindre — on rechargerait quand même depuis
PostgreSQL pour l'Explorer. *Fichiers JSON sur disque* : pas d'index, pas de transaction, purge RGPD
plus difficile à prouver. *Cache HTTP applicatif en mémoire* : perdu à chaque redémarrage, inutile
pour un poste qui s'éteint tous les soirs.

**Conséquences.** Le volume PostgreSQL devient précieux (voir D-02). `raw_payload` est conservé
(JSONB) pour pouvoir **re-mapper sans re-consommer le quota** quand le mapping évolue : c'est le seul
argument qui justifie son poids, et il est fort. Une purge de `raw_payload` au-delà de N jours est
prévue comme migration de données optionnelle si le volume devient gênant.

### D-08 — Pas de Redis, pas de Celery, pas d'Elasticsearch, pas de pgvector en V1

**Décision proposée.** Aucune de ces briques n'entre en V1. Chacune a une **condition d'entrée
écrite**, pour que la question ne se rediscute pas à chaque envie :

| Brique | Ce qu'elle apporterait | Condition d'entrée (et pas avant) |
|---|---|---|
| **Redis** | rate-limit partagé, cache de session, file de jobs | le jour où l'API tourne en **plusieurs workers** ou est **exposée** (le GATE PRODUCTION exige un rate-limit partagé ; un compteur en mémoire de process ne tient pas à 2 workers) |
| **Celery / RQ / ARQ** | imports longs et planifiés hors requête | le jour où un import dépasse ~30 s ou doit être **planifié** sans intervention. En V1 : `BackgroundTasks` + sémaphore (§4.5), avec ses limites écrites |
| **Elasticsearch / OpenSearch** | recherche multi-champs, facettes, pertinence fine | le jour où le catalogue dépasse ~1 M d'œuvres **ou** que la recherche plein texte PostgreSQL mesurée dépasse la cible de latence. Coût : +1 Go de RAM, un index à synchroniser, une deuxième source de vérité |
| **pgvector / embeddings** | la « recherche par thème ou idée » du brief `ex.txt` | le jour où la recherche sémantique est un objectif produit **validé**, avec un budget de calcul d'embeddings décidé. C'est une extension PostgreSQL : elle s'ajoute par migration sans changer de moteur — la porte est ouverte à coût nul aujourd'hui |

**Conséquence honnête.** La recherche V1 ne comprend pas les idées : elle trouve des titres, des noms
et des genres. Le brief de Kévin demande explicitement « recherche avec mot, description, thèmes »
(`ex.txt` §Utilisateurs) — **la V1 ne le fait pas**, et le CDC l'a déjà coupé (F-08). C'est écrit ici
pour qu'aucune relecture ne croie que c'est livré.

### D-09 — Recherche : plein texte PostgreSQL + trigram, normalisation applicative

**Décision proposée.**
- Une colonne générée `search_vector tsvector` sur `work`, alimentée par `to_tsvector('french', ...)`
  avec pondération (`setweight` A = titre, B = titre original, C = synopsis), index **GIN**.
- Une colonne `title_norm` (minuscule, sans accents, sans ponctuation) **calculée par l'application**,
  index **GIN trigram** (`pg_trgm`) pour la tolérance aux fautes de frappe et la recherche par
  fragment (`ILIKE '%…%'` reste inutilisable sans trigram).
- Idem pour `person.full_name_norm`.

**Le piège technique, dit maintenant :** une colonne `GENERATED ALWAYS AS ... STORED` exige une
expression **IMMUTABLE**. `to_tsvector('french', col)` avec la configuration écrite en littéral est
immutable → OK. **`unaccent()` ne l'est PAS** (elle dépend d'un dictionnaire modifiable) : l'utiliser
dans une colonne générée impose de la re-déclarer `IMMUTABLE` à la main, ce qui est un mensonge au
planificateur et peut corrompre un index après mise à jour du dictionnaire. **D'où la normalisation
côté application** (`unicodedata.normalize('NFKD', …)`, stdlib, zéro dépendance) plutôt qu'un hack SQL.

**Alternatives écartées.** *`ILIKE` seul* : scan séquentiel, et aucune tolérance à l'accent ou à la
faute. *Recherche côté application* : impossible dès que le catalogue dépasse quelques milliers de
lignes. *Elasticsearch* : voir D-08.

**Nouvelle dépendance à signaler** : extension PostgreSQL `pg_trgm` (fournie avec l'image officielle
`postgres:16-alpine`, activée par `CREATE EXTENSION` dans une migration, `DROP EXTENSION` au
`downgrade`). Ce n'est pas un paquet Python, mais c'est un ajout au périmètre — voir §1.9.

### D-10 — Frontière SOURCÉ / COMMUNAUTAIRE, garantie par les permissions PostgreSQL

> **C'est la décision la plus importante du document.** Elle traduit en architecture la seule règle
> forte, mais confusément écrite, du brief de Kévin.

**Contexte — ce que dit réellement le brief.** `contexte/ex.txt` §API : « cette api n'aura pas le droit
de contredire la communauté ni de réécrire sont contenue. Chaque donnée est conserver dans la base de
donnée qui est elle même isolé, de plus l'api ne peut pas les modifier si elle sont inscrite, ou alors
dans certaine condition (a déterminer) » et « l'API est seulement un exécutant, il ne peut donc pas
agir sans consigne utilisateurs ».

**Ce que ce texte est — sans lui prêter d'intention.** Il mélange trois objets distincts : (a) l'API
interne de Personae, (b) les API tierces d'où viennent les métadonnées, (c) un moteur de recommandation
automatique. Il évoque aussi des « droits d'écriture au niveau 3 » et un « accord super admin » dont
le sens technique n'est pas déterminable depuis le texte. **Je ne comble pas ce vide.** Je retiens
l'invariant qui, lui, est clair et non ambigu : **ce que produit un utilisateur n'est jamais modifié ni
supprimé par un processus automatique.** Le reste est remonté en question d'arbitrage (Q-05).

**Décision proposée — deux domaines disjoints, aucune table mixte.**

| Camp | Tables | Qui écrit | Qui ne peut pas écrire |
|---|---|---|---|
| **SOURCÉ** (propriété de la source externe, écrasable par un sync) | `work`, `person`, `credit`, `genre`, `genre_mapping`, `work_genre`, `work_relation`, `work_subtype`, `external_ref`, `import_run` | le job de sync, + le super admin en saisie manuelle | l'utilisateur standard |
| **COMMUNAUTAIRE** (propriété des utilisateurs, JAMAIS touché par un sync) | `app_user`, `review`, `review_like`, `collection_entry`, `follow`, `report`, `user_consent`, `erasure_log` | l'utilisateur propriétaire (et l'admin pour la modération, tracée) | **le job de sync, en aucun cas** |
| **ÉDITORIAL** (propriété de l'exploitant) | `theme`, `work_theme`, `admin_action_log` | le super admin uniquement | le job de sync, l'utilisateur |

**La garantie technique — et c'est le cœur.** La discipline applicative ne suffit pas : un agent
pressé, un `session.merge()` malheureux, et un sync efface un avis. Je propose **deux rôles PostgreSQL
distincts** :

- `personae_app` — le rôle de l'API : `SELECT/INSERT/UPDATE/DELETE` sur tout le schéma.
- `personae_sync` — le rôle du job d'import : `SELECT` partout, mais `INSERT/UPDATE/DELETE`
  **uniquement sur les tables SOURCÉ**. Aucun droit d'écriture sur `review`, `review_like`,
  `collection_entry`, `follow`, `app_user`, `user_consent`.

Le job d'import ouvre sa propre session avec ce rôle. Si un jour une ligne de code tente d'écrire un
avis depuis un chemin de sync, **PostgreSQL refuse** — l'erreur est immédiate, visible, et arrive en
développement, pas en production.

**Alternatives écartées.** *Convention de code + revue* : ne survit pas au premier agent qui ne l'a pas
lue ; c'est exactement le mode de défaillance de l'armée documenté en doctrine v4. *Triggers `BEFORE
UPDATE` de blocage* : possible, mais un trigger doit distinguer l'appelant — on retombe sur les rôles,
en plus opaque. *Deux bases séparées* : casse les jointures (note moyenne = agrégat de `review` par
`work`) et interdit l'intégrité référentielle.

**Conséquences.**
- Le calcul de la **note moyenne** d'une œuvre n'est **pas** stocké sur `work` (table SOURCÉ) : ce
  serait une donnée communautaire dans le camp sourcé, donc écrasable par un sync. Elle est **dérivée**
  à la lecture (P1 — état dérivé), depuis `review`. Voir §2.4.
- Une correction manuelle d'un champ sourcé ne se fait **pas** en écrivant dans `work` (le prochain
  sync l'écraserait) mais dans `work_field_override`, appliquée à la lecture. Voir §4.6.
- Deux jeux d'identifiants dans la configuration, donc deux secrets. Coût réel, assumé.

> **RISQUE — FAIBLE mais réel.** Deux rôles = une migration Alembic qui manipule des `GRANT`. Les
> `GRANT` ne sont pas versionnés par le schéma : un `alembic downgrade` doit les révoquer explicitement,
> et une restauration de dump `pg_dump` sans `--no-owner` peut réattribuer les droits. À écrire dans le
> runbook de restauration (§6.5), sinon la garantie disparaît silencieusement au premier restore.

### D-11 — Frontend : Next.js 14 App Router, avec les 3 pièges déjà payés

**Décision proposée.** Stack validée à l'identique : `next ^14.2.35` (⚠️ jamais sous 14.2.35 : faille
corrigée), `react 18.3.1`, `typescript 5.5.3` en `strict`, `tailwindcss 3.4.6`,
`@tanstack/react-query 5.51.1`, `zustand 4.5.4`.

**Les trois pièges, non négociables** (ils ont coûté 4 failles BLOQUANTES sur le Site NSG) :

1. **CSP stricte à nonce par requête** (P8) : middleware en `src/middleware.ts`, nonce posé sur les
   en-têtes **requête ET réponse**, `script-src 'self' 'nonce-…' 'strict-dynamic'`,
   `style-src 'self' 'unsafe-inline'` **sans nonce**, CSP hors de `next.config.js`, et **le reverse
   proxy ne pose aucune CSP concurrente**.
2. **`export const dynamic = 'force-dynamic'` au layout racine** (V-04) : sans lui, le Full Route Cache
   fige un corps HTML avec un nonce périmé → `strict-dynamic` bloque → **hydratation morte** sur les
   routes cachées, invisible au `curl`. Preuve exigée : toutes les routes en `ƒ` au `next build`.
3. **`method="post"` sur tout formulaire portant des identifiants ou du contenu** (P9) : login,
   inscription, rédaction d'avis. Sans lui, un JS non exécuté fait retomber le formulaire en **GET** et
   envoie mot de passe ou texte d'avis **en query string**, journalisés par le proxy (V-05, V-06).

**Typographie — point technique, la DA reste souveraine.** Les 9 maquettes chargent **Playfair Display
+ Inter depuis le CDN Google Fonts** [PROUVÉ 19/08 — code des maquettes]. Deux problèmes cumulés :
(a) **RGPD** — chaque visiteur envoie son IP à Google sans base légale ni consentement (c'est
exactement le motif de condamnations connues en Europe) ; (b) **CSP** — il faudrait ouvrir
`font-src`/`style-src` vers `fonts.googleapis.com` et `fonts.gstatic.com`, ce qui affaiblit la
politique ; (c) accessoirement, l'app ne fonctionnerait plus hors ligne. **Recommandation technique :
`next/font/google` en self-hosting** (Next télécharge les fichiers au build et les sert depuis
l'origine — zéro requête vers Google au runtime), ou fichiers `.woff2` versionnés via
`next/font/local`. Aucun impact visuel. Le choix des familles appartient à HUMAN.

### D-12 — Transport du JWT : cookie `httpOnly`, écart assumé au pattern P2

**Contexte.** Personae affiche **du texte libre écrit par d'autres utilisateurs** (avis). C'est la
définition d'une surface XSS *stored*. Le pattern armée P2 (SoloGrind) utilise `HTTPBearer` avec le
token géré côté client — sur SoloGrind, aucun contenu d'autrui n'était affiché : le risque n'existait
pas. Ici, il existe.

**Décision proposée.** Même JWT HS256, mais transporté par un **cookie `httpOnly`, `SameSite=Strict`,
`Path=/api`**, posé par l'API à la connexion et supprimé à la déconnexion. `Secure` est activé dès
qu'un schéma HTTPS existe (donc pas en loopback HTTP, et c'est une ligne du GATE PRODUCTION).

**Pourquoi.** Un token en `localStorage` est lisible par n'importe quel script injecté :
une seule XSS stored dans un avis suffit à exfiltrer les sessions de tous ceux qui lisent la fiche. Un
cookie `httpOnly` n'est pas lisible en JavaScript ; la XSS reste grave, mais elle ne devient pas un vol
de compte silencieux et durable.

**Conséquence — le CSRF.** Un cookie envoyé automatiquement rouvre la porte CSRF. Mitigations
cumulées : `SameSite=Strict` (bloque l'envoi cross-site), **aucune mutation en GET** (toutes les
écritures en POST/PUT/PATCH/DELETE), et un en-tête applicatif `X-Personae-Client` exigé sur toute
mutation (un formulaire HTML cross-site ne peut pas poser d'en-tête custom ; une requête qui en pose
déclenche un préflight CORS, refusé). Front et API sont **servis sur la même origine** via le reverse
proxy (D-13), donc aucune configuration CORS permissive n'est nécessaire.

**Alternative écartée — Bearer + token en mémoire seulement (Zustand non persisté).** Sécurité
comparable au cookie contre l'exfiltration durable, mais **déconnexion à chaque rafraîchissement de
page** : inutilisable. *Bearer + `localStorage`* : rejeté pour la raison ci-dessus. *Refresh token
rotatif* : hors V1 (voir D-14).

> **À signaler au Chef Dev** : c'est un **écart au pattern P2**. Il est motivé par une différence
> réelle de surface d'attaque, pas par une préférence. Si le Chef Dev tranche pour P2 à l'identique, la
> conséquence est qu'un XSS stored devient un vol de session — cette conséquence doit alors être
> écrite et acceptée, pas ignorée.

### D-13 — Un reverse proxy en V1, pour supprimer CORS et unifier l'origine

**Décision proposée.** Un conteneur **Caddy** en frontal, **seul** service publié, sur
`127.0.0.1:8080`. Il route `/api/*` vers l'API et tout le reste vers Next. Front et API partagent donc
la même origine.

**Pourquoi.** (a) Le cookie `SameSite=Strict` de D-12 devient trivial et robuste ; (b) **zéro
configuration CORS** — donc zéro possibilité de la configurer trop largement, ce qui est un point
d'audit récurrent ; (c) un seul port exposé, donc une surface de binding minimale à vérifier ; (d) la
trajectoire annoncée (site web) exigera de toute façon un frontal TLS : autant que la topologie ne
change pas au moment le plus risqué.

**Alternatives écartées.** *`rewrites` Next vers le backend* : supprime un conteneur, mais fait
transiter toute l'API par le processus Node, masque les codes d'erreur d'origine et complique le
diagnostic. *Deux ports exposés (3000 + 8000) avec CORS* : configuration CORS obligatoire, cookie
cross-origin, et deux bindings à surveiller.

> **RISQUE — MOYEN, piège déjà payé.** Sur le Site NSG, un `curl` sur `127.0.0.1` **sans en-tête
> `Host:`** attendu renvoyait `200` avec un **corps vide** : un faux CONFORME. Conséquences imposées :
> (1) le Caddyfile V1 répond sur `127.0.0.1` et `localhost` sans exiger de `Host` exotique ;
> (2) **toute preuve HTTP contrôle code + taille du corps + marqueur de contenu** (P-HTTP / LL-017),
> jamais le code seul ; (3) Caddy **ne pose aucune CSP** (au plus HSTS le jour du TLS) — sinon double
> CSP = intersection = hydratation re-bloquée (P8).

### D-14 — Auth V1 : access token seul, 30 minutes, pas de refresh

**Décision proposée.** Un access token JWT HS256, `exp` 30 min, pas de refresh token, pas de
révocation, pas de liste noire. Reconnexion manuelle à l'expiration.

**Pourquoi.** Le refresh introduit rotation, stockage, détection de réutilisation et révocation :
quatre mécanismes à faire correctement pour un bénéfice nul sur une instance mono-utilisateur en
loopback. Le retour d'audit du Site NSG classe déjà « access token 30 min sans refresh » comme
acceptable en MVP.

**Conséquences, dites franchement.** (a) Un JWT volé reste valable jusqu'à 30 min, sans moyen de le
tuer ; (b) « se déconnecter » côté serveur ne fait que supprimer le cookie, le token reste
cryptographiquement valide ; (c) une expiration en pleine rédaction d'un avis long doit être traitée
comme un **état dégradé** avec conservation du brouillon (§5).

**Fail-fast du secret — sans l'exception qui a troué le Site NSG.** `JWT_SECRET` sans valeur par
défaut, jamais committé, **longueur minimale 32 octets contrôlée dans TOUS les environnements** — le
Site NSG n'activait ce contrôle qu'hors `ENVIRONMENT=dev`, en déployant précisément en `dev` : le
contrôle ne s'appliquait donc jamais. Ici : pas d'exception dev. Refus de démarrage si absent, trop
court, ou présent dans la liste noire des placeholders connus. Le secret ne doit apparaître dans aucun
message d'erreur.

### 1.9 Dépendances proposées HORS stack validée — à arbitrer par le Chef Dev

| # | Dépendance | Nature | Pourquoi elle est nécessaire | Si elle est refusée |
|---|---|---|---|---|
| 1 | **`httpx` 0.27.2 en runtime** | déjà dans la stack, mais **classée dépendance de TEST** | client HTTP async pour appeler TMDB/OpenLibrary ; `requests` est bloquant et casserait la boucle asyncio | `aiohttp` (nouvelle dépendance, aucun acquis armée) — strictement pire |
| 2 | **Extension PostgreSQL `pg_trgm`** | extension SGBD (fournie avec `postgres:16-alpine`), pas un paquet Python | recherche par fragment et tolérance à la faute de frappe sur titres/noms | recherche plein texte seule : le mot doit être écrit correctement et en entier. Dégradation produit acceptable mais visible |
| 3 | **Caddy** (image `caddy:2-alpine`) | conteneur d'infra | reverse proxy D-13 : origine unique, zéro CORS, un seul port | `rewrites` Next (D-13, alternative écartée) — supprime la dépendance, dégrade le diagnostic |
| 4 | **`openapi-typescript`** | devDependency front uniquement, jamais dans le bundle | génère les types TS depuis le schéma OpenAPI produit par FastAPI → **un seul contrat**, dérive front/back impossible | types TS écrits à la main, avec le risque de divergence silencieuse au premier changement de payload |

**Ce que je n'ai PAS proposé, volontairement** : `passlib` (banni), `argon2-cffi` (bcrypt suffit),
`python-slugify` (20 lignes avec `unicodedata` de la stdlib), `slowapi` (voir §5 rate-limit),
`orjson`, `structlog`, `celery`, `redis`, `sentry`, toute librairie de sanitisation HTML (inutile :
on ne rend jamais d'HTML utilisateur — D-16), toute librairie d'admin auto-générée.

---

## 2. Modèle de données

### 2.1 Le point dur : la polymorphie des œuvres (D-05, tranché)

Le produit promet 7 types de contenus. La V1 en implémente 2. Le mauvais choix ici est celui qui rend
l'ajout du 3e type douloureux — et le brief de Kévin annonce explicitement la trajectoire inverse.

**Les quatre options, avec leurs conséquences réelles.**

| | (a) Table unique + JSONB discriminé | (b) Class Table Inheritance (`work` + `work_film`, `work_book`…) | (c) Single Table Inheritance à colonnes nullables | (d) EAV (`work_attribute(work_id, key, value)`) |
|---|---|---|---|---|
| **Filtre Explorer** (type + genre + langue + tri, toutes catégories mélangées) | une seule table à balayer, index classiques sur les colonnes communes → **direct** | jointure `LEFT JOIN` sur *chaque* table fille, ou `UNION ALL` de N requêtes → coût croissant à chaque type | direct | agrégation par pivot à chaque requête → **inutilisable** |
| **Indexation du spécifique** | index GIN sur `attributes`, ou index B-tree sur expression (`(attributes->>'isbn')`) pour les champs réellement filtrés | index natifs, optimaux | index natifs mais sur colonnes majoritairement NULL (index partiels obligatoires) | index sur `(key, value)` : sélectivité médiocre |
| **Validation** | **au niveau applicatif**, union discriminée Pydantic sur `work_type_code` — la base ne valide rien du contenu JSONB (sauf `CHECK jsonb_typeof`) | la base valide (colonnes typées, `NOT NULL`) | la base ne peut pas valider (une colonne obligatoire pour un type doit rester nullable pour les autres) | aucune validation |
| **Ajout d'un 7e type** | **1 INSERT** dans `work_type` + 1 schéma Pydantic + 1 mapping d'import. **Zéro migration de schéma.** | 1 migration `CREATE TABLE` + 1 modèle + toutes les requêtes transversales à réécrire | 1 migration `ADD COLUMN` × N champs spécifiques ; la table grossit indéfiniment | 0 migration, mais tout le reste est déjà cassé |
| **Lisibilité en base** (`psql`) | moyenne (le JSONB se lit, mais ne se contraint pas) | excellente | mauvaise (30 colonnes, 80 % NULL) | nulle |
| **Contraintes d'intégrité** | sur les colonnes communes uniquement | complètes | partielles | aucune |

**Décision proposée : (a), table unique `work` + colonnes communes typées + `attributes JSONB`,
discriminée par `work_type_code`, validée par union discriminée Pydantic.**

Le facteur décisif n'est pas l'élégance : c'est que **les requêtes dominantes du produit sont
transversales**. L'Explorer mélange les types dans une même grille [PROUVÉ 19/08 — filtre
`['Tous','Films','Séries','Musique','Livres','Podcasts','Docs','Vidéos']`], la fiche Personne liste des
œuvres de tous domaines (c'est *la* promesse du produit), la reco de la Fiche Œuvre est cross-type
[PROUVÉ 19/08 — `type:'Film'|'Livre'|'Musique'|'Podcast'|'Documentaire'` dans le bloc « Si vous avez
aimé »], et la Collection compte par type. Avec (b), chacune de ces vues devient un `UNION ALL` à N
branches qu'il faut rouvrir à chaque nouveau type : le coût d'extension est payé N fois, dans N
requêtes différentes, et c'est exactement le scénario de refonte que le Général veut éviter.

**Ce que ce choix coûte, sans enrobage.** La base ne garantit plus que le champ `isbn` d'un livre
existe et est une chaîne : c'est Pydantic qui le garantit, à l'entrée. Si une écriture contourne
l'application (script d'import ad hoc, `psql` à la main), du JSONB invalide entre sans bruit.
**Contre-mesures imposées** : (1) aucune écriture hors application, le rôle `personae_sync` passe par
le même code de mapping ; (2) un `CHECK (jsonb_typeof(attributes) = 'object')` pour au moins refuser
les scalaires ; (3) un test d'intégrité qui relit tout le catalogue à travers les schémas Pydantic et
échoue si une ligne ne valide plus — exécutable en une commande après chaque changement de schéma.

**Règle de discipline, à tenir dans la durée.** Un champ passe de `attributes` à une **colonne réelle**
dès qu'il est **filtré, trié ou joint** par au moins une vue. `attributes` est réservé à
l'**affichage**. Sans cette règle, JSONB devient un dépotoir et le modèle dérive vers (d). La migration
JSONB → colonne est additive et réversible : `ADD COLUMN` + `UPDATE ... FROM attributes` + `downgrade`
qui réinjecte dans le JSONB. Elle est écrite d'avance, elle n'a rien d'exceptionnel.

**Contenance et hiérarchie — ce que `work_relation` résout.** Une série contient des saisons qui
contiennent des épisodes ; un album contient des pistes ; un podcast contient des épisodes ; un livre a
des éditions. Deux façons de le faire : une colonne `parent_work_id` (arbre simple) ou une table de
relations typées. **Je propose `work_relation`** (`from_work_id`, `to_work_id`, `relation_type_code`,
`position`) parce qu'elle porte **aussi** les relations non hiérarchiques dont le produit a besoin dès
la V1 : adaptation (livre → film), suite, bande originale, œuvre citée. Un `parent_work_id` obligerait
à ajouter une seconde structure pour ces cas. Le coût : une jointure pour remonter un parent, contre un
accès direct. Négligeable ici.

> **RISQUE — MOYEN.** `work_relation` est une table auto-référentielle sans garde-fou naturel : rien
> n'empêche un cycle (A contient B contient A). Contraintes imposées : `CHECK (from_work_id <>
> to_work_id)`, unicité `(from_work_id, to_work_id, relation_type_code)`, et **profondeur de parcours
> bornée en dur côté application** (2 niveaux en V1). Pas de `WITH RECURSIVE` sans limite.

### 2.2 Diagramme

> Convention : `app_user` et non `user` (mot réservé PostgreSQL, `USER` étant une fonction —
> `SELECT * FROM user` échoue). Toutes les clés primaires sont des `uuid` v4 générés par l'application
> : ils ne fuitent pas le volume de la base, ils ne sont pas devinables (utile contre l'énumération),
> et ils permettent de préparer une ligne avant insertion. Le coût (16 octets, index plus larges)
> est sans objet à cette échelle.

```mermaid
erDiagram
    APP_USER ||--o{ REVIEW : "ecrit"
    APP_USER ||--o{ REVIEW_LIKE : "aime"
    APP_USER ||--o{ COLLECTION_ENTRY : "collectionne"
    APP_USER ||--o{ FOLLOW : "suit"
    APP_USER ||--o{ USER_CONSENT : "consent"
    APP_USER ||--o{ REPORT : "signale"
    APP_USER ||--o{ WORK_FIELD_OVERRIDE : "corrige"

    WORK ||--o{ REVIEW : "recoit"
    WORK ||--o{ COLLECTION_ENTRY : "figure_dans"
    WORK ||--o{ CREDIT : "credite"
    WORK ||--o{ WORK_GENRE : "classee"
    WORK ||--o{ WORK_THEME : "mise_en_avant"
    WORK ||--o{ WORK_RELATION : "origine"
    WORK ||--o{ WORK_FIELD_OVERRIDE : "corrigee_par"
    WORK ||--o{ EXTERNAL_REF : "sourcee_par"
    WORK_TYPE ||--o{ WORK : "type"
    WORK_TYPE ||--o{ WORK_SUBTYPE : "declinee"
    WORK_SUBTYPE ||--o{ WORK : "sous_type"

    PERSON ||--o{ CREDIT : "participe"
    PERSON ||--o{ EXTERNAL_REF : "sourcee_par"
    CREDIT_ROLE ||--o{ CREDIT : "role"

    GENRE ||--o{ WORK_GENRE : "regroupe"
    GENRE ||--o{ GENRE_MAPPING : "alias"
    THEME ||--o{ WORK_THEME : "regroupe"
    WORK_RELATION_TYPE ||--o{ WORK_RELATION : "type"
    EXTERNAL_SOURCE ||--o{ EXTERNAL_REF : "fournit"
    EXTERNAL_SOURCE ||--o{ GENRE_MAPPING : "vocabulaire"
    EXTERNAL_SOURCE ||--o{ IMPORT_RUN : "cible"

    REVIEW ||--o{ REVIEW_LIKE : "recoit"
    REVIEW ||--o{ REPORT : "signalee"

    APP_USER {
        uuid id PK
        string email UK "unique sur lower(email)"
        string pseudo UK "unique sur lower(pseudo)"
        string password_hash "bcrypt, jamais expose"
        string display_name
        text bio "max 500 car, texte brut"
        string avatar_path "chemin local, jamais URL externe"
        bool is_active "false = desactive par admin"
        bool is_superadmin
        datetime created_at
        datetime updated_at
    }
    USER_CONSENT {
        uuid id PK
        uuid user_id FK
        string purpose "compte, cgu"
        string policy_version
        datetime granted_at
        datetime revoked_at "nullable"
    }
    ERASURE_LOG {
        uuid id PK
        string subject_hash "sha256 de l id, pas l id"
        int reviews_deleted
        int entries_deleted
        int follows_deleted
        datetime erased_at
    }
    WORK {
        uuid id PK
        string work_type_code FK
        string work_subtype_code FK "nullable"
        string title
        string title_norm "normalise app, index trigram"
        string original_title "nullable"
        date release_date "nullable, precision variable"
        string original_language "ISO 639-1, nullable"
        text synopsis "nullable"
        string poster_url "URL source, nullable"
        string poster_path "copie locale, nullable, D-19"
        int runtime_minutes "nullable"
        jsonb attributes "specifique au type, valide Pydantic"
        tsvector search_vector "colonne generee, index GIN"
        bool is_manual "saisie super admin"
        datetime created_at
        datetime updated_at
    }
    WORK_TYPE {
        string code PK "film, serie, book"
        string label
        int sort_order
        bool is_enabled "false = masque de l UI"
    }
    WORK_SUBTYPE {
        string code PK
        string work_type_code FK
        string label "live, studio, compilation"
        int sort_order
    }
    PERSON {
        uuid id PK
        string full_name
        string full_name_norm "index trigram"
        text bio "biographie legere"
        date birth_date "nullable"
        date death_date "nullable"
        string photo_url "nullable"
        string photo_path "nullable"
        jsonb attributes
        tsvector search_vector
        datetime created_at
        datetime updated_at
    }
    CREDIT {
        uuid id PK
        uuid work_id FK
        uuid person_id FK
        string credit_role_code FK
        string character_name "nullable, ex Sebastian"
        int display_order "ordre d affichage du casting"
    }
    CREDIT_ROLE {
        string code PK "realisateur, acteur, auteur"
        string label
        string applies_to_type "nullable = tous types"
        int sort_order
    }
    GENRE {
        uuid id PK
        string slug UK
        string label "Action, Jazz, Roman policier"
        int sort_order
    }
    WORK_GENRE {
        uuid work_id FK
        uuid genre_id FK
    }
    GENRE_MAPPING {
        uuid id PK
        string source_code FK
        string source_value "valeur brute de la source"
        uuid genre_id FK "nullable = ignore volontairement"
    }
    THEME {
        uuid id PK
        string slug UK
        string label "Dystopie, Jazz et Soul"
        text description
        bool is_published
        int sort_order
    }
    WORK_THEME {
        uuid work_id FK
        uuid theme_id FK
        int position
    }
    WORK_RELATION {
        uuid id PK
        uuid from_work_id FK
        uuid to_work_id FK
        string relation_type_code FK
        int position "nullable, ordre piste ou episode"
    }
    WORK_RELATION_TYPE {
        string code PK "suite_de, adapte_de, contient"
        string label
        string inverse_code "nullable"
    }
    REVIEW {
        uuid id PK
        uuid user_id FK
        uuid work_id FK
        decimal rating "0.0 a 10.0, un decimale"
        text body "nullable, texte brut, max 5000"
        string status "publie ou retire"
        string removal_reason "nullable, visible par l auteur"
        datetime created_at
        datetime updated_at
    }
    REVIEW_LIKE {
        uuid review_id FK
        uuid user_id FK
        datetime created_at
    }
    COLLECTION_ENTRY {
        uuid id PK
        uuid user_id FK
        uuid work_id FK
        string status "to_consume, consumed, dropped"
        bool is_favorite "dimension distincte"
        bool is_highlight "coup de coeur, dimension distincte"
        datetime added_at
        datetime consumed_at "nullable"
    }
    FOLLOW {
        uuid follower_id FK
        uuid followee_id FK
        datetime created_at
    }
    EXTERNAL_REF {
        uuid id PK
        string source_code FK
        uuid work_id FK "nullable, exclusif"
        uuid person_id FK "nullable, exclusif"
        string external_id "id chez la source"
        datetime synced_at
        datetime stale_after "TTL, D-17"
        string payload_hash "sha256, detecte non changement"
        string http_etag "nullable"
        jsonb raw_payload "permet le re-mapping hors ligne"
        string last_error_code "nullable"
    }
    EXTERNAL_SOURCE {
        string code PK "tmdb, openlibrary, musicbrainz, manuel"
        string label
        string attribution_text "mention exigee par la licence"
        bool is_enabled
    }
    WORK_FIELD_OVERRIDE {
        uuid id PK
        uuid work_id FK
        string field_path "title ou attributes.isbn"
        jsonb value
        uuid set_by_user_id FK
        text reason
        datetime created_at
    }
    IMPORT_RUN {
        uuid id PK
        string source_code FK
        string kind "lazy, admin_refresh, bootstrap"
        string status "running, ok, partial, failed"
        int items_ok
        int items_failed
        string error_code "nullable, jamais de trace technique"
        datetime started_at
        datetime finished_at "nullable"
    }
    REPORT {
        uuid id PK
        uuid review_id FK
        uuid reporter_id FK
        string reason_code
        text comment "nullable"
        string status "ouvert, retire, rejete"
        datetime created_at
        datetime resolved_at "nullable"
    }
    ADMIN_ACTION_LOG {
        uuid id PK
        uuid actor_id FK
        string action_code
        string target_type
        uuid target_id
        text motive
        datetime created_at
    }
```

### 2.3 Ce que le diagramme ne dit pas — décisions de modélisation

**D-05a — La sous-catégorie légère du « Nota » de Kévin.** `ex.txt` : « Prévoir potentiellement des
sous catégories sans alourdir l'arborescence ? Proposer par exemple sur la page des albums, un trie par
album live, extrait de concert etc… sans en faire une catégorie a part entière ». Traduction :
`work_subtype`, rattachée à un `work_type`, **nullable sur `work`**, exposée uniquement comme **facette
de filtre** — jamais comme un niveau de navigation, jamais dans le sélecteur de type. Un album live
reste une œuvre de type `musique`, sous-type `live`. Alternative écartée : en faire un genre (pollue un
vocabulaire déjà multi-domaines) ; en faire un type (c'est exactement ce que Kévin refuse).

**D-05b — La note moyenne n'est pas stockée sur `work`.** Elle est **dérivée** (P1), calculée par
agrégat sur `review` avec `status='publie'` et auteur actif (RG-12 du CDC). Deux raisons : (1) `work`
est dans le camp SOURCÉ (D-10), y écrire une donnée communautaire viole la frontière ; (2) un compteur
dénormalisé se désynchronise, et sa remise à zéro lors d'une purge Art. 17 devient une opération de
plus qui peut échouer silencieusement. Coût : un `GROUP BY` par liste affichée — négligeable en V1, et
si la mesure l'exige un jour, une **vue matérialisée** rafraîchie périodiquement est la première marche
(elle reste dérivée, donc reconstructible), pas une colonne.

**D-05c — Le compteur de likes d'un avis n'est pas stocké non plus.** Les maquettes affichent un
compteur [PROUVÉ 19/08 — `likes:19|28|33|47` dans `Personae Fiche Oeuvre.html`]. La source de vérité est
`review_like` ; le compteur est un `COUNT(*)` joint, indexé sur `review_like(review_id)`. Motif : une
colonne `like_count` mise à jour en lecture-modification-écriture applicative reproduit **exactement**
la faille *lost-update* MAJEURE payée sur SoloGrind. Si le compteur devient coûteux (> ~100 k likes,
donc jamais en V1), la dénormalisation se fera par `UPDATE ... SET like_count = like_count + 1`
**atomique en SQL**, jamais en Python.

**D-05d — L'échelle de notation : 0,0 à 10,0 avec une décimale.** Les maquettes stockent
`note: 7.8 / 8.2 / 8.4 / 8.5 / 9.0 / 9.1 / 9.5` et dérivent l'affichage étoiles par
`Math.round(note/2)` [PROUVÉ 19/08 — `Personae Fiche Oeuvre.html`]. Donc : colonne `NUMERIC(3,1)`,
`CHECK (rating >= 0 AND rating <= 10)`, **les étoiles sont un affichage dérivé, jamais un stockage**
(P1). ⚠️ **Divergence avec le CDC** : `00-CDC-Personae-v1.md` RG-10 marque l'échelle `[INCONNU]` avec
pour hypothèse « 0,5–5 étoiles au pas de 0,5 ». Les maquettes tranchent différemment. Deux échelles
incompatibles ne peuvent pas coexister : si Kévin retient 5 étoiles, la saisie perd de la granularité
mais rien ne casse ; si les maquettes font foi, RG-10 doit être corrigé. **Question d'arbitrage Q-06.**
Techniquement, `NUMERIC(3,1)` sur 0–10 accueille les deux (5 étoiles = pas de 1,0 sur 0–10) : c'est le
choix qui ne ferme aucune porte.

**D-05e — `genre_mapping`, la table que personne ne voit venir.** TMDB expose une liste de genres
fermée et versionnée (~19 pour les films). OpenLibrary expose des **`subjects` en texte libre**, par
milliers, non contrôlés. MusicBrainz expose des **tags** communautaires (folksonomie). Sans table de
correspondance, le filtre Explorer — qui affiche une **liste plate et courte** de genres multi-domaines
[PROUVÉ 19/08 : Action, Drame, Jazz, Rock, Roman policier, Poésie, Essai…] — se remplirait de milliers
d'entrées incohérentes en une journée d'import. `genre_mapping(source_code, source_value, genre_id)`
traduit le vocabulaire de chaque source vers **un vocabulaire interne maîtrisé**, et `genre_id NULL`
signifie « ignoré volontairement ». C'est du travail éditorial, il doit être budgété.

> **RISQUE — ÉLEVÉ (produit, pas technique).** Sans cette table remplie, l'Explorer est inutilisable
> dès le 2e type de contenu. C'est la charge cachée la plus sous-estimée du projet : quelques centaines
> de correspondances à établir à la main pour un vocabulaire propre. Aucune automatisation fiable
> n'existe. À chiffrer par le Chef de Projet, pas à découvrir en fin de build.

**D-05f — `theme` : la table éditoriale que rien ne remplit.** L'Explorer des maquettes affiche
« Sélection de la semaine », « Par thème » (Dystopie, Jazz & Soul, Biographies, Épopées spatiales) et
« Nouveautés ». **Seule « Nouveautés » est dérivable des données** (`release_date DESC`). Les deux
autres sont du travail éditorial humain, et **aucun processus du produit ne les produit**. Trois issues,
aucune n'est neutre : (1) le super admin les remplit à la main (charge récurrente, réaliste pour un
usage personnel) ; (2) on les dérive par heuristique (« Sélection de la semaine » = mieux notées des
30 derniers jours) — honnête si le libellé change ; (3) on masque ces blocs tant qu'ils sont vides
(état dégradé §5, et **c'est le comportement par défaut que je propose** : un bloc éditorial vide ne
s'affiche pas, il ne promet rien). **Question d'arbitrage Q-07.**

**D-05g — `follow` : PK composite, pas de colonnes « au cas où ».** Les maquettes du Profil montrent 4
états de relation (`suivi / ami / proche / favori`) [PROUVÉ 19/08 — `Personae Profil.html`]. La V1 n'en
retient qu'un. Je **ne crée pas** les colonnes `is_close` / `is_favorite` par anticipation : elles
seraient vides, non testées, et donc de la dette (§8). La porte reste ouverte parce que leur ajout est
une migration **strictement additive** (`ADD COLUMN … NOT NULL DEFAULT false`), réversible sans perte
tant qu'aucune donnée n'y est écrite. Point important : **`ami` n'est pas un 4e état, c'est une
dérivation** — c'est la réciprocité de deux `follow`. Le stocker créerait deux vérités contradictoires.
`proche` et `favori`, eux, sont bien des attributs de l'arête.

**D-05h — `external_ref` polymorphe, mais avec intégrité référentielle.** Une seule table pour les
œuvres et les personnes, avec **deux FK nullables** (`work_id`, `person_id`) et un
`CHECK (num_nonnulls(work_id, person_id) = 1)`. Alternative écartée : `(entity_type, entity_id)` sans
FK — c'est la solution « propre » sur le papier et elle **supprime l'intégrité référentielle** : rien
n'empêche une référence vers une œuvre supprimée. Autre alternative écartée : deux tables séparées —
correct, mais dupliquée à chaque nouveau type d'entité référencée.

### 2.4 Contraintes d'unicité (nommées)

| Nom | Portée | Raison |
|---|---|---|
| `uq_app_user_email_lower` | UNIQUE sur `lower(email)` | l'unicité sensible à la casse laisse passer `A@x.fr` et `a@x.fr`. Le retour d'audit du Site NSG signale exactement ce piège en migration |
| `uq_app_user_pseudo_lower` | UNIQUE sur `lower(pseudo)` | idem, plus l'usurpation visuelle |
| `uq_review_user_work` | UNIQUE `(user_id, work_id)` | RG-11 : un avis par œuvre par utilisateur. **Contrainte en base, pas seulement en code** |
| `uq_review_like` | PK `(review_id, user_id)` | un like par personne ; empêche le double-clic de compter deux fois (P5) |
| `uq_collection_user_work` | UNIQUE `(user_id, work_id)` | une entrée de collection par œuvre |
| `pk_follow` | PK `(follower_id, followee_id)` + `CHECK (follower_id <> followee_id)` | pas de doublon, pas d'auto-suivi |
| `uq_external_ref_source_entity` | UNIQUE `(source_code, external_id, work_id, person_id)` avec `NULLS NOT DISTINCT` | une œuvre = au plus une référence par source (RG-21). `NULLS NOT DISTINCT` (PostgreSQL 15+) est indispensable : sans lui, les NULL rendent la contrainte inopérante |
| `uq_credit_natural` | UNIQUE `(work_id, person_id, credit_role_code, coalesce(character_name,''))` | un acteur peut avoir deux rôles dans un film, mais pas deux fois le même |
| `uq_work_genre` / `uq_work_theme` | PK composite | tables de liaison |
| `uq_work_relation` | UNIQUE `(from_work_id, to_work_id, relation_type_code)` + `CHECK (from <> to)` | pas de doublon, pas d'auto-relation |
| `uq_override_field` | UNIQUE `(work_id, field_path)` | une correction active par champ |
| `uq_genre_mapping` | UNIQUE `(source_code, source_value)` | une traduction par valeur source |

### 2.5 Index majeurs

| Index | Définition | Sert quoi |
|---|---|---|
| `ix_work_search` | GIN sur `search_vector` | recherche plein texte titre/synopsis |
| `ix_work_title_trgm` | GIN `gin_trgm_ops` sur `title_norm` | recherche par fragment, tolérance faute de frappe |
| `ix_person_name_trgm` | GIN `gin_trgm_ops` sur `full_name_norm` | recherche de personne |
| `ix_work_explorer` | B-tree `(work_type_code, release_date DESC, id DESC)` | Explorer : filtre par type + tri Nouveautés, **et clé de pagination keyset** (D-20) |
| `ix_work_lang` | B-tree `(original_language)` — partiel `WHERE original_language IS NOT NULL` | filtre Langue de l'Explorer |
| `ix_work_genre_genre` | B-tree `(genre_id, work_id)` | filtre par genre (sens le plus sélectif) |
| `ix_credit_person` | B-tree `(person_id, credit_role_code)` | filmographie d'une personne |
| `ix_credit_work_order` | B-tree `(work_id, display_order)` | casting ordonné d'une œuvre |
| `ix_review_work` | B-tree `(work_id, created_at DESC, id DESC)` — partiel `WHERE status='publie'` | avis d'une fiche + keyset |
| `ix_review_user` | B-tree `(user_id, created_at DESC)` | avis d'un profil, **et purge Art. 17** |
| `ix_review_like_review` | B-tree `(review_id)` | `COUNT(*)` des likes (D-05c) |
| `ix_collection_sort` | B-tree `(user_id, added_at DESC, id DESC)` | Collection, tri par défaut + keyset |
| `ix_collection_facets` | B-tree `(user_id, status)` + partiels `WHERE is_favorite` / `WHERE is_highlight` | compteurs par filtre de la Collection |
| `ix_follow_followee` | B-tree `(followee_id)` | « qui me suit » + purge Art. 17 |
| `ix_external_ref_stale` | B-tree `(stale_after)` — partiel `WHERE stale_after IS NOT NULL` | balayage des entités périmées (§4.5) |

**Ce que je n'indexe pas, et pourquoi.** Pas d'index sur `attributes` en V1 : aucun filtre ne le
traverse encore. Le jour où un filtre le fait, la règle D-05 s'applique (le champ devient une colonne)
— l'index GIN sur JSONB est un pis-aller, pas un objectif. Pas d'index de tri sur `work.title_norm`
pour la Collection : à moins de ~100 k entrées, PostgreSQL trie en mémoire pour un coût inférieur à la
maintenance de l'index. **Cette limite est écrite pour être re-mesurée, pas pour être crue.**

---

## 3. Contrats d'interface

### 3.0 Conventions transverses

**Préfixe et version.** Tout est sous `/api/v1`. La version est dans l'URL et non dans un en-tête :
elle est visible dans les logs, dans le navigateur, et dans un `curl` de preuve. Règle de
versionnement : `v1` n'accepte que des changements **additifs** (nouveau champ optionnel, nouvel
endpoint). Tout retrait ou changement de sémantique d'un champ ouvre `v2`. Sur une V1 mono-utilisateur
c'est peu contraignant ; c'est la discipline qui rend le passage web indolore.

**Nommage.** Chemins en `kebab-case` pluriel (`/works`, `/persons`, `/collection-entries`), champs JSON
en `snake_case` (cohérent avec Pydantic, aucune conversion à maintenir). Les ressources de l'utilisateur
courant sont sous `/me/...` — jamais `/users/{mon_id}/...`, ce qui supprime par construction une classe
entière d'IDOR.

**Dates.** ISO 8601 **UTC** avec suffixe `Z` (`2026-08-19T14:05:00Z`). Aucune date locale côté API. Les
dates de sortie d'œuvre sont des `date` nues (`1985-03-02`) car leur précision est variable selon la
source — et une source qui ne connaît que l'année renvoie `null`, **jamais** `1985-01-01` (une date
inventée est indiscernable d'une date vraie ; c'est de la corruption silencieuse).

**Authentification.** Cookie `httpOnly` (D-12). Toute mutation exige l'en-tête `X-Personae-Client: web`.
Les endpoints publics en V1 sont : `POST /auth/register`, `POST /auth/login`, `GET /healthz`,
`GET /readyz`. **Tout le reste exige un compte** — l'instance est locale, il n'y a pas de visiteur
anonyme à servir, et c'est la configuration la plus restrictive donc le meilleur défaut.

**Format d'erreur — un seul schéma, partout.**

```json
{
  "error": {
    "code": "work_not_found",
    "message": "Cette oeuvre n'existe pas ou n'est plus disponible.",
    "request_id": "0c9f1e2a-6b7d-4a11-9c3e-2f8b5d0a7e41",
    "fields": null
  }
}
```

- `code` : identifiant **stable**, machine-readable, jamais traduit. C'est lui que le front teste.
- `message` : phrase destinée à l'humain, en français, **écrite par HUMAN** (`hum-copy`), jamais
  générée depuis une exception. Aucun nom de table, de colonne, d'hôte, de fichier ou de driver.
- `request_id` : corrèle avec la ligne de log serveur. C'est ce qui permet de diagnostiquer **sans**
  exposer la cause à l'utilisateur.
- `fields` : `null` sauf en 422.

**Le cas 422, champ par champ** (le front doit pouvoir annoter chaque input) :

```json
{
  "error": {
    "code": "validation_error",
    "message": "Certains champs ne sont pas valides.",
    "request_id": "0c9f1e2a-6b7d-4a11-9c3e-2f8b5d0a7e41",
    "fields": [
      { "field": "rating", "code": "out_of_range", "message": "La note doit etre comprise entre 0 et 10." },
      { "field": "body",   "code": "too_long",     "message": "L'avis ne peut pas depasser 5000 caracteres." }
    ]
  }
}
```

> Le format 422 natif de FastAPI (`{"detail": [...]}`) **n'est pas exposé** : il fuite les chemins de
> validation internes (`body -> review -> rating`) et n'a pas de code stable. Un
> `RequestValidationError` handler le convertit vers le schéma ci-dessus. C'est une des rares
> personnalisations imposées.

| HTTP | `code` typiques | Quand |
|---|---|---|
| 400 | `malformed_cursor`, `unsupported_sort` | requête syntaxiquement recevable mais paramètre invalide |
| 401 | `not_authenticated`, `token_expired` | cookie absent, invalide ou expiré |
| 403 | `csrf_check_failed`, `admin_required` | en-tête client absent ; compte non admin |
| 404 | `work_not_found`, `review_not_found`, `user_not_found` | **inclut le cas « existe mais ne t'appartient pas »** (P3, anti-IDOR : jamais 403) |
| 409 | `review_already_exists`, `email_taken`, `pseudo_taken` | conflit d'unicité |
| 422 | `validation_error` | validation de payload |
| 429 | `too_many_attempts` | garde anti-force-brute sur `/auth/login` (§5) |
| 503 | `source_unavailable`, `database_unavailable` | dépendance en panne, avec `Retry-After` |

**Ce que l'API ne renvoie JAMAIS.** `password_hash` (aucun schéma de sortie ne le porte — la
protection est structurelle : les schémas Pydantic de sortie sont écrits en liste blanche, jamais par
`from_attributes` sur le modèle complet) · l'`email` d'un autre utilisateur (y compris à l'admin dans
les listes de modération : l'identification se fait par pseudo) · la clé API TMDB ou tout autre secret ·
un chemin disque ou un nom de conteneur · une trace d'exception, un extrait de SQL, un nom de
contrainte violée (`uq_review_user_work` devient `review_already_exists`) · les identifiants internes
d'un compte tiers autre que son `uuid` public.

**Pagination — keyset (curseur), pas offset. Tranché.**

Motif : la Collection et l'Explorer sont des listes longues et **mutables pendant le parcours**. Avec
`OFFSET`, ajouter une œuvre à sa collection pendant qu'on fait défiler décale toute la suite : on voit
un doublon ou on saute une ligne. Et `OFFSET n` fait parcourir puis jeter n lignes — coût linéaire à la
profondeur.

- Curseur **opaque** : base64url du tuple `(clé_de_tri, id)` du dernier élément rendu. Opaque signifie
  qu'il n'est **pas** un contrat : il peut changer de forme sans casser les clients.
- **Tie-breaker `id` obligatoire** dans chaque tri, sinon l'ordre n'est pas total et la pagination
  saute des lignes sur les ex æquo (deux œuvres de 1985, deux notes à 8,5).
- Réponse : `{ "items": [...], "page": { "next_cursor": "…", "has_more": true } }`. **Pas de `total`** :
  un `COUNT(*)` exact sur un catalogue filtré est le contraire de ce qu'on veut payer à chaque page.
- **Exception assumée** : les **compteurs de la Collection** sont exigés par les maquettes (compteur
  par filtre). Ils sont servis par un endpoint dédié `GET /me/collection/counts`, en **une** requête
  d'agrégat, appelé une fois au chargement — et non recalculé à chaque page.
- Un curseur invalide ou périmé → `400 malformed_cursor`, jamais une page 1 silencieuse (sinon
  l'utilisateur repart au début sans comprendre).

**Tri et filtrage.** `?sort=` avec une **liste blanche** de valeurs par ressource
(`added_at_desc`, `rating_desc`, `title_asc`, `title_desc`, `year_desc` pour la Collection — exactement
les 5 tris des maquettes [PROUVÉ 19/08 : `['Date d'ajout','Note','Titre A–Z','Titre Z–A','Année']`]).
Toute valeur hors liste → `400 unsupported_sort`. **Aucune construction de `ORDER BY` depuis une chaîne
utilisateur**, jamais, sous aucune forme. Filtres multi-valeurs en répétition de paramètre
(`?genre=action&genre=drame`), combinés en `OR` à l'intérieur d'une facette et en `AND` entre facettes
— le comportement doit être écrit dans la doc utilisateur, sinon les résultats paraissent aléatoires.

### 3.1 Endpoints — `auth`

| Méthode | Chemin | Auth | Entrée | Sortie | Erreurs |
|---|---|---|---|---|---|
| POST | `/api/v1/auth/register` | non | `email`, `pseudo`, `password`, `accept_terms` (bool), `policy_version` | 201, profil public + cookie posé | 409 `email_taken`/`pseudo_taken`, 422 |
| POST | `/api/v1/auth/login` | non | `email`, `password` | 200, profil + cookie | 401 `invalid_credentials` (**message générique unique**, anti-énumération, P2), 429 |
| POST | `/api/v1/auth/logout` | oui | — | 204, cookie supprimé | 401 |
| GET | `/api/v1/auth/me` | oui | — | profil complet du compte courant (email inclus, c'est le sien) | 401 |

`accept_terms=false` → `422`, et **aucun compte n'est créé** : le consentement est une condition
d'existence du compte, pas une case à cocher post-inscription (`user_consent` écrit dans la **même**
transaction que `app_user`).

**Pas de refresh token, pas de `/auth/refresh`** (D-14). Écrit ici pour que personne ne le cherche.

### 3.2 Endpoints — `works`, `persons`, `search`

| Méthode | Chemin | Auth | Paramètres | Sortie |
|---|---|---|---|---|
| GET | `/api/v1/works` | oui | `type`, `genre[]`, `theme`, `subtype`, `language`, `year_min`, `year_max`, `sort`, `limit` (≤ 48), `cursor` | page de `WorkCard` |
| GET | `/api/v1/works/{id}` | oui | — | `WorkDetail` (voir §3.6) |
| GET | `/api/v1/works/{id}/credits` | oui | `role`, `limit`, `cursor` | crédits ordonnés par `display_order` |
| GET | `/api/v1/works/{id}/similar` | oui | `limit` (≤ 12), `cross_type` (bool, défaut `true`) | `WorkCard[]` + `reason` par item |
| GET | `/api/v1/works/{id}/reviews` | oui | `sort` (`recent`/`top`), `limit`, `cursor` | avis publiés + auteur public + `like_count` |
| GET | `/api/v1/persons/{id}` | oui | — | `PersonDetail` (bio, dates, rôles connus) |
| GET | `/api/v1/persons/{id}/works` | oui | `role`, `type`, `sort`, `cursor` | filmographie/bibliographie **tous types confondus** |
| GET | `/api/v1/persons/{id}/related` | oui | `limit` | personnes co-créditées, avec le nombre d'œuvres partagées |
| GET | `/api/v1/search` | oui | `q` (≥ 2 car.), `scope` (`all`/`works`/`persons`), `type`, `limit`, `cursor` | résultats mixtes typés (`kind: "work"` \| `"person"`) |
| GET | `/api/v1/meta/reference` | oui | — | types, sous-types, genres, thèmes publiés, rôles, tris disponibles |

`/meta/reference` est ce qui **empêche le front de coder les listes en dur** — les maquettes le font
aujourd'hui (tableaux littéraux). Le front lit cet endpoint et construit ses filtres. Corollaire :
activer un 7e type de contenu est un `INSERT` + un rafraîchissement de cache client, pas un déploiement
front.

`similar` retourne un `reason` par item (`{"kind":"shared_genre","label":"Drame"}` /
`shared_credit` / `source_similar`). Sans ça, la reco V1 paraît arbitraire : c'est une reco par
métadonnées, elle doit **dire pourquoi** — c'est aussi ce qui la rend débogable.

### 3.3 Endpoints — `reviews`, `collection`, `follows`

| Méthode | Chemin | Auth | Notes |
|---|---|---|---|
| PUT | `/api/v1/works/{work_id}/review` | oui | **upsert** — un avis par œuvre par utilisateur (RG-11). PUT et non POST : l'opération est idempotente et la ressource est identifiée par `(moi, œuvre)`. Corps : `rating`, `body?` |
| DELETE | `/api/v1/works/{work_id}/review` | oui | supprime **son** avis. 404 si absent |
| PUT | `/api/v1/reviews/{id}/like` | oui | idempotent (P5) : deuxième appel = 204, pas 409, pas 2 likes |
| DELETE | `/api/v1/reviews/{id}/like` | oui | idempotent |
| POST | `/api/v1/reviews/{id}/report` | oui | signalement (CDC F-15). 409 si déjà signalé par ce compte |
| GET | `/api/v1/me/collection` | oui | `type`, `status`, `favorite` (bool), `highlight` (bool), `sort`, `cursor` — **3 dimensions indépendantes** |
| GET | `/api/v1/me/collection/counts` | oui | compteurs par facette, une requête d'agrégat |
| PUT | `/api/v1/me/collection/{work_id}` | oui | upsert : `status`, `is_favorite`, `is_highlight`, `consumed_at?` |
| DELETE | `/api/v1/me/collection/{work_id}` | oui | retire l'entrée. **Ne touche jamais l'avis** — ce sont deux objets distincts |
| PUT | `/api/v1/me/follows/{user_id}` | oui | idempotent. 409 `cannot_follow_self` |
| DELETE | `/api/v1/me/follows/{user_id}` | oui | immédiat, sans trace (RG-25) |
| GET | `/api/v1/me/feed` | oui | avis récents des comptes suivis, **anti-chronologique strict**, keyset |
| GET | `/api/v1/users/{id}` | oui | profil public : pseudo, avatar, bio, compteurs. **Jamais l'email** |
| GET | `/api/v1/users/{id}/reviews` | oui | avis publiés d'un compte actif |

**Point de conception à ne pas rater** : « retirer de ma collection » et « supprimer mon avis » sont
deux actions distinctes sur deux tables distinctes. Les coupler (supprimer l'avis en retirant l'œuvre)
détruirait du contenu utilisateur sans demande explicite — précisément l'invariant de D-10. L'UI doit
proposer les deux séparément, et HUMAN doit écrire les deux confirmations.

### 3.4 Endpoints — `rgpd`

| Méthode | Chemin | Auth | Notes |
|---|---|---|---|
| GET | `/api/v1/me/export` | oui (JWT) | export complet JSON (profil, avis, likes, collection, follows émis, consentements, signalements émis). En téléchargement direct, **rien n'est persisté sur disque** |
| DELETE | `/api/v1/me` | oui (JWT) | effacement Art. 17. Corps obligatoire : `{"confirm_pseudo": "<son pseudo>"}` — une confirmation qui exige de retaper son pseudo, pas un simple bouton |
| GET | `/api/v1/me/consents` | oui | historique des consentements |
| POST | `/api/v1/me/consents` | oui | nouveau consentement (changement de version de politique) |

**Aucun jeton porteur en query string, nulle part.** Sur le Site NSG, `/contact/gerer?token=CLAIR`
(GET **et** DELETE, portant PII et Art. 17) était journalisé en clair par uvicorn : quiconque lisait
`docker logs` détenait le jeton — faille MAJEURE BLOQUANTE. Ici l'utilisateur est **authentifié** :
l'identité vient du cookie, il n'existe aucun jeton d'accès dans l'URL. Le vecteur est supprimé par
conception, pas mitigé par un filtre de log.

**L'effacement est synchrone et transactionnel.** Une seule transaction : suppression en cascade de
`review` (donc `review_like` reçus), `review_like` émis, `collection_entry`, `follow` (émis **et**
reçus), `user_consent`, `report` émis, puis `app_user`. Écriture de `erasure_log` avec un **hash** de
l'identifiant et des compteurs — assez pour prouver la purge, pas assez pour ré-identifier. Les
moyennes des œuvres n'ont rien à recalculer puisqu'elles sont dérivées (D-05b) : c'est un bénéfice
direct et non anticipé de ce choix. `work_field_override.set_by_user_id` passe à `NULL`
(`ON DELETE SET NULL`) : la correction de métadonnée reste, l'auteur disparaît.

**Ce que l'effacement ne peut pas atteindre, et qui doit être dit** : les sauvegardes déjà prises. Une
purge ne réécrit pas un dump de la semaine dernière. La position soutenable est écrite dans le runbook :
rétention de sauvegarde bornée et documentée, et purge rejouée si une restauration a lieu. Prétendre le
contraire serait faux.

### 3.5 Endpoints — `admin` et exploitation

| Méthode | Chemin | Notes |
|---|---|---|
| GET | `/api/v1/admin/reports` | file de signalements, `status=ouvert` par défaut |
| POST | `/api/v1/admin/reports/{id}/resolve` | `{"action":"remove"\|"reject","motive":"…"}` → écrit `admin_action_log`, et le motif devient visible **par l'auteur de l'avis** (RG-13) |
| POST | `/api/v1/admin/users/{id}/deactivate` | masque sans purger (RG-03) |
| POST | `/api/v1/admin/imports/refresh` | `{"scope":"work"\|"person"\|"stale","ids":[...]}` — borné, jamais « tout » |
| GET | `/api/v1/admin/imports` | historique `import_run` |
| POST | `/api/v1/admin/works` | saisie manuelle d'une œuvre absente des sources (RG-24) |
| PUT | `/api/v1/admin/works/{id}/overrides` | correction de champ sourcé → `work_field_override` (§4.6) |
| GET | `/healthz` | **liveness**, hors `/api` : le processus répond. Aucune dépendance testée |
| GET | `/readyz` | **readiness** : base joignable **et** révision Alembic == `head`. C'est ce que le healthcheck Docker interroge |

La séparation `healthz`/`readyz` n'est pas de la cérémonie : un `healthz` qui teste la base fait
redémarrer l'API en boucle quand seule la base est tombée, ce qui aggrave la panne au lieu de la
signaler.

### 3.6 Exemples de payload

**`GET /api/v1/works/{id}` — fiche œuvre** (les valeurs sont fictives et servent d'illustration) :

```json
{
  "id": "b3f1c2d4-1111-4a55-9e22-77d0c4a5b901",
  "type": { "code": "film", "label": "Film" },
  "subtype": null,
  "title": "Titre de demonstration",
  "original_title": "Demonstration Title",
  "release_date": "2016-01-13",
  "original_language": "en",
  "runtime_minutes": 128,
  "synopsis": "Texte de synopsis fourni par la source externe.",
  "poster": {
    "url": "https://image.tmdb.org/t/p/w500/xxxxxxxx.jpg",
    "local_path": null,
    "available": true
  },
  "genres": [ { "slug": "drame", "label": "Drame" }, { "slug": "romance", "label": "Romance" } ],
  "themes": [ { "slug": "jazz-et-soul", "label": "Jazz et Soul" } ],
  "attributes": { "budget_usd": null, "studio": "Studio fictif", "collection": null },
  "community": {
    "rating_avg": 8.4,
    "rating_count": 12,
    "rating_distribution": { "0-2": 0, "2-4": 1, "4-6": 1, "6-8": 3, "8-10": 7 }
  },
  "my": {
    "rating": 9.2,
    "review_id": "c7a2...",
    "collection": { "status": "consumed", "is_favorite": true, "is_highlight": false, "added_at": "2026-08-02T19:40:00Z" }
  },
  "source": {
    "code": "tmdb",
    "external_id": "313369",
    "synced_at": "2026-08-19T09:12:44Z",
    "is_stale": false,
    "attribution": "This product uses the TMDB API but is not endorsed or certified by TMDB."
  },
  "flags": { "partial_import": false, "source_unavailable": false }
}
```

Trois points de conception visibles dans ce payload :
- `my` est **toujours présent** (jamais absent) avec des champs `null` : le front n'a pas à distinguer
  « absent » de « non noté », ce qui supprime une classe de bugs d'affichage.
- `flags` porte l'état dégradé **dans la donnée** (§5) : le front sait afficher « fiche incomplète »
  sans deviner.
- `attributes` est libre par type, mais tout ce qui est filtrable est **hors** de `attributes` (D-05).

**`PUT /api/v1/works/{id}/review` — requête puis réponse :**

```json
{ "rating": 9.2, "body": "Texte libre de l'utilisateur, stocke tel quel, jamais interprete." }
```
```json
{
  "id": "c7a2f0e9-2222-4bb1-8f70-9a1c2d3e4f55",
  "work_id": "b3f1c2d4-1111-4a55-9e22-77d0c4a5b901",
  "rating": 9.2,
  "body": "Texte libre de l'utilisateur, stocke tel quel, jamais interprete.",
  "status": "publie",
  "like_count": 0,
  "liked_by_me": false,
  "author": { "id": "9f0e...", "pseudo": "kevin", "avatar_path": "/media/avatars/9f0e.webp" },
  "created_at": "2026-08-19T14:05:00Z",
  "updated_at": "2026-08-19T14:05:00Z"
}
```

**Erreur 404 sur une ressource d'autrui** (P3 — anti-IDOR) :

```json
{
  "error": {
    "code": "review_not_found",
    "message": "Cet avis n'existe pas.",
    "request_id": "1a2b3c4d-5e6f-4071-8899-aabbccddeeff",
    "fields": null
  }
}
```

La réponse est **strictement identique** — même code, même message, même temps de réponse à la mesure
près — que l'avis n'existe pas ou qu'il appartienne à quelqu'un d'autre. Un `403` révélerait l'existence
de la ressource.

### 3.7 Contenu utilisateur : stockage et rendu (anti-XSS)

Le corps d'un avis est du texte libre affiché à d'autres comptes. C'est **la** surface d'injection du
produit. Règles, sans exception :

1. **Stocké brut**, tel que saisi, dans une colonne `text`. Aucune transformation à l'écriture (une
   sanitisation à l'écriture est une perte de données irréversible, et elle rate toujours un vecteur).
   Validations à l'entrée : longueur ≤ 5000 caractères, normalisation Unicode NFC, rejet des caractères
   de contrôle hors `\n` et `\t`, rejet du contenu vide après `strip()`.
2. **Rendu comme du texte, jamais comme du HTML.** En React : `{review.body}` — l'échappement est
   automatique. `dangerouslySetInnerHTML` est **interdit dans tout le dépôt**, et ce n'est pas une
   convention : c'est une règle ESLint (`react/no-danger` en `error`) plus un grep bloquant en CI. La
   même interdiction couvre `v-html`, `innerHTML`, `document.write` et l'injection de `<script>`.
3. **Pas de Markdown, pas de BBCode, pas de mise en forme en V1.** Le saut de ligne est rendu par
   `white-space: pre-wrap` en CSS, pas par une conversion `\n → <br>`. Conséquence : aucun *parser* de
   contenu utilisateur n'existe, donc aucune faille de *parser* n'est possible. Le jour où le Markdown
   est demandé, il faudra un rendu **serveur** avec liste blanche stricte — ce sera une décision
   d'architecture à part entière, pas un ajout de librairie.
4. **Aucune URL saisie n'est transformée en lien cliquable** (pas d'auto-linkification). C'est ce qui
   évite `javascript:`, l'*open redirect* et l'hameçonnage entre comptes. Coût produit : un lien collé
   dans un avis reste du texte. Assumé.
5. **Le pseudo et la bio suivent exactement les mêmes règles** — ce sont aussi du contenu affiché à
   autrui, et ils sont systématiquement oubliés.
6. La **CSP stricte** (D-11) est la deuxième ligne : même en cas d'injection réussie, `script-src` sans
   `'unsafe-inline'` empêche l'exécution. Défense en profondeur, pas substitut à l'échappement.

---

## 4. Stratégie d'import et de synchronisation des métadonnées

### D-15 — Import paresseux à la demande + amorçage manuel borné

> ### 🔴 RÉVISION 30/08/2026 — D-15 NE S'APPLIQUE PAS À LA DÉMO
>
> **Décision D-9 de Kévin (30/08) : jeu de données figé, démo 100 % hors ligne.** L'import paresseux
> décrit ci-dessous place un **appel réseau sur le chemin nominal** (recherche, puis ouverture de fiche) —
> c'est exactement le risque écarté quand l'option « import live pendant la présentation » a été
> formellement déconseillée (Q-12/C). Une démo qui dépend d'une API tierce pendant une présentation est
> le cliché de la démo qui plante.
>
> **Ce qui s'applique en démo :**
> - Variable de configuration **`IMPORT_MODE`**, trois états explicites (matrice §5.1) :
>   **`frozen`** (défaut démo — aucun appel sortant, jamais, quelle que soit la requête) ·
>   `lazy` (comportement décrit ci-dessous — mode de PRODUCTION) · `bootstrap` (amorçage admin, ponctuel).
> - La **constitution** du jeu se fait **hors ligne de démo**, une fois, par l'admin (lot L5), puis le jeu
>   est **gelé et versionné dans le dépôt**. Le risque réseau est concentré sur cette opération unique,
>   jamais pendant une présentation.
> - En `frozen`, une recherche sans résultat local renvoie un **état vide honnête** (« aucun résultat dans
>   le jeu de démonstration »), **jamais** une tentative d'appel distant ni une erreur réseau à l'écran.
>
> **Le texte ci-dessous reste la décision de PRODUCTION** — il n'est ni supprimé ni périmé pour la suite :
> il décrit le mode `lazy`, qui redevient le mode nominal le jour de l'exploitation réelle.


**Contexte.** Deux stratégies s'opposent. Le **pré-chargement** (dump ou top populaire) donne un
catalogue plein dès le premier écran ; l'**import à la demande** ne consomme que ce qui est réellement
consulté.

**Décision proposée : import paresseux par défaut, plus un amorçage explicite déclenché par l'admin.**

Le chemin nominal :
1. L'utilisateur cherche « … ». L'API cherche **d'abord en local** (plein texte + trigram).
2. En parallèle, si `q` fait ≥ 2 caractères, l'API interroge la source pour les résultats manquants.
   Les résultats distants sont retournés **marqués `not_imported`** — ils sont affichés, mais rien n'est
   encore écrit en base.
3. L'utilisateur ouvre une fiche non importée → **c'est là** que l'import complet a lieu
   (œuvre + crédits + personnes + genres, en une transaction), puis la fiche s'affiche.

**Pourquoi ce point de bascule.** Importer au moment de la recherche pollue la base avec des dizaines
d'œuvres jamais consultées, et multiplie les appels API par le nombre de résultats. Importer à
l'ouverture de la fiche fait payer un appel réseau pour une intention réelle. Coût : **la première
ouverture d'une fiche est lente** (~0,5–1,5 s, dépendante du réseau) — c'est le compromis explicite, et
il doit être traité en UI par un état de chargement honnête (« Récupération de la fiche… »), pas par un
écran figé.

**Alternative écartée — pré-chargement par dump.** OpenLibrary publie des dumps mensuels de plusieurs
Go ; TMDB publie des exports d'identifiants quotidiens. Importer un dump, c'est : des heures de
traitement, plusieurs Go de base sur un PC de bureau, un pipeline ETL à écrire et à maintenir, et un
catalogue dont **99,9 % ne sera jamais consulté**. Pour une V1 mono-utilisateur, c'est du coût pur.
Condition de réouverture : le jour où le produit est multi-utilisateurs et où la latence du premier
accès devient un problème de conversion.

**Amorçage (`bootstrap`) — la réponse au catalogue vide.** Un Explorer vide au jour 1 est un produit
qui ne se démontre pas. Endpoint admin `POST /admin/imports/refresh {"scope":"bootstrap","limit":200}`
qui importe un lot **borné et choisi** (ex. les titres populaires du moment de la source). Déclenché à
la main, une fois, tracé dans `import_run`. Ce n'est pas un dump, c'est une amorce.

### D-16 — Ce qui est mis en cache, avec quel TTL, et ce qui n'est jamais re-téléchargé

| Donnée | Stockée où | TTL proposé | Re-téléchargée ? |
|---|---|---|---|
| Fiche œuvre (titre, synopsis, date, langue, durée) | `work` | **30 jours** | oui, si périmée et si consultée |
| Crédits (casting, réalisation) | `credit` | 30 jours (avec la fiche) | oui, mais **en réconciliation**, jamais en `DELETE`+`INSERT` (§4.4) |
| Fiche personne (bio, dates) | `person` | **90 jours** — évolue lentement | oui |
| Genres de la source | `genre_mapping` | **jamais expiré** | non — mis à jour à la main quand une valeur inconnue apparaît |
| « Similaires » de la source | `work_relation` (type `source_similar`) | **7 jours** | oui — c'est ce qui bouge le plus |
| Charge utile brute | `external_ref.raw_payload` | — | non : conservée pour re-mapper hors ligne (D-07) |
| Images | voir D-19 | — | selon D-19 |
| **Tout ce qui est communautaire** | tables COMMUNAUTAIRE | — | **jamais touché, ni écrit, ni expiré** (D-10) |

**Invalidation.** Trois déclencheurs, et trois seulement : (1) `stale_after` dépassé **et** entité
consultée ; (2) demande explicite d'un admin sur des identifiants précis ; (3) `payload_hash` différent
du précédent — si le hash est identique, **rien n'est écrit** (pas d'`UPDATE` inutile, `synced_at`
seul est repoussé). Il n'y a **pas** d'invalidation globale : « tout rafraîchir » n'existe pas comme
bouton, parce que ça équivaut à consommer tout son quota d'un coup sans bénéfice mesurable.

### D-17 — Rafraîchissement sans ordonnanceur

**Contexte.** Pas de Celery en V1 (D-08). Il faut néanmoins rafraîchir sans bloquer une requête, sans
tâche cron, et sans surprendre l'utilisateur.

**Décision proposée — trois mécanismes, par ordre de priorité :**

1. **Rafraîchissement paresseux à la lecture, en arrière-plan.** À l'ouverture d'une fiche dont
   `stale_after` est dépassé : **on sert immédiatement le cache périmé**, et on programme le
   rafraîchissement via `BackgroundTasks` (post-réponse). L'utilisateur n'attend jamais un
   rafraîchissement — il n'attend que le **premier** import (D-15). Un sémaphore global (par ex. 3
   appels sortants concurrents) empêche une rafale d'ouvertures de saturer la source.
2. **Rafraîchissement admin borné**, sur identifiants explicites ou sur `scope=stale&limit=N`.
3. **Rien au démarrage.** Une tâche de sync au boot rallonge le démarrage, consomme le quota sans
   qu'aucun utilisateur ne l'ait demandé, et se déclenche à chaque redémarrage de conteneur (soit
   plusieurs fois par heure en développement). Écarté explicitement.

**Ce que `BackgroundTasks` ne fait pas, dit franchement** : la tâche meurt si le conteneur s'arrête ; il
n'y a ni file persistante, ni réessai, ni garantie d'exécution. C'est acceptable **uniquement parce que
la tâche est idempotente et re-déclenchée à la lecture suivante** : au pire, la fiche reste périmée
un jour de plus. Le jour où une tâche doit *aboutir* (envoi d'e-mail, facturation, export planifié),
`BackgroundTasks` ne suffit plus et la condition d'entrée d'une vraie file (D-08) est atteinte.

> **RISQUE — MOYEN.** `BackgroundTasks` s'exécute dans le même processus que l'API : une tâche qui
> plante doit **capturer son exception** et l'écrire dans `import_run.error_code`, sinon elle disparaît
> dans le vide. Et surtout : elle ne doit **jamais** propager d'exception SQLAlchemy non interceptée
> (voir §4.7 sur `hide_parameters`).

### D-18 — Traçabilité de la source : par entité, corrections par champ

**Décision proposée.** La traçabilité **de base est par entité** : une ligne `external_ref` porte la
source, l'identifiant externe, la date de synchronisation et le hash. Un suivi de provenance par champ
(« ce synopsis vient de TMDB, ce titre a été corrigé ») multiplierait le nombre de lignes par 15 pour
un besoin qui n'existe qu'aux **exceptions**.

Les exceptions sont traitées par `work_field_override` : **une ligne par champ réellement corrigé**.
Coût nul tant que personne ne corrige rien, précision maximale quand quelqu'un corrige.

**Réponse à la question « un champ corrigé à la main est-il écrasé au prochain sync ? » : NON.** Le
sync écrit dans `work` ; la lecture applique par-dessus les `work_field_override` de l'œuvre. Le champ
corrigé est donc **structurellement** insensible au sync — ce n'est pas une règle que le job doit
connaître, c'est une couche de lecture. Le sync continue d'enregistrer la valeur de la source
(nécessaire pour détecter les changements par hash), et la correction reste visible.

**Ce que ça implique, honnêtement** : la lecture d'une œuvre fait une jointure supplémentaire et une
fusion applicative. Sur une fiche, c'est gratuit. Sur une liste de 48 cartes, c'est une requête de plus
— acceptable, et court-circuitable (`WHERE EXISTS`) tant qu'aucune correction n'existe.

**Qui a le droit de corriger ?** En V1, le **super admin uniquement** (cohérent avec RG-24 du CDC).
Ouvrir la correction aux utilisateurs, c'est ouvrir une contribution collaborative — avec son besoin de
modération, d'historique et de réversion. C'est un autre produit. **Question d'arbitrage Q-08.**

### D-19 — Images : hotlink CDN en V1, avec la condition de bascule écrite

> ### 🔴 RÉVISION 30/08/2026 — D-19 EST RENVERSÉE : ZÉRO IMAGE TIERCE
>
> **La décision ci-dessous s'annule elle-même.** Elle énumère quatre conditions de bascule vers la copie
> locale ; **la condition n° 3 (« besoin hors ligne réel ») est remplie** par la décision D-9 de Kévin.
> S'y ajoute D-6 (« données fictives ou réelles mais **libres de droit** »), qui exclut de rediffuser des
> affiches sous droits.
>
> **Constat décisif, vérifié sur le code réel des maquettes le 30/08/2026 :**
> `grep -oh '<img' page-html/*.html | wc -l` → **0** · `grep -oh '<svg' page-html/*.html | wc -l` → **175**.
> **Les maquettes n'affichent aucune image importée : les jaquettes sont dessinées en SVG.** La politique
> « jaquettes maison » n'est donc pas un chantier à ouvrir — c'est un existant à conserver.
>
> **Ce qui s'applique :**
> - **Aucune image tierce, aucun hotlink.** Jaquettes **SVG maison** (existantes) + visuels libres vérifiés,
>   stockés localement s'il en faut.
> - **CSP : `default-src 'self'` · `img-src 'self' data:`** — la politique la plus stricte possible, obtenue
>   sans concession puisqu'il n'y a rien à ouvrir.
> - Le modèle **conserve** `poster_url` **et** `poster_path` (§2.2) : la porte reste ouverte à coût nul pour
>   la production, si un cadre juridique le permet un jour.
> - **L'attribution des sources reste due et affichée** (RG-23 / CA-16) — c'est une condition de licence des
>   **métadonnées**, indépendante du choix d'images.
>
> L'analyse comparative ci-dessous reste au dossier : elle documente pourquoi la question se re-posera au
> **GATE PRODUCTION**, avec les ToU sous les yeux.


> ⚠️ **Point à traiter frontalement, et à ne pas trancher sur des ToU supposées.** Les conditions
> d'utilisation exactes de TMDB **doivent être relues à la source** avant décision définitive
> (`https://www.themoviedb.org/api-terms-of-use`). Le CDC en cite les grandes lignes [usage
> non-commercial + attribution obligatoire — CDC §8, sources tracées]. **Je ne les invente pas et je
> ne les paraphrase pas au-delà de ce qui est déjà écrit et sourcé dans le CDC.** L'analyse ci-dessous
> est technique ; l'arbitrage juridique appartient à Kévin.

**Les deux options, sans complaisance :**

| | Hotlink vers le CDN de la source (`image.tmdb.org`) | Copie locale (téléchargement + stockage) |
|---|---|---|
| Stockage | zéro | ~50–150 Ko par affiche ; ~1–3 Go pour 10–20 k œuvres |
| Fraîcheur | toujours à jour | figée à la copie |
| **Vie privée** | **l'IP de chaque visiteur part chez le tiers** à chaque affichage — en V1 c'est l'IP de Kévin, sur son propre écran, chez un service qu'il a choisi. Exposé à des tiers, c'est un transfert de données personnelles qui exige une base légale | aucune requête sortante depuis le navigateur |
| CSP | `img-src` doit ouvrir le domaine du CDN — affaiblissement réel mais borné aux images | `img-src 'self'` : politique la plus stricte possible |
| Hors ligne | **images mortes** (le reste de l'app fonctionne) | fonctionne intégralement |
| Panne du CDN | images mortes, sans recours | insensible |
| Droits | pas de copie effectuée | **copie et rediffusion d'actifs** — c'est exactement le point à vérifier dans les ToU |
| Exploitation | rien à gérer | purge, quota disque, cohérence après effacement, sauvegarde alourdie |

**Décision proposée pour la V1 : hotlink**, parce que (a) l'utilisateur est Kévin sur son propre poste,
donc la fuite d'IP est une visite qu'il fait déjà lui-même vers TMDB ; (b) aucune copie d'actif n'est
effectuée, ce qui est la position la plus sûre tant que les ToU n'ont pas été relues ; (c) zéro
exploitation de cache disque à construire dans une V1 dont l'objectif est d'être petite.

**La porte est laissée ouverte à coût nul** : le modèle porte **déjà** `poster_url` **et**
`poster_path` (§2.2). Basculer vers la copie locale est un remplissage de colonne plus un changement de
résolution d'URL côté API — **aucune migration destructive**, aucune modification du front (qui lit
l'objet `poster`, pas une URL brute).

**Les 4 conditions qui font basculer vers la copie locale** (une seule suffit) :
1. **Exposition à des utilisateurs tiers** — leur IP part alors chez un tiers sans leur consentement :
   c'est le problème Google Fonts, appliqué aux images.
2. **Usage commercial / SaaS** — le cadre change de nature (voir Q-04) et la question du stockage
   d'actifs doit être re-tranchée avec les ToU sous les yeux.
3. **Besoin hors ligne réel** — si Kévin veut consulter sa collection sans Internet, le hotlink est
   éliminé.
4. **Instabilité mesurée du CDN** — pas supposée : mesurée.

Dans les deux cas, l'**attribution** exigée par la source est affichée (`external_source.attribution_text`
en base, rendue sur la fiche et dans l'écran « À propos » — CDC RG-23/CA-16). Elle ne dépend pas du
choix hotlink/copie.

### 4.6 D-20 — La frontière SOURCÉ / COMMUNAUTAIRE appliquée au sync (opérationnel)

Rappel de D-10 : deux camps, deux rôles PostgreSQL. Concrètement, un cycle d'import fait **exactement**
ceci :

```
1. ouverture d'une session avec le rôle personae_sync (droits d'ecriture SOURCE uniquement)
2. INSERT import_run (status=running)
3. appel HTTP source (timeout dur, voir §5)
4. si payload_hash identique au precedent -> UPDATE external_ref.synced_at seulement -> FIN
5. mapping vers le modele interne (union discriminee Pydantic ; echec = item en erreur, pas exception globale)
6. UPSERT work / person / credit / work_genre / work_relation      <- camp SOURCE
7. UPDATE external_ref (synced_at, stale_after, payload_hash, raw_payload, etag)
8. UPDATE import_run (status, items_ok, items_failed, error_code)
   -- aucune ecriture sur review / review_like / collection_entry / follow / app_user :
   -- ce n'est pas une regle de code, c'est une PERMISSION refusee par PostgreSQL
```

**Réconciliation des crédits — le piège à ne pas se tendre.** Rafraîchir un casting par
`DELETE FROM credit WHERE work_id=…` puis réinsertion casse les identifiants stables et,
surtout, prépare le jour où quelque chose d'utilisateur y sera accroché. La mise à jour se fait en
**réconciliation** sur la clé naturelle `uq_credit_natural` : `INSERT ... ON CONFLICT DO UPDATE` pour
les présents, `DELETE` **ciblé** pour ceux qui ont disparu de la source. Plus lent d'un facteur
négligeable, sans effet de bord.

**Ce que le brief laisse ambigu, et que je refuse de combler** : `ex.txt` mentionne des « droits
d'écriture au niveau 3 (écriture vlogue) » et « aucune modification dans le code ne sera accepter sans
accord super admin ». Ces deux phrases n'ont **pas** de traduction technique déterminable : « niveau 3 »
ne renvoie à aucune échelle définie ailleurs dans le document, et « modification dans le code » relève
du processus de développement, pas du modèle de permissions applicatif. **Je ne devine pas.**
→ **Question d'arbitrage Q-05.**

### 4.7 Journalisation des imports — sans PII, sans fuite

- `hide_parameters=True` sur l'engine SQLAlchemy async, **dès la première ligne de `db/session.py`**.
  Sans ce réglage, une exception SQLAlchemy journalise les paramètres liés : une contrainte violée sur
  `review` afficherait **le texte de l'avis et l'e-mail** dans `docker logs`. C'est une faille
  **CRITIQUE BLOQUANTE** déjà payée sur le Site NSG. Un seul engine dans tout le projet, `echo=False`.
- Les logs d'import ne contiennent **jamais** la clé API (elle ne doit apparaître ni dans une URL
  journalisée, ni dans un message d'erreur `httpx` — l'URL complète d'un appel TMDB **porte la clé en
  query string** : toute journalisation d'URL sortante doit être rédigée). C'est le pendant exact de la
  faille V-01 du Site NSG, côté sortant cette fois.
- `import_run.error_code` est un **code**, pas un message d'exception : `source_timeout`,
  `source_rate_limited`, `mapping_failed`, `source_not_found`. La trace complète va dans le log serveur
  avec un `request_id`, jamais dans la base ni dans une réponse API.

### 4.8 Clé API : serveur uniquement

La clé TMDB vit **exclusivement** dans l'environnement du conteneur API. Elle n'est jamais : dans une
variable `NEXT_PUBLIC_*` (tout ce qui porte ce préfixe est **inliné dans le bundle JavaScript** et
donc public), dans une réponse d'API, dans un fichier committé, ni dans un log. Le front **n'appelle
jamais l'API JSON de la source** — il appelle `/api/v1/...`, l'API appelle la source. Le seul contact
direct navigateur ↔ tiers est le chargement des **images** (D-19), qui n'exige aucune clé.

> **RISQUE — ÉLEVÉ si ignoré, nul si respecté.** Une clé API dans un bundle front est extractible en
> dix secondes par n'importe quel visiteur. Contrôle imposé au build : grep du répertoire `.next`
> à la recherche de la clé et de tout motif de secret, en échec bloquant.

---

## 5. États dégradés — livrable obligatoire (LL-006)

> Une architecture qui ne décrit que le chemin nominal n'est pas une architecture. Chaque ligne de
> cette section est un **critère d'acceptation testable** transmis au Chef Dev, puis à la QA.
> Principe qui les gouverne toutes : **jamais de page blanche, jamais de message technique brut,
> jamais un CTA qui promet ce qui n'existe pas.**

### 5.1 Matrice « 3 états » des variables de configuration

Fait fondateur de cette règle : sur le Site NSG, `INFRAAUDIT_URL` était bien prévue configurable — mais
**personne n'avait spécifié le comportement quand elle est vide**. Résultat : un bouton d'appel à
l'action visible pointant vers un domaine en `.example`, qui ne résout jamais. Le code faisait ce qui
était spécifié : c'était un trou de conception, donc une faute d'architecte.

| Variable | État **VIDE** (non configuré) — **c'est le défaut** | État **CONFIGURÉ** | État **ERREUR** (injoignable / invalide / 5xx) |
|---|---|---|---|
| `JWT_SECRET` | **refus de démarrage** (fail-fast), message : « secret d'authentification absent ou trop court », **sans jamais afficher la valeur**. Aucun défaut committé, aucune exception « en dev » | JWT signés normalement | n/a — un secret ne peut pas être « en erreur », il est absent ou trop court |
| `DATABASE_URL` | refus de démarrage, message pointant vers le runbook | connexions normales | `/readyz` en 503, l'app sert une page « service momentanément indisponible » (voir 5.2) |
| `TMDB_API_KEY` | **la source TMDB est désactivée** : `external_source.is_enabled=false`. La recherche ne renvoie que le catalogue local ; l'UI affiche « Recherche limitée au catalogue local — aucune source externe configurée ». **Aucun bouton d'import affiché**, aucune promesse | import et recherche distante actifs | clé refusée (401 de la source) → source marquée indisponible pour 15 min, message utilisateur générique, **jamais « 401 Unauthorized »** ni la clé |
| `SECONDARY_SOURCE` (OpenLibrary **ou** MusicBrainz selon Q-01) | le 2e type d'œuvre est **masqué du filtre Explorer** (`work_type.is_enabled=false`) — pas un onglet vide, pas un onglet grisé sans explication : **absent** | type affiché et importable | idem TMDB |
| `IMAGE_MODE` (`hotlink` \| `local`) | défaut `hotlink` (D-19) | selon la valeur | valeur inconnue → refus de démarrage (pas de repli silencieux sur un mode non voulu) |
| `PUBLIC_BASE_URL` | défaut `http://127.0.0.1:8080`. **Aucune URL fictive nulle part** : ni `.example`, ni `changeme`, ni `TODO`, ni un domaine qui ressemble à un vrai | valeur explicite | n/a |
| `ADMIN_BOOTSTRAP_EMAIL` | aucun compte admin créé automatiquement ; la commande de création est documentée dans le runbook | compte créé au premier démarrage si absent | e-mail invalide → refus de démarrage avec message clair |

**Règle sans exception : aucune valeur de repli ne doit ressembler à une vraie ressource.** Une URL de
repli plausible passe les tests et casse en public — c'est précisément ce qui s'est produit.

### 5.2 Matrice des situations dégradées

| # | Situation | Détection | Comportement système | Ce que voit l'utilisateur | Trace |
|---|---|---|---|---|---|
| E-01 | **Source tierce injoignable** (DNS, réseau coupé, TCP refusé) | `httpx` : timeout de connexion **5 s**, timeout total **10 s** | *circuit breaker* : après 3 échecs consécutifs, la source est marquée indisponible **15 min** ; on cesse d'appeler. Le catalogue local reste entièrement servi | Bandeau non bloquant : « Les nouveautés en ligne sont momentanément indisponibles. Ta collection et ton catalogue restent accessibles. » Le champ de recherche fonctionne **sur le catalogue local** | `import_run.error_code=source_unreachable` + log serveur avec `request_id`. **Aucune URL portant la clé API** |
| E-02 | **Source rate-limitée (429)** | code 429 + en-tête `Retry-After` | respect strict de `Retry-After` (défaut 60 s si absent), file d'attente **abandonnée** plutôt que réessayée en boucle, backoff exponentiel plafonné | « Trop de demandes vers la source pour l'instant. Réessaie dans une minute. » Le bouton d'import est **désactivé avec un compte à rebours**, pas cliquable dans le vide | `source_rate_limited` + horodatage de reprise |
| E-03 | **Import partiel** (fiche créée, crédits ou synopsis manquants) | comparaison au schéma attendu après mapping | **l'œuvre est créée quand même** avec les champs disponibles ; `flags.partial_import=true` dans le payload ; `stale_after` forcé à **+1 h** pour re-tenter tôt | La fiche s'affiche. Mention discrète : « Fiche incomplète — informations en cours de récupération. » Les blocs vides (casting, synopsis) **ne s'affichent pas** au lieu d'afficher un cadre vide | `import_run.items_failed` + liste des champs manquants (codes, pas de trace) |
| E-04 | **Image manquante ou 404** | `onError` sur la balise `<img>` (hotlink) ou fichier absent (mode local) | substitution par un **placeholder local** aux dimensions identiques (pas de saut de mise en page) | Affiche générique sobre portant le titre. **Jamais** l'icône d'image cassée du navigateur, jamais un trou dans la grille | compteur agrégé, pas de log par image (bruit) |
| E-05 | **Œuvre supprimée ou fusionnée côté source alors qu'un utilisateur l'a notée** — **cas dur** | sync renvoie 404, ou un identifiant de redirection/fusion | **on ne supprime RIEN.** L'œuvre est marquée `source_orphaned` ; `external_ref.last_error_code=source_gone`. **L'avis, la note et l'entrée de collection restent intacts.** Si la source indique une fusion, une ligne `work_relation` de type `remplace_par` est créée, et la fusion réelle des deux œuvres reste une **opération manuelle d'admin** | La fiche reste consultable et notée. Mention : « Cette fiche n'est plus référencée par la source. » Aucune donnée perdue | `admin_action_log` si fusion manuelle ; `import_run` sinon |
| E-06 | **Base de données injoignable** | échec de connexion asyncpg ; `/readyz` en échec | l'API répond **503** avec `Retry-After`, sur **toutes** les routes de données. Le front affiche une page de service dégradée. Pas de redémarrage en boucle (`healthz` ≠ `readyz`, D-3.5) | Page maison : « Personae ne peut pas accéder à ses données pour le moment. » **Zéro trace technique**, zéro nom d'hôte, zéro message de driver | log serveur `database_unavailable` + `request_id` |
| E-07 | **Migration en échec au démarrage** | `alembic upgrade` en erreur, ou révision ≠ `head` au contrôle de démarrage | **l'API refuse de démarrer.** Elle ne sert pas une version partiellement migrée. Message renvoyant au runbook + à la sauvegarde à restaurer | rien — le service n'est pas là. C'est **volontaire** : servir un schéma incohérent produirait des 500 aléatoires en cours d'usage, le mode de défaillance le plus coûteux à diagnostiquer | log de démarrage explicite + révision attendue vs constatée |
| E-08 | **JWT expiré pendant une action longue** (rédaction d'un avis) | 401 `token_expired` sur la soumission | le front **conserve le brouillon en mémoire**, propose une reconnexion **en superposition** (sans changer de page, sans perdre le texte), rejoue la requête après authentification | Modale : « Ta session a expiré. Reconnecte-toi, ton avis est conservé. » **Aucune perte de texte** — perdre un avis long est la faute produit la plus impardonnable de cette liste | log `token_expired` sans PII |
| E-09 | **Hors ligne (PC sans Internet)** | échec réseau navigateur / source injoignable | **Ce qui reste utilisable :** navigation dans le catalogue déjà importé, consultation des fiches, **écriture et modification d'avis**, gestion de la collection, recherche locale, profil, follows. **Ce qui ne l'est pas :** import d'une nouvelle œuvre, rafraîchissement, images en mode hotlink (E-04) | Bandeau discret « Mode hors ligne — le catalogue en ligne est indisponible ». Les actions impossibles sont **désactivées avec un motif**, jamais cliquables pour échouer | aucune |
| E-10 | **Disque plein** (mode image locale, ou base) | `ENOSPC` à l'écriture, ou seuil d'occupation | **écriture d'images suspendue** immédiatement, repli automatique sur le hotlink pour les nouvelles fiches ; **la base est prioritaire** sur le cache d'images. Une purge LRU du cache d'images est proposée à l'admin, jamais exécutée sans validation | Rien de visible côté utilisateur standard (les images basculent en hotlink). Alerte visible dans l'écran admin | `admin_action_log` + log serveur `image_cache_full` |
| E-11 | **Force brute sur `/auth/login`** | compteur d'échecs par (e-mail, IP) | **retard progressif** puis `429 too_many_attempts` avec `Retry-After` au-delà de 5 échecs / 15 min. Compteur **en mémoire de processus** en V1 | « Trop de tentatives. Réessaie dans X minutes. » Message identique que le compte existe ou non | log `too_many_attempts` **sans le mot de passe, sans l'e-mail complet** |
| E-12 | **Catalogue vide au premier lancement** | `COUNT(work) = 0` | l'Explorer n'affiche **aucune grille vide** : il affiche un état d'accueil expliquant comment ajouter une première œuvre (recherche), plus le bouton d'amorçage si l'admin est connecté | « Ton catalogue est vide. Cherche un titre pour l'ajouter. » Pas un écran blanc, pas un squelette de chargement infini | aucune |
| E-13 | **Bloc éditorial vide** (thème, sélection de la semaine — D-05f) | `COUNT = 0` sur la section | **la section entière n'est pas rendue.** Pas de titre suivi du vide, pas de « bientôt disponible » qui promet une date | rien : la page est plus courte, c'est tout | aucune |
| E-14 | **Mapping source impossible** (la source a changé de format) | échec de validation Pydantic sur le payload | l'item est compté en `items_failed`, **les autres items du lot continuent** (jamais de transaction globale qui annule un lot entier pour un item). `raw_payload` est conservé → le re-mapping se fera **sans re-consommer le quota** (D-07) | rien pour cet item : il n'apparaît pas. Aucune fiche corrompue n'est créée | `mapping_failed` + chemin du champ fautif (**pas** la charge utile complète, qui pourrait être volumineuse) |

**Ce que la V1 n'a pas** — et qu'il faut savoir : aucune alerte automatique. Si une source est
indisponible trois jours, personne n'est prévenu ; seul l'écran admin le montre. En loopback
mono-utilisateur c'est acceptable. **Ça ne l'est plus dès l'exposition** — le GATE PRODUCTION exige une
alerte fonctionnelle avec un titulaire nommé.

### 5.3 Timeouts et limites — valeurs proposées

| Paramètre | Valeur proposée | Motif |
|---|---|---|
| Timeout connexion source | 5 s | au-delà, le réseau est en cause, pas la source |
| Timeout total source | 10 s | une requête d'import ne doit jamais bloquer un worker davantage |
| Réessais | 2 maximum, backoff exponentiel + gigue | au-delà, on aggrave un incident au lieu de le traiter |
| Ouverture du circuit | 3 échecs consécutifs → 15 min | évite le martèlement d'une source déjà en difficulté |
| Appels sortants concurrents | 3 | protège la source et la boucle asyncio |
| `limit` de pagination | défaut 24, plafond 48 | au-delà, la page devient lourde sans bénéfice |
| Longueur d'un avis | 5000 caractères | borne explicite plutôt qu'un `text` illimité, qui devient un vecteur de saturation |
| Taille de corps de requête | 64 Ko (hors upload d'avatar) | limite posée au reverse proxy **et** à l'API |

---

## 6. Migrations réversibles, seed et tests

### 6.1 Politique Alembic

| Règle | Détail |
|---|---|
| **Une migration = un changement cohérent** | jamais un fourre-tout de fin de sprint. Le message décrit l'intention (`add_work_subtype`), pas l'outil (`update_models`) |
| **`downgrade()` réellement écrit** | `pass` est un échec de revue, pas un raccourci. Une migration irréversible est un aller sans retour vers la production |
| **Séquence de vérification imposée** | `upgrade head` → `downgrade -1` → `upgrade head`, rejouée **sur une base contenant les fixtures** (pas sur une base vide : une base vide ne prouve rien sur la perte de données) |
| **Autogénération relue à la main** | `--autogenerate` **rate** les changements de type, les renommages (vus comme `DROP`+`ADD` = perte de données), les index d'expression, les contraintes `CHECK`, les extensions et les `GRANT`. Il produit un brouillon, jamais un livrable |
| **Contraintes et index nommés explicitement** | une contrainte anonyme (`work_check1`) ne peut pas être supprimée proprement dans un `downgrade` : le nom diffère selon l'environnement. Convention de nommage déclarée dans `MetaData(naming_convention=...)` dès la première ligne |
| **Aucune migration au démarrage** | D-03 : l'API contrôle et refuse de démarrer, elle ne migre pas |
| **Séparation schéma / données** | une migration qui déplace des données ne change pas le schéma dans le même fichier. Motif : un échec en milieu de migration mixte laisse un état ni ancien ni nouveau |

### 6.2 Migrations de données

Trois figurent au socle et sont **réversibles par construction** : peuplement de `work_type`,
`credit_role`, `work_relation_type`, `external_source` (le `downgrade` supprime exactement les codes
insérés, `DELETE WHERE code IN (...)`) ; création des extensions `pg_trgm` (`DROP EXTENSION` au
retour) ; création des rôles `personae_app` / `personae_sync` et de leurs `GRANT` (`REVOKE` +
`DROP ROLE` au retour).

> **RISQUE — MOYEN, spécifique aux tables de référence.** Le `downgrade` d'un peuplement échoue si une
> ligne métier référence le code (FK). C'est **le comportement voulu** : refuser de retirer le type
> `book` tant que des livres existent est correct. Le message d'erreur doit le dire clairement, et le
> `downgrade` doit lever une exception explicite plutôt que de laisser PostgreSQL renvoyer une
> violation de FK brute.

### 6.3 Migrations destructives — procédure imposée

Aucune suppression de colonne ou de table, ni changement de type, en une seule étape. Le découpage
obligatoire, en 4 migrations distinctes :

1. **Ajouter** la nouvelle colonne, nullable, sans contrainte.
2. **Migrer les données** (ancienne → nouvelle), en écrivant les deux le temps de la transition.
3. **Basculer le code** pour ne lire que la nouvelle. Déployer. Observer.
4. **Supprimer** l'ancienne colonne, plus tard, dans une migration séparée — avec **sauvegarde
   préalable nommée** (§6.5).

**Interdictions explicites, sans exception :** `docker compose down -v`, `DROP DATABASE`, suppression de
volume, `alembic stamp head` pour « débloquer » — **aucun de ces gestes n'apparaît dans une procédure de
remédiation**. Si l'une de ces commandes est la seule issue documentée face à un écart de schéma, c'est
que la stratégie de migration est absente, et l'architecture est refusée. (C'est exactement ce qui était
écrit dans `RESET-DB.md` du Site NSG. Ce n'est pas une remédiation, c'est une perte de données.)

**Qui sauvegarde avant migration, et comment on restaure** — nommément, parce que « il faudrait
sauvegarder » n'est pas une procédure :

| Rôle | Titulaire proposé | Geste |
|---|---|---|
| Exécution de la sauvegarde avant toute migration destructive | **`dev-devops`** (Bastien), au moment du build ; **Kévin** s'il exécute la migration lui-même | `pg_dump -Fc` vers un fichier horodaté et **nommé dans le compte rendu de migration** |
| Vérification que la sauvegarde est restaurable | **`res-sysadmin`** (titulaire « sauvegarde/restauration » de la doctrine v4) | restauration sur une base jetable + contrôle de trois compteurs (`app_user`, `review`, `work`) |
| Décision de restaurer en cas d'échec | **Kévin** | `pg_restore` sur base vierge, puis `alembic upgrade head` |

Une sauvegarde jamais restaurée n'existe pas. La restauration doit avoir été **faite une fois** avant
que la migration destructive soit autorisée.

### 6.4 Seed et fixtures — zéro donnée réelle

**Décision proposée.** Un jeu de fixtures **entièrement fabriqué** : ~20 œuvres fictives réparties sur
les 2 types V1, ~15 personnes fictives, un vocabulaire de genres réduit, 2 thèmes, 3 comptes de test
(`admin`, `alice`, `bob`), des avis, des likes, des entrées de collection couvrant les 3 statuts × les
2 booléens, et 2 relations `follow`. Chargé par une commande explicite, jamais au démarrage de l'API.

**Pourquoi on ne seed JAMAIS depuis un appel à la source réelle** — quatre raisons cumulatives, chacune
suffisante :
1. **Les tests deviennent non déterministes** : la source change ses données, un test vert hier échoue
   aujourd'hui sans qu'une ligne de code ait bougé. On finit par ignorer les échecs — c'est le pire
   résultat possible.
2. **Les tests exigent un réseau et une clé API** : ils ne tournent plus hors ligne, ni en CI sans
   secret. Un secret en CI pour faire tourner des tests est une surface d'exposition gratuite.
3. **Consommation de quota** à chaque exécution.
4. **On ne teste plus son code**, on teste la disponibilité d'un tiers.

Les appels sortants sont **systématiquement simulés** dans les tests, à partir de charges utiles
**capturées une fois puis versionnées** en fichiers de référence — y compris des charges utiles
**malformées** (champ manquant, type inattendu, tableau vide) pour prouver E-14.

> ⚠️ **Piège de fixture, déjà payé** : `email-validator 2.2.0` **rejette les TLD réservés** (`.local`,
> et selon la configuration `.test`). Les comptes de fixtures doivent utiliser un domaine
> syntaxiquement valide (`@example.com`). Sinon l'inscription de test échoue en 422 pour une raison
> qui n'a rien à voir avec ce qu'on teste — et on perd une demi-journée.

### 6.5 Sauvegarde et restauration

| Élément | Proposition |
|---|---|
| Outil | `pg_dump -Fc` (format personnalisé, compressé, restaurable sélectivement) |
| Fréquence | avant **chaque** migration, et hebdomadaire tant que la base contient des avis réels |
| Destination | **hors du volume Docker** — une sauvegarde dans le volume qu'on s'apprête à détruire ne sert à rien |
| Rétention | bornée et écrite (proposition : 4 sauvegardes), parce qu'elle a une conséquence RGPD directe (§3.4) |
| Restauration | `pg_restore` sur base vierge + `alembic upgrade head` + contrôle de compteurs. ⚠️ **Réappliquer les `GRANT`** des rôles `personae_app` / `personae_sync` : un `pg_restore` peut ne pas les rétablir, et la garantie D-10 disparaîtrait **silencieusement** |
| Preuve | la restauration doit avoir été exécutée **au moins une fois** (CDC CA-20, GATE PRODUCTION) |

### 6.6 D-21 — Tests d'intégration sur PostgreSQL jetable, pas sur SQLite

**Contexte.** Le pattern armée P4 fait tourner les tests d'intégration sur **SQLite async in-memory**
(`StaticPool`, override de `get_db`, `ASGITransport`). C'est rapide, sans conteneur, et ça a bien
servi sur SoloGrind.

**Ce que SQLite ne couvre PAS sur ce modèle-ci** — et la liste est disqualifiante :

| Fonctionnalité | Conséquence sur SQLite |
|---|---|
| `JSONB` + opérateurs + index GIN | typé `TEXT`, comportement différent → **le cœur du modèle polymorphe n'est pas testé** |
| `tsvector` / `to_tsvector` / colonne générée | inexistant → la recherche n'est pas testable |
| `pg_trgm` | inexistant |
| `UNIQUE NULLS NOT DISTINCT` | sémantique NULL différente → `uq_external_ref_source_entity` ne se comporte pas pareil |
| Index d'expression `lower(email)` | possible, mais collations différentes |
| Rôles et `GRANT` (garantie D-10) | inexistant → **la garantie centrale du projet n'est pas testable** |
| `ON DELETE CASCADE` | inactif par défaut → **la purge Art. 17 pourrait passer au vert en laissant des orphelins** |
| `NUMERIC(3,1)` | stocké en flottant → arrondis différents sur les notes |

**Décision proposée.** Les tests d'intégration tournent sur un **service PostgreSQL jetable** (un
conteneur `db-test` du même compose, base recréée par migration `alembic upgrade head` — pas par
`create_all`, ce qui **teste les migrations à chaque exécution**, bénéfice gratuit et considérable).
Deux niveaux :
- **Tests unitaires purs**, sans base : dérivation des étoiles depuis la note, mapping source → modèle,
  normalisation `title_norm`, construction et lecture des curseurs, calcul de similarité. Rapides,
  nombreux, ils constituent le gros du volume.
- **Tests d'intégration sur PostgreSQL** : auth, IDOR, unicités, cascade RGPD (**obligatoire**),
  recherche, pagination, import simulé, permissions du rôle `personae_sync`.

**Ce que ça coûte** : des tests plus lents (quelques secondes de démarrage de conteneur), et
l'impossibilité de tout lancer sans Docker. **Ce que ça évite** : une suite verte qui ne prouve rien —
exactement le type de preuve creuse que la doctrine v4 combat. Un test de purge Art. 17 vert sur SQLite
avec les FK désactivées est **pire que pas de test** : il donne confiance à tort.

> **À signaler au Chef Dev** : c'est un **écart au pattern P4**. Il est motivé par des fonctionnalités
> PostgreSQL dont le modèle dépend, pas par une préférence d'outillage.

**Deux tests non négociables, à écrire avant la fonctionnalité correspondante** :
1. **Purge Art. 17** : créer un compte, produire de la donnée dans les 7 tables liées, supprimer,
   **balayer chaque table** à la recherche de l'identifiant → zéro ligne, hors `erasure_log`
   (qui ne contient qu'un hash). Plus un **contrôle négatif** (désactiver une cascade → le test doit
   échouer), qui prouve que le test n'est pas trivialement vert.
2. **Permissions du rôle de sync** : ouvrir une session `personae_sync`, tenter un `UPDATE` sur
   `review` → **doit lever une erreur de permission**. C'est le test qui garde D-10 vivant.

---

## 7. Topologie de services

### 7.1 Description

Quatre conteneurs, **un seul port publié**, tout en loopback strict.

| Service | Image | Binding | Rôle |
|---|---|---|---|
| `proxy` | `caddy:2-alpine` | **`127.0.0.1:8080` → 80** | seul point d'entrée. Route `/api/*` vers `api`, le reste vers `web`. Ne pose **aucune CSP** (P8) |
| `web` | `node:20-alpine` | **aucun port publié** | Next.js 14, joignable uniquement par le réseau interne |
| `api` | `python:3.12-slim` | **aucun port publié** | FastAPI/uvicorn, seul service qui parle à la base et aux sources externes |
| `db` | `postgres:16-alpine` | **aucun port publié** | PostgreSQL 16, volume nommé |

**Le binding est le point de sécurité n°1 de cette topologie.** `ports: - "8080:80"` publie sur
**`0.0.0.0`** — c'est-à-dire sur tout le LAN, y compris depuis un autre poste. La forme correcte est
`"127.0.0.1:8080:80"`, et **seul le proxy** en a un. Vérification imposée avant toute preuve de
conformité : un `netstat`/`ss` montrant l'absence d'écoute hors loopback, **plus** une tentative
d'accès depuis un second appareil du réseau (CDC CA-03). Un test depuis la machine elle-même ne prouve
rien.

**Ordre de démarrage.** `db` (healthcheck `pg_isready`) → **`migrate`** (conteneur éphémère
`alembic upgrade head`, qui sort en 0 ou fait échouer la chaîne) → `api`
(`depends_on: condition: service_healthy` sur `db` et `service_completed_successfully` sur `migrate`) →
`web` → `proxy`. Le conteneur `migrate` est ce qui rend D-03 opérationnel sans migrer dans le lifespan.

**Healthchecks.** `db` : `pg_isready`. `api` : `GET /readyz` (base joignable **et** révision Alembic ==
`head`). `web` : requête sur une route servie, avec **contrôle de la taille du corps** — un `200` avec
`Content-Length: 0` est un échec (P-HTTP / LL-017 : le Site NSG a produit exactement ce faux positif).
`proxy` : requête traversante de bout en bout.

**Secrets.** Un fichier `.env` **à la racine, hors dépôt** (`.gitignore` avant le premier commit),
lu par compose. `JWT_SECRET`, `POSTGRES_PASSWORD`, les mots de passe des deux rôles applicatifs,
`TMDB_API_KEY`. Un `.env.example` versionné ne contient **que des clés vides et des commentaires** —
jamais une valeur, même bidon : un placeholder qui ressemble à un secret finit par être utilisé.
Aucune de ces variables n'est préfixée `NEXT_PUBLIC_` (§4.8). Compose utilise la forme
`${JWT_SECRET:?renseigner JWT_SECRET}` : **échec du démarrage si la variable est absente**, plutôt
qu'un repli silencieux (piège payé sur SoloGrind).

**Volumes.** `pgdata` (nommé, **jamais** un bind-mount Windows — D-02), `media` (avatars, et cache
d'images si D-19 bascule), et **rien d'autre**. Le code n'est pas monté en volume dans l'image de
production ; en développement, un bind-mount du code est acceptable **côté API uniquement**.

**Ce qui est exposé / ce qui ne l'est pas.** Exposé : `http://127.0.0.1:8080` (l'application). Non
exposé : PostgreSQL, l'API en direct, Next en direct, `/docs` et `/openapi.json` (**désactivés par un
flag explicite `ENABLE_DOCS=false` par défaut, découplé de `ENVIRONMENT`** — sur le Site NSG, le
couplage à `ENVIRONMENT=dev` laissait Swagger ouvert en permanence, relevé en audit). Aucun accès
`psql` depuis l'hôte n'est publié : on passe par `docker compose exec`.

### 7.2 Schéma

```mermaid
flowchart TB
    subgraph HOST["PC de Kevin - Docker Desktop Windows"]
        NAV["Navigateur"]
        subgraph NET["Reseau interne compose - personae_net"]
            PROXY["proxy - Caddy 2<br/>publie 127.0.0.1:8080<br/>aucune CSP posee ici"]
            WEB["web - Next.js 14<br/>App Router - TS strict<br/>middleware CSP nonce<br/>force-dynamic"]
            API["api - FastAPI + uvicorn<br/>role personae_app<br/>role personae_sync pour le sync"]
            MIG["migrate - alembic upgrade head<br/>conteneur ephemere<br/>doit sortir en 0"]
            DB[("db - PostgreSQL 16<br/>volume nomme pgdata<br/>pg_trgm")]
            MEDIA[("volume media<br/>avatars + cache images optionnel")]
        end
    end
    EXT["Sources externes<br/>TMDB - OpenLibrary ou MusicBrainz"]
    CDN["CDN images de la source<br/>uniquement si mode hotlink"]

    NAV -->|"http 127.0.0.1:8080"| PROXY
    PROXY -->|"/api/*"| API
    PROXY -->|"tout le reste"| WEB
    WEB -->|"appels serveur vers l API"| API
    API --> DB
    API --> MEDIA
    MIG --> DB
    API -->|"httpx - cle API cote serveur uniquement"| EXT
    NAV -.->|"images seulement - aucune cle - D-19"| CDN

    classDef exposed fill:#2E75B6,stroke:#0F2A52,color:#fff
    classDef internal fill:#DCE9F4,stroke:#0F2A52,color:#0F2A52
    classDef external fill:#fff,stroke:#999,color:#333,stroke-dasharray: 4 3
    class PROXY exposed
    class WEB,API,DB,MIG,MEDIA internal
    class EXT,CDN external
```

Lecture du schéma : **une seule flèche entre dans l'hôte** (le navigateur vers le proxy). Une seule
flèche pleine sort (l'API vers les sources). La flèche en pointillés navigateur → CDN d'images
**n'existe que si le mode hotlink est retenu** — c'est précisément la fuite d'IP décrite en D-19, et
elle est le seul contact direct entre le navigateur et un tiers.

---

## 8. Prévu, mais pas construit

> **Le principe, brutalement : une table vide « au cas où » n'est pas de la prévoyance, c'est de la
> dette.** Elle a un schéma que personne n'a validé contre un besoin réel, aucun test, aucun code, et
> elle sera de toute façon refaite le jour où la fonctionnalité arrive — mais entre-temps elle aura
> traversé douze migrations, alourdi chaque revue, et donné l'illusion que le travail est commencé.
>
> Une **vraie** porte ouverte est une décision qui coûte quasi rien aujourd'hui et évite une refonte
> demain : une colonne de provenance, une relation typée, une contrainte qu'on n'a pas verrouillée
> trop tôt. Une **fausse** porte ouverte est une infrastructure inutilisée.

### 8.1 Tableau des extensions du backlog

| Fonctionnalité | Où ça se branche dans le modèle proposé | Ce qu'il ne faut PAS verrouiller aujourd'hui | Ce qu'on ne pré-construit surtout PAS |
|---|---|---|---|
| **Chat public par œuvre (temps réel)** | nouvelle table `work_message(work_id, user_id, body, created_at)`, camp COMMUNAUTAIRE ; transport WebSocket sur une route dédiée du proxy | ne pas figer un modèle d'authentification incompatible avec WebSocket (le cookie `httpOnly` de D-12 fonctionne pour la poignée de main WS : c'est un bon point) ; garder un point d'entrée proxy capable de router `/ws` | **aucune table de messages, aucun WebSocket, aucun Redis pub/sub.** Le temps réel impose un état partagé entre workers : c'est une décision d'architecture entière, pas un ajout |
| **Groupes de débat privés (max 10)** | `debate_group`, `debate_member`, `debate_message` — trois tables et un modèle de permissions **par groupe**, distinct du modèle actuel (qui n'a que « moi / les autres ») | ne pas coder en dur l'hypothèse « tout contenu est public » dans les schémas de sortie : la visibilité doit rester un paramètre de la requête, pas une constante implicite | les 3 tables. Le point dur n'est pas le schéma, c'est le **contrôle d'accès transversal** — le concevoir à vide produit un modèle faux |
| **Messages privés** | `conversation`, `conversation_member`, `direct_message` | idem ; et **ne pas promettre le chiffrement de bout en bout** dans une architecture qui ne le permet pas (le serveur lit tout) | tout. Les MP ajoutent une obligation RGPD lourde : la purge Art. 17 d'un compte dans une conversation à deux est une **question de conception non résolue** (que devient le fil pour l'autre ?) |
| **Amis proches + notifications** | `follow.is_close` (colonne additive, D-05g) + une table `notification` + un canal de diffusion | ne pas figer `follow` sur une PK qui empêcherait d'ajouter des attributs (la PK composite proposée ne gêne pas) | **surtout pas un système de notifications.** C'est l'exemple canonique de fausse porte : file, préférences, dédoublonnage, lecture/non-lecture, purge — des centaines de lignes qui ne servent à rien tant que rien n'émet |
| **Épingles 48 h sur le profil** | `profile_pin(user_id, work_id, expires_at)` — 1 table, 3 colonnes | ne rien verrouiller : c'est indépendant du reste | la table. Le seul vrai point d'attention est **l'expiration** : purger par tâche planifiée (donc un ordonnanceur, D-08) ou filtrer à la lecture (`WHERE expires_at > now()`). **La lecture filtrée est la bonne réponse** et elle ne demande aucune infrastructure — à écrire maintenant, à implémenter plus tard |
| **Quiz hebdomadaire (5 questions)** | `quiz_run`, `quiz_question`, `quiz_answer`. Les questions se dérivent du catalogue **de l'utilisateur** (`collection_entry` + `review`) — la matière existe déjà dans le modèle | rien de spécifique. La génération des questions est un moteur **de règles pur** (P1), testable sans base | les tables. Et surtout pas de « générateur de questions par IA » : c'est un produit à part entière |
| **Badges** | `badge` (référence) + `user_badge` (attribution). L'attribution se **dérive** de compteurs déjà présents | ne pas dénormaliser de compteurs « pour les badges » (D-05b/c) : les badges se calculent depuis les données brutes | les tables. Un badge non gagné par personne est du code mort |
| **i18n / traduction** | deux besoins **distincts** à ne pas confondre : (a) l'interface (fichiers de chaînes côté front, aucun impact base) ; (b) le **contenu** (synopsis traduits) → `work_translation(work_id, lang, field, value)` et un paramètre `language` aux appels de source | **ne PAS coder les libellés d'interface en dur dans les composants** — c'est la seule vraie précaution, et elle est gratuite si elle est prise dès le premier écran. Conserver le paramètre de langue dans les appels source dès la V1 (il est déjà là) | la table de traduction de contenu, et tout mécanisme de détection de langue |
| **Moteur de reco autonome** | remplace le calcul de `similar` (D-05/§3.2). Un travail hors ligne écrit dans `work_relation` avec un `relation_type_code` dédié — **le modèle est déjà prêt**, c'est la meilleure porte ouverte du document | ne pas figer `similar` comme un calcul en ligne dans la couche HTTP : le passer par un **service dédié** dès la V1, pour que sa substitution soit locale | tout embedding, tout pgvector, tout entraînement. Condition d'entrée en D-08 |
| **Modération / DSA** | `report` et `admin_action_log` **existent déjà en V1** (CDC F-15) : ce sont les fondations minimales | ne pas rendre la suppression d'avis destructive et non tracée : le retrait est un **changement de statut** avec motif (RG-13), pas un `DELETE` | tout back-office de modération, tout automatisme de détection, tout rapport de transparence. **Le DSA ne s'applique pas à une instance non exposée** (CDC §8) — mais il s'applique **le jour même** de l'exposition, et c'est une charge **humaine récurrente**, pas une fonctionnalité |
| **Types de contenus 3 à 7** (vidéo, documentaire, podcast, jeu vidéo) | `INSERT` dans `work_type` + un schéma Pydantic d'attributs + un adaptateur de source + des lignes de `genre_mapping`. **Zéro migration de schéma** — c'est exactement ce que D-05 achète | ne pas coder les listes de types en dur dans le front (d'où `/meta/reference`, §3.2). Ne pas supposer qu'une œuvre a une durée, un auteur unique ou une date précise | aucun adaptateur de source non utilisé. Un adaptateur écrit sans être exercé contre l'API réelle est **faux** — la seule question ouverte d'un adaptateur, c'est ce que la source renvoie vraiment |
| **Passage SaaS / multi-tenant / exposition Internet** | voir §8.2 — ce n'est pas une fonctionnalité, c'est un changement de nature | voir §8.2 | voir §8.2 |

### 8.2 Le passage SaaS : ce qui casse, et ce qui ne casse pas

**Ce qui ne casse pas** (et c'est l'essentiel du travail) : le modèle de données, les contrats d'API, la
séparation SOURCÉ/COMMUNAUTAIRE, les migrations, la logique métier. Un déploiement multi-utilisateurs
sur un serveur n'exige **aucune refonte** de ce qui est proposé ici.

**Ce qui casse, ou change de nature** :

| Sujet | Ce qui change | Gravité |
|---|---|---|
| **Licence TMDB** | l'usage non-commercial ne couvre plus un service monétisé. Ce n'est pas un détail technique : c'est **la fondation des données du produit**. Un accord commercial se négocie, il ne se décrète pas | **RISQUE — ÉLEVÉ**, structurant. Voir Q-04 |
| **Images en hotlink** | l'IP de chaque visiteur part chez un tiers : traitement de données personnelles sans base légale. Bascule obligatoire (D-19) | ÉLEVÉ |
| **Rate-limit** | le compteur en mémoire de processus ne tient pas à plusieurs workers → Redis (condition D-08 atteinte) | MOYEN |
| **Authentification** | 30 min sans refresh ni révocation devient intenable ; un compte compromis ne peut pas être coupé | MOYEN |
| **Modération / DSA** | obligations immédiates : point de signalement, retrait des contenus illicites notifiés, motivation des décisions. Charge **humaine**, pas logicielle | ÉLEVÉ |
| **RGPD** | passage de « mes données » à « les données d'autrui » : mentions légales, politique de confidentialité, registre des traitements, DPA avec les sous-traitants, base légale du transfert d'IP | ÉLEVÉ |
| **Multi-tenant ?** | **le modèle proposé est multi-**utilisateurs**, pas multi-**tenant**.** Personae est un produit à catalogue partagé : le multi-tenant (données cloisonnées par organisation) n'a **aucun sens** ici et ne doit pas être préparé. Écrit noir sur blanc pour que personne n'ajoute une colonne `tenant_id` « au cas où » | — |
| **GATE PRODUCTION** | 15 exigences bloquantes avec titulaires nommés. Aucune n'est satisfaite par une V1 loopback, **et ce n'est pas un défaut** : c'est la définition du gate | — |

**Le point le plus important de cette section** : la V1 ne doit **rien** faire pour préparer le SaaS,
sauf ne pas se fermer les portes listées ci-dessus. Chaque heure passée à « préparer le SaaS » sur une
application locale est une heure prise à la seule chose qui décidera de l'existence du SaaS : est-ce
que Kévin utilise Personae tous les jours ?

---

## 9. Questions d'arbitrage pour Kévin

> Aucune de ces questions ne peut être tranchée par l'Architecte, le Chef Dev ou le Général. Chacune
> est fermée, avec ses options et ma recommandation motivée.

**Q-01 — Quel 2e type de contenu en V1 : Livres (OpenLibrary) ou Musique (MusicBrainz) ?**

| Critère d'architecte | Livres / OpenLibrary | Musique / MusicBrainz |
|---|---|---|
| Hiérarchie de contenance | **Œuvre → Édition**, 2 niveaux — structurellement proche de Série → Saison → Épisode. Exerce `work_relation` sans le sur-solliciter | **Artiste → Album → Piste**, 3–4 niveaux (release-group / release / recording). Exerce le modèle à fond dès la V1 : bon test de robustesse, mais **charge de mapping bien supérieure** |
| Promesse transversale du produit | **forte** : la relation *adaptation* livre ↔ film est démontrable dès la V1, et c'est exactement ce que montrent les maquettes (« Si vous avez aimé … découvrez aussi » vers un Livre) | moyenne : le lien film ↔ bande originale existe, mais il est moins lisible pour un premier utilisateur |
| Visuels (les maquettes sont des grilles d'affiches) | couvertures servies par un service de couvertures d'OpenLibrary — **couverture inégale, à vérifier** | MusicBrainz **ne sert pas les pochettes** : elles viennent d'une source distincte (Cover Art Archive) → **une source de plus à intégrer en V1** |
| Licence / trajectoire SaaS | API ouverte, non conçue pour un usage bulk/commercial [CDC §8] | **cœur en CC0** [CDC §8] — la situation la plus sûre juridiquement |
| Vocabulaire de genres (`genre_mapping`, D-05e) | `subjects` en texte libre, par milliers → **gros travail de correspondance** | tags/genres communautaires → même problème, ampleur comparable |

> ⚠️ Les points « visuels » ci-dessus sont des **hypothèses à vérifier à la source avant gel**, pas des
> faits établis. Je ne les présente pas comme prouvés.

**Ma recommandation : Livres / OpenLibrary**, pour trois raisons d'architecture — la hiérarchie à
2 niveaux valide le modèle polymorphe sans mobiliser d'emblée le cas le plus complexe ; l'adaptation
livre ↔ film prouve la promesse transversale du produit dès la V1 ; et une seule source suffit
(là où la musique en demande deux avant d'avoir la première pochette).
**Le critère qui inverse ma réponse** : si le SaaS commercial est un horizon **court** (< 12 mois), la
musique devient préférable, parce que CC0 supprime un risque juridique là où OpenLibrary et TMDB en
ajoutent chacun un.

**Q-02 — Images : hotlink vers le CDN de la source, ou copie locale ?**
Options : (a) hotlink ; (b) copie locale ; (c) hotlink maintenant avec bascule ultérieure.
**Ma recommandation : (c)** — hotlink en V1, la porte étant déjà ouverte par les deux colonnes
`poster_url` / `poster_path` (D-19). Aucune copie d'actifs tant que les conditions d'utilisation n'ont
pas été relues à la source, et bascule automatique sur l'un des 4 critères listés en D-19.

**Q-03 — Portée de la purge Art. 17 sur les avis publics : suppression dure ou pseudonymisation ?**

| | (a) Suppression dure des avis | (b) Pseudonymisation (avis conservé, auteur remplacé par « compte supprimé ») |
|---|---|---|
| Juridique | la plus sûre : plus rien à rattacher à la personne | défendable **si** la pseudonymisation est irréversible ; mais un avis long et personnel peut rester **ré-identifiant** par son contenu même. Le RGPD ne reconnaît pas comme anonyme une donnée encore ré-identifiable |
| Produit | les notes moyennes baissent en nombre d'avis ; un fil de discussion perdrait des messages | conserve la valeur collective du catalogue |
| Technique | `ON DELETE CASCADE`, testable en une requête, preuve simple | l'avis survit dans une table COMMUNAUTAIRE sans propriétaire → il faut un état « orphelin » et décider qui peut le modifier ou le supprimer ensuite |
| Coût aujourd'hui | **nul** : pas de débats en V1, donc aucun fil à trouer | non nul : cas supplémentaires partout |

**Ma recommandation : (a), suppression dure**, et la raison est datée : **tant qu'il n'y a ni débats ni
messages privés, (a) ne coûte rien et donne la garantie la plus forte**. La question se rouvrira le jour
où un fil de discussion existe — et à ce moment-là elle sera un vrai arbitrage, avec des utilisateurs
réels. Décider aujourd'hui la solution la plus protectrice est gratuit ; l'inverse ne l'est pas.

**Q-04 — Usage commercial futur : que fait-on de la contrainte TMDB ?**
TMDB est [CDC §8, sourcé] gratuit en usage **non-commercial** avec attribution ; un usage commercial
demande un accord. Options : (a) V1 locale non commerciale, question repoussée **explicitement** avec
un point de contrôle écrit avant toute monétisation ; (b) négocier l'accord dès maintenant ; (c) choisir
d'emblée des sources compatibles commercialement (donc renoncer aux films/séries en V1, ce qui vide le
produit de son cas d'usage principal).
**Ma recommandation : (a)**, avec deux conditions qui la rendent non-négligente : (1) le point de
contrôle est **écrit dans le GATE PRODUCTION** de ce projet, comme point bloquant nommé ; (2) le code
isole l'accès aux sources derrière un **adaptateur** (une interface, une implémentation par source), de
sorte que remplacer TMDB reste un travail borné et non une réécriture. Cet isolement est déjà dans
l'architecture proposée — il ne coûte rien de plus.

**Q-05 — Que signifient les « droits d'écriture niveau 3 » et « l'accord super admin » du brief ?**
`ex.txt` §API mentionne « l'API aura les droit d'écriture au niveau 3 (écriture vlogue) » et « aucune
modification dans le code ne sera accepter sans accord super admin ». **Ces phrases n'ont pas de
traduction technique déterminable** : aucune échelle de niveaux n'est définie ailleurs dans le
document, et « modification dans le code » relève du processus de développement, pas d'un modèle de
permissions applicatif. **Je n'ai rien inventé.** Options : (a) ces phrases décrivent la règle déjà
formalisée en D-10 (le sync ne touche jamais le contenu utilisateur) et il n'y a rien de plus à
implémenter ; (b) elles décrivent un modèle de permissions à plusieurs niveaux qu'il faut spécifier ;
(c) elles décrivent un processus de validation humaine des changements de code, hors périmètre produit.
**Ma recommandation : (a)** — D-10 couvre l'intention lisible et vérifiable du texte. Si Kévin visait
(b), il faut une spécification, pas une interprétation.

**Q-06 — Échelle de notation : 0–10 avec une décimale (maquettes) ou 0,5–5 étoiles (hypothèse du CDC) ?**
Les maquettes tranchent : `note: 9.2 / 8.7 / 7.8`, étoiles **dérivées** par `Math.round(note/2)`
[PROUVÉ 19/08]. Le CDC marque RG-10 `[INCONNU]`. Les deux ne peuvent pas coexister.
**Ma recommandation : 0–10 avec une décimale**, avec les étoiles comme affichage dérivé (P1). Motif :
c'est ce que les maquettes implémentent déjà, la granularité est plus fine, et le stockage
`NUMERIC(3,1)` accueille aussi une échelle en 5 étoiles si Kévin change d'avis — **le choix inverse ne
serait pas réversible** sans perte de précision. Si Kévin retient 5 étoiles, RG-10 est confirmé, les
maquettes sont corrigées, et le stockage reste identique.

**Q-07 — Qui remplit les thèmes et la « sélection de la semaine » ?**
Options : (a) le super admin, à la main, régulièrement (charge récurrente, réaliste pour un usage
personnel) ; (b) une heuristique (« mieux notées des 30 derniers jours »), avec un libellé honnête ;
(c) les blocs ne s'affichent pas tant qu'ils sont vides.
**Ma recommandation : (c) comme comportement système par défaut** (c'est déjà l'état dégradé E-13) et
**(a) comme usage** — les thèmes sont un geste éditorial, c'est leur intérêt. **(b) est le piège** :
appeler « Sélection de la semaine » un tri automatique, c'est promettre un travail humain qui n'existe
pas.

**Q-08 — Qui peut corriger une métadonnée fausse ?**
Options : (a) le super admin seul (cohérent avec RG-24 du CDC) ; (b) tout utilisateur, avec
modération ; (c) personne, on subit la source.
**Ma recommandation : (a)** en V1. (b) transforme Personae en produit collaboratif — ce qui demande
historique, réversion et modération : un autre produit, à décider en tant que tel. (c) est intenable :
une date fausse sur une œuvre notée est visible et irritante.

**Q-09 — Gel de périmètre DS-009.**
Question de commandement, pas d'architecture, mais elle conditionne tout le reste : **DS-009 fixe un
seul chantier actif jusqu'au 21/09/2026, le Site Web NSG.** Personae en serait un second. Options :
(a) Personae reste au cadrage, aucune ligne de code avant le 21/09 ; (b) DS-009 est explicitement
amendé par Kévin ; (c) le Site Web NSG est gelé au profit de Personae.
**Aucune recommandation d'architecte ici** — c'est un arbitrage de priorité qui appartient à Kévin.
Je signale seulement qu'aucune des trois n'est neutre, et que la pire des quatre serait de démarrer
Personae sans trancher : deux chantiers ouverts, aucun fini.

---

## 10. Récapitulatif des risques

| # | Risque | Gravité | Où c'est traité |
|---|---|---|---|
| R-01 | Licence TMDB non commerciale : bloque la trajectoire SaaS annoncée | **ÉLEVÉE** | Q-04, §8.2, D-19 |
| R-02 | `genre_mapping` non rempli → Explorer inutilisable dès le 2e type. Charge éditoriale manuelle sous-estimée | **ÉLEVÉE** | D-05e |
| R-03 | Clé API dans le bundle front si `NEXT_PUBLIC_` est utilisé par inadvertance | ÉLEVÉE si ignoré | §4.8 |
| R-04 | JSONB devient un dépotoir si la règle « filtré ⇒ colonne » n'est pas tenue | MOYENNE | §2.1 |
| R-05 | Volume PostgreSQL sur Docker Desktop Windows : bind-mount interdit, I/O lentes | MOYENNE | D-02 |
| R-06 | `GRANT` non versionnés : la garantie D-10 disparaît silencieusement après un `pg_restore` | MOYENNE | D-10, §6.5 |
| R-07 | `BackgroundTasks` sans garantie d'exécution ; exception avalée si non capturée | MOYENNE | D-17 |
| R-08 | Cycles dans `work_relation` (table auto-référentielle sans garde-fou naturel) | MOYENNE | §2.1 |
| R-09 | Faux CONFORME au `curl` : `200` avec corps vide (piège payé sur le Site NSG) | MOYENNE | D-13, §7.1 |
| R-10 | Écart au pattern P4 (tests PostgreSQL au lieu de SQLite) : à valider par le Chef Dev | FAIBLE | D-21 |
| R-11 | Écart au pattern P2 (cookie `httpOnly` au lieu de Bearer) : à valider par le Chef Dev | FAIBLE | D-12 |
| R-12 | Périmètre : feature creep. Le risque n°1 du projet n'est pas technique | **ÉLEVÉE** | §8, Q-09 |

---

*Architecte Logiciel — Division Dev, armée NSG. Document de PROPOSITION du 19/08/2026.*
*Aucune ligne de code n'existe sur ce projet. Rien de ce qui est décrit ici n'est en place.*
*Prochaine étape : arbitrage de Kévin sur Q-01 à Q-09, puis révision de cet ADR avant tout ordre de production.*






