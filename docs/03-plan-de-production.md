# Plan de production Personae V1 DÉMO

> **Mission PERSONAE-001** · Le Général · 19/08/2026 · **Révision v1.1 — PERSONAE-002 (19/08/2026).**
> Replanifié pour une **DÉMO présentable** (décision Kévin), pas un service exploité : F-15 sort du build,
> F-14 devient conditionnel (CDC §6bis), la sauvegarde restaurée devient un reset/reseed prouvé, et une
> **répétition générale de la démo** entre au pipeline. Timing : **Kévin a décidé de ne pas attendre le 21/09**
> (ex-Q-01 — acté, DS-010 ; ma mise en garde reste au dossier, je ne la re-plaide pas).
> **CE PLAN N'EST PAS LANCÉ.** Kévin doit : (1) valider le périmètre démo révisé, (2) trancher les questions
> restantes de `04-questions-arbitrage-kevin.md`, (3) donner son GO explicite. Aucune date calendaire (P-VERITE).

---

## 1. Vue d'ensemble du pipeline (doctrine P-AUTO)

```
J0 Arbitrages Kévin
 └─> PHASE 1  DA complète (HUMAN) ∥ CDC v1.1 gelé (GESTION)        → J1
      └─> PHASE 2  ADR validé + contrats figés (DEV)                → J2
           └─> PHASE 3  Build DEV (devops → backend → frontend)     → J3, J4a
                └─> PHASE 4  AUDIT AUTO Viktor (bloquant, P-D1)     → J4b
                     └─> PHASE 5  QA + Humanisation + Client Devil  → J5
                          └─> PHASE 6  Déploiement local prouvé,
                               runbook de démo, reset/reseed prouvé,
                               RÉPÉTITION GÉNÉRALE, remise DÉMO     → J6
```

