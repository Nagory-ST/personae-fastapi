#!/usr/bin/env bash
# =============================================================================
# CI Personae — exécutable en local ET en intégration continue
# =============================================================================
# Doctrine armée v4 : le trou « 0 CI » a un titulaire. Un test qui ne tourne
# qu'à la main n'est pas un test.
#
# Tout tourne DANS le conteneur : la CI vérifie exactement ce qui sera exécuté,
# pas ce qu'un environnement Python local voudrait bien exécuter. Aucune
# dépendance n'est installée sur le poste de Kévin.
#
# Usage :  bash scripts/ci.sh
# Sortie :  0 = vert. Tout autre code = rouge, et la porte V-3 n'est pas franchie.
# =============================================================================

set -euo pipefail

cd "$(dirname "$0")/.."

echo "=============================================="
echo " CI Personae"
echo "=============================================="

# Le code est monté depuis le disque, PAS celui figé dans l'image au build :
# une CI qui vérifie une image périmée valide du code que personne n'a écrit.
# `pwd -W` donne le chemin Windows attendu par Docker Desktop (Git Bash) ;
# MSYS_NO_PATHCONV empêche Git Bash de réécrire le chemin de destination.
if PROJECT_DIR=$(pwd -W 2>/dev/null); then
  export MSYS_NO_PATHCONV=1
else
  PROJECT_DIR=$(pwd)
fi
SRC_MOUNT="${PROJECT_DIR}/backend:/src"
IMAGES_MOUNT="${PROJECT_DIR}/medias/ambiances:/ambiances:ro"

# Clé de test, sans valeur : les tests ne touchent pas aux vrais comptes admin.
CLE_TEST=MDEyMzQ1Njc4OTAxMjM0NTY3ODkwMTIzNDU2Nzg5MDE=

run_in_backend() {
  docker compose run --rm --no-deps -v "$SRC_MOUNT" -v "$IMAGES_MOUNT" -e AMBIANCES=/ambiances -w /src     -e POSTGRES_PASSWORD=ci-mot-de-passe     -e JWT_SECRET=ci-secret-de-test-suffisamment-long-pour-passer-la-garde     api "$@"
}

run_in_backend_db() {
  docker compose run --rm -v "$SRC_MOUNT" -v "$IMAGES_MOUNT" -e AMBIANCES=/ambiances -w /src -e ADMIN_TOTP_KEY="$CLE_TEST" migrate "$@"
}

if [ ! -f .env ]; then
  echo "ECHEC : aucun fichier .env." >&2
  echo "        Copier .env.example vers .env et le remplir." >&2
  exit 1
fi

echo
echo "--- [1/9] Aucun secret versionné ---------------------------------------"
# Le contrôle porte sur ce que git suit réellement, pas sur le disque : un
# .env présent localement est normal, un .env suivi par git ne l'est pas.
if git ls-files --error-unmatch .env >/dev/null 2>&1; then
  echo "ECHEC : le fichier .env est suivi par git." >&2
  exit 1
fi
tracked_secrets=$(git ls-files -z \
  | xargs -0 grep -lE '^(JWT_SECRET|POSTGRES_(APP_|ADMIN_)?PASSWORD|ADMIN_TOTP_KEY|TMDB_API_KEY)=.+' 2>/dev/null \
  | grep -v '.env.example' || true)
if [ -n "$tracked_secrets" ]; then
  echo "ECHEC : secret renseigné dans un fichier versionné :" >&2
  echo "$tracked_secrets" >&2
  exit 1
fi
echo "OK : aucun secret dans l'arbre versionné."

echo
echo "--- [2/9] Lint (ruff) ---------------------------------------------------"
run_in_backend ruff check .

echo
echo "--- [3/9] Format (ruff format --check) ----------------------------------"
run_in_backend ruff format --check .

echo
echo "--- [4/9] Tests (pytest) ------------------------------------------------"
# `--no-deps` : les tests unitaires ne doivent pas avoir besoin d'une base.
# Les tests marqués `integration` tournent séparément (lot L6).
run_in_backend pytest -m "not integration"

echo
echo "--- [5/9] Contraste WCAG des tokens -------------------------------------"
# Lit design/tokens.css. Casser une couleur casse la CI : l'exigence
# d'accessibilité de la DA devient un garde-fou exécutable, pas une note.
python scripts/check_contrast.py

