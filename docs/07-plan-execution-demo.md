# 07 — Plan d'exécution de la DÉMO Personae

> **Établi le 30/08/2026**, sur GO de Kévin. Prolonge `03-plan-de-production.md` (qui reste le plan
> **organisationnel** : phases, divisions, qui fait quoi) — celui-ci est le plan **opérationnel** :
> lot par lot, avec **une porte de vérification par lot**, comme demandé.
> **P-VERITE : au 30/08/2026, zéro ligne de code applicatif existe.** Tout ce qui suit est à faire.
> Aucune date calendaire n'est promise. Charges en sessions de travail, estimations révisables.

---

## 0. Décisions de Kévin du 30/08/2026 — actées

| # | Décision | Conséquence directe |
|---|---|---|
| **D-7** | **GO de construction donné.** « Passe à la prod de la démo » — en partant des maquettes HTML existantes. Exigences posées : **tout planifier pour ne rien oublier**, et **vérifier à chaque étape** | Ce document. Chaque lot porte une porte de vérification avec preuve exigible (§3) et un registre récapitulatif (§5) |
| **D-8** | **PI : NSG détient** le code, le nom « Personae » et l'identité visuelle. Le commanditaire est **client**, pas propriétaire | Q-15 close. Q-17 : NSG sera **responsable de traitement** s'il exploite (pas sous-traitant → pas de DPA, mais mentions légales et registre à son nom). Q-18 : **NSG** porte la relation TMDB/OpenLibrary au passage commercial. ⚠️ Q-16 (cadre contractuel écrit) **reste ouverte** — voir §6 |
| **D-9** | **Données de démo : option A** — jeu figé hybride, import unique puis gel, démo 100 % hors ligne | Lot L5 entier. L'ADR **D-15 (import paresseux)** devient inapplicable en démo → révision obligatoire (L1) |
| **D-10** | **Identité visuelle : à décider avec le commanditaire** | Conséquence d'architecture : le logo doit avoir **un seul point de substitution** dans tout le code (composant `<Logo/>` + token). Changer d'identité doit coûter une ligne, pas une reprise des 9 écrans. Décision inscrite à l'ordre du jour de la démo (`06-perimetre-DEMO.md` §8) |

---

## 1. Point de départ — ce qui existe VRAIMENT [PROUVÉ 30/08/2026]