Une fois le GO donné, l'armée déroule en mode **Mission V1 autonome** (P-AUTO) : je ne remonte à Kévin
que pour décision structurante, blocage insurmontable, action irréversible, ou remise de la V1.
Réunions tracées dans `ARMEE\GENERAL\reunions\` (P-REU) : kickoff build, synchro post-audit, livraison.

---

## 2. Qui fait quoi — nommément

### Général (moi)
Orchestration, briefings auto-portants (P-A1), validation de chaque livrable inter-division, arbitrages,
déclenchement d'office de l'audit (P-D1), réunions, mémoire (`ARMEE\GENERAL\`). Je ne code pas.

### Division GESTION — Colonelle Sophie (gest-chef)
| Agent | Mission | Livrable exigible |
|---|---|---|
| **Antoine** (gest-chef-projet) | Consolider le CDC v1.1 post-arbitrages (intégrer les réponses Q-01→Q-06, geler RG et CA), matrice de traçabilité F ↔ CA | `docs/00-CDC-Personae-v1.md` révisé + matrice |
| **Viktor** (gest-audit-cyber) | Audit bloquant post-build : OWASP + **gate P-SEC-DATA complet dès le loopback** (DS-004), CA-13/14 (RGPD) vérifiés par exécution, matrice de surface exhaustive (LL-008), verdict à deux colonnes loopback/exposé | Rapport d'audit, verdict |
| **Lucie** (gest-qa) | Dérouler les 20 CA du CDC en scénarios réels multi-comptes, cas limites (import partiel, réseau coupé, double avis…) | Rapport QA par CA |
| **Élise** (gest-doc) | **Runbook de DÉMO** sur service qui tourne (LL-018 : déclenchée dès J4, pas « à la fin ») : démarrage/arrêt, **reset/reseed exécuté et prouvé** (CA-20 adapté), conduite à tenir si incident PENDANT une présentation | Runbook de démo, preuve de reset |
| Sam (gest-optimiseur) | **EN SOMMEIL — non mobilisé.** Zéro trafic à mesurer en V1 locale | — |

### Division DEV — Colonel Léo (dev-chef)
| Agent | Mission | Livrable exigible |
|---|---|---|
| **Théo** (dev-architecte) | ADR finalisé post-arbitrages (schéma physique, contrats d'interface figés, états dégradés LL-006, plan de migrations) | `docs/02-architecture-proposee.md` → ADR gelé |
| **Alexis** (dev-devops) | **DÉBUT de chaîne** (doctrine v4) : docker-compose local, healthchecks, gestion des secrets hors dépôt, **CI qui tourne vert** (titulaire nommé du trou « 0 CI »), stratégie de rollback d'image | 4 artefacts devops + CI verte prouvée |
| **Romain** (dev-backend) | FastAPI + PostgreSQL : auth JWT, modèle polymorphe (film/série/livre), **seed du jeu de démo + intégrité** (selon Q-12), avis/collections/follows, **schéma de purge RGPD conçu dès le modèle** (implémentation self-service selon CDC §6bis — conditionnelle en démo), pytest verts | Code + tests, preuve d'exécution |
| **Ines** (dev-frontend) | Next.js/Tailwind sur la DA validée (jamais avant — P-DA), les 9 écrans V1, **exécution réelle prouvée (jsdom, LL-009)** + preuve d'échappement XSS, tests front (titulaire nommée du trou « 0 test front ») | Code + preuves d'exécution |
| Mia (dev-data-ia) | **EN SOMMEIL — non mobilisée.** La reco V1 (F-10) est de la similarité SQL, pas du ML. Réveil éventuel uniquement si Q-04 ouvre un moteur autonome, sur cadrage séparé | — |

### Division HUMAN — Colonelle Camille (hum-chef)
| Agent | Mission | Livrable exigible |
|---|---|---|
| **Jade** (hum-ux) | **Direction Artistique complète standard P-DA v2** (10 points) dérivée des 9 maquettes (base : `docs/05-analyse-maquettes-et-DA.md`), flux utilisateurs V1, points de friction | `docs/DIRECTION-ARTISTIQUE.md` |
| **Chloé** (hum-copy) | Tone of voice Personae (distinct de NSG selon Q-02), labels, messages d'erreur et d'états vides en français réel | Copy deck intégré à la DA |
| **Max** (hum-anti-ia) | Passage anti-IA sur DA puis sur écrans livrés : zéro « template IA » | Verdict anti-IA |
| **Léa** (hum-accessibilite) | AA en analyse statique pendant le build + audit final (CA-18), mention « non vérifié en conditions réelles » tant que non affiché | Rapport a11y |
| **Marc** (hum-client-devil) | Verdict final en conditions de démo, persona : « **spectateur à qui on présente Personae, 15 minutes, zéro contexte** » — il assiste au déroulé du scénario `06-perimetre-DEMO.md` et cherche ce qui casse la crédibilité | REFUSÉ / SOUS RÉSERVE / VALIDÉ |

### Division RÉSEAU — Colonel Marcus (res-chef) — mobilisation MINIMALE
| Agent | Mission | Livrable exigible |
|---|---|---|
| **Bastien** (res-virtualisation) | Déploiement Docker Desktop local (mandat Docker local acté), binding loopback vérifié (CA-03), snapshots/rollback d'image, **preuve de vie P-VIVANT** (docker ps + smoke) à la remise puis tous les 14 jours tant que le projet est déclaré actif | Preuves d'exécution |
| **Tom** (res-monitoring) | Sonde smoke locale sur la stack qui tourne (P-HTTP : code + taille + marqueur, jamais un 200 nu) | Script de sonde + première alerte prouvée |
| Nathan, Karim, Sara | **Non mobilisés en V1** : aucune VM, aucun VLAN, aucun pare-feu, aucun TLS — la V1 est loopback local. Ils entrent en jeu au premier projet d'exposition (GATE PRODUCTION) | — |

---

## 3. Phases et jalons

> Charges en **sessions de travail** (une session = un créneau Claude Code piloté par Kévin, ~1-3 h). Estimations honnêtes pour un pilote seul à temps partiel — pas des promesses.

### J0 — Validation du périmètre démo + arbitrages restants (Kévin, préalable absolu)
Validation du périmètre démo révisé + réponses aux questions encore ouvertes (Q-02, Q-04, Q-06 → Q-12 — voir `04-questions-arbitrage-kevin.md` v1.1). **Rien ne démarre avant.** Charge Kévin : 1 lecture + 1 session de décision.

### PHASE 1 → J1 : DA + CDC gelés (~2-3 sessions, parallélisables)
- HUMAN produit la DA complète (peut démarrer AVANT le 21/09 si Q-01=A : document pur, charge Kévin ≈ une validation).
- GESTION consolide le CDC v1.1 (post-arbitrages).
- **Jalon J1** : DA validée par Kévin + CDC v1.1 gelé. Dépendance dure : **aucun code front avant J1 (P-DA)**.

### PHASE 2 → J2 : contrats figés (~1-2 sessions)
- DEV (Théo) fige l'ADR : schéma physique, endpoints, états dégradés, plan de migrations.
- **Jalon J2** : ADR validé par moi. Dépendance : J1 (le CDC nourrit le schéma).

### PHASE 3 → J3/J4a : build (~6-10 sessions — le gros morceau)
Ordre imposé (doctrine v4 : devops en début de chaîne) :
1. Alexis : compose + CI + secrets (**~1-2 sessions**) → socle prouvé avant tout code métier.
2. Romain : socle backend (auth, modèle film/série/livre, migrations) → **Jalon J3 : pytest verts sur auth + intégrité du modèle et du seed** (~2-3 sessions).
3. Romain : constitution du jeu de données de démo (selon Q-12) + avis/collections/follows (~2-3 sessions).
4. Ines : écrans sur DA validée + tests exécution (~2-3 sessions).
- **Jalon J4a** : build complet, CI verte, stack up en local.

### PHASE 4 → J4b : audit bloquant (~1-2 sessions, y compris corrections)
- Je déclenche Viktor d'office (P-D1). Faille CRITIQUE/MAJEURE = arrêt, correction, re-audit. **Personne ne peut outrepasser, moi compris.**
- **Jalon J4b** : verdict CONFORME (colonne loopback ; colonne exposé = NON AUDITÉ, assumé).

### PHASE 5 → J5 : QA + humanisation + Client Devil (~2-3 sessions)
- Lucie déroule les CA applicables en démo (CDC §9, applicabilité v1.1) + les CA-D du scénario (`06-perimetre-DEMO.md` §5) — dont la cohérence inter-écrans des chiffres. Léa : audit AA sur le parcours de démo. Max : anti-IA sur écrans réels. Chloé : repasse copy.
- Marc rend son verdict en conditions de démo (le scénario lui est déroulé). BLOQUANT = correction avant remise.
- **Jalon J5** : QA verte + Client Devil VALIDÉ (ou SOUS RÉSERVE documenté).

### PHASE 6 → J6 : remise DÉMO (~1-2 sessions)
- Bastien : déploiement final + preuve de vie. Tom : sonde. Élise : runbook de démo + **reset/reseed exécuté et prouvé deux fois de suite** (CA-20 adapté).
- **Répétition générale** : le scénario `06-perimetre-DEMO.md` est déroulé de bout en bout, hors ligne, chronométré, devant Marc — avant toute présentation réelle.
- Réunion de livraison tracée, debrief `03-lessons-learned.md`, remise formelle de la démo à Kévin.
- **Jalon J6** : démo remise. Ensuite, P-VIVANT s'applique : preuve d'exécution tous les 14 jours ou bascule en `NON PROUVÉ` — et un **reset systématique avant chaque présentation**.

**Total estimé : ~12-18 sessions de travail** (F-15 sorti du build, F-14 conditionnel ; s'y ajoute la constitution du jeu de démo). À ton rythme réel (2-3 sessions/semaine en période chargée), c'est un chantier de **plusieurs semaines à quelques mois**. Je ne le convertirai pas en date.

---

## 4. Dépendances dures et points de blocage

| # | Blocage potentiel | Parade |
|---|---|---|
| B-01 | **Arbitrages non rendus** (Q-01→Q-05) | Rien ne se lance. Pas de « on commence en attendant » |
| B-02 | **DS-009 amendée par décision de Kévin (19/08 — DS-010)** : deux chantiers actifs assumés | Décision actée, mise en garde au dossier (rapport PERSONAE-001), non re-plaidée. Parade résiduelle : si le Site NSG re-mobilise fortement, Personae passe en **pause déclarée** plutôt que de dégrader les deux chantiers |
| B-03 | **Panne Docker Desktop** (précédent : 3 semaines perdues, LL-013) | P-ENV : ticket tracé `ARMEE\GENERAL\tickets-env.md`, re-présenté à chaque kickoff. Le build ne démarre pas sur environnement non prouvé : `docker ps` en préflight |
| B-04 | **Rate-limit / indisponibilité TMDB/OpenLibrary** | Si jeu figé (Q-12) : risque concentré sur la **constitution unique** du jeu, hors présentation — la démo elle-même tourne **hors ligne** (CA-07 adapté). États dégradés complets = exigence de prod (ADR §5) |
| B-05 | **Licences des images** (posters TMDB, couvertures) plus restrictives que les métadonnées | Vérification au build par Léo AVANT implémentation ; pour une démo hors ligne : **copie locale BORNÉE au jeu de démo** (quelques dizaines de visuels, attribution affichée — Q-07 révisée) ; le hotlink reste la position de production |
| B-06 | **Sous-agents en background qui « terminent » sans livrer** (LL-003/LL-010) | Spawns synchrones exigés dans tous mes ordres ; contrôle-sur-preuve disque avant toute validation |
| B-07 | **Feature creep en cours de build** | Garde-fous de `01-perimetre-V1.md` §5 : idée nouvelle → backlog, échange 1 pour 1, ordre de sacrifice pré-décidé |
| B-08 | **Charge réelle de Kévin** (alternance + rentrée ENI sept. 2026) | Jalons sans dates ; le pipeline P-AUTO minimise ses interventions : J0, validation DA (J1), remise (J6) — le reste est autonome |
| B-09 | **Table de correspondance des genres (`genre_mapping`)** — vocabulaire fermé TMDB vs sujets en texte libre OpenLibrary : entrées éditoriales MANUELLES, aucun automatisme fiable. Signalé par DEV comme le risque le plus sous-estimé | **En mode démo à jeu figé, le mapping est BORNÉ au jeu de démo** (quelques dizaines d'entrées, faisable à la main) — le chantier complet (centaines d'entrées) est un préalable de PRODUCTION, chiffré par Antoine avant ce passage. Le filtre Explorer Livres reste masqué (`is_enabled=false`) tant que son mapping n'est pas jugé suffisant |

---

## 5. Ce que ce plan ne contient volontairement PAS

- **Aucune exposition réseau** (LAN/homelab/Internet) : le GATE PRODUCTION (15 exigences, titulaires nommés) est le passage obligé d'un éventuel futur chantier d'exposition — hors V1.
- **Aucun chantier SaaS/monétisation** : préalable juridique TMDB (Q-03) + V1 utilisée réellement.
- **Aucune promesse de date.** Les charges en sessions sont des estimations, révisables au premier jalon réel.

---

*Général — armée NSG. Ce plan s'active sur GO explicite de Kévin après arbitrages — pas avant.*
