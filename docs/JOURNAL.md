# Journal Personae — à reporter dans SYSTEME-CHARTE (coffre injoignable le 17/12/2026)

## Fiche projet (→ SYSTEME-CHARTE/projets/Personae.md)
- Quoi : catalogue culturel transversal films/séries/livres, commande d'un tiers à NSG (Q-16 contrat : toujours non écrit).
- Deux versions :
  - **Référence (décision Kévin 17/12)** : portage 03/10 — Next 16 statique GitHub Pages + 14 RPC Supabase, dépôt public `Nagory-ST/Personae`, compte invité réel « Victor », reset nocturne pg_cron. État au 17/12 : [NON PROUVÉ] — projet Supabase `byakeeek…` absent du connecteur (supprimé ou en pause selon Kévin) ; seul « Peronae-demo » visible, statut INACTIVE.
  - **Archive** : ce dossier (FastAPI + Docker WSL), gelé au tag `avant-reprise-20261217`. Plus de correctif.
- Méthode de mesure de l'état en ligne : connecteur Supabase `list_projects` + chargement de la page GitHub Pages (taille + marqueur).

## Bilan 17/12/2026 (charte §9)
- Fait : commit des docs du 23/09 (`728d9ec`), `.gitattributes` LF + renormalisation de 27 fichiers commités en CRLF (`3a70c1b`, diff hors fins de ligne = `.gitattributes` seul), tag `avant-reprise-20261217`, dossier `backend;C` supprimé, README marqué archive (`c164f7e`).
- Scan de secrets sur tout l'historique : 0 clé réelle (seules les valeurs factices CI) ; témoin positif `demo-personae-2026` trouvé (15).
- Abandonné sur décision : point 2 (vérif. de schéma dans `/api/health`) — code archivé.
- Push : dépôt privé `Nagory-ST/personae-fastapi` (créé par Kévin), `main` = 39c0a22 + tag `avant-reprise-20261217` [PROUVÉ 17/12 : `git ls-remote origin`, API GitHub `private: true`]. Méthode : `git bundle` depuis le PC (aucun identifiant GitHub dans le shell distant), push depuis l'espace Claude ; README auto-généré par GitHub écrasé par `--force-with-lease` verrouillé sur son commit.
- Niveau d'audit : Léger. NON TESTÉ : aucun.

## Erreurs → cause → solution
- Reprise d'un projet depuis le coffre alors qu'une version plus récente vivait ailleurs (GitHub + Supabase, 03/10) → le portage n'avait été consigné ni dans le coffre ni dans la mémoire → au démarrage d'une reprise, lister les dépôts distants du compte (`list_repos <nom>`) et les projets d'hébergement avant de croire le coffre.

## Piège transverse (→ pieges-transverses.md ou base/git-outils-agents.md)
- Un projet peut exister en deux versions (locale + portée ailleurs) dont une seule est mémorisée → reprendre la mauvaise et la « corriger » pour rien → à chaque reprise, chercher le nom du projet dans les dépôts GitHub et les hébergeurs avant le plan ; tout portage s'inscrit dans la fiche projet le jour même.

## 17/12/2026 (suite) — décision stack et lot A
- Kévin : hébergement final OVH → **reprise de la version FastAPI** (l'archivage du matin est levé). Données réelles uniquement sur OVH.
- Banc : PostgreSQL 16 local + Python 3.12, `alembic upgrade head` + seed → empreinte `d0fff76b…` identique ; **45 tests** avant modification [PROUVÉ 17/12] (le journal en annonçait 52 : écart d'annonce, pas de test perdu identifié).
- Lot A livré : **60 tests verts**, 22 contrôles d'intégrité OK, empreinte intacte après tests [PROUVÉ 17/12].

## Erreurs → cause → solution (lot A)
- `hide_parameters=True` réputé suffisant contre la fuite de PII dans les logs → faux : asyncpg recopie la valeur dans son propre message (`invalid input for query argument $1: '…'`) et PostgreSQL aussi sur une violation d'unicité → gestionnaire `DBAPIError` qui ne journalise que type + SQLSTATE, testé avec `caplog` et témoin positif.
- « Un seul module calcule les moyennes » (journal V-6) → faux : tri par note et découverte de l'accueil recalculaient chacun → condition unique `notation.avis_comptabilises()` utilisée partout.
- Casse-tests (intérimaire léger) sur le lot A : 5 défauts injectés, **3 non détectés** (remise à zéro du compteur après succès, filtre « auteur actif » sur le tri par note, port ignoré dans le contrôle d'origine). 4 tests ajoutés (dont la découverte de l'accueil), chacun **re-prouvé en réinjectant son défaut** → 64 tests verts, empreinte intacte [PROUVÉ 17/12].
- Bilan lot A : audit Complet — casse-tests fait ; audit final et contre-audit reportés à la fin de la v1 (lot J). 0 bug trouvé par Kévin. Pièges versés : 2 (ci-dessus, à reporter dans SYSTEME-CHARTE).
