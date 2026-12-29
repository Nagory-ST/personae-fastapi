# Espace admin Personae — plan (23/12/2026)

**Objectif** : un site séparé de Personae, réservé à Kévin et à son associé, pour gérer le catalogue,
les comptes et le travail de l'équipe (tâches, notes, projets).

## Décisions de Kévin (23/12)
- Ni surcouche ni sous-page de l'appli : un **site à part, avec ses identifiants**.
- **Comptes admin distincts + code à 6 chiffres** (application d'authentification).
- Suppression d'une œuvre : **corbeille 30 jours** (avis et collections compris), puis suppression définitive.
- Organisation v1 : tâches (tableau et calendrier), notes et idées, suivi de projet par lots. Pas de tâches récurrentes.
- Canevas validé avant le code.

## Architecture proposée
- `admin/` : front Next séparé (mêmes versions que `frontend/`), conteneur `admin-web`.
- **Lien depuis Personae** (demande de Kévin, 23/12) : « Console », à côté du profil, pour les seuls comptes désignés (`app_user.lien_console`,
  posé en ligne de commande). Il n'ouvre **aucun droit** : la console demande ensuite un compte admin et le code OTP.
- API séparée : `app.admin.main:app`, même code et même image que l'API, **autre processus** (`admin-api`).
  Le proxy public (:8080) n'a aucune route vers elle ; un second site Caddy (:8081) sert admin-web + admin-api.
  L'API publique ne contient aucune route d'administration.
- Exposition : 127.0.0.1 en dev. Sur OVH : sous-domaine dédié, `noindex`, accès réseau restreint (Tailscale ou liste d'IP).
- Connexion : table `admin_account` (sans lien avec `app_user`), bcrypt, TOTP (RFC 6238, secret chiffré par une clé
  d'environnement, anti-rejeu), 8 codes de secours hachés à usage unique, limite d'essais. Sessions opaques en base
  (empreinte du jeton, révocables, 8 h max, 30 min d'inactivité), cookie `httpOnly` + `SameSite=Strict`, contrôle d'origine.
  Création des comptes **en ligne de commande** seulement : aucune inscription, aucun mot de passe par défaut.
- Re-saisie du code pour les actions irréversibles (effacer un compte, vider la corbeille).
- Journal : `admin_action_log` rattaché à `admin_account` ; chaque écriture = une ligne (qui, quoi, motif si exigé), non modifiable depuis l'interface.

## Fonctions v1
| Module | Contenu |
|---|---|
| Tableau de bord | chiffres du catalogue et des comptes, tâches proches, corbeille, dernières actions |
| Catalogue | liste filtrable ; ajouter, modifier (titre, dates, genres, crédits, relations, synopsis, champs du type), corbeille, restauration ; personnes ; genres ; sélections de l'accueil |
| Utilisateurs | liste ; fiche ; désactiver / réactiver ; retirer un avis, une photo ou une bannière (motif) ; effacement RGPD (`erasure_log`) |
| Organisation | projets → lots → tâches (responsable, priorité, échéance) ; tableau et calendrier ; notes avec étiquettes, transformables en tâche |
| Journal | qui a fait quoi, filtrable |

Hors v1 : invitations et réinitialisation de mot de passe (lot C), signalements (lot E), imports de masse (lot F),
SQL libre, tâches récurrentes, notifications par e-mail.

## Points durs
1. **Corbeille** : `work.deleted_at`. Toutes les lectures publiques (listes, recherche, facettes, accueil, profils, badges,
   notes moyennes, suggestions, relations) doivent ignorer une œuvre en corbeille — un seul point de passage, prouvé par test sur chaque route.
2. **Données personnelles** : l'admin n'affiche ni mot de passe ni empreinte ; l'e-mail n'apparaît que sur la fiche ; un profil
   privé n'est pas ouvert « par curiosité » (contenu privé masqué, seulement les compteurs).
3. ~~`admin_action_log.actor_id` et `work_field_override.set_by_user_id` pointent sur `app_user`~~ : migrés (AD1, AD2).
4. Une œuvre corrigée à la main ne doit pas être écrasée par un futur import (`work_field_override`).
5. Deux personnes modifient en même temps : refus 409 si la fiche a changé depuis l'ouverture.

## Lots
AD1 socle, connexion, sécurité · AD2 catalogue et corbeille · AD3 utilisateurs et journal · AD4 organisation · AD5 tableau de bord, audit final, livraison.

## Audit : niveau Complet
Modules : socle, web exposé, données personnelles, infra, visuel.
Contraintes : l'application d'authentification sur un vrai téléphone et Docker sur le PC de Kévin sont testés par Kévin (sinon « NON TESTÉ »).

## Audit du plan (23/12) : GO SOUS CONDITIONS — conditions intégrées
**Bloquants, réglés dans le plan :**
1. **Trois rôles PostgreSQL** : propriétaire (migrations, seed), `personae_app` (aucun droit sur les tables admin, organisation, journal),
   `personae_admin` (ne lit pas `app_user.password_hash` ; journal en INSERT/SELECT). Sans cela, une faille de l'API publique lirait les comptes admin.
2. **Corbeille = filtre global SQLAlchemy** (`do_orm_execute` + `with_loader_criteria`) sur la session de l'API publique, étendu aux tables filles
   lues sans passer par `work` (avis, collections, références, relations). Un test par route, et un test qui échoue si le filtre est retiré.
3. **`slug` devient une vraie colonne unique** (avancé du lot F à AD2), corbeille comprise.
4. **Effacement RGPD livré avec le lot D** (un seul service pour l'admin et l'utilisateur). Avant : désactivation seulement.
5. **Seed refusé sur une base réelle** (`TRUNCATE … CASCADE`) ; aucune clé étrangère de l'organisation vers `work` ou `app_user`.

**À corriger, repris dans les lots :** réseau Docker et secrets propres à l'admin ; cookie `__Host-` ; `Origin` obligatoire en écriture ;
limite d'essais en base (mot de passe, code, codes de secours) ; CLI `creer` / `reinit-totp` / `desactiver` ; routes `DELETE /api/admin/users/…`
et `is_superadmin` retirés de l'API publique ; « Annuler » et vitrine face à une œuvre en corbeille ; purge par commande journalisée (cron) ;
colonne `version` pour le conflit 409 ; journal pseudonymisable par le seul effacement ; empreinte du seed étendue (`deleted_at`, `status`, `is_active`) ;
dossier `commun/` partagé par les deux fronts ; avis retiré : motif visible par l'auteur, republication bloquée.
**CDC à amender :** F-03 (« pas de back-office complet »), RG-20 (purge automatique), SEC-01 (session admin en base).
**Écarté :** l'auditeur jugeait « note → tâche » superflu ; Kévin l'a choisi, on garde. Genres : libellé et ordre modifiables, pas de création en v1 (chaque genre a ses couleurs dans le code).

**Décidé (23/12) :** thème **papier clair**. **À trancher :** personne connue par une seule œuvre en corbeille (proposition : masquée avec elle).

## Propositions de la communauté (23/12, demande de Kévin) — lot PR
**Décisions de Kévin :** les membres **Créateur** et **Prime** proposent des **œuvres** ; **tous les comptes votent** ; un admin **valide** toujours l'ajout.
**Réglages proposés (modifiables) :** 3 propositions en cours par personne ; une voix par compte et par proposition, retirable ; vote ouvert 30 jours,
puis « En cours d'examen » ; statuts `en_vote`, `a_decider`, `ajoutee`, `refusee` (motif obligatoire, montré à l'auteur), `retiree`.

- **Trois comptes, deux logiques** (précisé par Kévin le 23/12) : **Prime** = abonnement le plus haut des membres classiques ;
  **Créateur** = personne ou groupe **référencé dans l'application** pour ce qu'il crée (musique, vidéo, documentaire…). Ce n'est pas un palier sous Prime.
- **Formule** : `app_user.formule` (`gratuite` / `prime` ; « créateur » est à part, voir le lot CR), vérifiée côté serveur, changée seulement depuis l'admin et journalisée.
  **Aucun paiement** ici : la bêta est gratuite, l'encaissement attend la société. Une formule perdue ne retire pas les propositions en cours.
- **Données** : `proposition` (type, titre, année, personne, lien, motif 280 caractères, auteur, statut, œuvre créée) et `proposition_vote` (clé unique compte + proposition).
- **Doublons** : contrôle sur titre normalisé + type + année, contre le catalogue (corbeille comprise, sans la révéler) et les propositions ouvertes.
- **Lien** : domaines autorisés seulement (Wikidata, MusicBrainz, OpenLibrary) ; jamais ouvert par le serveur (pas de SSRF).
- **Vie privée** : nom de l'auteur affiché seulement si son profil est public, sinon « un membre » ; la liste des votants n'est jamais exposée.
- **Effacement (lot D)** : votes supprimés, propositions anonymisées. Compte désactivé : ses voix ne comptent plus, ses propositions sont masquées.
- **Texte libre public** : signalement et retrait dépendent du lot E, bloquant avant l'ouverture, pas avant le développement.
- **Ajout** : « Préparer la fiche » préremplit le formulaire ; œuvre créée et proposition close dans la même transaction (409 si l'autre admin a déjà décidé).
- **Tests obligatoires** : compte gratuit → 403 à la proposition ; double vote simultané → une voix ; vote hors délai → refus ; 4e proposition → refus ;
  auteur privé jamais nommé, sur toutes les routes ; l'API publique ne peut pas écrire `formule`.
- **Accès** : page sous Explorer, et depuis une recherche sans résultat. Le menu validé (Accueil, Explorer, Ma collection) ne change pas.

**Ordre :** voir « Rôle de la console » (28/12). PR vient après AD3 et CR : le droit de proposer est `prime` OU créateur validé.
Cet ajout est postérieur à l'audit du plan : **à faire auditer avant de coder les lots CR et PR**.
- **Conflit d'intérêts** : un créateur peut proposer sa propre œuvre ; c'est déclaré, signalé dans l'admin, et affiché publiquement **seulement si son profil est public** (sinon, cela relierait les deux) ; il ne vote pas pour elle (contrôle serveur).
  Son lien officiel (site, chaîne) remplace alors Wikidata ; ce domaine libre s'affiche comme lien externe `nofollow`, jamais ouvert par le serveur.

## Créateurs référencés — lot CR (plan audité le 28/12)
- `fiche_createur` : compte (unique), domaines, lien officiel, `person_id` (sa fiche dans le catalogue, donc ses œuvres), vérifiée par / le.
- **Vérification d'identité par les deux fondateurs avant tout référencement** : sinon n'importe qui se fait passer pour un artiste. Journalisée, révocable.
- Une page de créateur est publique par nature, alors que les profils sont privés par défaut : consentement explicite, et le profil personnel (avis, collection) garde sa propre visibilité.
- **Catalogue** : « documentaire » existe comme genre ; **« vidéo » n'existe pas** : nouveau type d'œuvre (valeur en base, onglet Explorer, jaquette, badges).
- Personae référence et renvoie vers l'œuvre ; **aucun hébergement** de musique ou de vidéo (droits, coût, statut d'hébergeur).

**Décisions de Kévin (28/12) :** page publique **dès la bêta**, en version simple ; compte Créateur **gratuit**, accordé
seulement quand **les deux fondateurs** l'ont validé ; **badge Créateur** ; type d'œuvre **« Vidéo »** accepté.

**Plan du lot CR, après audit (28/12, GO SOUS CONDITIONS ; les 3 bloquants sont intégrés ici) :**
- **Créateur n'est pas une formule.** `app_user.formule` vaut `gratuite` ou `prime` ; un créateur garde la sienne. Est créateur un
  compte dont la `fiche_createur` est validée.
- **Fondateur = attribut** `admin_account.fondateur`, posé en ligne de commande et journalisé. « Deux comptes admin » ne suffirait pas :
  une seule personne peut en ouvrir deux. Il faut l'accord de **deux fondateurs distincts et actifs**, vérifiés dans la transaction du second accord.
  Limite de confiance : qui a accès au serveur peut créer un fondateur.
- **Un accord porte sur l'empreinte de la fiche lue**, pris sous verrou. **Tout** champ public modifié (nom, lien, texte, œuvres rattachées) remet les
  accords à zéro ; la version déjà validée reste en ligne jusqu'au nouvel accord. `person_id` ne se règle que depuis la console, est unique, et peut être vide.
- **Refuser ou révoquer : un seul fondateur suffit**, avec un motif montré au membre et un recours. Effet immédiat.
- **Fondateur désactivé** : son accord ne compte plus sur une demande en attente ; une fiche déjà validée le reste, avec une alerte.
- **États montrés au membre** : demandée, en attente du second accord, validée, refusée (motif), révoquée (motif).
- **Preuve** : code aléatoire propre à la fiche, qui expire et change avec le lien, affiché par le membre sur sa page officielle. Il prouve le contrôle du lien,
  pas que c'est le bon : le fondateur part d'une source indépendante. Nouveau contrôle possible à tout moment. Le serveur n'ouvre jamais le lien.
- **Lien** : `https` seulement, sans identifiants, domaine réel affiché, `rel="nofollow noopener noreferrer"`.
- **Page publique** : nom, badge, texte court, lien, œuvres visibles du catalogue. Jamais l'identifiant du compte ; ni pseudo ni lien vers le profil, sauf profil public (décision 4).
- **Fusion et suppression d'une personne** (AD2b) : la fusion déplace la fiche créateur, et refuse si les deux en ont une ; la suppression refuse une personne liée.
- **Groupe** : un seul compte représentant. La décision 3 porte alors sur les œuvres du groupe ; ses membres crédités séparément ne sont pas reliés à ce compte.
- **Compte désactivé ou supprimé** : page en 404, badge masqué, droit de proposer suspendu (à couvrir par l'oracle « désactivé = supprimé »).
- **Accord du membre** : case séparée, horodatée (`user_consent`, donc `policy_version` du lot H) ; la retirer dépublie aussitôt. Durée de conservation des demandes : lot D.
- **Signalement** : `report` doit pouvoir viser une page de créateur et une proposition. Bloquant avant l'ouverture, comme pour PR.
- **Droits de base** : l'API publique n'écrit ni le statut, ni les accords.

**Type « Vidéo »** (`video`), par migration (une base réelle ne passe pas par le jeu de test), `is_enabled = false` jusqu'à ce que tout soit prêt :
- limite : vidéo = publiée d'abord en ligne ; film = sortie en salle, télévision ou plateforme. Un documentaire garde son genre, quel que soit le type ;
- durée en minutes, arrondie, 1 au minimum ; lien officiel contrôlé comme celui du créateur ; aucun hébergement, aucun lecteur intégré ;
- à toucher : `admin/oeuvres.py` (`ATTRIBUTS`, `Literal`), rôles de crédit, `FormulaireOeuvre`, `TYPES`, `Jaquette` (deux copies), `Icon`, Explorer, Collection,
  menu, `statuts.ts`, Classement et jetons `--domaine-*`, `schemas/social.py` (4 domaines de goûts au maximum), `check_integrity`. Badges et classement ignorent le domaine Vidéo tant que ses 8 badges ne sont pas dessinés.

**Tranché par Kévin (28/12) :**
1. Lui et son associé **peuvent être créateurs**, avec exactement la même double validation que les autres. Un fondateur donne donc l'un des deux accords
   sur sa propre fiche ; l'autre fondateur reste nécessaire. La console ne peut pas le repérer (comptes admin et comptes Personae sont sans lien) : il le dit dans la demande.
2. L'un des deux absent : la demande **attend**, et le membre voit qu'elle est en attente (règle « pour le moment »).
3. Un créateur **ne note pas ses propres œuvres** : refus côté serveur sur toute œuvre dont l'équipe cite sa personne. Ses notes déjà
   posées sont retirées des moyennes au moment où l'œuvre lui est rattachée ; la console le dit avant de confirmer.
   La règle se **calcule à la lecture** (compte → fiche validée → personne → équipe de l'œuvre), rien n'est effacé : crédit ajouté ou retiré, personnes
   fusionnées, `person_id` changé ou fiche révoquée s'appliquent d'eux-mêmes, et la note revient si le lien disparaît. Elle vaut aussi pour badges et classement.
   Fiche sans `person_id` : rien ne peut être refusé, la console le signale tant que le lien n'est pas fait.
4. **Pas de badge Créateur sur ses avis si son profil est privé.** Le compte d'un créateur est pensé public et lié à son nom d'artiste :
   on le lui propose à l'activation, **le choix reste le sien**, comme pour tout membre. Public : sa page et son profil se renvoient l'un à l'autre, et le badge
   suit son nom. Privé : rien ne relie les deux. Passer de public à privé retire aussitôt les liens et le badge, anciens avis compris (calculé à la lecture).
5. Les 8 badges à gagner du domaine Vidéo : **plus tard**. On avance étape par étape.

**Précisions pour le lot PR, après audit :** plafond de 3 propositions compté sous verrou, plus un quota par mois ; « en cours d'examen » calculé à la lecture, sans
tâche planifiée ; un doublon avec une œuvre à la corbeille n'est dit qu'à l'admin ; « un membre » et « c'est mon œuvre » jamais affichés ensemble ; compte désactivé ou
créateur révoqué : ses propositions en cours sont retirées ; liens vidéo : règle propre, Wikidata et MusicBrainz n'en couvrent presque aucune.

## Lot AD1 — livré le 23/12
Connexion (mot de passe + OTP), activation par QR code, codes de secours, sessions, journal (20 dernières actions), lien « Console », rôles PostgreSQL,
service `migrate`, réseaux Docker séparés. Les deux retraits d'image modérés sont passés de l'API publique à la console (écran : AD3).
**Écarts assumés :** pas de dossier `commun/` — un seul fichier est dupliqué (`proxy.ts`, CSP) et la CI échoue s'il diverge ;
`work_field_override.set_by_user_id` sera repointé en AD2, avec son premier usage.
**Ajouter une table de console :** `TABLES_CONSOLE` et `DROITS_ADMIN` dans `app/admin/roles.py` (sinon l'API publique la lirait ; un test l'arrête pour les noms en `admin_`).

## Lot CR1 — créateurs, partie serveur (29/12)
Trois étapes : **CR1** serveur (ici), **CR2** écrans (après planches), **CR3** type « Vidéo ».
- **Tables** : `createur_demande` (écrite par le membre), `fiche_createur` (version en ligne et dernière décision) et `createur_accord` (console seule). L'état ne se stocke pas, il se calcule (`services/createurs.py`).
- **Nommer un fondateur** : `docker compose exec admin-api python -m app.admin.cli fondateur --email …` (`--retirer` pour l'inverse). À faire pour Kévin et pour son associé : sans deux fondateurs, aucune page ne peut être mise en ligne.
- **Retirer sa page** n'autorise pas à noter ses propres œuvres : seule la révocation lève la règle. Sinon il suffirait de la retirer pour se noter. Conservation de ce lien : lot D.
- **Refus ou révocation** : la personne du catalogue est libérée, pour que le vrai artiste puisse y être relié. Une version encore en ligne garde la sienne. La révocation libère aussi l'adresse.
- **Fusion de personnes** : elle annule les accords en attente. Sur une page déjà en ligne, elle déplace la fiche, et les œuvres affichées suivent sans nouvel accord : à dire avant de confirmer (CR2).
- **Code de preuve expiré** : il n'empêche pas l'accord, le fondateur a pu le contrôler avant. À montrer nettement (CR2).
- **À reprendre au lot D** : après un retrait, la version validée (nom, texte, lien, domaines) reste en base sans être servie, et le journal garde « relié à <nom> ».
- **Texte de l'accord** : version `provisoire-2026-12`, à remplacer au lot H.

## Lot AD2 — livré le 24/12
Œuvres (liste, ajout, modification) et corbeille. Personne sans autre œuvre visible : masquée avec elle (proposition faite à Kévin le 23/12, sans objection).
- **Une nouvelle table fille de `work`** lue par l'API publique s'ajoute à `core/corbeille.py` ; `tests/test_corbeille.py` échoue si une route la trahit.
- **Purge** : dans le processus `admin-api`, chaque heure (pas de cron à installer) ; journal « Automatique ».
- **Un lien entre œuvres fait avancer la version des DEUX fiches** : sinon enregistrer l'une effacerait le lien posé depuis l'autre.
- **Recharger le jeu de démonstration refuse** s'il existe des œuvres saisies ou modifiées dans la console (`--ecraser` pour forcer).
**Écarts avec les planches :** l'ordre des genres n'est pas réglable (la couleur d'accent suit l'ordre du catalogue) ; équipe réordonnée par flèches, pas au glisser ;
actions groupées limitées à la corbeille. **Limite connue :** le bouton Précédent du navigateur quitte une fiche sans prévenir.
## Rôle de la console (28/12, demande de Kévin)
« Gérer l'ensemble des évolutions et le bon fonctionnement de l'application. » Conséquences :
- **Ordre changé** : AD3 → **AD4 → AD5** → CR → PR. Le pilotage passe avant les créateurs et les propositions.
- **AD4 (évolutions)** : suivi par lots prérempli avec `docs/PLAN-BETA.md`, tâches, notes et idées.
- **AD5 (bon fonctionnement)** : tableau de bord avec l'état de chaque service, la version du schéma, les erreurs
  récentes sans donnée personnelle, la dernière purge et la dernière sauvegarde (à partir du lot I pour celle-ci).

## Lot AD2b — livré le 28/12
- **Personnes** : liste filtrable (rôle, à compléter, doubles possibles), fiche (nom, biographie, dates au jour ou à
  l'année), fusion de deux fiches côte à côte, suppression d'une fiche qu'aucune œuvre ne cite. L'ancienne adresse
  publique d'une fiche fusionnée mène à la fiche gardée.
- **Genres** : nom et ordre, ni ajout ni retrait (chaque genre a ses couleurs dans le code). L'ordre décide de la
  couleur d'accent d'une œuvre à plusieurs genres.
- **Couverture** (lot V1) : champ « Ambiance de la couverture » dans la fiche d'œuvre, aperçu en direct ; « Automatique » par défaut (`docs/VISUELS.md`).
- **Sélections** : créer, texte, publier ou masquer, œuvres et leur ordre, ordre sur l'accueil, supprimer.
  Une sélection publiée mais vide n'est pas affichée. L'accueil montre les cinq premières couvertures.
- **Saisies simultanées** : une **empreinte** de ce que l'admin a lu, recalculée sous verrou avant d'écrire. Pas de
  colonne de version à tenir, et un changement venu d'un autre écran est vu aussi.
- Une correction marque la personne (`attributes.corriges`) : l'import du lot F ne devra pas l'écraser.

## Lot AD3 — livré le 28/12
- **Comptes** : liste (pseudo, formule, état), fiche, désactiver et réactiver, formule Gratuite ou Prime, retrait d'une photo ou d'une bannière.
  L'adresse e-mail est masquée ; l'afficher, ou chercher un compte par son adresse, est noté au journal. Elle ne passe jamais dans une URL.
- **Avis** : liste et retrait avec motif. L'auteur voit le motif sur la fiche de l'œuvre et ne peut ni modifier, ni supprimer, ni republier
  l'avis retiré (« Annuler » compris). Les avis d'un profil privé ne se listent pas ensemble.
- **Journal** : filtres (qui, quoi, dates à l'heure de Paris), pages, lien vers la fiche. Un membre n'y est jamais nommé.
- **Compte désactivé = compte supprimé aux yeux des autres** : prouvé par l'oracle de la corbeille sur toutes les routes publiques.
- **Pas encore là** : effacement RGPD (lot D), signalements et contestation d'un retrait (lot E), e-mail au membre (lot C).
- **Une action de modération porte sur ce qui a été LU** : empreinte de l'avis, version de l'image ; sinon 409.
- **Limites assumées** : l'auteur d'un avis est affiché même si son profil est privé (l'avis est public sur la fiche de l'œuvre), donc la liste générale permet de les
  recouper ; une session d'avant la désactivation revit si on réactive dans les 30 minutes (réinitialisation de mot de passe : lot C).
- **Bloquant avant l'ouverture (lots C, D, E)** : motif et recours envoyés au membre dont le compte est désactivé ou l'image retirée ; effacement par
  l'auteur du texte d'un avis retiré.

## Lot AD4 — livré le 28/12
- **Tâches** : tableau en 4 colonnes et calendrier du mois. Glisser une carte change son état ou son jour ; au clavier et au téléphone, la fiche fait la même chose.
  Tri automatique (priorité, puis échéance) : pas d'ordre à tenir à la main. Les 10 dernières faites, le reste à la demande.
- **Projets** : lots ordonnés avec leur état. « Bloque l'ouverture » n'est pas une liste à part : c'est une tâche cochée ainsi et pas encore faite.
  Un projet avec des lots s'archive, il ne se supprime pas ; un lot supprimé laisse ses tâches.
- **Notes** : étiquette libre, recherche, « Transformer en tâche » (la note reste, reliée).
- **« Bêta Personae » préremplie** par la migration `d94c7be15a20` : 12 lots et 8 tâches tirés de `docs/PLAN-BETA.md` et de ce fichier. Rien ne la réécrit ensuite : à partir de là, **la
  console fait foi pour l'organisation, le dépôt pour la technique**.
- **Au journal** : créations, changements d'état, suppressions. Pas chaque retouche de texte.
- Fenêtre ouverte et session expirée : la fenêtre s'efface pendant la reconnexion et revient avec la saisie (défaut présent depuis AD2, corrigé partout).
- **Modifiée ou supprimée ailleurs** : l'enregistrement est refusé, et « Reprendre la dernière version » repart de la nouvelle en gardant ce qui a été tapé
  (`useFiche`). Si les deux ont touché au même champ, l'autre valeur est écrite noir sur blanc avant d'enregistrer.
- Projet archivé ou compte désactivé : on filtre encore dessus, plus rien n'y entre (contrôle serveur).
- **Limites :** glisser ne marche qu'à la souris (la fiche fait pareil) ; le bouton Précédent du navigateur ferme une fiche sans demander, comme depuis AD2 ;
  pas de rappel par e-mail (lot C). Après la migration, `app.admin.roles` se rejoue seul (service `migrate`).

## Lot AD5 — livré le 28/12
- **Accueil de la console = Tableau de bord** ; le journal est à `/journal`. Relu chaque minute quand l'onglet est regardé.
- **À faire** : tâches à rendre sous 7 jours, points bloquants, corbeille qui s'efface sous 7 jours, fiches à compléter. Chaque chiffre mène à sa liste.
- **État** : chaque API écrit un signe de vie par minute dans `service_etat` ; au-delà de 3 minutes, « Ne répond plus ». Version du code comparée à celle de la base, taille, dernier nettoyage, dernier import, sauvegarde (« Aucune » jusqu'au lot I).
- **Erreurs** : `erreur_app`, une ligne par jour, service, méthode, modèle de route et type, avec un compteur. Ni message, ni adresse complète, ni compte. Effacées après 30 jours. Noter une erreur ne peut pas aggraver la panne (2 secondes au plus, échec ignoré).
- **Ne voit pas** : les pages web elles-mêmes, ni une erreur survenue base coupée. C'est écrit à l'écran. Aucune alerte par e-mail ou téléphone (lot C ou I).
- **Une nouvelle API** : `Exploitation("nom", moteur).brancher(app)` et `en_marche()` dans son démarrage, son nom dans `SERVICES` (`tableau.py`).
