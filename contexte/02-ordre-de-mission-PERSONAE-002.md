---
mission: PERSONAE-002
emetteur: Kévin (via Claude Code)
destinataire: armee-general
date: 2026-08-19
type: RÉVISION DE CADRAGE (suite aux clarifications de Kévin)
execution: TOUJOURS INTERDITE — Kévin n'a pas donné son GO de construction
---

# ORDRE DE MISSION PERSONAE-002 — révision du cadrage

Kévin a lu la synthèse de PERSONAE-001 et clarifié 4 points. **Ce ne sont pas des suggestions :
ce sont ses décisions.** Réviser les livrables existants — ne PAS repartir de zéro.

## Décisions de Kévin (19/08/2026, verbatim reformulé)

1. **CIBLE = PRÉ-PROD / DÉMO PRÉSENTABLE, PAS PRODUCTION.**
   « je parle pour personae de pré prod, juste une version démo pour la présenter,
   la prod se fera plus tard ensuite. »
   → Le livrable visé est une **démo qu'on montre à quelqu'un**, pas un service exploité.

2. **PÉRIMÈTRE DOMAINES RÉDUIT** : « on va se contenter des **films, séries, auteurs,
   acteurs et livres** pour le moment. »
   → Types d'œuvres : **Films/Séries + Livres**. Personnes : **auteurs + acteurs**.
   → Musique, podcasts, vidéos, documentaires : **hors périmètre démo** (backlog).
   → Ceci **tranche Q-03** : le 2e domaine est **Livres**, pas Musique. Ta reco n'est pas retenue,
      acte-le sans la re-plaider — mais **conserve au dossier** le point de vigilance juridique
      OpenLibrary, il redeviendra actif au passage commercial.

3. **DÉBATS : confirmé hors périmètre**, « arrivera aussi plus tard ». Q-05 est donc validée
   sur ce point. Les autres coupes (quiz, MP, badges, épingles, traduction) ne sont pas contestées.

4. **TIMING / DS-009** : le Site Web NSG « avance bien » et sa date « va sûrement être avancée ».
   Kévin ne veut pas attendre le 21/09 pour Personae. → **Q-01 : l'option « build après le 21/09 »
   n'est pas retenue en l'état.** Note-le, mais ne re-plaide pas : ta mise en garde est déjà écrite.

## Ce que tu dois produire — RÉVISION, pas réécriture

Mets à jour **en place** (versionne l'en-tête, garde la traçabilité de ce qui change) :
- `00-CDC-Personae-v1.md` → périmètre domaines réduit, statut « démo » assumé.
- `01-perimetre-V1.md` → devient le périmètre **DÉMO**. Musique et compagnie descendent au backlog.
- `03-plan-de-production.md` → replanifié pour une démo, pas pour un service exploité.
- `04-questions-arbitrage-kevin.md` → **retire les questions tranchées** (Q-01, Q-03 domaine, Q-05),
  inscris les décisions prises et leur date, **garde uniquement ce qui reste ouvert**.
- `02-architecture-proposee.md` → n'y touche que si le passage à 2 domaines Films/Livres invalide une ADR.

Nouveau document attendu :
- `06-perimetre-DEMO.md` — **le scénario de démonstration** : le parcours exact qu'on montre,
  écran par écran, et le jeu de données nécessaire pour qu'il soit crédible.

## Le point que tu dois traiter avec le plus de rigueur : ce que « démo » allège — et ce qu'il n'allège PAS

Le statut démo (local, loopback, données fictives, aucun utilisateur tiers réel) **allège
légitimement** certaines exigences. Mais c'est exactement le mécanisme par lequel une dette se cache
et resurgit à la mise en ligne (cf. LL-005, verdict « CONFORME loopback » qui repoussait le
durcissement en backlog). Donc :

- Écris **deux colonnes explicites** dans le CDC : `exigé pour la DÉMO` / `exigé pour la PRODUCTION`.
- Ce qui est reporté doit être **nommé, listé, et rattaché au GATE PRODUCTION** — pas effacé.
- **RGPD** : une démo à données fictives n'expose pas de données personnelles de tiers → l'exigence
  d'effacement self-service peut être **reportée**, à condition d'être inscrite comme bloquante pour
  la prod. **Mais si Kévin présente la démo à des personnes qui y créent un compte réel, ça ne
  tient plus** : signale-le comme condition.
- **Modération / DSA** : sans contenu public d'utilisateurs tiers, l'obligation ne se déclenche pas
  en démo. Elle redevient bloquante avec les débats et l'exposition.
- **TMDB / OpenLibrary** : usage **non commercial** = compatible avec une démo. L'attribution reste
  due dès la démo (c'est une condition de licence, pas une exigence de prod). Le verrou commercial
  reste entier pour plus tard.

## Deux inconnues — ne les invente pas

- **[INCONNU] À QUI la démo est présentée, et quand.** Kévin ne l'a pas dit. Ça change le scénario
  de démonstration et le jeu de données. Traite-le en **paramètre** : construis le scénario de façon
  robuste, et pose la question dans `04-questions-arbitrage-kevin.md`. Je la pose de mon côté en
  parallèle — si j'obtiens la réponse pendant que tu travailles, je te la transmets.
- **[INCONNU] Origine des données de démo** : import réel TMDB/OpenLibrary, ou **jeu de données
  fixe saisi à la main** ? Donne ta reco argumentée. Considère sérieusement l'option « jeu fixe » :
  une démo qui dépend du réseau et d'une API tierce **pendant une présentation** est un risque.

## Note sur `ex.txt`
Kévin signale que son brief contient déjà des éléments prévus pour le futur. Traite-les comme
**backlog documenté**, pas comme périmètre à couvrir. Ne les fais pas remonter dans la démo.

## INTERDITS — inchangés et toujours actifs
❌ Aucun code, aucun `docker`/`npm`/`pip`, aucun service lancé, aucune modification de la matière
source (`ex.txt`, logo, images, maquettes HTML), aucun appel API tierce, aucune date promise.
✅ Écriture limitée à `NSG\Personae\docs\` (+ mémoire `ARMEE\`).
**Kévin n'a PAS donné son GO de construction. Il valide le périmètre révisé d'abord.**

## Rapport attendu
Court. Ce qui a changé, ce que la démo contient exactement, ce qui est reporté à la prod (et
redevient bloquant quand), et les questions qui restent ouvertes.
