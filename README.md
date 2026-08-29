# Personae

> Projet ouvert le **19/08/2026**. Statut au **30/08/2026** : 🟢 **GO DE CONSTRUCTION DONNÉ — chantier ouvert, rien n'est encore construit.**
> Cadrage terminé (8 documents). Plan d'exécution opérationnel : **`docs/07-plan-execution-demo.md`** — 13 lots, une porte de vérification par lot.
> **P-VERITE : zéro ligne de code applicatif à ce jour.**
> [PROUVÉ 30/08/2026 : `find NSG/Personae -type f` → 8 docs, 10 maquettes HTML, 2 images, 3 fichiers de contexte. Aucun fichier source, aucun `docker-compose`, aucun dépôt git.]

## Ce que Personae est — au 30/08/2026

| Point | Valeur | Statut |
|---|---|---|
| Nom | Personae | [PROUVÉ] |
| Nature | Catalogue culturel transversal (œuvres + personnes) : noter, avis, collection, découvrir | [DÉCLARÉ — `contexte/ex.txt`] |
| **Nature du projet** | **Commande passée à NSG par un tiers** — rôle, PI et cadre contractuel **[INCONNU]** | [DÉCLARÉ 19/08 par Kévin] |
| Cible du prochain livrable | **DÉMO pré-prod locale**, pas un service exploité | [DÉCIDÉ 19/08 — D-1] |
| Périmètre domaines | **Films/Séries + Livres** · personnes : **auteurs + acteurs** | [DÉCIDÉ 19/08 — D-2] |
| Hors périmètre démo | Débats, musique, podcasts, vidéos, documentaires, quiz, MP, badges | [DÉCIDÉ 19/08 — D-2/D-3] |
| Cible d'exécution | **Docker Desktop local PC, loopback strict.** Pas le homelab | [DÉCLARÉ] |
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

| Étape | État |
|---|---|
| Cadrage (CDC, périmètre, ADR, plan, DA, scénario démo) | ✅ **Fait** — 19/08, missions PERSONAE-001 et 002 |
| **J0 — arbitrages de Kévin** | ✅ **Rendus** — 30/08 (D-7 → D-10). GO de construction donné |
| **Plan d'exécution lot par lot** | ✅ **Écrit** — `docs/07-plan-execution-demo.md` |
| L0 → L12 (préflight → DA → build → audit → QA → remise démo) | ⬜ **Aucun lot démarré.** ~15-21 sessions estimées |

**Le prochain lot est L0 — préflight environnement** : Docker Desktop up, ports libres, aucun conflit
avec la stack Site Web NSG. Si Docker est HS, un ticket P-ENV s'ouvre et **rien ne démarre** (LL-013).

**Deux points à traiter avant le premier commit** (détail : `docs/07-plan-execution-demo.md` §2) :
1. **Deux ADR sont périmées** par la décision « jeu figé hors ligne » — D-15 (import paresseux) et D-19 (hotlink CDN). À réviser en L1.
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
