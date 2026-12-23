#!/usr/bin/env bash
# Ajoute à .env les secrets de la console d'administration (lot AD1).
# Rejouable : une valeur déjà remplie n'est jamais changée. N'affiche aucun secret.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "Aucun fichier .env : copier .env.example d'abord." >&2; exit 1; }

poser() { # nom, valeur
  # [^[:space:]] et non .+ : dans un .env Windows (CRLF), une valeur vide est « \r ».
  if grep -qE "^$1=[^[:space:]]" .env; then
    echo "$1 : déjà en place"
    return
  fi
  { grep -vE "^$1=" .env || true; } > .env.tmp
  # Un .env sans saut de ligne final collerait la nouvelle clé à la dernière.
  [ -z "$(tail -c1 .env.tmp)" ] || echo >> .env.tmp
  printf '%s=%s\n' "$1" "$2" >> .env.tmp
  cat .env.tmp > .env
  rm .env.tmp
  echo "$1 : créé"
}

poser POSTGRES_APP_PASSWORD "$(openssl rand -hex 24)"
poser POSTGRES_ADMIN_PASSWORD "$(openssl rand -hex 24)"
poser ADMIN_TOTP_KEY "$(openssl rand -base64 32 | tr '+/' '-_')"
poser ADMIN_URL http://127.0.0.1:8081
echo "Sauvegarder ADMIN_TOTP_KEY dans un gestionnaire de mots de passe."
