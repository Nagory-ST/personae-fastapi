# Personae

> 🟠 **RÉFÉRENCE BÊTA depuis le 17/12/2026 — décision de Kévin.** Après un archivage de quelques heures
> (au profit du portage GitHub Pages + Supabase du 03/10), cette version FastAPI redevient la base :
> l'hébergement final est un **VPS OVH** (Docker), et cette stack est faite pour ça.
> Plan de la bêta : **`docs/PLAN-BETA.md`**. Journal : `docs/JOURNAL.md`.
> Le tableau de statut ci-dessous date du 23/09 ; l'état à jour est dans le journal.

> Projet ouvert le **19/08/2026**. Statut au **23/09/2026** : 🟢 **EN CONSTRUCTION — 9 lots sur 13. La démo tourne de bout en bout.**
> Le code existe : dépôt git, stack Docker qui tourne, schéma de données réversible prouvé.
> Plan d'exécution et journal des preuves : **`docs/07-plan-execution-demo.md`**.
> **Démo accessible sur http://127.0.0.1:8080** [PROUVÉ 23/09/2026 : 4/4 conteneurs healthy · smoke P-HTTP 200/11 400 octets · 40 œuvres, 101 avis en base · empreinte du jeu identique à la référence du 11/09]

> ⚠️ **23/09/2026 — le moteur Docker a changé.** Docker Desktop a été désinstallé du PC ; Docker vit
> désormais dans la **VM WSL2 `Debian`**. Les volumes de Docker Desktop sont **perdus** : la base a été
> reconstruite de zéro. **`docker compose up` ne suffit plus** — voir « Remettre la démo en route »
> ci-dessous, et le journal §13 pour les preuves et les 3 défauts trouvés.

## Ce que Personae est — au 23/09/2026

| Point | Valeur | Statut |
|---|---|---|
| Nom | Personae | [PROUVÉ] |
| Nature | Catalogue culturel transversal (œuvres + personnes) : noter, avis, collection, découvrir | [DÉCLARÉ — `contexte/ex.txt`] |
| **Nature du projet** | **Commande passée à NSG par un tiers** — rôle, PI et cadre contractuel **[INCONNU]** | [DÉCLARÉ 19/08 par Kévin] |
| Cible du prochain livrable | **DÉMO pré-prod locale**, pas un service exploité | [DÉCIDÉ 19/08 — D-1] |
| Périmètre domaines | **Films/Séries + Livres** · personnes : **auteurs + acteurs** | [DÉCIDÉ 19/08 — D-2] |
| Hors périmètre démo | Débats, musique, podcasts, vidéos, documentaires, quiz, MP, badges | [DÉCIDÉ 19/08 — D-2/D-3] |
| Cible d'exécution | ~~Docker Desktop local PC~~ → **Docker dans la VM WSL2 `Debian`, loopback strict.** Pas le homelab. Les ports `127.0.0.1` restent joignables depuis Windows (localhost forwarding WSL2) | [PROUVÉ 23/09/2026] |
| Données de démo | Fictives, ou réelles mais libres de droit | [DÉCIDÉ 19/08 — D-6] |
| Stack | Proposée dans l'ADR, **non gelée** (dépend des arbitrages) | [PROPOSÉ] |
| Public de la démo | Le commanditaire — partenaire de conception, pas un prospect | [DÉCIDÉ 19/08 — D-5] |
| **Échéance de la démo** | **[INCONNU]** — Kévin ne l'a pas fixée | [INCONNU] |

## Arborescence réelle

```
Personae/
├── contexte/    → brief source (ex.txt), ordres de mission PERSONAE-001/002, planche visuelle
├── docs/        → CDC v1.1, périmètre démo, ADR, plan de production, arbitrages, analyse DA, scénario démo
├── logo/        → masque de théâtre doré (non utilisé par les maquettes — cf. Q-02b)
└── page-html/   → 9 maquettes HTML statiques (base de discussion, pas du code final)
```

## Où en est le travail

| Lot | Objet | État |
|---|---|---|
| — | Cadrage (CDC, périmètre, ADR, plan, DA, scénario démo) | ✅ 19/08 |
| — | Arbitrages de Kévin (D-7 → D-10) + **GO de construction** | ✅ 30/08 |
| **L0** | Préflight environnement | ✅ **V-0** — Docker UP · 3000 pris par SoloGrind → front sur **3001** |
| **L1** | Révision de l'ADR + gel du CDC | ✅ **V-1** — ADR v1.1 (D-15 et D-19 révisées), CDC v1.2 gelé |
| **L2** | **Direction Artistique** | ✅ **V-2 — VALIDÉE par Kévin.** DA gelée, 3 corrections AA. Planche : `design/planche-da.html` |
| **L3** | Socle du dépôt : devops, config, CI | ✅ **V-3** — 2/2 `healthy`, CI verte, 0 secret versionné |
| **L4** | Schéma de données + migrations | ✅ **V-4** — cycle réversible + **7 contrôles négatifs rejetés** |
| **L5** | **Jeu de données de démo** | 🟡 **V-5 — mécanique prouvée** sur un jeu **provisoire** : tu fourniras le tien (D-11) |
| **L6** | **API backend** | ✅ **V-6** — 26 routes, **39 tests verts**, cohérence des chiffres vérifiée contre la base |
| **L7** | **Socle front + navigation** | ✅ **V-7** — 10 écrans, 0 erreur console, **XSS échappé** |
| **L8** | **Les écrans** | ✅ **V-8** — **40 œuvres comparées écran ↔ base, aucun écart** · 11/09 : **retrait d'une sélection** (statut et note), prouvé dans le navigateur |
| **L9** | **Autonomie hors ligne** | 🟡 **BLOQUÉ — 3 requêtes tierces** (les polices). **Ta décision** |
| L10 → L12 | Audit, QA, remise | ⬜ Non démarrés |
| **Hors lot** | **Démo partagée par tunnel** (demande du 11/09) | 🟡 Mode `shared` **prouvé** · runbook écrit · **en attente : Kévin répare le homelab (ENV-003) puis revient avec IP de la VM 101, accès SSH, compte Cloudflare** — liste exacte au journal, D-12 |

