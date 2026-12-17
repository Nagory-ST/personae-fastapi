# PROC-NSG-20261217-01 — Ouvrir Personae (dev) à ton téléphone et à ton associé avec Tailscale

| Champ | Valeur |
|---|---|
| Référence | PROC-NSG-20261217-01 |
| Version | 1.0 |
| Date | 17/12/2026 |
| Auteur | Kévin — NSG / Personae |
| Niveau requis | Avancé |
| Durée estimée | ~20 min (partie A) + ~10 min (partie B, avec ton associé) |
| Impact production | Aucun : environnement de développement seulement |
| Retour arrière | Possible, immédiat |

## 1. Objectif

Rendre la version de dev de Personae, qui tourne dans Docker sur ton PC, accessible en HTTPS depuis ton téléphone et depuis les appareils de ton associé. Tout passe par le réseau privé Tailscale : aucun port n'est ouvert sur la box et rien n'est publié sur Internet.

## 2. Périmètre

- **S'applique à :** la stack Docker Personae sur le PC Windows de Kévin (Docker Desktop + WSL), dont le point d'entrée est le proxy sur `http://127.0.0.1:8080`.
- **Accès donnés :** les appareils de Kévin (son compte Tailscale) et ceux de son associé, via le **partage d'une seule machine**. L'associé ne voit pas le reste de ton réseau (homelab, autres PC).
- **Ne s'applique pas à :**
  - la production OVH ;
  - une démo publique : c'est le runbook `docs/RUNBOOK-DEMO-PARTAGEE.md` (Cloudflare Access) ;
  - **Tailscale Funnel**, qui publie sur Internet et est **interdit ici**.
- **Disponibilité :** l'accès n'existe que **PC allumé, non en veille, Docker et Tailscale démarrés**. Pour un accès permanent, il faudra la VM du homelab ou un VPS (autre procédure).

## 3. Prérequis

- **État initial attendu :** la stack tourne. `docker compose ps` montre `db`, `api`, `web` et `proxy` en `running` / `healthy`, et `http://127.0.0.1:8080` affiche Personae sur le PC.
- **Comptes :**
  - toi : un compte Tailscale, propriétaire de ton tailnet ;
  - ton associé : **son propre** compte Tailscale (gratuit). Il le crée lui-même : c'est son compte, pas le tien.
- **Logiciels :** Tailscale sur ton PC Windows, sur ton téléphone, et sur le ou les appareils de ton associé (iOS, Android, Windows ou macOS).
- **Sauvegarde :** aucune nécessaire, la procédure ne touche ni aux données ni au code. Exception : **copie ta politique d'accès Tailscale actuelle** avant l'étape 8, voir le retour arrière.

## 4. Avertissements

> ⚠️ **Partager une machine Tailscale peut ouvrir tous ses ports**, pas seulement Personae. Ton PC Windows peut exposer le bureau à distance (3389), le partage de fichiers (445) ou d'autres services. L'étape 8 limite l'accès de ton associé au port 443 (HTTPS). **Ne saute pas l'étape 8.**

> ⚠️ **Ne passe jamais les ports Docker sur `0.0.0.0`** pour « faire marcher » l'accès. La règle CA-03 du projet les garde sur `127.0.0.1`. Tailscale Serve s'y branche en local : il n'y a aucune raison de changer `docker-compose.yml`.

> ⚠️ **En mode `demo` (le mode actuel de dev), l'inscription est ouverte** et l'écran de connexion affiche les comptes de démonstration. Tout compte créé par ton associé vit dans la base de dev et **disparaît au prochain `seed`**. Le mode `shared` les ferme (§ 9).

> ⚠️ **N'utilise pas `tailscale funnel`** : il publie le site sur Internet, pour n'importe qui.

## 5. Procédure

### Partie A — Ton PC et ton téléphone

**1. Installer Tailscale sur le PC Windows**

Télécharger depuis https://tailscale.com/download, installer, puis se connecter avec ton compte.

*Résultat attendu :* l'icône Tailscale de la zone de notification affiche « Connected ».

---

**2. Vérifier que MagicDNS est actif**

