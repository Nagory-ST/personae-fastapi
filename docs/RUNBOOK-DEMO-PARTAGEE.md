# Runbook — démo partagée par tunnel (Cloudflare Tunnel + Access)

> **Établi le 11/09/2026.** Objet : rendre la démo Personae consultable par **une personne identifiée**
> (le commanditaire) depuis son navigateur, **à tout moment**, sans rien installer chez elle, sans
> ouvrir de port sur la box, et sans coût.
>
> **Ce que c'est** : un accès privé, authentifié par Cloudflare Access, à une démo qui tourne sur une
> machine de Kévin. **Ce que ce n'est pas** : une mise en ligne. Le GATE PRODUCTION (15 exigences) ne
> s'applique pas tant que l'accès reste réservé à des personnes nommées. **Il s'applique intégralement
> le jour où l'URL est ouverte sans authentification** — et « juste pour voir » ne fait pas exception.
>
> **Convention de ce document** (doctrine `gest-doc`) : chaque commande porte `[VÉRIFIÉE]` si elle a été
> exécutée, `[NON VÉRIFIÉE]` sinon. Les commandes `cloudflared` sont **toutes NON VÉRIFIÉES** :
> l'outil n'est installé sur aucune machine au 11/09, et la machine cible n'est pas arrêtée.

---

## 0. Le préalable qui bloque : la machine

« Consultable à tout moment » impose **une machine allumée en permanence**. Trois possibilités, dans
l'ordre de préférence :

| Machine | État au 11/09/2026 | Verdict |
|---|---|---|
| **Homelab — VM 101 « SaaS Dev »** | 🟠 **Joignable, non authentifié (11/09/2026).** ~~Ping sans réponse~~ : c'était une mauvaise adresse (192.168.1.x dans le vault) ; le node répond en **192.168.0.37** (ENV-003 fermé). Reste : aucune clé SSH autorisée ni jeton API (**ENV-006**), Pi .115 instable (**ENV-005**), IP de la VM 101 [INCONNU] | **La bonne cible, mais ENV-006 d'abord.** |
| **PC de Kévin** | 🟢 Stack fonctionnelle (arrêtée depuis 11 jours, `docker compose up -d` suffit) | **Utilisable tout de suite**, mais la démo n'est accessible que PC allumé. Ce n'est pas « à tout moment » |
| **VPS à ~4 €/mois** (Hetzner CX22, OVH Starter) | — | Seule option « à tout moment » si le homelab reste HS. C'est le « coût particulier » minimal : à décider, pas à subir |

**Décision attendue de Kévin** avant toute exécution du §3. Le §1 et le §2 ne dépendent pas de la machine.

---

## 1. Ce qui est DÉJÀ fait dans le code — mode `shared`

Un quatrième état d'environnement, `ENVIRONMENT=shared`, durcit automatiquement la stack. **Un seul
prédicat** (`settings.is_exposed`) commande tous les durcissements : impossible d'en oublier un en
changeant de mode.

| Durcissement | `demo` | `shared` | Vérification |
|---|---|---|---|
| Cookie de session `secure` (TLS devant) | non | **oui** | en-tête `Set-Cookie` contient `Secure` |
| Documentation de l'API `/api/docs` | ouverte | **fermée (404)** | `curl -o /dev/null -w "%{http_code}" …/api/docs` → 404 |
| Inscription `/api/auth/inscription` | ouverte | **fermée (404)** | POST → 404 |
| Aide de connexion (comptes fictifs, mot de passe) | affichée | **retirée** | l'écran `/connexion` n'a plus le bloc |
| `/api/config` — ce que le front lit pour s'adapter | `{"mode":"demo","inscription_ouverte":true,"aide_connexion_affichee":true}` | `{"mode":"shared",…false,…false}` | `curl …/api/config` |

**Pourquoi l'inscription se ferme** : au premier compte réel, l'effacement RGPD self-service (Art. 17)
devient dû (CDC §6bis), et il n'est pas implémenté en démonstration. On ferme la porte plutôt que de
laisser naître une obligation qu'on ne peut pas honorer. Le commanditaire utilise un compte fictif.