echo
echo "--- [6/9] Jeu de données : déterminisme et intégrité ----------------------"
# ⚠️ Cette étape RECHARGE la base de démonstration. C'est voulu : le
# déterminisme du reseed est une exigence de la démo (CA-D2), et il ne se
# vérifie qu'en rechargeant réellement. La base est un jeu figé, versionné :
# il n'y a rien à perdre.
run_in_backend_db alembic upgrade head
run_in_backend_db python -m app.admin.roles
run_in_backend_db python -m app.seed.seed > /tmp/personae-seed-1.txt
run_in_backend_db python -m app.seed.seed > /tmp/personae-seed-2.txt
h1=$(grep -o 'empreinte=.*' /tmp/personae-seed-1.txt)
h2=$(grep -o 'empreinte=.*' /tmp/personae-seed-2.txt)
if [ "$h1" != "$h2" ]; then
  echo "ECHEC : deux seeds successifs donnent des états différents." >&2
  echo "  1 : $h1" >&2
  echo "  2 : $h2" >&2
  exit 1
fi
echo "OK : reseed déterministe ($h1)"
run_in_backend_db python -m app.seed.check_integrity

echo
echo "--- [7/9] Tests d'intégration (API sur PostgreSQL) -----------------------"
# ADR D-21 : sur PostgreSQL, jamais SQLite. Le schéma s'appuie sur JSONB,
# tsvector et le trigramme — un test qui passe sur SQLite ne prouverait rien.
# Ils tournent APRÈS le reseed : ils lisent le jeu qui vient d'être chargé.
run_in_backend_db pytest -m integration -q

# Les tests d'intégration écrivent (noter une œuvre, la retirer). S'ils
# laissent la moindre trace, le jeu n'est plus celui qui a été chargé — et
# personne ne s'en apercevrait sans ce contrôle. C'est arrivé : un test notait
# une œuvre déjà notée, l'écrasait, puis supprimait l'avis d'origine.
run_in_backend_db python -m app.seed.seed --hash > /tmp/personae-seed-3.txt
h3=$(grep -o 'empreinte=.*' /tmp/personae-seed-3.txt)
if [ "$h3" != "$h1" ]; then
  echo "ECHEC : les tests ont modifié le jeu de données." >&2
  echo "  avant les tests : $h1" >&2
  echo "  après les tests : $h3" >&2
  exit 1
fi
echo "OK : les tests n'ont laissé aucune trace dans le jeu."

echo
echo "--- [8/9] Front : rendu HTML interdit + types --------------------------------"
# ADR §3.7 : aucun rendu HTML de contenu. Next 16 a retiré `next lint` (la règle
# react/no-danger) : la garde devient une recherche bloquante, plus simple et
# impossible à désactiver par un commentaire.
if grep -rnE 'dangerouslySetInnerHTML|\.innerHTML\s*=|document\.write' frontend/src admin/src; then
  echo "ECHEC : rendu HTML brut dans le front." >&2
  exit 1
fi
# Copie assumée (deux images séparées) : elle ne doit pas dériver.
for f in proxy.ts styles/tokens.css components/Jaquette.tsx; do
  cmp "frontend/src/$f" "admin/src/$f" || { echo "ECHEC : $f diffère entre les deux sites." >&2; exit 1; }
done
docker run --rm -v "${PROJECT_DIR}/frontend:/app" -w /app node:20-slim sh -c "[ -d node_modules ] || npm ci --no-audit --no-fund; npx tsc --noEmit"
docker run --rm -v "${PROJECT_DIR}/admin:/app" -w /app node:20-slim sh -c "[ -d node_modules ] || npm ci --no-audit --no-fund; npx tsc --noEmit"

echo
echo "--- [9/9] Front : build ----------------------------------------------------"
# Le build est le SEUL contrôle qui vérifie réellement les types de bout en
# bout : `next lint` ne les vérifie pas. Un front qui compile n'est pas un
# front qui marche, mais un front qui ne compile pas ne marche sûrement pas.
docker run --rm -v "${PROJECT_DIR}/frontend:/app" -w /app node:20-slim npx next build
docker run --rm -v "${PROJECT_DIR}/admin:/app" -w /app node:20-slim npx next build

echo
echo "=============================================="
echo " CI VERTE"
echo "=============================================="