`https://login.tailscale.com/admin/dns` → section **MagicDNS** → doit être activé (c'est le défaut des tailnets récents).

*Résultat attendu :* MagicDNS « Enabled ». Note le **nom de ton tailnet** affiché sur cette page (de la forme `tailXXXX.ts.net`).

---

**3. Activer les certificats HTTPS**

Même page (`admin/dns`) → section **HTTPS Certificates** → **Enable HTTPS**. `[À CONFIRMER : libellé exact du bouton dans la console]`

Sans cette option, `tailscale serve` ne peut pas fournir de certificat. Il affiche alors un lien pour l'activer : suis-le.

*Résultat attendu :* HTTPS activé.

---

**4. Vérifier que Personae répond en local**

```powershell
# sur le PC de Kévin — PowerShell, utilisateur normal
curl.exe -s -o NUL -w "%{http_code}`n" http://127.0.0.1:8080/
```

*Résultat attendu :* `200`. Sinon → Dépannage, ligne « 502 / page vide ».

---

**5. Publier Personae dans le tailnet**

```powershell
# sur le PC de Kévin — PowerShell
tailscale serve --bg --https=443 http://127.0.0.1:8080
```

*Résultat attendu :* Tailscale affiche l'adresse publiée, de la forme
`https://<nom-du-pc>.<ton-tailnet>.ts.net/` → proxy `http://127.0.0.1:8080`,
puis « Serve started and running in the background ». **Note cette adresse** : c'est celle que ton téléphone et ton associé ouvriront.

---

**6. Contrôler la publication**

```powershell
# sur le PC de Kévin — PowerShell
tailscale serve status
```

*Résultat attendu :* une seule entrée `https://<nom-du-pc>.<ton-tailnet>.ts.net (tailnet only)` → `http://127.0.0.1:8080`. La mention **tailnet only** confirme que rien n'est publié sur Internet.

---

**7. Ouvrir Personae sur ton téléphone**

Installer l'app Tailscale (App Store / Play Store) → se connecter avec **ton** compte → activer le VPN → ouvrir dans le navigateur l'adresse notée à l'étape 5.

*Résultat attendu :* Personae s'affiche avec le cadenas HTTPS, et la barre de navigation est en bas de l'écran (version téléphone).

### Partie B — L'accès de ton associé

**8. Limiter ce que voit un utilisateur invité**

Avant de modifier quoi que ce soit, ouvrir `https://login.tailscale.com/admin/acls` → onglet de l'éditeur JSON → **copier toute la politique actuelle** dans un fichier de sauvegarde.

Ensuite, dans le tableau `grants` (le créer s'il n'existe pas) :
- **remplacer** la règle « tout autorisé » par défaut par une règle réservée aux membres de ton tailnet ;
- **ajouter** la règle des invités.

```json
"grants": [
  // Toi et tes appareils : accès complet, comme avant.
  { "src": ["autogroup:member"], "dst": ["*"], "ip": ["*"] },
  // Invités (partage de machine) : HTTPS uniquement.
  { "src": ["autogroup:shared"], "dst": ["*"], "ip": ["443"] }
]
```

Si ta politique contient déjà des règles propres au homelab (OPNsense, routeur de sous-réseau…), **garde-les**. Ne remplace que la règle générique `src: ["*"]`.

`[À CONFIRMER]` Selon ta politique actuelle, la règle par défaut est écrite sous l'ancienne forme `"acls": [{"action": "accept", "src": ["*"], "dst": ["*:*"]}]`. Dans ce cas, remplace `"*"` par `"autogroup:member"` dans `src` et ajoute la règle invités ci-dessus. Utilise l'onglet **Preview rules** de la console pour vérifier avant d'enregistrer.

*Résultat attendu :* la console enregistre sans erreur, et **Preview rules** pour un utilisateur partagé ne montre que `:443` sur ton PC.

---

**9. Partager ton PC avec ton associé**

`https://login.tailscale.com/admin/machines` → ligne de ton PC → menu **…** → **Share** → saisir **l'e-mail de ton associé** (invitation à usage unique) → envoyer.

Préfère l'e-mail au lien réutilisable : un lien se transmet comme un mot de passe.

*Résultat attendu :* l'invitation apparaît « en attente ». Un lien non utilisé expire après 30 jours.

---

**10. Faire accepter l'invitation (côté associé)**

Ton associé :
- installe Tailscale sur son téléphone ou son PC ;
- crée **son** compte ;
- ouvre le lien reçu par e-mail ;
- clique sur **Accept**.

Il doit être propriétaire ou administrateur de son propre tailnet, ce qui est le cas par défaut à la création du compte.

*Résultat attendu :* ton PC apparaît dans la liste des machines de son application Tailscale.

---

**11. Ouvrir Personae (côté associé)**

Avec le VPN Tailscale actif, ouvrir **l'adresse complète** notée à l'étape 5 : `https://<nom-du-pc>.<ton-tailnet>.ts.net`. Le nom court du PC ne fonctionne pas pour une machine partagée.

*Résultat attendu :* Personae s'affiche avec le cadenas HTTPS.

## 6. Vérification

1. **Sur ton téléphone et sur un appareil de ton associé :**
   - la page d'accueil s'affiche en HTTPS ;
   - la connexion avec un compte de démonstration aboutit ;
   - le profil s'ouvre.

   La connexion est le test qui compte : c'est une écriture, que l'API refuse si l'en-tête `Origin` ne correspond pas à l'hôte servi.
2. **Sur le PC :** `tailscale serve status` montre toujours `(tailnet only)`.
3. **Contrôle de l'étape 8 :** dans la console, **Access controls → Preview rules** pour l'utilisateur de ton associé → seul le port `443` de ton PC est listé.

**Ce qui a été testé avant la rédaction (banc, 17/12/2026) :**
- Une connexion via le proxy avec `Host` et `Origin` réglés sur un nom en `.ts.net` répond `200`, et une origine étrangère répond `403`.
- Les pages `/` et `/connexion` répondent `200` avec ce même en-tête `Host`.

**NON TESTÉ :**
- les commandes Tailscale elles-mêmes, qui ne peuvent être exécutées que sur ton PC et ton compte ;
- le passage par Caddy, le proxy réel de Docker. Caddy conserve l'en-tête `Host` par défaut, et Tailscale Serve aussi d'après deux sources indépendantes, mais je ne l'ai pas observé de bout en bout.

## 7. Retour arrière (rollback)

| Pour annuler | Commande / chemin |
|---|---|
| La publication Personae | `tailscale serve --https=443 off` (ou `tailscale serve reset` pour tout effacer) |
| L'accès de ton associé | `admin/machines` → ton PC → **Share** → **…** → **Revoke invite**. Effet immédiat |
| La politique d'accès (étape 8) | `admin/acls` → recoller la sauvegarde faite à l'étape 8 → enregistrer |
| Tailscale sur le PC | Désinstaller depuis Paramètres Windows → Applications |

Aucune étape n'est irréversible. Rien n'a été modifié dans Docker, dans le code ni dans la base.

## 8. Dépannage

| Symptôme | Cause probable | Action |
|---|---|---|
| La page s'affiche, mais la connexion échoue avec « Origine refusée » (403) | Un intermédiaire réécrit l'en-tête `Host` (autre proxy, extension de navigateur, adresse IP Tailscale au lieu du nom `.ts.net`) | Utiliser **l'adresse `.ts.net`**, pas l'IP `100.x.y.z`. Publier directement `http://127.0.0.1:8080` comme à l'étape 5, sans autre proxy |
| Erreur de certificat / « connexion non sécurisée » | HTTPS non activé dans la console, ou adresse ouverte en `http://` | Étape 3, puis rouvrir en `https://` |
| L'associé ne trouve pas le site (nom introuvable) | Nom court utilisé, ou MagicDNS désactivé de son côté | Adresse complète `<pc>.<ton-tailnet>.ts.net`, MagicDNS actif dans **son** tailnet |
| Le site ne répond plus du tout | PC éteint ou en veille, Tailscale déconnecté, Docker Desktop fermé | Réveiller le PC, vérifier l'icône Tailscale, relancer Docker Desktop puis `docker compose up -d` |
| 502 / page vide via Tailscale, mais `curl` à l'étape 4 échoue aussi | La stack n'est pas démarrée ou l'API est en `unhealthy` | `docker compose ps`. Si l'API est `unhealthy` après une mise à jour : `docker compose exec api alembic upgrade head`, puis le seed, puis `docker compose up -d` (incident déjà rencontré après le lot P) |
| `permission denied … docker.sock` dans WSL | Utilisateur hors du groupe docker (incident déjà rencontré) | `sudo usermod -aG docker $USER`, puis `wsl --shutdown` et rouvrir |
| L'associé atteint autre chose que Personae sur ton PC | Étape 8 non faite, ou règle `src: ["*"]` laissée en place | Refaire l'étape 8 et vérifier avec **Preview rules** |

## 9. Annexes

- **Option — mode `shared` pour ton associé.** `ENVIRONMENT=shared` dans `.env` ferme l'inscription et la documentation de l'API, retire l'aide de connexion et rend le cookie `Secure`, ce qui fonctionne puisque Tailscale fournit le HTTPS. Revers : tu dois alors lui transmettre un compte de démonstration en privé, et toi non plus ne peux plus t'inscrire en dev. Détail dans `docs/RUNBOOK-DEMO-PARTAGEE.md` § 1.
- **Documentation Tailscale :** Serve — https://tailscale.com/kb/1242/tailscale-serve · Partage de machine — https://tailscale.com/kb/1084/sharing · Politique d'accès — https://login.tailscale.com/admin/acls
- **Pourquoi ça marche sans toucher au code :** le proxy Caddy sert le front et l'API sur la même origine (ADR D-13). Tailscale Serve termine le HTTPS et transmet la requête à `127.0.0.1:8080` en conservant le nom `.ts.net` comme hôte. L'API voit donc `Origin` égal à `Host` et accepte les écritures.