**Tests** : 4 tests unitaires verrouillent ces comportements (`tests/test_config.py`), dont un qui
vérifie qu'une **faute de frappe** dans `ENVIRONMENT` est refusée au démarrage plutôt que de retomber
en silence sur le mode le plus ouvert.

**Ce que `shared` ne couvre PAS** (et qui reste vrai) : pas de limitation de débit, pas de sauvegarde
(le jeu est figé, `seed` le restaure), pas de monitoring. Acceptable pour un accès privé à une personne.
Inacceptable pour une URL publique.

---

## 2. Ce que Kévin fait lui-même — je ne peux pas le faire à sa place

Ces trois étapes exigent **son compte** et engagent **son domaine**. Aucune n'est automatisable d'ici,
et aucune ne doit l'être : créer un compte ou toucher au DNS de `netsystemsgroup.fr` sont ses actes.

### 2.1 Compte Cloudflare (gratuit) et domaine
1. Créer un compte sur cloudflare.com (offre Free).
2. Ajouter le domaine `netsystemsgroup.fr`. Cloudflare demande de **pointer les serveurs de noms du
   domaine vers les siens** (chez le registrar actuel). ⚠️ **Ça déplace la gestion DNS de tout le
   domaine** — y compris les enregistrements existants (site vitrine, mail). Cloudflare les importe
   automatiquement, mais **vérifier la liste avant de basculer**, et prévoir jusqu'à 24 h de propagation.
   Alternative sans toucher aux serveurs de noms : **un domaine dédié** à la démo (≈ 5–10 €/an) — c'est
   un coût, mais il isole complètement la démo du domaine de la marque.

