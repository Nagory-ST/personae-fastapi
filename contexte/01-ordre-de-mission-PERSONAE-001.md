---
mission: PERSONAE-001
emetteur: Kévin (via Claude Code)
destinataire: armee-general
date: 2026-08-19
type: CADRAGE + PRÉPARATION DE PRODUCTION
execution: INTERDITE — validation Kévin obligatoire avant toute production
---

# ORDRE DE MISSION PERSONAE-001

## Objet
Lire l'intégralité de la matière déposée par Kévin, produire un **cahier des charges**
et **préparer la production** du projet Personae. **Ne rien lancer.** Kévin valide avant.

## Matière réelle sur disque [PROUVÉ 19/08/2026]
- `NSG/Personae/contexte/ex.txt` (5 971 o) — brief produit manuscrit de Kévin. **Source de vérité fonctionnelle.**
- `NSG/Personae/contexte/ChatGPT Image 25 avr. 2026, 17_39_10.png` (2,2 Mo)
- `NSG/Personae/logo/ChatGPT Image 22 juin 2026, 14_50_29.png` (2,1 Mo) — logo
- `NSG/Personae/page-html/` — **9 maquettes HTML** + 1 standalone :
  Accueil, Accueil-print, Collection, Débats, Explorer, Fiche Oeuvre, Fiche Personne,
  Profil, Quiz, et « Fiche Oeuvre (standalone) » (1,8 Mo, assets embarqués).
  Typo commune : Playfair Display + Inter (Google Fonts, chargées en CDN).
- `NSG/Personae/contexte/00-brief-personae.md` — gabarit **NON rempli** (Kévin a répondu via `ex.txt`).

## Livrables attendus (dans `NSG/Personae/docs/`)
1. `00-CDC-Personae-v1.md` — cahier des charges : vision, personas, périmètre fonctionnel,
   règles de gestion, modèle de données, exigences non-fonctionnelles, sécurité/RGPD, critères d'acceptation.
2. `01-perimetre-V1.md` — découpage brutal **V1 locale** vs **backlog**. Ce qu'on NE fait PAS est aussi important.
3. `02-architecture-proposee.md` — ADR : stack, schéma de données, contrats d'interface, états dégradés. **Proposition, pas décision.**
4. `03-plan-de-production.md` — séquencement, ordres de mission par division, jalons, dépendances, points de blocage.
5. `04-questions-arbitrage-kevin.md` — décisions structurantes que le Général **n'a pas le droit** de prendre seul.
6. `05-analyse-maquettes-et-DA.md` — ce que les 9 maquettes révèlent réellement (parcours, composants, DA extraite : palette, typo, grille, motion).

## Points durs à traiter obligatoirement (ne pas contourner)
- **Origine des métadonnées culturelles** : films/séries/musique/livres/podcasts. Bases tierces
  (TMDB, MusicBrainz, OpenLibrary, Deezer…), saisie manuelle, ou mixte ? **Licences et conditions
  d'usage commercial** = point structurant n°1, il conditionne la trajectoire SaaS.
- **La section « API » du brief est ambiguë** : Kévin y décrit à la fois une API interne et un moteur
  de recommandation autonome avec des règles de non-contradiction de la communauté. **Désambiguïser
  explicitement**, ne pas inventer l'intention manquante.
- **RGPD (P-SEC-DATA, gate bloquant)** : avis, messages privés, groupes de débat, graphe d'amis,
  « amis proches » = données personnelles + données sensibles déductibles (goûts, opinions).
  Droit à l'effacement **self-service** dès le CDC.
- **Modération / DSA** : chat public par œuvre + débats = contenu généré par les utilisateurs.
  Obligation légale, pas une option de backlog. À chiffrer en charge réelle.
- **Périmètre démesuré** : 6 types de contenus + social + débats + quiz + reco + badges + traduction.
  Kévin a un **risque connu de feature creep**. Le Général doit **couper**, pas tout accepter.
- **Gel de périmètre DS-009** : un seul chantier actif jusqu'au 21/09/2026 (Site Web NSG).
  Personae en fait un deuxième → à remonter en arbitrage, pas à contourner en silence.
- **Cible d'exécution V1** : PC local de Kévin (Docker Desktop Windows). Pas le homelab.
- **P-VERITE** : tout statut porte `[PROUVÉ jj/mm]` / `[DÉCLARÉ]` / `[INCONNU]`. Aucune fonctionnalité
  décrite comme existante. Aucune date promise.

## INTERDITS ABSOLUS sur cette mission
- ❌ Aucun code applicatif écrit (ni backend, ni frontend, ni script de build).
- ❌ Aucun `docker build/run/compose up`, aucun `npm install`, `pip install`, aucun service démarré.
- ❌ Aucune modification/suppression des maquettes HTML, du logo ou de `ex.txt` (matière source, intouchable).
- ❌ Aucun appel à une API tierce, aucune création de compte, aucun achat, aucune réservation de domaine.
- ❌ Aucune date de livraison promise.
- ✅ Autorisé : lecture, analyse, et **écriture de documents dans `NSG/Personae/docs/` uniquement**.

## Sortie attendue au commandant (Kévin)
Une synthèse courte : ce que Personae est vraiment, ce qui est coupé de la V1, les 3 risques majeurs,
et les décisions qu'il doit trancher. Ton direct, sans flatterie. Les idées faibles doivent être dites faibles.
