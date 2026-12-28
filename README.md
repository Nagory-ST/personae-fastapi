# Personae

Catalogue culturel transversal : œuvres (films, séries, livres, albums) et personnes, notes, avis, collection, profil.

## Statut au 28/12/2026

| Étape | État |
|---|---|
| Démo | ✅ **Validée** par le client final (17/12), confirmée par Kévin (28/12) |
| **Version de production** | 🟢 **En création** |
| **Bêta** (première version de production) | 🟢 **En développement** — début estimé en avril 2027, dates non fixées |
| Version payante | Après la bêta et la création de la société |

- Ce qui est fait et ce qui reste, lot par lot : **`docs/PLAN-BETA.md`**.
- Preuves, erreurs et solutions : **`docs/JOURNAL.md`**.
- La **console d'administration** est l'outil de pilotage : contenu, comptes, évolutions du projet et bon
  fonctionnement de l'application. Plan : **`docs/ADMIN.md`**.
- Phase démo (août à décembre 2026), gardée pour mémoire : `docs/07-plan-execution-demo.md`, `docs/06-perimetre-DEMO.md`,
  et l'ancien README dans l'historique git (`git show 7d280cf:README.md`).

**Données : fictives uniquement** tant que la bêta n'est pas ouverte sur le VPS OVH.

## Démarrer (Docker dans la VM WSL2 `Debian`)

```bash
bash scripts/env-admin.sh           # une fois : secrets de la console, rejouable
docker compose up -d --build        # après chaque mise à jour ; `migrate` met à jour le schéma et les droits
docker compose run --rm migrate python -m app.seed.seed   # base vide seulement : efface et recharge le jeu de test
docker compose run --rm import       # catalogue de la bêta, voir docs/IMPORT-CATALOGUE.md
```

| Adresse | Quoi |
|---|---|
| http://127.0.0.1:8080 | Personae. Comptes de test proposés sur l'écran de connexion |
| http://127.0.0.1:8081 | Console. Comptes en ligne de commande : `docs/PROC-NSG-20261223-01-console-admin.md` |

- Depuis Windows, tout `docker` s'invoque via `wsl -d Debian -- docker ...`. Les ports n'écoutent que sur la machine ;
  accès d'un téléphone ou d'un autre PC : `docs/PROC-NSG-20261217-01-acces-personae-dev-tailscale.md`.
- `/api/health` renvoie **503** tant que la base n'est pas migrée.
- `ENVIRONMENT=demo` dans `.env` est le nom technique du mode local ouvert. Le garder : `production` ferme la
  documentation de l'API, l'inscription et le chargement du jeu de test.
- Recharger le jeu de test est **refusé** si quelque chose a été saisi dans la console (`--ecraser` passe outre).
- Empreinte attendue du jeu : `304e03b2…` (depuis le lot AD3, qui y fait entrer la formule). Format d'un jeu : `docs/CONTRAT-JEU-DE-DONNEES.md`.

## Vérifier

`bash scripts/ci.sh` : secrets, lint, format, tests, contrastes, déterminisme du jeu, types et construction des deux
sites. Parcours dans le navigateur : `frontend/tests/e2e/` et `admin/tests/e2e/`.

## Arborescence

```
backend/    API publique et API de la console (FastAPI), migrations, jeu de test
frontend/   Personae (Next)
admin/      console d'administration (Next)
proxy/      Caddy : un fichier par site
docs/       plan, journal, décisions, cahier des charges, procédures
design/     jetons de couleur et planche
contexte/, logo/, page-html/   sources d'origine, non modifiées
```

⚠️ Aucune annonce publique (page, prix, pitch) tant que la bêta n'est pas ouverte.