### 2.2 Cloudflare Access — c'est LUI qui protège la démo
Dans le tableau de bord **Zero Trust** (gratuit jusqu'à 50 utilisateurs) :
1. Access → Applications → **Add an application** → Self-hosted.
2. Nom : `Personae démo` · domaine : `personae-demo.netsystemsgroup.fr`.
3. **Policy** : Allow · règle **Emails** → l'adresse de l'ami (et celle de Kévin). **Rien d'autre.**
4. Méthode de connexion : **One-time PIN** (code par e-mail). Aucun compte à créer chez l'ami.
5. Durée de session : 24 h convient.

Résultat : quiconque ouvre l'URL voit une page Cloudflare demandant son adresse. Seules les adresses
de la policy reçoivent un code. **La stack n'est jamais atteinte par un inconnu.**

### 2.3 Transmettre le mot de passe des comptes fictifs
Le mot de passe (`demo-personae-2026`) n'est plus affiché à l'écran en mode `shared`. Le donner à
l'ami **de vive voix ou par message direct** — pas dans un e-mail à côté du lien, pas écrit dans
l'application. Compte conseillé pour lui : `alexandre@example.org` (le compte de démonstration, qui
suit deux autres comptes et a un fil d'accueil vivant).

---

## 3. Sur la machine qui héberge — après la décision du §0

### 3.1 Installer cloudflared

Sous Debian (homelab ou VPS) `[NON VÉRIFIÉE]` :
```bash
curl -L --output cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo dpkg -i cloudflared.deb
cloudflared --version
```

Sous Windows (PC de Kévin) `[NON VÉRIFIÉE]` :
```powershell
winget install --id Cloudflare.cloudflared
cloudflared --version
```

### 3.2 Créer le tunnel `[NON VÉRIFIÉE]`
```bash
cloudflared tunnel login                       # ouvre le navigateur, choisir le domaine
cloudflared tunnel create personae-demo        # affiche l'ID du tunnel et crée <ID>.json
cloudflared tunnel route dns personae-demo personae-demo.netsystemsgroup.fr
```
La dernière commande crée l'enregistrement DNS `CNAME` automatiquement. **Le fichier `<ID>.json` est un
secret** : il reste sur la machine, il n'entre pas dans le dépôt (`.gitignore` le couvre), il ne
s'envoie pas.

### 3.3 Configurer
Copier `proxy/cloudflared/config.yml.example` vers `config.yml`, remplacer l'ID du tunnel et le chemin
du fichier de credentials. Le service cible est `http://127.0.0.1:8080` : **le proxy Caddy de la stack,
sur la boucle locale de la même machine**. Rien ne change dans `docker-compose.yml`.

### 3.4 Passer la stack en mode `shared` `[VÉRIFIÉE en local le 11/09]`
Dans `.env` : `ENVIRONMENT=shared`. Puis :
```bash
docker compose up -d --force-recreate api
curl -s http://127.0.0.1:8080/api/config
# attendu : {"mode":"shared","inscription_ouverte":false,"aide_connexion_affichee":false}
```

### 3.5 Lancer le tunnel comme service `[NON VÉRIFIÉE]`
```bash
sudo cloudflared service install      # Debian : service systemd, redémarre avec la machine
sudo systemctl status cloudflared
```
Sous Windows : `cloudflared service install` en PowerShell administrateur.

### 3.6 Vérifier — depuis un navigateur qui n'est PAS sur le réseau de Kévin
| Contrôle | Attendu |
|---|---|
| Ouvrir `https://personae-demo.netsystemsgroup.fr` | Page Cloudflare Access demandant une adresse |
| Adresse absente de la policy | Refus |
| Adresse de l'ami → code reçu → entrée | La démo s'affiche, en HTTPS (cadenas) |
| `/connexion` | **Aucun** bloc « Comptes de démonstration » |
| `/api/docs` | 404 |
| Connexion avec `alexandre@example.org` | Fonctionne ; le cookie est `Secure` |
| Le pivot : `/oeuvres/dune-2021` → « Adapté de → Dune (1965) » | Fonctionne |

---

## 4. Retrait

Couper l'accès, dans l'ordre :
1. Zero Trust → Access → supprimer la policy, ou l'application entière → **l'ami ne peut plus entrer,
   immédiatement**, même si le tunnel tourne encore.
2. `sudo systemctl stop cloudflared` (ou `cloudflared service uninstall`).
3. `ENVIRONMENT=demo` dans `.env`, `docker compose up -d --force-recreate api` → retour boucle locale.
4. `cloudflared tunnel delete personae-demo` pour supprimer le tunnel côté Cloudflare.

---

## 5. Incidents prévisibles

| Symptôme | Cause probable | Conduite |
|---|---|---|
| Cloudflare affiche « 502 Bad Gateway » | La stack est arrêtée sur la machine | `docker compose ps` puis `up -d` |
| L'ami ne reçoit pas le code | Adresse absente de la policy, ou faute de frappe | Vérifier la policy Access — **ne pas** élargir à « tout le monde » pour dépanner |
| Connexion impossible malgré le bon mot de passe | Le cookie `Secure` n'est pas accepté parce que l'URL est en HTTP | Toujours passer par l'URL HTTPS du tunnel, jamais par une IP directe |
| Le fil d'accueil est vide | L'ami s'est connecté avec un compte qui ne suit personne | Lui indiquer `alexandre@example.org` |
| Données modifiées par erreur pendant une séance | — | Refusé en mode exposé (AD1) : repasser `ENVIRONMENT=demo`, puis `docker compose run --rm migrate python -m app.seed.seed`, puis remettre le mode |

---

## 6. Ce que ce runbook laisse ouvert

- **ENV-003.** Rien de ce document ne répare le homelab. Tant qu'il est HS, « à tout moment » passe
  par le PC (donc pas vraiment « à tout moment ») ou par un VPS payant.
- **Les polices** (lot L9) restent chargées depuis Google Fonts. Sans conséquence ici — l'ami a du réseau.
- **Q-16**, le cadre contractuel avec ce même commanditaire : toujours pas écrit. Lui donner un accès
  permanent à la démo rend la question un peu plus pressante, pas moins.