**Ce qui tourne réellement** [PROUVÉ 23/09/2026]

```
personae-proxy-1  up       127.0.0.1:8080->8080/tcp   <- point d'entrée de la démo
personae-web-1    healthy  3001/tcp                    (front Next.js)
personae-api-1    healthy  127.0.0.1:8001->8000/tcp    <- 8001 depuis le 23/09 (8000 pris par le Site NSG)
personae-db-1     healthy  5432/tcp                    (non publié)
```

**Ouvrir la démo : http://127.0.0.1:8080** — comptes de démonstration proposés sur l'écran de connexion
(mot de passe commun `demo-personae-2026`, comptes fictifs).

**Remettre la démo en route** — la même séquence sert **après chaque mise à jour du code** (un lot peut
ajouter une migration, comme le lot K du 17/12) et après toute perte de volume :

```bash
bash scripts/env-admin.sh           # une fois : secrets de la console (lot AD1), rejouable
docker compose up -d --build        # le service `migrate` met à jour le schéma et les droits
docker compose run --rm migrate python -m app.seed.seed   # base vide seulement : efface et recharge le jeu
```

**Console d'administration** (http://127.0.0.1:8081) : comptes en ligne de commande, voir
`docs/PROC-NSG-20261223-01-console-admin.md`.

Depuis le 17/12, `/api/health` renvoie **503** avec `"schema": "absent"` ou `"en_retard"` tant que la
base n'est pas migrée : le piège du 23/09 (4/4 `healthy` sur une base vide) n'est plus possible.

Contrôle : l'empreinte affichée doit valoir `84ea21a8…` (depuis le lot AD2 du 24/12 : slug, corbeille, version, statut des avis et état des comptes y entrent ; `929abcb1…` depuis le lot X du 21/12 : trois réglages d'interface écrits par le seed ; `7882e28a…` aux lots U2 et W ; `549968e4…` au lot U ; `b091f4ea…` au lot T ; `e39230c8…` au lot K ; `0a9214c1…` au lot P, `15b2a70b…` au lot M, `d0fff76b…` avant). Si elle diffère, le jeu n'est pas celui de la
référence. Depuis Windows, tout `docker` s'invoque via `wsl -d Debian -- docker ...`.

**Vérifier soi-même** : `bash scripts/ci.sh` — 6 étapes : secrets non versionnés, lint, format, tests,
**contraste WCAG des tokens**, **déterminisme et intégrité du jeu de données**. La CI recharge réellement
la base deux fois et compare les empreintes : le déterminisme casse la CI s'il se perd.

**Le jeu de données actuel est provisoire** (D-11) : Kévin fournira sa propre base, retravaillée pour
la démo. Ce que L5 a réellement livré, c'est la **mécanique** — chargement déterministe, 22 contrôles,
empreinte, export de relecture — qui s'appliquera telle quelle au jeu définitif.
Format attendu : `docs/CONTRAT-JEU-DE-DONNEES.md`. La relecture factuelle se fera sur le jeu définitif,
le seul qui sera montré.

**Valider la DA** : ouvrir `design/planche-da.html` dans un navigateur. Elle est rendue avec les tokens
réels — ce qui s'y voit est ce que le front utilisera.

**Partager la démo avec le commanditaire** : `docs/RUNBOOK-DEMO-PARTAGEE.md`. Le mode `ENVIRONMENT=shared`
durcit la stack (cookie `Secure`, doc API et inscription fermées, aide de connexion retirée) — prouvé.
Ce qui bloque : **le homelab est HS (ENV-003, depuis le 07/08)**, et le compte Cloudflare est à créer par Kévin.

**Deux réserves écrites, à ne pas oublier**
1. Le workflow **GitHub Actions n'a jamais tourné** — le dépôt n'a aucun remote. La CI prouvée est `scripts/ci.sh`, en local.
2. **Q-16 — le cadre contractuel** de la commande n'existe nulle part. NSG détient la PI (D-8), mais le périmètre convenu avec le client n'est écrit dans aucun document. Non bloquant pour construire ; bloquant le jour où le client attend autre chose.

## Chaîne de travail (protocole armée NSG)

1. ✅ Kévin a rendu ses arbitrages (30/08 — D-7 à D-10) et **donné son GO de construction**.
2. `armee-general` déroule `docs/07-plan-execution-demo.md` en mode P-AUTO, **lot par lot**.
3. **Aucun lot n'est déclaré fini sans sa preuve exécutée** — registre §5 du plan, sortie de commande collée,
   jamais une simple affirmation. C'est LL-012 appliquée à ce chantier.

⚠️ **DS-010 (19/08/2026)** : Kévin a assumé **deux chantiers actifs** (Site Web NSG + Personae), amendant
de fait le gel DS-009. Parade résiduelle inscrite au plan (B-02) : si le Site NSG re-mobilise, Personae
passe en **pause déclarée** plutôt que de dégrader les deux.

⚠️ **P-VERITE** : aucune annonce publique de Personae (page, prix, pitch, CTA) tant qu'aucune démo
testable n'existe. C'est la leçon LL-012 (InfraAudit annoncé « en production » sans une ligne de code).
