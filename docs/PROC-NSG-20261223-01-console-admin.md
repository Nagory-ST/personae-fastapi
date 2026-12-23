# Console d'administration : mise en route et comptes

À lancer depuis le dossier du projet, là où tourne Docker. Rien n'est publié sur Internet.

> ⚠️ `ADMIN_TOTP_KEY` (fichier `.env`) chiffre les secrets OTP. La copier dans un gestionnaire de mots de passe.
> Perdue, il faut réinitialiser chaque compte admin.

## Première mise en route
1. Créer les secrets (rejouable, n'écrase rien, n'affiche rien) :
   ```bash
   bash scripts/env-admin.sh
   ```
2. Construire et démarrer :
   ```bash
   docker compose up -d --build
   docker compose ps
   ```
   *Attendu :* `migrate` est terminé (code 0), les sept autres services sont `running` / `healthy`.
3. Créer les deux comptes admin. Chaque commande affiche un mot de passe provisoire, valable 24 h :
   ```bash
   docker compose exec admin-api python -m app.admin.cli creer --email [EMAIL] --nom Kévin
   docker compose exec admin-api python -m app.admin.cli creer --email [EMAIL_ASSOCIE] --nom [PRENOM]
   ```
4. Ouvrir http://127.0.0.1:8081, se connecter, choisir son mot de passe (14 caractères au moins), scanner le QR code, ranger les 8 codes de secours.
5. Afficher le lien « Console » à côté du profil, sur chaque compte **Personae** :
   ```bash
   docker compose exec admin-api python -m app.admin.cli lien --pseudo [PSEUDO]
   ```
   En démo, Alexandre l'a déjà. Le lien est posé en base : recharger le jeu de démonstration l'efface pour les autres comptes.

## Au quotidien
| Besoin | Commande (`docker compose exec admin-api python -m app.admin.cli …`) |
|---|---|
| Voir les comptes | `lister` |
| Téléphone **et** codes perdus, ou plus de codes | `reinitialiser --email [EMAIL]` |
| Couper un accès tout de suite | `desactiver --email [EMAIL]` |
| Retirer le lien | `lien --pseudo [PSEUDO] --retirer` |

## Accès de l'associé par Tailscale [NON TESTÉ]
1. Publier la console sur un second port :
   ```powershell
   tailscale serve --bg --https=8443 http://127.0.0.1:8081
   ```
2. Dans la politique d'accès (étape 8 de la procédure du 17/12), remplacer `"ip": ["443"]` par `"ip": ["443", "8443"]`.
3. Dans `.env`, mettre `ADMIN_URL=https://[NOM-DU-PC].[TAILNET].ts.net:8443`, puis `docker compose up -d api`.

## Dépannage
| Symptôme | Cause | Solution |
|---|---|---|
| `required variable … is missing a value` | Secrets absents de `.env` | Étape 1 |
| `migrate` en échec | Lire `docker compose logs migrate` | Corriger, puis `docker compose up -d` |
| « Code incorrect » alors qu'il est juste | Horloge du PC ou du téléphone décalée de plus de 30 s | Activer l'heure automatique sur les deux |
| « Trop d'essais » | 5 échecs en 15 minutes | Attendre 15 minutes |
| « Origine refusée » | Adresse ouverte différente de celle publiée | Utiliser l'adresse exacte (127.0.0.1 ou `.ts.net`) |

## Retour arrière
`docker compose run --rm migrate alembic downgrade -1` supprime les tables de la console, **ses comptes et son journal**, puis revenir au code précédent.