| Actif | État réel | Réutilisable ? |
|---|---|---|
| **9 maquettes HTML** (+1 print, +1 standalone) | **React 18 UMD + Babel standalone chargés depuis unpkg**, JSX compilé dans le navigateur. Styles = **objets JS inline**, `grep -c 'class='` → **0** sur les 10 fichiers. Polices Playfair Display + Inter via Google Fonts | **Le JSX : oui, largement.** Les styles : à systématiser (§2.2) |
| **Visuels** | **`<img>` → 0. `<svg>` inline → 175.** Les jaquettes sont **dessinées en SVG**, pas des images importées | **Oui — et ça résout Q-07 de fait** (§2.4) |
| **Responsive** | `min-width: 1440px` sur **10/10** fichiers. Aucune adaptation mobile/tablette | Assumé desktop pour la démo (§2.3) |
| **Navigation** | **Inexistante entre écrans** — chaque maquette est une île (`05-analyse-maquettes-et-DA.md` §2.2) | À construire intégralement (L7) |
| **Chiffres affichés** | **En dur, et incohérents entre écrans** (124 / 127 / 342 pour la même donnée — §2.6 de l'analyse) | **À supprimer intégralement.** Tout chiffre vient de la base (CA-D3) |
| **ADR** `02-architecture-proposee.md` | Complet, D-01→D-21. Stack : FastAPI + SQLAlchemy 2.0 async + Pydantic v2 · PostgreSQL 16 · Alembic · monorepo · Next.js 14 App Router · JWT cookie httpOnly · reverse proxy · FTS + trigram | **Oui, sauf 2 décisions périmées** (§2.1) |
| **Code applicatif** | **RIEN** | — |

---

## 2. Corrections préalables — à traiter AVANT le premier commit

### 2.1 Deux ADR sont périmées par les décisions du 19-30/08 — elles doivent être révisées

L'ADR a été écrite à 14 h 40 le 19/08 ; les décisions « démo » sont tombées à 15 h 00. Elle n'a jamais
été repassée dessus. Deux décisions structurantes sont désormais **en contradiction directe** avec le
périmètre validé :

| ADR | Ce qu'elle dit | Pourquoi c'est mort | Révision |
|---|---|---|---|
| **D-15** — import paresseux à la demande | L'API interroge la source pendant la recherche ; l'import a lieu à l'ouverture d'une fiche | **D-9 impose un jeu figé et une démo 100 % hors ligne.** Un appel réseau sur le chemin nominal est exactement le risque écarté (Q-12/C) | **Import = opération d'amorçage HORS ligne de démo**, exécutée une fois par l'admin, puis **gelée**. Le chemin nominal de la démo ne sort jamais du réseau. Le mécanisme paresseux est conservé au code mais **désactivé par configuration** (`IMPORT_MODE=frozen`), et redevient le mode de production |
| **D-19** — hotlink des images vers le CDN de la source | Pas de copie d'actif, `img-src` ouvert au CDN | **Sa propre condition de bascule n° 3 (« besoin hors ligne réel ») est remplie** par D-9. Et D-6 (« libres de droit ») exclut de rediffuser les affiches | **Zéro image tierce.** Jaquettes SVG maison (déjà faites, §2.4) + visuels libres vérifiés stockés localement. **`img-src 'self' data:`** — la CSP la plus stricte, gratuitement |

> **Porte V-1 (bloquante)** : l'ADR est republiée en **v1.1** avec D-15 et D-19 révisées et un bandeau de
> traçabilité. Preuve : un `grep` sur le fichier renvoie les deux entrées de révision datées.

### 2.2 Les styles : le vrai coût du portage

Les maquettes n'ont **aucune classe CSS** — chaque couleur, chaque espacement est un littéral répété
dans des objets JS, 9 fois. L'analyse HUMAN parle de « 7 tokens répliqués 9 fois ». Deux voies :

| Voie | Coût | Verdict |
|---|---|---|
| Porter les styles inline tels quels | Le plus rapide au premier écran | **Écartée.** Une correction de couleur = 9 fichiers ; le standard P-DA v2 (tokens 3 niveaux) devient inatteignable ; c'est la dette qu'on paie deux fois |
| **Extraire en tokens + Tailwind (pattern armée)** | +1 session au démarrage | **Retenue.** Les tokens sortent du code réel des maquettes (ils y sont déjà, dupliqués) — c'est de l'extraction, pas de la création |

Palette relevée dans le code : fond `#0B132B` · texte `#F0E6E6` · accent cuivre `rgba(233,177,166,…)` ·
typographie Playfair Display (titres) + Inter (texte). **La DA n'est pas à inventer : elle est à extraire.**

### 2.3 Responsive : décision assumée

`min-width: 1440px` partout. Pour une démo présentée sur un écran de bureau, **c'est acceptable et on
l'assume par écrit**. Le responsive est inscrit au **backlog de production**, pas bricolé à la va-vite.
Ce qui est exigé en démo : que la fenêtre de présentation soit ≥ 1440 px — vérifié à la répétition générale.

### 2.4 Q-07 (visuels) est résolue par le code existant

Les maquettes n'affichent **aucune image tierce** : les jaquettes sont des **SVG dessinés**. La politique
« V-C jaquettes maison » n'est donc pas un chantier à ouvrir, c'est un existant à conserver. Conséquences :
zéro risque de droit d'image en démo, zéro requête sortante, CSP stricte gratuite.
**Seule dépendance réseau restante côté front : les Google Fonts** — à internaliser (L9).

---

## 3. Le plan — 13 lots, 13 portes de vérification

> Règle générale (exigence de Kévin) : **aucun lot n'est déclaré fini sans sa preuve exécutée**.
> Une case cochée sans preuve est un mensonge de statut (LL-012). Toute preuve est une **commande dont
> la sortie est collée** au registre §5, jamais une affirmation.

### L0 — Préflight environnement *(0,5 session · titulaire : Bastien)* ✅ **EXÉCUTÉ le 30/08/2026**
Docker Desktop up, ports libres, aucun conflit avec les autres stacks du poste.
**Porte V-0** : `docker ps` répond · ports vérifiés libres · si Docker est HS →
**ticket P-ENV ouvert dans `ARMEE/GENERAL/tickets-env.md`, et le lot suivant ne démarre pas** (LL-013 : 3 semaines perdues).

**Résultat — preuve exécutée, voir §8 :** Docker Desktop **UP** (v29.6.2). **Le port 3000 est OCCUPÉ** par
`sologrindfull-app-1`. 8000, 5432, 8080, 5173, 8081 sont libres.

**Plan d'adressage arrêté en conséquence** (à figer dans le `docker-compose.yml` du lot L3) :

| Service | Port hôte | Justification |
|---|---|---|
| `web` (Next.js) | **3001** | 3000 est pris par SoloGrind. On ne débranche pas une stack existante pour prendre son port |
| `api` (FastAPI) | **8000** | Libre |
| `proxy` | **8080** | Libre — point d'entrée réel de la démo |
| `db` (PostgreSQL) | **non publié** | Accessible uniquement depuis le réseau Docker interne. C'est la position la plus stricte, elle ne coûte rien, et elle immunise contre tout conflit futur sur 5432 (SoloGrind fait déjà ce choix) |

**Tous les bindings sur `127.0.0.1` uniquement** (CA-03) — jamais `0.0.0.0`, qui exposerait la démo au réseau local.

### L1 — Gel des décisions et révision de l'ADR *(0,5 session · Théo + Antoine)*
Réviser D-15 et D-19 (§2.1) · appliquer les défauts des questions restantes (§6) · geler le CDC v1.1 ·
matrice de traçabilité F ↔ CA.
**Porte V-1** : ADR v1.1 publiée, les 2 révisions repérables par `grep` · CDC gelé, aucune fonction sans CA associé.

### L2 — Direction Artistique complète *(1,5-2 sessions · Jade + Chloé, appui tokens Ines, verdict Max)*
Standard **P-DA v2 (10 points)**, dérivée du code réel : tokens 3 niveaux (global → sémantique → composant),
états hover / focus / active / disabled, bibliothèque de composants (les 7 variantes de carte relevées par
l'analyse **fusionnées en un seul composant paramétré**), motion, iconographie, do/don't, AA intégrée.
**+ contrainte D-10 : le logo est un composant unique `<Logo/>` alimenté par un token** — un seul point à changer.
**Porte V-2 (bloquante — P-DA)** : `docs/DIRECTION-ARTISTIQUE.md` couvre les 10 points · **verdict anti-IA de Max : PROPRE** ·
**validation explicite de Kévin**. ⛔ **Aucune ligne de front avant cette porte.**

### L3 — Socle repo + devops *(1-1,5 session · Alexis)*
Monorepo git initialisé · `docker-compose.yml` (db, api, web, proxy) avec **healthchecks réels** ·
`.env.example` + secrets **hors dépôt** · `.gitignore` · Alembic initialisé · **CI qui tourne vert**
(lint + tests + build) · stratégie de rollback d'image.
**Porte V-3** : `docker compose up` → **tous les services `healthy`** (pas `running` : `healthy`) ·
CI verte, run affiché · `git log` non vide · **recherche de secrets sur l'arbre versionné → 0 résultat**.

### L4 — Schéma de données et migrations *(1-1,5 session · Romain)*
Modèle polymorphe œuvres (film / série / livre) selon ADR §2 · personnes, crédits, genres · comptes,
avis, collection, follows · **schéma de purge RGPD conçu dès maintenant** (suppression dure, §6) ·
tables de référence, index, contraintes d'unicité nommées.
**Porte V-4** : `alembic upgrade head` → OK · **`alembic downgrade base` → OK** · `upgrade head` de nouveau → OK.
**Une migration non réversible est un échec de lot**, pas un détail.

### L5 — Constitution du jeu de démo *(2-3 sessions · Romain — LE lot critique)*
Sélection éditoriale de **~40 œuvres** (~25 films/séries + ~15 livres) dont **6 à 8 paires livre ↔ adaptation**
· ~30 personnes (acteurs + auteurs) avec les croisements réels · 4 comptes fictifs · 60-80 avis à
distributions plausibles · **textes réécrits maison** (RG-27 : jamais copiés) · jaquettes SVG ·
`genre_mapping` **borné au jeu** (B-09) · le tout **versionné dans le dépôt** et rejouable.
**Porte V-5 (la plus stricte)** :
1. `seed` exécuté **deux fois** → **état final identique** (hash de contrôle sur les tables) ;
2. **script d'intégrité vert** : aucune œuvre sans genre, aucun avis orphelin, aucune paire livre ↔ film cassée, aucune moyenne recalculée divergente ;
3. **relecture factuelle humaine** des 40 œuvres (année, domaine, auteur / réalisateur) — **zéro erreur tolérée** (un Bergman rangé en « Livre » est disqualifiant devant le commanditaire) ;
4. contrôle anti-copie : aucun résumé identique à sa source.

### L6 — API backend *(2-3 sessions · Romain)*
Auth JWT cookie httpOnly · `works` / `persons` / `search` (FTS + trigram) · `reviews` / `collection` /
`follows` · reco par similarité (F-10, **zéro IA**) · `admin` · endpoints RGPD (schéma prêt, activation
conditionnelle) · **`IMPORT_MODE=frozen` par défaut** (§2.1) · états dégradés.
**Porte V-6** : `pytest` **vert** sur PostgreSQL jetable (pas SQLite — ADR D-21) · chaque endpoint du
contrat §3 de l'ADR répond avec le payload figé · **contrôle négatif** : un appel non authentifié sur
une route protégée renvoie 401, prouvé.

### L7 — Front : socle et navigation *(1,5-2 sessions · Ines)*
Next.js 14 App Router · layout et chrome applicatif · **la navigation entre écrans, qui n'existe dans
aucune maquette** · auth (login / logout / session) · tokens DA appliqués · **états vides, chargement,
erreur, et destination manquante** (« prévu — hors démo », jamais une 404 brute ni un bloc vide menteur).
**Porte V-7** : **exécution réelle prouvée en jsdom** sur le code servi (LL-009 — pas une compilation qui
passe : un rendu qui s'exécute) · **preuve d'échappement XSS** (un avis contenant `<script>` s'affiche
en texte) · **zéro erreur console** · tous les liens du chrome mènent quelque part.

### L8 — Front : les 9 écrans *(2-3 sessions · Ines)*
Portage des maquettes sur la DA validée, branchés sur l'API : Accueil · Explorer · Fiche Œuvre ·
Fiche Personne · Collection · Profil · (Débats et Quiz : **écrans « hors démo » assumés**, pas supprimés).
**Règle dure : aucun chiffre en dur. Aucun. Chaque compteur, chaque moyenne, chaque distribution sort d'une requête.**
**Porte V-8 (CA-D3)** : **contrôle croisé écran par écran** — pour chaque compteur affiché sur Accueil,
Fiche, Collection et Profil, la valeur affichée est comparée à la requête SQL équivalente. **Une seule
divergence bloque le lot** (c'est le défaut n° 1 des maquettes, et le commanditaire le verra).

### L9 — Autonomie hors ligne *(0,5-1 session · Ines + Alexis)*
**Internalisation des Google Fonts** (Playfair Display + Inter servies en local — dernière dépendance
réseau du front) · aucun CDN · CSP `img-src 'self' data:` · `default-src 'self'` · vérification qu'aucun
appel sortant ne subsiste.
**Porte V-9** : **réseau physiquement coupé**, la démo se déroule **intégralement** · onglet réseau : **zéro
requête vers un domaine tiers** · les polices s'affichent correctement (pas de repli système silencieux).

### L10 — Audit cybersécurité bloquant *(1-2 sessions · Viktor — déclenché d'office, P-D1)*
OWASP Top 10 · **gate P-SEC-DATA complet dès le loopback** (DS-004) · matrice de surface exhaustive
(LL-008) · contrôle négatif · parcours dégradé sans JS.
**Porte V-10 (bloquante, non contournable — Général compris)** : verdict à **deux colonnes** — `loopback`
= CONFORME exigé · `exposé` = **NON AUDITÉ**, écrit tel quel. **Toute faille CRITIQUE ou MAJEURE arrête
tout**, correction puis **re-audit**.

### L11 — QA, accessibilité, humanisation, Client Devil *(2-3 sessions)*
Lucie : les CA du CDC applicables + **CA-D1 → CA-D5** du scénario, cas limites (double avis, réseau coupé,
compte supprimé, données manquantes) · Léa : **AA en analyse statique**, contrastes chiffrés sur fond réel
composé · Max : anti-IA sur écrans réels · Chloé : repasse copy (messages d'erreur et états vides en
français réel) · **Marc : verdict en conditions de démo**, le scénario lui est déroulé.
**Porte V-11** : rapport QA par CA · rapport a11y AA (mention « non vérifié en conditions réelles » tant
que non affiché en navigateur) · verdict anti-IA PROPRE · **Client Devil : VALIDÉ ou SOUS RÉSERVE documenté.
REFUSÉ = correction avant remise.**

### L12 — Remise de la démo *(1-1,5 session)*
Bastien : déploiement local final + **preuve de vie P-VIVANT** (`docker ps` + smoke) · Tom : sonde smoke
(**P-HTTP : code + taille du corps + marqueur de contenu**, jamais un 200 nu) · Élise : **runbook de démo**
(démarrage, arrêt, reset, conduite à tenir si incident **pendant** une présentation) ·
**RÉPÉTITION GÉNÉRALE** : scénario `06-perimetre-DEMO.md` déroulé de bout en bout, **hors ligne, chronométré, devant Marc**.
**Porte V-12** : **reset / reseed exécuté et prouvé deux fois de suite avec état final identique** (CA-D2) ·
déroulé complet **≤ 15 min** (CA-D5) · zéro erreur visible, zéro erreur console · runbook exécuté par
quelqu'un qui ne l'a pas écrit.

---

## 4. Les 4 portes réellement bloquantes

Les 13 portes se vérifient toutes. **Quatre arrêtent le chantier si elles échouent** — personne ne les outrepasse :

| Porte | Pourquoi elle est dure |
|---|---|
| **V-2 — DA validée** | P-DA : aucun front avant. Coder les écrans sur une DA non figée, c'est les recoder |
| **V-5 — intégrité du jeu de démo** | Le public est un partenaire qui connaît le produit. Une incohérence de données tue la démo plus sûrement qu'un écran moche |
| **V-10 — audit cyber** | Faille CRITIQUE / MAJEURE = arrêt. Doctrine armée, non négociable |
| **V-12 — répétition générale hors ligne** | Une démo jamais répétée n'est pas une démo, c'est un pari |

---

## 5. Registre de vérification — à remplir avec les preuves, pas avec des coches

| Lot | Porte | Preuve exigible (commande / sortie) | Vérifié par | État |
|---|---|---|---|---|
| L0 | V-0 | `docker ps` + ports libres | Kévin/CC | ✅ **30/08** — voir §8. Docker UP v29.6.2 · **3000 occupé** → web sur **3001** |
| L1 | V-1 | `grep` des 2 révisions ADR + CDC gelé | Kévin/CC | ✅ **30/08** — ADR v1.1 (D-15, D-19 révisées), CDC v1.2 gelé |
| L2 | V-2 | DA 10 points + verdict Max + **validation Kévin** | Kévin/CC | ✅ **30/08 — VALIDÉE PAR KÉVIN.** DA gelée, 3 corrections AA appliquées |
| L3 | V-3 | tous services `healthy` + CI verte + 0 secret versionné | Kévin/CC | ✅ **30/08** — 2/2 healthy, CI verte, `.env` non suivi |
| L4 | V-4 | `upgrade` → `downgrade base` → `upgrade` | Kévin/CC | ✅ **30/08** — cycle complet + **7 contrôles négatifs rejetés** |
| L5 | V-5 | double seed identique + intégrité verte + **relecture factuelle** | Kévin/CC | 🟡 **30/08 — mécanique prouvée sur un jeu PROVISOIRE.** Kévin fournira son propre jeu (D-11) : la porte se rejouera dessus |
| L6 | V-6 | `pytest` vert sur PG jetable + contrôle négatif 401 | Kévin/CC | ✅ **30/08** — 32 tests d'intégration + 7 unitaires, contrôles négatifs verts |
| L7 | V-7 | exécution réelle + preuve XSS + 0 erreur console | Kévin/CC | ✅ **30/08** — navigateur, 0 erreur console, XSS échappé |
| L8 | V-8 | **contrôle croisé des chiffres, écran par écran** | Kévin/CC | ✅ **30/08** — 40 œuvres comparées, **aucun écart** |
| L9 | V-9 | **réseau coupé** : déroulé complet, 0 requête tierce | Kévin/CC | 🟡 **BLOQUÉ — 3 requêtes tierces** (les polices). Décision de Kévin requise |
| L10 | V-10 | verdict 2 colonnes, CRITIQUE / MAJEURE = 0 | Viktor | ⬜ |
| L11 | V-11 | rapports QA + a11y + anti-IA + verdict Marc | Lucie / Léa / Max / Marc | ⬜ |
| L12 | V-12 | **double reset identique** + déroulé ≤ 15 min hors ligne | Élise / Bastien / Tom | ⬜ |

**Charge totale estimée : ~15-21 sessions.** Ce n'est pas une date. À 2-3 sessions par semaine en période
chargée (alternance + BTS + rentrée ENI), c'est un chantier de plusieurs semaines.

---

## 6. Ce qui reste ouvert — défauts appliqués sauf objection de Kévin

Ces points ne bloquent aucun lot. **Ils sont appliqués tels quels si Kévin ne dit rien**, et inscrits ici pour qu'aucun ne passe en douce :

| Q | Défaut appliqué | Réversible ? |
|---|---|---|
| **Q-06** notation | **/10 au pas de 0,1**, stocké `NUMERIC(3,1)` — c'est ce que ses maquettes affichent (9.2 / 9.0 / 8.9) | Oui vers des étoiles ; l'inverse non |
| **Q-04** section « API » du brief | **Lecture A** : API backend interne à permissions strictes + reco par similarité SQL. **Aucun moteur autonome, aucune IA** | Oui — chantier séparé, Mia reste en sommeil |
| **Q-07** visuels | **Jaquettes SVG maison** — déjà dans les maquettes (§2.4) | Sans objet |
| **Q-08** purge RGPD | **Suppression dure**, conçue au schéma dès L4, activée avant tout compte réel | Le schéma est le point de non-retour : c'est pour ça qu'il se décide maintenant |
| **Q-09 / Q-10** éditorial, correction de métadonnée | **Super admin seul**, corrections tracées par champ, protégées du refresh | Oui |
| **Q-11** échéance de la démo | **[INCONNU]** — calibrera la répétition générale, sans bloquer | — |
| **Q-13** acte TMDB commercial | **« Aucun revenu ni exposition commerciale sans accord écrit TMDB préalable »** — position par défaut, sans objet en démo non commerciale | — |

### Le seul point qui reste vraiment ouvert : Q-16 — le cadre contractuel

D-8 tranche **qui possède** (NSG). Ce qui n'est écrit nulle part : **le périmètre convenu avec le client,
la contrepartie, et l'échéance.** Aucun document contractuel n'existe au dossier [INCONNU 30/08].

Ce n'est pas bloquant pour construire — **ça le devient au moment où le client attend quelque chose que
personne n'a écrit.** Les garde-fous anti-feature-creep de `01-perimetre-V1.md` §5 ne valent que si le
périmètre est **opposable**. Une page suffit : périmètre démo, ce qui n'y est pas, contrepartie, PI à NSG.
**Elle peut être rédigée dès que Kévin le décide.**

---

## 7. Risques opérationnels de ce plan

| # | Risque | Parade inscrite |
|---|---|---|
| R-01 | **Docker Desktop tombe** (précédent : 3 semaines perdues, LL-013) | Porte V-0 en préflight de chaque reprise · ticket P-ENV obligatoire · le chantier ne démarre pas sur environnement non prouvé |
| R-02 | **Le jeu de démo dérape en temps** (L5 sous-estimé : sélection éditoriale + réécriture + vérification factuelle de 40 œuvres, c'est du travail humain) | Ordre de sacrifice pré-décidé : descendre à ~25 œuvres / 4 paires livre ↔ film **avant** de rogner sur l'intégrité. On ne sacrifie jamais V-5 |
| R-03 | **Le portage des styles s'éternise** (0 classe CSS, 9 fichiers de styles inline) | Extraction des tokens **une seule fois** en L2, avant tout écran · 7 variantes de carte fusionnées en 1 composant paramétré |
| R-04 | **Feature creep venu du client** (il découvre la démo et demande les débats) | Réponses préparées, `06-perimetre-DEMO.md` §7 · règle 1 pour 1 : rien n'entre sans que quelque chose sorte |
| R-05 | **Site Web NSG re-mobilise** (DS-010 : 2 chantiers actifs assumés) | Personae passe en **pause déclarée** par écrit — jamais deux chantiers dégradés en parallèle |
| R-06 | **Sous-agents qui « terminent » sans livrer** (LL-003 / LL-010) | Spawns synchrones · contrôle sur preuve disque avant toute validation de porte |
| R-07 | **Une porte cochée sans preuve** | Le registre §5 exige une **sortie de commande collée**, pas une affirmation. C'est LL-012 appliquée à ce chantier |

---

*Plan d'exécution établi le 30/08/2026 sur GO de Kévin (D-7). Il s'exécute lot par lot, porte par porte.
Rien n'est construit à ce jour.*


---

## 8. Journal des vérifications exécutées

> **La règle de Kévin appliquée à la lettre : une porte n'est franchie que par une sortie de commande collée.**
> Ce journal est le seul endroit où une porte peut être déclarée franchie. Pas de coche sans preuve datée.

### V-0 — Préflight environnement · 30/08/2026 · ✅ FRANCHIE avec réserve

```
$ docker ps --format "table {{.Names}}	{{.Status}}	{{.Ports}}"
NAMES                      STATUS                    PORTS
sologrindfull-app-1        Up 50 minutes             0.0.0.0:3000->3000/tcp, [::]:3000->3000/tcp
sologrindfull-postgres-1   Up 50 minutes (healthy)   5432/tcp

$ docker version --format '{{.Server.Version}}'
29.6.2

# Get-NetTCPConnection -State Listen (ports candidats)
3000  OCCUPE  (com.docker.backend,wslrelay)
8000  LIBRE
5432  LIBRE
8080  LIBRE
5173  LIBRE
8081  LIBRE
```

**Verdict** : environnement **PROUVÉ opérationnel**. Aucun ticket P-ENV à ouvrir — R-01 ne se déclenche pas.

**Réserve n° 1 — conflit de port, traité** : le port 3000 est pris. Personae prend **3001** pour le front.
Décision inscrite au plan d'adressage de L0. Aucune stack existante n'est débranchée.

**Réserve n° 2 — à porter à la connaissance de Kévin, il décide** : `sologrindfull-app-1` et
`sologrindfull-postgres-1` **tournent depuis ~50 minutes** alors que **SoloGrind est déclaré gelé par DS-009**.
Ce n'est pas une faute — un conteneur qui tourne n'est pas un chantier actif, et le gel porte sur le
développement, pas sur l'exécution. Mais c'est un fait à connaître : ça consomme un port, de la RAM et
du disque, et ça brouille la lecture de « ce qui tourne sur ce poste ». **Deux options, au choix de Kévin :**
laisser tourner (Personae s'adapte, c'est déjà fait), ou arrêter la stack SoloGrind pour libérer 3000 et
les ressources. **Aucune action n'a été prise sur SoloGrind** — on ne touche pas à la stack d'un autre projet
sans ordre.


### V-1 — Révision de l'ADR et gel du CDC · 30/08/2026 · ✅ FRANCHIE

```
$ grep -c "RÉVISION 30/08/2026" docs/02-architecture-proposee.md
2
3:> **Statut : ADR v1.1 — VALIDÉE ET GELÉE le 30/08/2026** (GO de Kévin, D-7)
1345:> ### 🔴 RÉVISION 30/08/2026 — D-15 NE S'APPLIQUE PAS À LA DÉMO
1473:> ### 🔴 RÉVISION 30/08/2026 — D-19 EST RENVERSÉE : ZÉRO IMAGE TIERCE
9:> **Statut : CDC v1.2 — GELÉ le 30/08/2026.**
```

**D-15** devient un mode de configuration (`IMPORT_MODE`) à trois états, défaut `frozen` :
la démo ne peut pas sortir sur le réseau, quelle que soit la requête. Le mode `lazy` reste
la décision de production, conservée au dossier.
**D-19** est renversée : zéro image tierce, CSP `img-src 'self' data:`. Le constat décisif
est venu du code des maquettes — elles ne contiennent aucune image importée.

### V-3 — Socle du dépôt · 30/08/2026 · ✅ FRANCHIE

```
$ docker compose ps --format '{{.Name}} {{.Health}} {{.Ports}}'
personae-api-1  healthy  127.0.0.1:8000->8000/tcp
personae-db-1   healthy  5432/tcp          <- non publié, réseau Docker interne

$ curl -s -o /dev/null -w "code=%{http_code} taille=%{size_download}o" .../api/health
code=200 taille=115o
  corps : {"service":"personae-api","status":"ok","database":"up",
           "environment":"demo","import_mode":"frozen","offline":true}
  contrôle négatif : GET /api/nexiste-pas -> 404

$ bash scripts/ci.sh
  [1/4] Aucun secret versionné .... OK
  [2/4] Lint (ruff) .............. All checks passed!
  [3/4] Format (ruff format) ..... 17 files already formatted
  [4/4] Tests (pytest) ........... 7 passed
  CI VERTE
```

**Réserve écrite** : le workflow GitHub Actions existe mais **n'a jamais tourné** — le dépôt
n'a aucun remote. La CI réellement prouvée est `scripts/ci.sh`, en local. Ne pas annoncer
« CI en place » au sens GitHub.

**Correction relevée en cours de lot** : la CI lintait le code figé dans l'image, pas les
sources du disque — elle aurait validé du code que personne n'avait écrit. Les sources sont
désormais montées dans le conteneur de vérification.

### V-4 — Schéma et migration réversible · 30/08/2026 · ✅ FRANCHIE

```
[1] alembic upgrade head    -> Running upgrade -> 4d6074f85400, schema initial
    tables : 26  (25 métier + alembic_version)
[2] alembic downgrade base  -> Running downgrade 4d6074f85400 -> (base)
    tables restantes : 1  (alembic_version, par conception d'Alembic)
    extension pg_trgm restante : 0
[3] alembic upgrade head    -> Running upgrade -> 4d6074f85400
    tables : 26
[4] état final : app_user=0  work=0  review=0   (aucune donnée résiduelle)
```

**Contrôle négatif — les contraintes mordent-elles vraiment ?** Une contrainte déclarée mais
non appliquée est un mensonge de schéma. 7 violations tentées, **7 rejetées par PostgreSQL** :

| # | Tentative | Contrainte qui a mordu |
|---|---|---|
| 1 | Note à 11 sur une échelle /10 | `ck_review_rating_bornes` |
| 2 | Un compte qui se suit lui-même | `ck_follow_pas_soi_meme` |
| 3 | Une œuvre adaptée d'elle-même (cycle) | `ck_work_relation_pas_de_boucle` |
| 4 | Statut « vu » sans date de consommation | `ck_collection_consumed_coherent` |
| 5 | Deux avis du même compte sur la même œuvre | `uq_review_user_work` |
| 6 | Pseudo identique à la casse près (« ALICE » / « alice ») | `uq_app_user_pseudo_lower` |
| 7 | Référence externe pointant une œuvre ET une personne | `ck_external_ref_cible_exclusive` |

**Défaut trouvé et corrigé pendant la vérification** : `default=` en SQLAlchemy n'est appliqué
que par l'ORM — tout INSERT SQL direct échouait sur `is_active`. Le seed du jeu de démo (L5)
aurait planté. Passé en `server_default`. **C'est exactement ce que la porte est censée
attraper** : sans le contrôle négatif, le défaut se serait révélé au milieu de L5.

### Erreur de date corrigée · 30/08/2026

Les documents produits ce jour avaient d'abord été datés du **25/08/2026**. Date réelle
vérifiée à l'horloge système : **30/08/2026**. 46 occurrences corrigées dans 14 fichiers
(documents, mémoire armée, commentaires de code). Signalé ici plutôt que corrigé en silence :
dans un projet dont la doctrine repose sur des dates de preuve, une date fausse invalide la preuve.


### V-2 — Direction Artistique · 30/08/2026 · 🟡 LIVRÉE, EN ATTENTE DE VALIDATION

Livrables : `docs/DIRECTION-ARTISTIQUE.md` (10 points P-DA v2) · `design/tokens.css` (3 niveaux,
exploitable tel quel par L7/L8) · `scripts/check_contrast.py` (contrôle exécutable, intégré à la CI).

**Méthode** : la DA est **extraite du code des 10 maquettes**, pas inventée. Les maquettes contiennent
déjà un objet `C` de 8 tokens, **identique dans les 9 écrans** — le socle visuel de Kévin est cohérent,
il fallait le systématiser, pas le remplacer.

**Trois corrections bloquantes, avec leur preuve chiffrée :**

| # | Défaut relevé dans le code | Correction | Preuve |
|---|---|---|---|
| 1 | **`mauve` #6D5B6E échoue au contraste** : **2.95** sur `night`, **2.43** sur `dark` — et il porte du texte de **9 à 12 px** (~90 occurrences : années, genres, rôles, compteurs) | **#9C889D** — teinte 297° et saturation 9 % **inchangées**, luminosité 39 % → 57 % | **5.62** / **4.62** — AA sur les deux fonds |
| 2 | **Aucun état de focus clavier** dans les 10 maquettes | Anneau `2px` + `outline-offset: 2px` sur tout élément focusable | Écrit dans `tokens.css`, applicable sans effort côté composants |
| 3 | **15 tailles de police, dont 7 px et 8 px** | Échelle de **7 tailles**, plancher absolu **11 px** | §4.2 de la DA |

**Le contrôle de contraste est exécutable et intégré à la CI** — il lit `design/tokens.css`, aucune
couleur en dur. L'exigence d'accessibilité cesse d'être une phrase dans un document.

```
$ python scripts/check_contrast.py
  texte courant sur fond          15.03   OK AAA
  métadonnées sur fond             5.62   OK AA     <- corrigé (était 2.95)
  métadonnées sur surface          4.62   OK AA     <- corrigé (était 2.43)
  accent sur fond                  9.90   OK AAA
  texte de bouton primaire         9.90   OK AAA
  ... 11 paires vérifiées, toutes conformes.        code de sortie : 0
```

**Contrôle négatif du contrôle lui-même** — un garde-fou qui ne mord jamais ne prouve rien :
en remettant `#6D5B6E`, le script sort en **échec, code 1**, avec les deux paires nommées.

**Deux défauts trouvés pendant ce lot :**
1. *Dans le script* : la résolution des alias `var()` s'arrêtait au premier saut, si bien que le contraste
   du **texte sur bouton primaire** était déclaré « non calculable » et **silencieusement ignoré** — un faux OK
   dans un contrôle d'accessibilité. Corrigé : la paire passe à 9.90, AAA.
2. *Dans mon propre compte rendu* : j'ai d'abord annoncé que l'objet `C` **divergeait** entre maquettes,
   sur la foi de hachages différents. C'était **le formatage** qui différait, pas les valeurs. Vérifié
   token par token : identiques partout, Quiz ajoutant seulement `green` et `red`.

**Ce qui reste ouvert** : l'identité visuelle définitive (D-10 — décision à prendre avec le commanditaire).
Le composant `Logo` isole ce choix : en changer coûtera un fichier, pas les 9 écrans.

✅ **PORTE V-2 FRANCHIE — Kévin a validé la DA le 30/08/2026.** La DA est **gelée** :
`docs/DIRECTION-ARTISTIQUE.md` et `design/tokens.css` deviennent la référence opposable du front.
Toute évolution ultérieure passe par une décision explicite, pas par une retouche en cours de route.
Le front (L7/L8) est débloqué.


---

## 9. Point de reprise — session du 30/08/2026

**Où on en est** : L0, L1, L3, L4 franchis avec preuves. **L2 livrée, en attente de la validation de Kévin.**

**La seule chose qui bloque** : la validation de la DA (`design/planche-da.html`). Aucune ligne de front
ne s'écrit avant — P-DA.

**Ce qui peut démarrer sans elle** : **L5** (jeu de données de démo) et **L6** (API backend). Aucun des
deux ne touche au front. L'ordre entre eux n'est pas imposé.

**Reprendre le travail** :
```bash
cd "C:/Users/Kévin/Desktop/obsidian/vault/NSG/Personae"
docker compose up -d          # si la stack a été arrêtée
bash scripts/ci.sh            # doit sortir « CI VERTE » — préflight de reprise
```

**État de la stack à la fin de session** : `personae-db-1` et `personae-api-1` laissés **en marche**
(`healthy`). Pour les arrêter sans rien perdre : `docker compose stop` (les données du volume `pgdata`
et la migration appliquée survivent). `docker compose down -v` **détruirait la base** — ne pas l'employer.

**Rappel P-VIVANT** : sans preuve d'exécution sous 14 jours, ce projet bascule en `NON PROUVÉ`.
Prochaine preuve attendue avant le **13/09/2026**.

**Ce qui reste ouvert et n'est toujours pas écrit** : **Q-16 — le cadre contractuel** (périmètre convenu
avec le client, contrepartie, échéance). Non bloquant pour construire, bloquant le jour où le client
attend autre chose que ce qui a été fait.


### V-5 — Jeu de données de démonstration · 30/08/2026 · 🟡 3 POINTS SUR 4

**Volumétrie obtenue** — 40 œuvres, conforme à la cible du périmètre démo :

```
  type        œuvres   avis  moyenne
  Film            19     54     8.61
  Série            6     15     8.83
  Livre           15     32     8.49

  9 paires livre <-> adaptation · 71 personnes · 4 comptes fictifs · 101 avis
```

Écart au plan, assumé : **101 avis au lieu des 60-80 prévus** (les distributions gagnent en crédibilité)
et **71 personnes au lieu de ~30** (chaque œuvre a sa réalisation et ses interprètes principaux).
**9 paires livre ↔ adaptation** au lieu des 6-8 visées.

#### Point 1 — Déterminisme du reseed ✅

```
=== SEED 1 ===  Jeu chargé : 40 œuvres · 71 personnes · 101 avis · 12 relations
                empreinte=d0fff76b0dd9eeaae063c061ed78c81776f5d9431f5a49871867c757c77170fb
=== SEED 2 ===  Jeu chargé : 40 œuvres · 71 personnes · 101 avis · 12 relations
                empreinte=d0fff76b0dd9eeaae063c061ed78c81776f5d9431f5a49871867c757c77170fb
✅ DETERMINISTE — empreintes identiques
```

Trois choix rendent cette propriété possible : identifiants **UUID v5** dérivés d'un espace de noms fixe
(jamais `uuid4()`), **horodatages figés** (jamais `now()`), **empreinte bcrypt pré-calculée** — bcrypt tire
un sel aléatoire à chaque appel, ce qui aurait suffi à casser le déterminisme. Ce dernier point est
documenté comme réservé aux comptes fictifs de la démo : la création de compte réelle (L6) tirera un sel
par utilisateur.

**Conséquence directe pour la démo** : le reset avant présentation (CA-D2) est prouvé. Après avoir cassé
volontairement des données, un reseed a restauré **exactement** la même empreinte.

#### Point 2 — Intégrité ✅ (22 contrôles)

Les contrôles portent sur ce qui tuerait la démonstration devant quelqu'un qui connaît le produit :
aucune œuvre sans genre ni crédit, aucune personne orpheline, aucun avis en double, cohérence du statut
« vu » avec sa date, **chaque adaptation relie bien un livre à un écran**, au moins 6 paires,
aucune moyenne ronde suspecte, aucune photo de personne, aucune œuvre publiée plus de deux ans après
le décès de son auteur (contrôle croisé qui attrape les erreurs d'attribution).

**Contrôle négatif du contrôle** — en cassant volontairement deux données :

```
  ECHEC  Aucune œuvre sans genre       -> Parasite
  ECHEC  Aucune photo de personne      -> Jane Austen
ECHEC — 2 contrôle(s) sur 20 en défaut.        (code de sortie 1)
```

#### Point 3 — Relecture factuelle ❌ **RESTE À FAIRE, ET PAS PAR MOI**

C'est la limite honnête de ce lot. Les 22 contrôles vérifient la **cohérence interne** du jeu ; aucun ne
peut vérifier son **exactitude**. Qu'un film soit sorti en 1982, qu'un acteur y ait joué, qu'une date de
naissance soit la bonne : rien de tout cela ne se vérifie hors ligne, et la démo est hors ligne par construction.

**`docs/RELECTURE-FACTUELLE.md`** liste **123 lignes à cocher** (40 œuvres, 71 personnes, 12 relations),
régénérable par `python -m app.seed.export_relecture`. Une ligne non cochée n'est pas vérifiée.
**Le risque le plus élevé porte sur les dates de naissance**, saisies sans source consultable.

#### Point 4 — Anti-copie 🟡 partiel

Deux contrôles vérifient qu'aucun synopsis ni aucune biographie n'est dupliqué dans le jeu. C'est un
contrôle **faible** de RG-27 : il attrape la duplication interne, **pas** une copie depuis une source
externe, qui ne se vérifie pas sans réseau. Les textes ont été rédigés pour Personae — c'est une
affirmation d'auteur, pas une preuve exécutable, et c'est écrit tel quel.

#### Le pivot, vérifié en base

```
film                          -> livre d'origine                                   -> auteur
Blade Runner                  -> Les androïdes rêvent-ils de moutons électriques ? -> Philip K. Dick
Dune                          -> Dune                                              -> Frank Herbert
Le Trône de fer (série)       -> Le Trône de fer                                   -> George R. R. Martin
No Country for Old Men        -> Non, ce pays n'est pas pour le vieil homme        -> Cormac McCarthy
... 9 paires au total
```

**11 personnes croisent plusieurs œuvres** — c'est ce qui rend la fiche Personne vivante : Javier Bardem
(Coen et Villeneuve), Sean Bean (cinéma et série), Ryan Gosling et Harrison Ford (les deux Blade Runner),
Damien Chazelle (ses deux films).

#### La CI passe à 6 étapes

L'étape 6 **recharge réellement la base deux fois** et compare les empreintes, puis déroule les 22 contrôles.
Le déterminisme cesse d'être une intention : il casse la CI s'il se perd.


---

## 10. D-11 — Kévin fournira son propre jeu de données (30/08/2026)

> « Je te donnerai une base de données avec toutes les infos dans les domaines,
> retravaillée pour la démo, à la fin. Pour le moment continue. »

**Ce que ça change, et il vaut mieux l'acter que le découvrir à la livraison :**

| | Avant D-11 | Après D-11 |
|---|---|---|
| Le jeu de L5 | le jeu **de la démo** | un jeu **de travail**, provisoire |
| La relecture factuelle | à faire sur ces 123 lignes | **suspendue** — elle se fera sur le jeu de Kévin, le seul qui sera montré |
| Ce que L5 a réellement livré | des données | **une mécanique** : chargement déterministe, 22 contrôles, empreinte, export de relecture |

**Rien n'est perdu, et c'est le point important.** Les 22 contrôles d'intégrité, le contrôle de
déterminisme, l'export de relecture et l'empreinte ne portent sur aucune donnée en particulier : ils
s'appliqueront **tels quels** au jeu de Kévin. Le travail de L5 était l'outillage ; les données n'en
étaient que le premier client.

**Le jeu provisoire reste utile jusqu'au bout** : sans lui, ni l'API (L6) ni les écrans (L7/L8) ne
seraient testables. On ne peut pas construire une fiche Œuvre contre une base vide.

**Ce qui devient un risque, et sa parade** : le format des données de Kévin. Si sa base arrive « à la
fin » dans une structure imprévue, la reprise peut coûter cher au pire moment. Parade immédiate :
**`docs/CONTRAT-JEU-DE-DONNEES.md`** décrit ce que le chargeur attend, champ par champ. Kévin peut s'y
conformer, ou l'écart se traite par un adaptateur d'import — mais l'écart sera **connu à l'avance**,
pas découvert la veille de la présentation.

**Ce qui reste vrai quel que soit le jeu** : zéro photo de personne, textes rédigés et non copiés,
attribution des sources affichée, comptes fictifs. Ce sont des règles de conformité, pas des propriétés
du jeu provisoire — les contrôles les vérifieront sur le sien aussi.


### V-6 — API backend · 30/08/2026 · ✅ FRANCHIE

**26 routes** montées sur `/api` : comptes (inscription, connexion, déconnexion, session), catalogue
(types, genres, liste, fiche, similaires), personnes, recherche, avis, collection, follows, profil, accueil.

**39 tests verts** — 7 unitaires + **32 d'intégration sur PostgreSQL** (ADR D-21 : jamais SQLite, le
schéma s'appuie sur JSONB, tsvector et le trigramme).

#### La cohérence des chiffres, vérifiée contre la base

Sept tests comparent **ce que l'API affiche** à **ce que la base contient**, par une requête SQL
indépendante. Ils existent parce que le défaut n°1 des maquettes était qu'une même donnée valait 124 ici,
127 là et 342 ailleurs :

- la moyenne d'une fiche égale `round(avg(rating),1)` calculé à part ;
- la somme de l'histogramme égale le compteur affiché à côté ;
- les cinq compteurs du profil correspondent à cinq requêtes distinctes ;
- la répartition par domaine totalise le compteur de collection ;
- une collection filtrée annonce le total de **ce qu'elle affiche**, pas un total global ;
- **la même œuvre porte la même note sur la carte et sur la fiche**, vérifié sur cinq œuvres ;
- le compteur d'une fiche Personne égale ses œuvres distinctes (quelqu'un à la fois acteur et
  réalisateur d'un même film ne compte qu'une fois).

La parade est **structurelle** : `app/services/notation.py` est le seul endroit où une moyenne se calcule.
Aucun écran ne recalcule dans son coin, aucun compteur n'est stocké.

#### Contrôles négatifs

401 sur toute écriture sans session · 401 sur la collection · message **identique** pour un compte
inconnu et un mot de passe faux (les distinguer permettrait d'énumérer les comptes) · vérification du mot
de passe exécutée même pour un compte inexistant, contre une empreinte factice (parade temporelle) ·
404 sur une œuvre inconnue · 422 sur une note à 11, à −1 et à 8,47 (l'échelle est au dixième) ·
400 sur « se suivre soi-même » · cookie vérifié `HttpOnly` et `SameSite=lax`.

#### Deux défauts trouvés par l'exécution

1. **Une relation annoncée à l'envers.** La fiche affichait « Blade Runner est **précédé par** Blade
   Runner 2049 » — l'inverse de la vérité. Les codes de relation inverse étaient croisés dans le
   référentiel. Corrigé, et **un test le verrouille désormais** dans les deux sens.
   Aucun contrôle d'intégrité ne pouvait l'attraper : la donnée était cohérente, elle était fausse.
2. **Un test qui mangeait une donnée du jeu.** Le test d'échappement XSS notait « 1984 », que le compte
   de démonstration avait déjà noté : le `PUT` écrasait l'avis existant, le `DELETE` de nettoyage le
   supprimait pour de bon. Le jeu passait de 101 à 100 avis **sans que rien ne le signale**.
   Découvert en comparant l'empreinte après la CI.
   → Les tests d'écriture se limitent aux œuvres non notées par le compte, et **la CI compare désormais
   l'empreinte avant et après les tests**. Le défaut ne peut plus repasser inaperçu.

#### La CI passe à 7 étapes

secrets · lint · format · tests unitaires · contraste WCAG · déterminisme et intégrité du jeu ·
**tests d'intégration + contrôle que le jeu est intact après**.


### V-7 — Socle du front et navigation · 30/08/2026 · OK FRANCHIE

**10 routes** en Next.js 14 App Router, servies derrière Caddy : le front et l'API partagent la même
origine (ADR D-13), donc pas de CORS et le cookie de session part naturellement.

**Le trou principal des maquettes est comblé** : elles étaient neuf îles sans aucun lien entre elles.
Toute la navigation est construite — et **chaque lien mène quelque part**, y compris Débats et Quiz, qui
affichent un état « prévu, hors périmètre » assumé plutôt qu'une 404.

```
curl à travers le proxy         code  taille  marqueur
  /                             200   11400o    oui
  /explorer                     200   14398o    oui
  /collection                   200   14333o    oui
  /connexion                    200   14363o    oui
  /debats                       200   14142o    oui
  /quiz                         200   13955o    oui
  /oeuvres/blade-runner         200   12448o    oui
  /nexiste-pas                  404   13522o    oui   <- page rendue, pas une 404 brute
```

**Zéro erreur console** — vérifié dans un onglet neuf après navigation.

**Un défaut corrigé en cours de lot** : le front interrogeait `/auth/moi`, qui répond **401** pour un
visiteur non connecté. Comportement correct côté API, mais le navigateur inscrivait une erreur dans la
console **à chaque visite anonyme** : du bruit qui masque les vraies erreurs, et un mauvais effet si
quelqu'un ouvre les outils de développement pendant la démonstration. Ajout de `/auth/session`, route
d'introspection qui répond **200 avec `null`**. `/auth/moi` garde sa 401, bonne sémantique pour une
ressource protégée.

**Preuve d'échappement XSS**, exécutée dans le navigateur :

```
charge injectée : <script>window.__XSS_EXECUTE = true</script>
                  <img src=x onerror="window.__XSS_EXECUTE=true">
résultat :  script exécuté .............. false
            balises injectées ........... 0
            échappée dans le HTML ....... true  (&lt;script&gt;)
            affichée en texte ........... true
            VERDICT ..................... ECHAPPEMENT OK
```

Le texte est stocké **brut** en base et échappé **au rendu** (ADR §3.7) : stocker de l'HTML échappé
masquerait l'injection au lieu de la neutraliser, et rendrait le contenu inexploitable.

**Limite de méthode, écrite telle quelle** : les clics *synthétiques* de l'outil de navigation
n'atteignent pas les éléments dans cet environnement. Vérifié que ce n'est **pas** un défaut de
l'application — React est hydraté (`__reactFiber` présent) et un `.click()` DOM déclenche correctement
les gestionnaires. Le pilotage s'est donc fait par JavaScript. **Un humain doit néanmoins cliquer
lui-même avant la remise** : le clic physique n'est pas prouvé.

### V-8 — Les écrans et la cohérence des chiffres · 30/08/2026 · OK FRANCHIE

Écrans livrés : Accueil · Explorer · Fiche Œuvre · Fiche Personne · Collection · Profil · Connexion ·
Débats et Quiz (hors périmètre assumé) · page introuvable.

**Contrôle croisé exécuté dans le navigateur** — ce que l'écran affiche contre ce que la base contient :

```
œuvres comparées ......... 40
fiches vérifiées ......... 12   (note et nombre d'avis : carte == fiche)
accueil vs explorer ...... même note pour toute œuvre présente dans les deux
histogramme .............. somme == compteur affiché
avis listés .............. nombre == compteur affiché
profil ................... répartition {Film 11, Livre 9, Série 3} = 23 = collection
collection ............... items affichés == total annoncé
ECARTS ................... AUCUN
```

C'est la réponse directe au défaut n°1 des maquettes, où la même donnée valait 124, 127 et 342 selon
l'écran. **La parade est structurelle** : un seul module calcule les notes, un seul composant `WorkCard`
remplace les neuf variantes, et aucun compteur n'est stocké.

**Automatisation** : le contrôle croisé tourne en CI **au niveau de l'API** (7 tests d'intégration).
Le contrôle au niveau de l'ECRAN a été fait à la main dans le navigateur — l'automatiser demanderait un
navigateur sans interface en CI (Playwright), chantier à part, non engagé.

### V-9 — Autonomie hors ligne · 30/08/2026 · BLOQUEE, décision de Kévin requise

**Tout est fait sauf un point**, et il est mesuré :

```
Ressources chargées, par origine :
  http://127.0.0.1:8080 ......... 13   OK  tout le front, l'API, les scripts, le CSS
  https://fonts.googleapis.com ... 1   TIERCE
  https://fonts.gstatic.com ...... 2   TIERCE
```

**Aucune image tierce, aucun CDN de script, aucun appel d'API externe.** Les jaquettes sont des SVG
dessinés, déterministes. La CSP est déjà posée : `default-src 'self'`, `img-src 'self' data:`,
`connect-src 'self'`, `frame-ancestors 'none'`.

**Ce qui reste : Playfair Display et Inter**, encore servies par Google Fonts comme dans les maquettes
d'origine. Les internaliser exige de télécharger les fichiers — action non engagée sans l'accord de Kévin.

**Le risque a été mesuré, et il est cosmétique.** Simulation du mode hors ligne (liens de polices retirés,
repli système forcé) : la mise en page tient, rien ne casse, les titres passent en Georgia, proche de
Playfair. **Sans réseau, la démonstration reste présentable ; elle perd du caractère typographique,
pas sa lisibilité ni son fonctionnement.**

Trois issues, au choix de Kévin : autoriser le téléchargement des deux familles (licence libre) ·
fournir les fichiers · assumer le repli système et retirer les liens distants.


---

## 11. Démo partagée par tunnel — demande de Kévin du 11/09/2026

> « J'aimerais héberger cette démo quelque part pour qu'elle soit accessible via Internet pour mon
> ami, quelque chose de simple sans coût particulier le temps du dev. » Puis : consultable **à tout
> moment** depuis son PC, sans rien installer chez lui.

**Décisions** : Cloudflare Tunnel + Access (URL HTTPS, code par e-mail, rien à installer côté ami) ·
**inscription fermée** (les comptes fictifs suffisent, et un compte réel déclencherait l'obligation
RGPD d'effacement self-service, non implémentée).

**Ce que « à tout moment » implique, et le fait qui bloque** : une machine allumée en permanence, donc
le homelab. **Le homelab est injoignable** — ping Proxmox et Pi 5 sans réponse, **ticket ENV-003 ouvert
depuis le 07/08 (35 jours)**, aucune clé SSH sur le PC de travail. C'est un blocage P-ENV : rien de
ce qui suit ne le contourne. Alternatives : le PC de Kévin (accessible seulement PC allumé) ou un VPS
à ~4 €/mois (le « coût particulier » minimal).

### Ce qui a été fait — indépendant de la machine

**Un 4e état d'environnement, `ENVIRONMENT=shared`**, entre `demo` et `production`. Un seul prédicat,
`settings.is_exposed`, commande tous les durcissements : impossible d'en oublier un en changeant de mode.

**Preuve d'exécution, API relancée en mode `shared` le 11/09** :

```
$ curl /api/config
{"mode":"shared","inscription_ouverte":false,"aide_connexion_affichee":false}

  /api/docs              -> 404
  /api/openapi.json      -> 404
  POST /auth/inscription -> 404
  compte « tentative » en base après le POST refusé : 0

$ POST /auth/connexion  ->  set-cookie: personae_session=<jeton>; HttpOnly; Max-Age=1800;
                                        Path=/; SameSite=lax; Secure
```

Le front lit `/api/config` à l'exécution et retire l'aide de connexion (comptes fictifs, mot de passe)
quand `aide_connexion_affichee` est faux — **masquée par défaut** tant que l'API n'a pas répondu, pour
ne jamais afficher un mot de passe par erreur. Une seule source de vérité, le backend : changer de mode
ne demande pas de reconstruire le front.

**4 tests unitaires** verrouillent le mode (11 au total), dont un qui vérifie qu'une **faute de frappe**
dans `ENVIRONMENT` est refusée au démarrage plutôt que de retomber en silence sur le mode le plus ouvert.

**Livrables** : `docs/RUNBOOK-DEMO-PARTAGEE.md` (étapes Kévin / étapes machine / vérifications /
retrait / incidents, commandes `cloudflared` marquées NON VÉRIFIÉES — l'outil n'est installé nulle
part) · `proxy/cloudflared/config.yml.example` (gabarit, secrets ignorés par git).

### Ce que Kévin fait lui-même — non automatisable, et ça ne doit pas l'être

Créer le compte Cloudflare · rattacher `netsystemsgroup.fr` (⚠️ déplace la gestion DNS de tout le
domaine — vérifier les enregistrements existants avant, ou prendre un domaine dédié à ≈ 5–10 €/an) ·
configurer Cloudflare Access avec l'adresse de l'ami · transmettre le mot de passe de démo de vive voix.

### Doctrine

Ce n'est **pas** une mise en ligne au sens du GATE PRODUCTION tant que l'accès est réservé à des
personnes nommées par Access. **Le gate s'applique intégralement le jour où l'URL est ouverte sans
authentification.** Ce que `shared` ne couvre pas et qui reste vrai : pas de limitation de débit, pas
de sauvegarde (le jeu figé se restaure par `seed`), pas de monitoring.


### Décision de Kévin du 11/09/2026 — D-12

> « Je vais réparer mon homelab dans un premier temps, je reviens vers toi une fois que c'est bon
> avec tous les détails. »

**ENV-003 devient le préalable de la démo partagée**, et c'est Kévin qui s'en charge. Rien ne se
déploie d'ici là — ni sur le PC, ni sur un VPS. Le mode `shared` est prêt et prouvé ; il attend
une machine.

**Ce dont la reprise a besoin — à fournir par Kévin quand le homelab répond :**

| # | Information | Pourquoi |
|---|---|---|
| 1 | ~~Que `ping 192.168.1.37` et `.115` répondent~~ **Fait le 11/09/2026** : `ping 192.168.0.37` → 2 ms (l'adresse du vault était fausse, ENV-003 fermé). Nouveau prérequis : **accès authentifié** au node (clé SSH ou jeton API, ENV-006) | Sans accès authentifié, la VM 101 reste [INCONNU] |
| 2 | **L'adresse IP de la VM 101** (« SaaS Dev ») | Elle est `[INCONNU]` partout dans le vault, y compris dans le schéma réseau du 07/09 |
| 3 | **Un accès SSH depuis ce PC** : clé `~/.ssh/id_ed25519` en place et `ssh adm_mg@<ip-vm-101>` qui aboutit | Aucune clé n'existe sur ce PC au 11/09. Sans SSH, je ne peux ni déployer ni vérifier |
| 4 | **Docker présent sur la VM** ou non | S'il n'y est pas, l'installation est une étape de plus, à faire avant la stack |
| 5 | **Le compte Cloudflare créé, et le domaine rattaché** — ou la décision « domaine dédié » | Ce sont les étapes du runbook §2, que seul Kévin peut faire. Elles ne dépendent pas du homelab : elles peuvent se faire en parallèle de la réparation |

Avec ces cinq éléments, la suite est : copier le dépôt sur la VM, `docker compose up -d` en mode
`shared`, installer `cloudflared`, créer le tunnel, vérifier depuis un réseau extérieur. Le runbook
§3 couvre tout ; ses commandes `cloudflared` passeront alors de NON VÉRIFIÉES à VÉRIFIÉES.

**État laissé** : stack sur le PC en mode `demo`, arbre git propre au commit `9caafa0`.
**P-VIVANT** : preuve d'exécution du 11/09, prochaine attendue avant le **25/09/2026**.


---

## 12. Retrait d'une sélection — demande de Kévin du 11/09/2026

> « Je veux qu'il soit possible de retirer les sélections, pour permettre aux utilisateurs de faire
> des modifications mais aussi de l'enlever en cas d'erreur de leur part. »

**Le défaut, constaté par Kévin lui-même** : sur la fiche Œuvre, les trois statuts de collection se
sélectionnaient, mais **rien ne permettait de revenir à « aucun »**. Cliquer sur le statut actif le
renvoyait tel quel. Une sélection faite par erreur était définitive. L'API savait déjà retirer une
entrée (`DELETE`, lot L6) — c'est le front qui ne l'appelait jamais.

**Preuve que le besoin est réel, trouvée par le contrôle d'empreinte** : avant toute modification,
l'empreinte du jeu différait de la référence. Cause : une entrée `Alexandre → Mad Max : Fury Road →
consumed` datée du 11/09 — **le clic de Kévin sur « Vu / lu »**, visible sur sa capture d'écran. Il a
testé, n'a pas pu défaire, et a demandé la fonction. Au passage, **c'est le premier clic physique
humain prouvé sur l'application** — une réserve du journal V-7 tombe.

### Ce qui a été fait

1. **Bascule des statuts** : cliquer sur le statut **déjà actif** appelle `DELETE` et retire l'œuvre
   de la collection ; cliquer sur un autre statut le remplace. Une indication visible sous les boutons
   dit l'état et ce qu'un clic va faire (« Dans ma collection — cliquer à nouveau sur le statut pour
   la retirer » / « Choisir un statut pour ajouter à ma collection »). Le libellé accessible du bouton
   actif annonce « cliquer pour retirer » — un lecteur d'écran l'entend, pas seulement un survol.
2. **Retrait de la note** — même intention, même écran, même « en cas d'erreur » : un bouton
   secondaire « Retirer ma note » apparaît **uniquement s'il y a une note à retirer**. Sans lui, une
   note posée par mégarde restait dans la moyenne pour toujours.

### Preuves d'exécution — navigateur, connecté en Alexandre, 11/09

```
Mad Max : Fury Road (l'entrée de Kévin)
  état 0   actif = « Vu / lu »        indication : Dans ma collection — cliquer à nouveau…
  clic sur « Vu / lu »        →  actif = aucun      indication : Choisir un statut pour ajouter…
  clic sur « À voir / à lire » →  actif = « À voir »  indication : Dans ma collection…
  re-clic « À voir / à lire » →  actif = aucun      indication : Choisir un statut…

Le Septième Sceau (aucune note d'Alexandre dans le jeu)
  avant     8,6 sur 2 avis   bouton « Retirer ma note » : absent    principal : « Enregistrer »
  note 3,5  6,9 sur 3 avis   bouton « Retirer ma note » : PRÉSENT   principal : « Modifier ma note »
  retrait   8,6 sur 2 avis   bouton « Retirer ma note » : absent    principal : « Enregistrer »

Console : aucune erreur.
Empreinte du jeu après : d0fff76b… — identique à la référence (55 entrées, 101 avis).
```

**Deux tests d'intégration** verrouillent l'aller-retour côté API : le compteur du profil monte de un
puis redescend, la fiche ne porte plus de statut, **un second retrait est refusé (404)** — pas un 200
menteur ; et une note retirée sort de la moyenne, qui revient exactement à sa valeur d'avant.
(41 tests d'intégration au total.)

**Pilotage** : par `.click()` DOM, comme documenté au journal V-7 — les clics synthétiques de l'outil
n'atteignent pas les éléments ici. Le clic physique, lui, est désormais prouvé par Kévin.

---

## 13. Changement de moteur Docker et re-preuve de vie — 23/09/2026

> Kévin : « ok j'ai enlevé docker desktop, peux-tu remonter mes docker du vault dans ma machine debian »

**Ce qui a changé sous le projet.** Docker Desktop a été désinstallé du PC. Le moteur Docker vit
désormais dans la **VM WSL2 `Debian`** (Debian 13 trixie, systemd PID 1, service `docker` `enabled`,
serveur 29.8.1, Compose v5.5.1). La ligne « Cible d'exécution : **Docker Desktop** local PC » du
README est donc périmée — corrigée le même jour.

**Ce que ça a coûté, et qui n'était écrit nulle part.** Les volumes de Docker Desktop vivaient dans sa
VM `docker-desktop-data`, supprimée avec lui. Au premier contrôle, `docker volume ls` renvoyait **une
liste vide** : `personae_pgdata` n'existait plus. La base est repartie de zéro. **Aucune sauvegarde
n'existait** — NF-06 avait été remplacée au CDC par « un script de reset/reseed prouvé » (CA-D2), et ce
script relève de L10-L12, **non démarrés**. Le reseed a donc été fait à la main, et c'est précisément
ce que CA-D2 demande d'automatiser.

**Le piège qui a failli passer pour un succès.** Après remontage, les 4 conteneurs étaient `healthy` et
`/api/health` répondait `{"status":"ok","database":"up"}` — sur une base **sans une seule table**. Le
plan d'adressage a par ailleurs dû bouger : le backend du Site NSG occupe déjà `127.0.0.1:8000`, donc
`API_PORT` passe à **8001** (`.env`, sauvegarde `.env.bak-20260923`).

### Séquence de remise en route — à reprendre telle quelle

```
docker compose up -d --build                          # 4/4 conteneurs, base VIDE
docker compose exec -T api alembic upgrade head       # -> revision 4d6074f85400, 26 tables
docker compose exec -T api python -m app.seed.seed    # -> 40 oeuvres · 71 personnes · 101 avis · 12 relations
```

### Preuves d'exécution — 23/09/2026

```
CONTENU DE LA BASE (psql, apres reseed)
  oeuvres=40  personnes=71  avis=101  entrees_collection=55  comptes=4
  -> 55 entrees et 101 avis : les chiffres exacts du journal du 11/09 (§12)

EMPREINTE DU JEU
  d0fff76b0dd9eeaae063c061ed78c81776f5d9431f5a49871867c757c77170fb
  -> IDENTIQUE a la reference du 11/09, apres destruction totale de la base
     et sur un moteur Docker entierement different.

SMOKE P-HTTP (depuis Windows, code + taille du corps)
  http://127.0.0.1:8080/              200    11 400 octets
  http://127.0.0.1:8080/api/health    200       115 octets
  http://127.0.0.1:8080/api/works     200     4 798 octets
```

**Ce que ces preuves établissent réellement.** Le déterminisme du jeu de données (L5) n'est plus
seulement vérifié par la CI sur une même machine : il vient de survivre à une **reconstruction complète
de la base sur un autre moteur Docker**, douze jours plus tard, à l'octet près. C'est la propriété que
CA-D2 cherchait à garantir. Ce qu'elles n'établissent pas : rien n'a été **cliqué** ce jour-là — les
écrans ne sont pas re-validés visuellement, seul le service est prouvé debout.

**P-VIVANT** : dernière preuve d'exécution le 11/09, celle-ci le 23/09 — **12 jours**, le projet est
resté dans la fenêtre des 14 jours. Il n'a jamais basculé en `NON PROUVÉ`.

### Trois défauts trouvés en passant — aucun n'est corrigé

| # | Défaut | Pourquoi ça compte |
|---|---|---|
| **A** | **Le mode dégradé E-07 n'est pas implémenté.** L'ADR (`02-architecture-proposee.md` §E-07) écrit : « l'API **refuse de démarrer** si la révision ≠ head ». Dans les faits elle a démarré `healthy` sur une base **sans aucune table**, en annonçant `database: up` | Le healthcheck teste la **connexion**, pas le **schéma**. Le jour d'une démo, un `docker compose up` sur un volume perdu donnerait 4/4 `healthy` puis des 500 en direct devant le commanditaire — exactement le mode de défaillance que E-07 était censé rendre impossible |
| **B** | **`git status` est illisible** : 30 fichiers modifiés, **7 927 insertions pour 7 927 suppressions**. En ignorant les fins de ligne il ne reste que **2 fichiers, 1 ligne chacun**. Cause : aucun `.gitattributes`, `core.autocrlf` non défini, et le dépôt est désormais manipulé par un git **Linux** (WSL) là où il l'était par un git **Windows** | Du bruit CRLF à ce volume **masque le vrai travail**. Les 2 seules modifications réelles sont les mises à jour ENV-003 → ENV-006 du 11/09, **toujours non committées** au 23/09 |
| **C** | Un dossier **`backend;C` vide** traîne à la racine depuis le 30/08 — artefact d'une commande PowerShell où `;` a été lu comme séparateur | Cosmétique, mais il apparaît dans toute exploration du projet et fait douter de l'arborescence |

**Réserve inchangée** : le dépôt n'a toujours **aucun remote** (`git remote -v` → vide). Tout ce projet
ne vit qu'à un seul endroit, sur ce disque. La perte des volumes du 23/09 est un rappel de ce que ça
implique.
