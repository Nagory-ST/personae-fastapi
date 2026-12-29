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

## 17/12/2026 — lot B (front)
- Next 16.5.3 / React 19, `npm audit --omit=dev` : 0 ; build : 10 routes dynamiques + proxy CSP [PROUVÉ 17/12].
- Parcours E2E + socle du banc commun : **28 vérifications** (CSP nonce neuf par requête et sans eval, polices locales chargées, pivot film → livre → auteur, note en direct 8,6 → 6,9 → 8,6, avis hostile affiché en texte, axe-core AA, 0 requête externe, 0 erreur console). Empreinte du jeu identique avant/après [PROUVÉ 17/12].
- Contrôles négatifs : lien Google Fonts remis → banc en échec (la CSP bloque, erreur console) ; une note laissée par un run interrompu → empreinte `adf272…` ≠ `d0fff76b…`, attrapée ; garde `dangerouslySetInnerHTML` : témoin attrapé.
- NON TESTÉ : build de l'image Docker du front (pas de démon Docker sur le banc) → à prouver sur le homelab.

## Erreurs → cause → solution (lot B)
- `frontend/public` absent du dépôt (git ne versionne pas un dossier vide) alors que le Dockerfile le copie → un clone neuf (VPS) échoue au build → `public/robots.txt` versionné (Disallow : bêta non indexée).
- Étiquette « hors démo » de la barre latérale en `--color-decor-muted` (contraste 2,95) → la DA l'interdisait pour du texte, jamais vérifié en rendu → `--color-text-secondary` ; trouvé par axe-core dans le banc.
- E2E : `wait_for_load_state("networkidle")` rend la main avant la requête d'une navigation côté client → attendre la disparition de l'état « Chargement en cours ».
- Tuer `node server.js` par nom rate le processus (il se renomme `next-server`) : l'ancien build continue de servir → arrêter par le port (`fuser -k 3001/tcp`).
- **Bug du banc commun (à corriger dans la charte)** : `Banc.injections()` = scripts inline − scripts sous `<body>` vaut **−1** sur une page Next saine (scripts à nonce) → faux échec ; remplacer par un comptage direct (`img[src=x]`, `svg[onload]`, scripts contenant la charge).
- Le front affiche « Distribution » pour l'auteur d'un livre → à reprendre dans la relecture des textes (lot H/copy).
- 17/12 : `npm ci` de Kévin (WSL) → Next 16.5.3, types OK, mais **1 faille high** : `postcss 8.4.47` (dépendance de dev, build uniquement). Mon contrôle `npm audit --omit=dev` ne la voyait pas → postcss 8.5.35, `npm audit` complet : 0 ; build OK ; E2E 28/28 ; empreinte intacte [PROUVÉ 17/12].
- Erreur → cause → solution : audit limité à la prod annoncé comme « 0 faille » → une faille de dev passait (impact faible : postcss ne traite que notre CSS) → auditer **tout** l'arbre (`npm audit`), puis qualifier l'impact.

## 17/12/2026 — lot R (retours sur captures + comparatif)
- Livré : responsive, fil compact, type sur cartes, jaquettes genre/type, crédits par rôle, pied des sources calculé, retour contextuel, « Annuler » fidèle, histogramme filtrant, filtres Explorer dans l'URL.
- Preuves [PROUVÉ 17/12] : pytest 75 verts (11 nouveaux, chacun re-prouvé en réinjectant le défaut) ; E2E 69/69 dont socle axe AA + débordement + 0 requête externe à 375/768/1024/1440 ; empreinte `d0fff76b…` identique avant/après pytest ET E2E.
- Audit (agent auditeur) : GO sous réserve → points 2 à 7 corrigés ; point 1 (TMDB) remonté à Kévin.

## Erreurs → cause → solution (lot R)
- « Annuler » recréait une ligne neuve (autre id, date du jour, coups de cœur perdus) → défaire = réécrire, pas restaurer → instantané signé de la ligne (JWT, audience dédiée, 15 min, lié au compte) rendu par l'action, restauré par `POST /annulations`. **Trouvé par l'empreinte du jeu, pas par les tests** : toujours recalculer l'empreinte après les captures, pas seulement après les tests.
- Changer de statut depuis la fiche effaçait les coups de cœur (défaut antérieur, `is_favorite=False` par défaut) → champs optionnels, absent = inchangé.
- Bouton retour monté avant l'enregistrement de sa page (effets enfants d'abord) → piste avec abonnés.
- Lien de genre d'une fiche vers Explorer : le filtre n'était jamais lu (défaut antérieur) → filtres lus et écrits dans l'adresse.
- Retour vers Explorer sans les filtres en cours (trouvé par l'auditeur) → `majHrefCourant()` après `replaceState`.

## Pièges transverses (lot R)
- Un « Annuler » qui recrée au lieu de restaurer passe tous les tests de « contenu » : comparer la LIGNE (id, dates) avant/après.
- Une source marquée dans un jeu de données devient une mention légale publiée dès qu'un pied de page la calcule.
- Un jeton signé avec le secret de session doit avoir une audience distincte, sinon il ouvre une session.

## 17/12/2026 — lot V (couleurs et mouvement)
- Retour de Kévin après montage Docker sur son PC (image du front construite : l'écart « NON TESTÉ » du lot B est levé) : « trop uniforme, fait application de garage, ajouter des animations sans perdre la fluidité ».
- Livré : couleur de couverture + encre par genre (tokens, 16 paires de contraste ajoutées et vérifiées), survol des cartes (levée, liseré à l'encre du genre, motif qui tourne, titre coloré ; idem au focus clavier), rangées avec arrêt sur carte et flèches (ordinateur, seulement si débordement), bandeau coloré en tête de fiche, histogramme qui monte, apparition des couvertures en cascade, `prefers-reduced-motion` respecté.
- Preuves [PROUVÉ 17/12] : E2E 73/73 aux 4 largeurs (+4 : survol, absence de flèche sans débordement, flèche qui avance, mouvement réduit), contrastes 27/27, empreinte intacte.

## Erreurs → cause → solution (lot V)
- axe a relevé des contrastes en échec sur Explorer → il mesurait les textes en plein fondu d'apparition → fondu sur la couverture seule, glissement sans opacité pour les textes.
- Survol muet si l'animation d'apparition finit en `both` → l'état final d'une animation écrase le transform du survol → `backwards` (preuve négative faite).

## 17/12/2026 — lot V2 (profondeur de l'arrière-plan)
- Demande de Kévin : « la DA est bonne mais il manque quelque chose » → précisé : profondeur / texture du fond.
- Livré : halo de lumière fixe derrière le contenu, à la couleur du contexte (genre de la fiche, genre filtré dans Explorer), transition de couleur 700 ms via `@property --halo` ; grain de pellicule très léger (SVG généré, data:, CSP intacte) ; barre latérale opaque pour faire des plans.
- check_contrast.py calcule désormais le fond le plus clair produit par le halo de CHAQUE genre et y vérifie texte, métadonnées, accent : 51 paires. A fait baisser la force du halo de 85 % à 70 % (fantasy et SF passaient sous 4,5).
- Preuves [PROUVÉ 17/12] : E2E 75/75 aux 4 largeurs (+2 : halo horreur sur la fiche Shining, retour au halo par défaut), empreinte intacte.

## Erreurs → cause → solution (lot V2)
- Halo invisible au premier essai → le fond de <body> se peint au-dessus d'une couche fixe en z-index négatif → fond porté par <html> seul. Vu sur capture, pas par un test (le test vérifie la couleur calculée, pas le rendu) : toujours regarder la capture d'un effet visuel.

## 17/12/2026 — lot N (barre du haut + pellicule)
- Avis demandé par Kévin sur la barre latérale : d'accord, trop lourde (240 px pour 3 destinations, deux entrées « À venir », bouton cuivre plein qui vole le regard, hors usage du secteur). Kévin demande un rappel culturel → pellicule.
- Livré : barre du haut collante de 56 px (logo aligné sur le contenu, 3 liens, compte à droite, connexion en bouton contour), transparente sur le halo puis opaque au défilement ; bande de pellicule dont les perforations avancent avec le défilement (transform, rAF, rien sans défilement, rien en mouvement réduit) ; onglet actif dessiné comme une image posée sur la bande ; Débats et Quiz sortis de la navigation (adresses toujours servies) ; ancres de la fiche décalées de la hauteur de la barre.
- Preuves [PROUVÉ 17/12] : E2E 79/79 aux 4 largeurs (+4 : 3 destinations, onglet actif, pellicule qui avance, barre opaque), logo et titre alignés à 202 px, empreinte intacte.

## 17/12/2026 — lot M (musique, documentaires, filtres)
- Demande de Kévin : filtres (ordre alphabétique, date de sortie), ajout de la musique et des documentaires.
- Choix de modèle (assumés, réversibles) : Musique = domaine (`album`), Documentaire = GENRE de film/série (modèle Wikidata et SensCritique) ; `documentaire` en tête de l'ordre des genres (sort_order 0) pour qu'un documentaire prenne sa couleur plutôt que celle de son sujet — voulu, pas une erreur de saisie.
- Livré : type Musique, rôles compositeur / interprétation musicale, genres documentaire, bande originale, jazz, électronique, pop ; relations « bande originale » et « porte sur / évoqué dans » ; 5 albums, 2 documentaires, 7 personnes (source « Saisie Personae »), 5 avis, 2 sélections ; Explorer : domaine Musique, facette Période (décennies réellement présentes), tri A→Z / Z→A ; Ma collection : domaine Musique, tri (ajout, A→Z, Z→A, sortie récente/ancienne) ; statuts selon le type (À voir / Lu / Écouté…) ; jaquettes : disque pour la musique, motifs viseur, portée, ligne de jazz.
- Faits saisis vérifiés en ligne par l'auditeur (Wikipédia) : 6 dates de personnes, 7 années d'œuvres, nombres de titres. Corrigés : Homogenic = octuor (pas quatuor), bio Vangelis (une seule SF dans les années 1980).
- Preuves [PROUVÉ 17/12] : pytest 90 verts (15 nouveaux, défauts injectés détectés), E2E 90/90 aux 4 largeurs, 22 contrôles d'intégrité, contrastes 66 paires. **Nouvelle empreinte de référence : `15b2a70b…`** (README et PLAN-BETA mis à jour).

## Erreurs → cause → solution (lot M)
- Réécriture des JSON du jeu de données par `json.dumps` : 3 000 lignes reformatées pour 115 utiles → insertion textuelle dans le style d'origine, avec contrôle que le contenu chargé est identique. Piège : ne jamais réécrire un fichier mis en forme à la main avec un sérialiseur.

## 17/12/2026 — lot P (profil et personnalisation)
- Demande de Kévin, périmètre choisi : édition du profil, vitrine « mes 4 », statistiques de goûts, visibilité privé/public ; goûts déclarés, suggestions expliquées, réglages d'affichage.
- Livré : migration 7c1e2a9b5d40 (visibilité privée par défaut — comptes existants compris —, bannière, réglages, goûts, table vitrine 4 places garanties par la base) ; routes /moi (profil, réglages, goûts, vitrine, suggestions) ; profil privé = identité seule pour un tiers, liste d'avis 403, fil d'accueil et abonnement fermés aux comptes privés ; page Réglages ; profil refait (bannière, @pseudo, vitrine, goûts, activité) ; épingler depuis la fiche (vitrine pleine dite avant le clic) ; rangée « Pour vous » avec la raison sous chaque carte ; notes /5, mouvement réduit, cartes compactes appliqués partout.
- Empreinte : réglages, goûts, visibilité et vitrines entrent dans le calcul → **nouvelle référence `0a9214c1…`**. Elle a attrapé un test qui ne remettait pas les réglages en état.
- Preuves [PROUVÉ 17/12] : pytest 100 % vert, défauts injectés détectés (visibilité ignorée, déjà-vu suggéré, filtre du fil retiré) ; E2E 100/100 aux 4 largeurs ; migration montée/descente/remontée + alembic check.

## Erreurs → cause → solution (lot P)
- Fuite d'un profil privé par le fil d'accueil (trouvée par l'auditeur) → la règle de visibilité n'était posée que sur l'endpoint dédié → filtre dans le fil + refus d'abonnement. **Piège transverse : une règle de visibilité s'applique à TOUS les chemins qui agrègent par auteur.**
- Refus 409 « vitrine pleine » = erreur console, refusée par le banc → la fiche le sait avant le clic (`vitrine_pleine`) : pas de requête vouée à l'échec.
- Remonter le contenu pour appliquer les réglages faisait perdre focus et brouillons sur la page Réglages → page exclue du remontage.

## 17/12/2026 — lot P2 (barres de défilement, graphiques du profil)
- Demande de Kévin : aucune barre de défilement blanche nulle part ; graphiques du profil « trop IA », à refaire d'après des exemples réels mêlés à la thématique.
- Références capturées (§7 bis, non republiées) : Letterboxd (bilan annuel, histogramme d'une fiche), MyAnimeList (répartition des notes), Goodreads (Year in Books), TMDB (profil). Backloggd et Last.fm refusent le navigateur : non contournés.
- Livré : barres horizontales masquées ; flèches de rangée dès qu'il y a une souris, rentrées dans la rangée sous 1024 px ; fondu de bord sur les zones sans flèches. Profil : générique de chiffres sans tuiles, genres en dos de livres (hauteur strictement proportionnelle, libellé sous la planche), histogramme fin des notes, frise des décennies en photogrammes, bobine des 12 mois.
- Preuves [PROUVÉ 17/12] : pytest vert (+1 test, échoue avec l'ancien code), E2E 100/100 aux 4 largeurs, barre mesurée à 0 px (1440 et 768), contrastes 66 paires, empreinte `0a9214c1…` inchangée.

## Erreurs → cause → solution (lot P2)
- Débordement de 2 px à 375 px (banc) → flèches à `right: -20px` hors du conteneur une fois affichées à toute largeur → flèches à 4 px du bord sous 1024 px.
- BLOQUANT d'audit : la frise affichait 0 pour des décennies fournies → l'API renvoyait le top 6, le front comblait les trous → série complète. **Piège transverse : top N côté API + axe continu comblé côté front = zéros inventés.**
- Dos de livres à 45 % de plancher : forme qui exagère les petits genres et coupe les libellés → hauteur proportionnelle, libellé hors du dos.
- Prettier n'est pas le formateur du dépôt : `prettier --write` sans options a mis des guillemets doubles → toujours `--single-quote --no-semi --print-width 110`.

## 17/12/2026 — lot L (vrai logo) + procédure d'accès Tailscale
- Logo : l'emblème doré au masque remplace le monogramme « P ». Disque intérieur détouré (80 px, affiché à 40 px), icône d'onglet 192 px et icône d'écran d'accueil 180 px sur fond `#000B20`. Essais à 30/40/48/96 px : illisible sous 40 px → une favicon 16 px nette demandera une version vectorielle simplifiée.
- Procédure `docs/PROC-NSG-20261217-01-acces-personae-dev-tailscale.md` : `tailscale serve` (tailnet only) + partage de machine pour l'associé, limité au port 443. Testé au banc : `Host`/`Origin` en `.ts.net` → connexion 200, origine étrangère → 403. Commandes Tailscale NON TESTÉES (compte et PC de Kévin).
- Audit logo : rien de bloquant ; paramètre `taille` devenu inutile supprimé, image réduite (38 → 17 Ko).
- Preuves [PROUVÉ 17/12] : E2E 100/100 aux 4 largeurs, empreinte `0a9214c1…` inchangée.

## 17/12/2026 — lot K (badges, classement entre amis, profil allégé)
- Demande de Kévin : profil trop chargé de graphiques ; système de badges selon le nombre de livres/films vus ou notés, récompense et petite compétition entre amis. Choix de Kévin : page Statistiques, paliers par domaine, amis mutuels + 5 badges épinglables sur le profil, classement du mois + total.
- Garde-fou posé avant de construire : une œuvre compte si elle est **terminée ET notée** (ajouter en masse ne rapporte rien).
- Références (§7 bis, non republiées) : badges et classement TMDB, défi Goodreads, succès Steam (cachés, rareté), succès épinglés GitHub. Refus non contournés : Untappd (connexion), PSNProfiles et TrueAchievements (Cloudflare), Stack Overflow (bloqué par le réseau), profil Steam privé.
- Livré : service `badges.py` (badges calculés, date = première qualification), tables `badge_epingle` et `qualification` (ajout seul), routes `/users/{id}/badges`, `/moi/badges/epingles/{code}`, `/moi/classement`, réglage `classement_amis` ; front : badges en forme d'objet du domaine (ticket, écran à clap, ex-libris, disque), métaux bronze/argent/or en jetons vérifiés à 4.5:1, pages Badges, Statistiques, Classement, section Réglages.
- Preuves [PROUVÉ 17/12] : pytest 124 verts (20 du lot), défauts injectés détectés (collection non exigée, abonnement unilatéral, privé inclus d'office, date réécrivable) ; E2E 109/109 aux 4 largeurs ; contrastes 72 paires ; migration up/down/up + alembic check ; **nouvelle empreinte de référence `e39230c8…`**.

## Erreurs → cause → solution (lot K)
- Classement du mois sans borne haute (trouvé par le test) → borne `< 1er du mois suivant`.
- AUDIT : re-dater son historique (statut aller-retour, avis supprimé puis recréé) recomptait tout dans le mois → date de première qualification en table **en ajout seul**. **Piège transverse : toute compétition par période repose sur un horodatage en ajout seul, jamais sur des colonnes que l'utilisateur réécrit.**
- AUDIT : épingle d'un badge perdu invisible mais bloquant une place (409) → purge sous verrou avant de compter ; retrait sans verrou (500 possible) → même verrou.
- AUDIT : texte « Oui » du réglage sous-déclarait ce que voient les amis → texte complet (nom, détail par domaine, mois et total, lien).
- AUDIT : `obtenu_le` horodaté UTC à la microseconde → jour en heure de Paris.
- AUDIT : « lot B » déjà pris par la montée Next 16 → renommé **lot K**.
- `--space-10` n'existe pas (2e fois, déjà noté au lot P2) → `--space-12`. **À vérifier avant d'écrire un espacement : `grep -- '--space-' design/tokens.css`.**
- Lint : `ruff check .` échoue déjà sur des fichiers d'avant ce lot (`core/annulation.py` UP038, tests des lots M/P/R au format) — signalé, non corrigé ici.

## 18/12/2026 — lot T (thèmes de profil, bannières et badges redessinés)
- Demande de Kévin : images pour les badges et les bannières du profil « avec Claude Design », puis thèmes de profil assortis aux bannières, applicables par l'utilisateur, et application des nouveaux dessins.
- Canevas Claude Design « Personae — badges et bannières » : planches Badges (24), Bannières (11), En situation, Thèmes. Références bannières (§7 bis, non republiées) : Letterboxd, Mastodon, Bluesky, YouTube (A24), Behance, Spotify ; SoundCloud n'a rien affiché.
- Livré : `Banniere.tsx` (motifs calculés, trait non mis à l'échelle), nouveau `MedailleBadge` (repère 132, objet empilé, cadre, ampoules ; taille 88), réglage `theme_profil` (écrit par PUT /moi/profil, conservé par PUT /moi/reglages, exposé seulement sur un profil public), CSS du thème (accents, titres de section, chiffres du générique), paires de contraste du thème dans `check_contrast.py`, Théo en thème assorti dans le seed.
- Preuves [PROUVÉ 18/12] : pytest 129 verts (5 du lot) ; défaut injecté (route des réglages qui écrase le thème) détecté ; E2E 115/115 aux 4 largeurs, dont la couleur calculée des titres ; contrastes 105 paires ; **nouvelle empreinte de référence `b091f4ea…`**. Captures du profil, du profil de Théo et de la page Badges à 1440 et 375 vérifiées.

## Erreurs → cause → solution (lot T)
- Thème de démo sur Margaux (drame) invisible : l'encre drame vaut le cuivre par défaut → démo déplacée sur Théo (fantasy, vert).
- Thème trop discret (liens seulement) → titres de section et chiffres du générique à l'encre du genre.
- Avatar caché sous la bannière dans le canevas : la bannière positionnée passe au-dessus d'un frère non positionné → `position: relative; z-index: 1` sur l'avatar.
- AUDIT : PUT /moi/reglages remplaçait tout le dict et remettait le thème à zéro → la route conserve `theme_profil`, seul PUT /moi/profil l'écrit.
- AUDIT : viewBox passé de 64 à 132 sans agrandir l'affichage → chiffres à 7–9 px → médaille à 88 px.
- **Piège transverse : redéfinir `--color-accent` sur un conteneur ne fait pas suivre les jetons déclarés `var(--color-accent)` sur `:root` (`--btn-bg-primary`, `--rating-color`) : ils sont résolus à la racine.**
- Hors périmètre, signalé : `ruff` a retrié un import dans `seed.py` et `collection.py`.

## 18/12/2026 — lot T2 (fond du thème assorti)
- Demande de Kévin : des touches de couleur ou un dégradé de fond selon la bannière. Planche « Fond du profil » au canevas (A fondu, B teinte à plat, C petites touches) ; références (§7 bis, non republiées) : profil Steam, album Apple Music, artiste Bandcamp, album et artiste Spotify, Letterboxd ; Deezer et YouTube Music n'ont rien affiché. Choix de Kévin : **A + C**.
- Livré : `useFonduTheme` pose `data-theme-profil` et `--encre-theme` sur `<html>` (retirés en quittant la page) ; arrière-plan avec fondu borné par `--fondu-force: 55%` ; pellicule du haut à l'encre ; filet inset sous la bannière. `check_contrast.py` : textes sur le haut du fondu + assertion `--fondu-force ≤ --halo-force`.
- Preuves [PROUVÉ 18/12] : pytest 129 verts ; E2E 117/117 aux 4 largeurs (attribut posé, puis attribut et encre retirés après navigation interne) ; contrastes 149 paires ; empreinte `b091f4ea…` inchangée ; captures du profil de Théo à 1440 et 375.

## Erreurs → cause → solution (lot T2)
- AUDIT : `border-bottom` sur un bloc arrondi suit l'arrondi → filet en `box-shadow: inset`.
- AUDIT : `--encre-theme` posé deux fois (conteneur et `<html>`) → seul le hook le pose.
- **Piège transverse : une règle qui doit battre une règle en `@layer` doit rester hors couche ; la ranger dans une couche la désactive sans erreur. Le dire en commentaire.**

## 18/12/2026 — lot U (avatar du compte)
- Demande de Kévin : un rond pour une image sur le profil, des images par défaut proposées, l'import d'une image, et l'image en haut de l'application. **Renverse la décision du lot P « aucune image téléversée »** : consigné au CDC (RG-27 révisée, registre §6bis) et dans RELECTURE-FACTUELLE.
- Références (§7 bis, non republiées) : membres Letterboxd (rond, aplat par défaut), identicon GitHub (motif tiré de l'identifiant), profils Mastodon, Bluesky, Steam, Behance (avatar qui chevauche la bannière).
- Livré : colonnes `avatar` / `avatar_version` (contrainte), table `avatar_image` (cascade), suppression de `avatar_path` (jamais utilisée) ; service `avatar.py` (data URL → Pillow sur les seuls décodeurs PNG/JPEG/WebP, refus au-delà de 2048² px avant décodage, `exif_transpose`, recadrage, WebP 256 px sans EXIF/ICC/XMP, un décodage à la fois hors boucle) ; routes `/moi/avatar`, `/moi/avatar/image`, `/users/{id}/avatar` (visibilité du profil, ETag, `no-cache`, `no-store` si privé), `/admin/users/{id}/avatar` (motif dans le corps, journal) ; middleware de taille de corps + `request_body` dans Caddy ; front : `Avatar.tsx` (10 motifs), en-tête, profil, réglages (import réduit à 512 px dans le navigateur, motif appliqué par un bouton).
- Preuves [PROUVÉ 18/12] : pytest vert (13 du lot) ; défauts injectés détectés ; E2E 122/122 aux 4 largeurs, 3 passages de suite ; migration up/down/up + alembic check ; contrastes 149 paires ; **nouvelle empreinte `549968e4…`**. Captures profil, en-tête, réglages à 1440 et 375.
- **Conditions d'ouverture (BLOQUANT, registre CDC §6bis)** : signalement d'une photo + file de modération, information du titulaire, clause CGU sur les droits de l'image, registre RGPD + politique de confidentialité, photo dans l'export, rétention des sauvegardes, compteur d'imports partagé si plusieurs workers.

## Erreurs → cause → solution (lot U)
- Le classement échouait une fois sur trois au banc → la réponse du mois arrivait après celle de « Depuis le début » et l'écrasait (course dans la page, lot K) → réponse périmée ignorée dans l'effet ; test qui attend le bouton pressé puis la bonne liste. **Piège transverse : tout `useEffect` qui charge selon un paramètre doit ignorer la réponse périmée (garde dans le nettoyage).** Même motif encore présent dans Explorer et Collection (filtres) : à vérifier.
- AUDIT : Pillow appelé dans un `async def` bloquait toute l'API (6300² px = +450 Mo) → `run_in_threadpool` sous sémaphore, bornes calées sur ce que le front envoie. **Piège transverse.**
- AUDIT : la limite de corps de 64 Ko du doc 02 n'avait jamais été posée → Caddy + middleware API.
- AUDIT : les flèches du clavier supprimaient la photo (enregistrement au `onChange` des radios) → choix puis bouton explicite.
- Ruff reformate les fichiers après écriture : un remplacement de texte fait ensuite peut ne rien trouver sans erreur (migration restée sans la contrainte) → relire le fichier après chaque remplacement scripté.

## 18/12/2026 — lot U2 (bannière importée)
- Demande de Kévin : permettre d'importer une image pour la bannière.
- Livré : `normaliser(data_url, sortie_px)` (recadrage centré à la proportion voulue ; refus d'une image trop petite), colonne `banniere_version`, table `banniere_image` (cascade), routes `/moi/banniere/image`, `/users/{id}/banniere` (helper `_servir_image` commun avec la photo), `/admin/users/{id}/banniere` ; matcher Caddy `@imports_image` ; front : `Banniere` accepte une image, réglages (import 3:1, aperçu, suppression), profil.
- Preuves [PROUVÉ 18/12] : pytest vert (9 du lot) ; E2E 125/125, 3 passages ; migration up/down/up + alembic check ; **empreinte `7882e28a…`** ; capture du profil avec une bannière importée. Caddyfile NON TESTÉ (pas de Caddy au banc).
- Registre CDC §6bis : la ligne des images importées couvre désormais photo ET bannière (mêmes conditions BLOQUANT avant toute personne réelle).

## Erreurs → cause → solution (lot U2)
- AUDIT : repli PNG quand le navigateur n'encode pas le WebP (Safari) → une bannière photo de 1500 px dépassait 2 Mo → repli JPEG 0,9.
- E2E : vérifier l'en-tête juste après l'annonce lisait l'ancien avatar (l'en-tête se recharge après l'événement) → attendre le détachement de l'image.
- **Piège transverse (Caddy 2.8) : un `handle` sur matcher nommé ou à plusieurs chemins n'est pas trié par spécificité, il garde l'ordre d'écriture.**
- Dette notée : encodage WebP `method=6` derrière un sémaphore global à 1 → imports en file ; envisager `method=4` en production.

## 20/12/2026 — lot W (badges étendus)
- Demande de Kévin : « plus de badges, pour une grande possibilité et évolutivité ». Choix (questions) : familles Diversité, Créateurs et sagas, Social et ponctuels (pas « Critique ») ; paliers 500 et 1000 ; anti-abus dans ce lot ; canevas d'abord. Planche « Nouveaux badges » validée (« ok ajoute les dans l'application »).
- Livré : `CATALOGUE` déclaratif (56 badges), `etaler()` (quota du jour), `_progressions()` (une liste de dates par famille ; compteur = longueur), `avis_permis()` (429), migration `a3f19c6e7b42` (`vitrine.created_at`), schéma `BadgeOut` + forme/rang/critere/chiffre, `FamilleBadgesOut` + groupe/etat ; front : 8 formes dessinées en plus, rangs 0–7, jeton `--badge-platine`, page groupée (h2 groupe, h3 famille, sommaire d'ancres).
- Preuves [PROUVÉ 20/12] : pytest vert (21 du lot) ; E2E 129/129, 3 passages ; contrastes 151 ; migration up/down/up + alembic check ; empreinte `7882e28a…` avant et après ; captures de la page des badges à 1280 et 390 px.
- Lettre : « V » était déjà pris (couleurs par genre, 17/12) → ce lot est W.

## Erreurs → cause → solution (lot W)
- Test du quota qui réécrivait l'avis d'Alexandre sur « parasite » (déjà noté) → toujours écrire sur `OEUVRES_SANS_AVIS_DU_COMPTE_DEMO` ou sur des œuvres sans avis NI collection.
- `ruff format` a reformaté des fichiers entiers (moi.py, user.py, seed.py, tests) → diff illisible ; fichiers remis depuis HEAD et modifications réappliquées. **Ne lancer `ruff format` que sur les fichiers neufs ou entièrement réécrits.**
- Ancre `groupe-diversite-` : `normalize('NFD')` laisse l'accent combinant, remplacé par un tiret → retirer `\u0300-\u036f` d'abord.
- E2E : `wait_for_function` refusé par la CSP (pas d'`unsafe-eval`), `wait_for_url` attend un `load` qu'une ancre ne déclenche pas → lire `p.url` après un court délai.
- **Piège transverse : `str.isdigit()` accepte « ² » ; `int()` lève alors → `isascii() and isdigit()`.**
- **Piège transverse : l'empreinte du seed ne lit pas `follow.created_at` ni `vitrine.created_at` ; un test qui les modifie passe inaperçu → les tests remettent ces dates et VÉRIFIENT la date du badge après remise.**

## 21/12/2026 — lot X (navigation et ambiances)
- Demande de Kévin : travailler l'esthétique générale, la bande du haut « trop simple », laisser l'utilisateur choisir une ambiance (cinéma, musique…), une vraie dimension interactive et artistique, « pas gadget ». Choix (questions) : 4 ambiances, bande + petits ornements, en-tête et navigation, canevas d'abord. Planches v1 → v7 (retours : bande d'un seul tenant, animation sur toute la longueur, spectre et non « vocal », pas de fenêtres pour les séries, menus au centre, position au choix) ; v7 validée.
- Livré : `Bande.tsx` (motif calculé côté navigateur à la longueur réelle, vague pilotée en JS → variables CSS `--x/--f/--xc/--fc`, sous-menus, Échap, mouvement réduit, défilement sans souris), `Recherche.tsx`, `MenuCompte.tsx`, AppShell réécrit (bande en haut, rails gauche/droite collants, barre fixe en bas), Explorer et Ma collection lisent l'adresse, section Réglages « Interface » (cartes avec aperçus), jetons papier/bande + 2 courbes d'animation, réglages `ambiance`, `position_barre`, `raccourci_recherche`.
- Preuves [PROUVÉ 21/12] : pytest vert ; E2E 143/143 ×3 (vague, sous-menus souris pas à pas en mouvement réduit, Échap au survol, clavier, recherche, réglages bas/musique puis droite/séries puis rétablis) ; contrastes 170 ; axe 0 violation sur les états ouverts ; empreinte `929abcb1…` avant et après ; captures des 4 ambiances, des 4 positions et du téléphone à 390 px.
- Calendrier (Kévin, 21/12) : dates de bêta non fixées, début estimé en avril 2027.

## Erreurs → cause → solution (lot X)
- **Piège transverse : Tailwind purge les classes de `@layer components` qui n'apparaissent pas en entier dans les sources.** `apercu-${code}` et `ecran-${c}` avaient perdu leur CSS (aperçus vides) → écrire les noms de classe en entier dans le code (tableau de constantes), vérifier dans le CSS construit.
- **Piège transverse : la remise à zéro « mouvement réduit » ne coupait pas `transition-delay`.** Avec un sous-menu masqué par `clip-path` (qui ne reçoit plus le pointeur) et `visibility` retardée, le menu se refermait sous la souris → `transition-delay: 0ms` dans la remise à zéro + pont de survol (`.bande-entree::after`) qui couvre le vide entre lien et sous-menu. Les E2E qui font `hover()` puis `click()` téléportent la souris et ne le voyaient pas → déplacer la souris pas à pas (`mouse.move(..., steps=12)`).
- Anneau de focus cuivre à 1,5:1 sur le papier du ticket et du sommaire, et rogné par la découpe → `outline-offset: -2px` et encre du papier.
- En-tête collant plus haut (56 → 105 px avec la bande) : les ancres à 88/96 px masquaient les titres → `--entete-totale` mesurée par ResizeObserver.
- Défauts de réglages écrits en dur dans `test_lot_p.py` → mis à jour à chaque nouvelle clé (ici 3 fois : ambiance, position, raccourci).
- E2E : la case « / » est `sr-only` derrière une pastille → cliquer la pastille, pas `uncheck()` ; une `Section` des réglages n'a pas d'`id` (seulement `aria-labelledby`).

## 21/12/2026 — lot Y (pages : fonds d'ambiance, Accueil, Explorer)
- Demande de Kévin : « les pages un peu vides », motifs discrets dans le fond, réagencer. Choix (questions) : Accueil et Explorer d'abord, motif selon l'ambiance, à peine visible, canevas puis code. Références capturées : MUBI, Apple TV, A24, SensCritique, Bandcamp, Discogs, Letterboxd (Criterion bloqué par un contrôle anti-robot, non touché).
- Retour sur les planches : « mettre l'image du film, une scène publique, qui change à chaque retour sur l'accueil ; sinon parfait, lance le code ». La rotation est faite ; les images de films sont **écartées** (CDC, politique visuels : V-A refusé, « libres de droit » ; une photo de plateau publicitaire reste protégée). Décision renvoyée à Kévin et au GATE PRODUCTION.
- Livré : `/facettes`, `_filtres` partagé par `/works` et `/facettes`, suppression de `/decennies`, `ThemeOut.paires`, texte de la sélection corrigé (« Neuf œuvres » alors qu'elle en compte six) ; Accueil et Explorer réécrits ; `.fond-ambiance` dans AppShell ; `main[data-large]` à 1240 px.
- Preuves [PROUVÉ 21/12] : voir PLAN-BETA ligne Y.

## Erreurs → cause → solution (lot Y)
- Planche : motifs invisibles → `url("data:…")` avec guillemets doubles DANS un attribut `style="…"` coupait l'attribut → guillemets simples dans `url('…')`.
- Débordement horizontal à 375 px (Accueil) : une pile de cinq pochettes plus large que sa carte → `overflow: hidden` sur la carte de sélection. (Explorer) : la rangée de genres qui défile élargissait la grille → `grid-template-columns: minmax(0, 1fr)`. **Piège transverse : une colonne de grille `1fr` prend la largeur min de son contenu ; un défilement horizontal dedans élargit la page → `minmax(0, 1fr)`.**
- ~~Le banc en mode démo connecte Alexandre d'office, même sans cookie~~ **FAUX, corrigé au lot AD1** : c'était `proxy_banc.py` qui gardait les cookies.
- E2E dépendant d'un ordre fixe (« la première raison commence par… », « Livre · 1965 » sur l'accueil) cassés par la une tirée au sort → vérifier des propriétés (toutes les raisons expliquées, la une absente de « Pour vous », elle change au retour).
- `fill: var(--…)` impossible dans un SVG en `data:` → motif en `mask` et couleur en `background: var(--motif-trait)` (les jetons restent la source).- Audit : un tirage écrit dans une variable de module PENDANT le rendu (useMemo) est faussé par le double rendu du mode strict → tirer dans un effet, écrire la variable après. **Piège transverse : une région `role=status` montée au moment où son texte apparaît n'est pas annoncée → la laisser montée, ne changer que le texte.**
- Audit : un bouton d'action posé sur une œuvre « mise en avant » doit tenir compte de son état réel (ici une œuvre déjà terminée aurait été repassée « À découvrir » par le PUT).

## 21/12/2026 — lot Z (sous-pages du profil et réglages)
- Demande de Kévin : « fait pareil pour les paramètres et les pages et sous-pages du profil ». Planches Profil, Badges, Statistiques, Classement, Réglages (références : Letterboxd, GitHub profil et réglages, Bluesky, Backloggd, Steam). Réponse : « lance le code sauf pour la partie en photo » — la photo montrait la planche **Profil** : la page Profil principale reste telle quelle (vérifié par l'audit : fichier et CSS inchangés, pas de colonne élargie).
- Livré : `TeteProfil` (tête réduite + onglets), Badges (colonne collante, anneau, filtre, jauges), Statistiques en cartes, Classement (barres par domaine, règle du jeu), Réglages (sommaire collant, cartes, signal « non enregistré », aperçu en direct, `Segments`, nuancier). Retirés : `TitreReleve`, `.releve*`, `.pastille-couleur`, `.reglage-compte`.

## Erreurs → cause → solution (lot Z)
- `prettier --write` sur un fichier existant l'a reformaté en entier (le dépôt n'a pas de configuration Prettier) → fichier repris depuis l'index, indentation corrigée à la main. **Piège transverse, comme `ruff format` : ne jamais lancer un formateur sur un fichier existant de ce dépôt.**
- E2E : `check()` sur une radio `sr-only` derrière un libellé échoue (élément non visible) → radio en surcouche transparente dans son segment.
- Trois passages E2E de suite ont échoué au 2e : la limite d'imports d'image (par heure, en mémoire) était épuisée par les nombreux passages de la journée (429) → relancer l'API entre deux passages du banc. Ce n'est pas un défaut de l'appli.
- Échec isolé « échelle sur 5 appliquée » : AppShell rend la page avec les réglages par défaut avant la réponse de la session, puis la remonte ; le test lisait entre les deux → attendre le texte attendu. **Piège transverse : après un changement de réglage d'affichage, attendre le rendu final, pas la fin du chargement.**
- Audit : **une ancre vers une page qui charge ses données côté client ne fait pas défiler** (la section n'existe pas encore) → refaire défiler une fois les données là. **Un brouillon comparé à une valeur nettoyée par le serveur (`strip`) reste « modifié »** → comparer des valeurs normalisées.

## 23/12/2026 — lot AD1 (console d'administration, étape 1)
- Demande de Kévin : espace admin pour lui et son associé, « pas une surcouche ni une sous-couche » mais un site avec ses identifiants ; puis : lien vers la console à côté du profil sur leurs deux comptes, connexion avec le compte admin, OTP. Choix : comptes séparés + code, thème papier clair, œuvres proposées par Créateur et Prime (lot PR), validation par un admin.
- Livré : `backend/app/admin/`, `admin/` (Next), migration `c5d81f3a7e90`, `docker-compose.yml` (migrate, admin-api, admin-web, admin-proxy, 4 réseaux), `scripts/env-admin.sh`, `docs/PROC-NSG-20261223-01-console-admin.md`. Preuves : PLAN-BETA ligne AD1.
- `is_superadmin` ouvrait deux routes de modération publiques sans OTP → devenu `lien_console`, sans droit ; routes passées à la console.

## Erreurs → cause → solution (lot AD1)
- **Piège transverse : `httpx.AsyncClient` garde les cookies.** Le proxy de banc rejouait la session du premier connecté pour TOUS les navigateurs ; un défaut d'accessibilité visible du seul visiteur était masqué → `CookieJar(DefaultCookiePolicy(allowed_domains=[]))`. Tester aussi avec le vrai Caddy.
- **Piège transverse : un cookie ignore le port.** Deux sites sur le même nom (8080/8081, ou Tailscale 443/8443) reçoivent les cookies l'un de l'autre ; `__Host-` n'y change rien → retiré dans chaque Caddyfile (`request_header Cookie`).
- **Piège transverse : `FastAPI` + `from __future__ import annotations` + `status_code=204` et `-> None`** lève une erreur à l'import → `response_model=None`.
- **Piège transverse : `pkill -f motif` tue aussi le shell qui porte ce motif dans sa commande** → passer par un script.
- Trois services Compose avec `build:` et le même nom d'`image:` : constructions concurrentes vers une étiquette → pas de nom commun.
- `grep "^CLE=.+"` prend le `\r` d'un `.env` Windows pour une valeur → `[^[:space:]]`.
- Des tests sans filtre fermaient les vraies sessions admin → toute écriture de test est limitée aux comptes `test-ad1…`.
- Test OTP qui échouait une fois sur dix : l'horloge passait la tranche de 30 s en plein test (prouvé en partant à la 27e seconde) → heure figée dans les tests.

## 24/12/2026 — lot AD2 (œuvres et corbeille)
- Kévin confirme AD1 par une capture : Docker et vrai téléphone passent.
- Livré : `app/admin/oeuvres.py`, `app/core/corbeille.py`, migration `e7a42b9c1d35`, écrans Œuvres et Corbeille. Empreinte du jeu : `84ea21a8…`. Preuves : PLAN-BETA ligne AD2.

## Erreurs → cause → solution (lot AD2)
- **Méthode à garder : l'oracle.** Plutôt qu'un test par requête, comparer toutes les réponses « en corbeille » et « supprimée » dans une transaction annulée. A aussi révélé des listes à l'ordre instable (à note égale) → départage par `id` partout.
- **Piège transverse : une relation lue des deux côtés doit faire avancer la version des deux fiches**, sinon l'enregistrement d'une fiche périmée efface le lien en silence.
- **Piège transverse : `\x00`, demi-caractères `\ud800` et texte allongé par la normalisation (« ½ ») → 500.** Validateur commun à toutes les entrées ; réponse 422 SANS la valeur reçue (FastAPI la renvoie, mot de passe compris).
- **Piège transverse (React) : `beforeunload` ne voit pas les liens internes ; une réponse 401 qui démonte la page perd la saisie ; une frappe pendant l'envoi est écrasée.** → interception des clics, page gardée montée derrière la connexion, `fieldset disabled`.
- **Piège transverse : une liste de suggestions doit se vider dès que le texte change**, sinon Entrée choisit l'ancien résultat.
- `<dialog>` : appeler `close()` dans `useLayoutEffect` (avant le retrait du DOM), sinon le focus est perdu.

## 28/12/2026 — démo close, lot AD2b
- Kévin : démo validée, version de production en création, bêta en développement ; la console sert à gérer les évolutions et le bon fonctionnement. README réécrit pour la bêta, mentions « démonstration » retirées des écrans, ordre des lots revu (AD4 et AD5 avant CR et PR).
- Livré : `app/admin/{commun,personnes,rangement}.py`, écrans Personnes, Genres, Sélections. Aucune migration. Preuves : PLAN-BETA ligne AD2b.

## Erreurs → cause → solution (lot AD2b)
- Le garde du rechargement refusait un jeu intact : il comparait les numéros d'ordre, que la console renumérote → comparer l'ordre, pas les numéros.
- Une adresse « /selections/ordre » serait entrée en collision avec une sélection nommée « Ordre » → l'ordre s'écrit sur la collection (`PUT /selections`).
- Parcours instable : `tbody tr` lu avant le changement de page (l'ancien tableau répondait) → attendre le titre de la nouvelle page. **Piège transverse.**
- Empreinte du jeu : `4a9be0d9…` (avant : `84ea21a8…`) ; elle ne voyait ni l'ordre des sélections, ni les genres, ni les biographies, que ce lot modifie. **À chaque lot : ce qu'il rend modifiable entre dans l'empreinte.**
- **Piège transverse : l'ordre des verrous.** Une clé étrangère verrouille la ligne citée dans l'ordre des insertions ; croisée avec un écran qui verrouille par identifiant, elle donne un interblocage (500). → tenir d'abord les lignes citées, `ORDER BY id FOR KEY SHARE` ; et 40P01 → 409 « Réessayez ».
- **Piège transverse : une année seule stockée au 1er janvier** se compare à l'année, partout. La fusion l'avait oublié et perdait une date en silence → une seule fonction, et tout ce qui est écarté est écrit au journal.
- **Piège transverse : une exception créée une fois et relancée** (`CONFLIT = HTTPException(…)`) garde une trace qui grossit → une fonction qui la crée.
- **Piège transverse (React) : `fieldset disabled` et `disabled` sur le bouton d'envoi font perdre le focus** → `aria-disabled` et focus rendu après l'envoi (`useEnvoi`).
- Un test de verrou peut réussir grâce à un AUTRE verrou : retirer chaque protection une par une le montre.

## 28/12/2026 — lot AD3 (comptes, avis, journal) et décisions sur les créateurs
- Kévin : page publique de créateur dès la bêta ; compte Créateur gratuit, validé par les deux fondateurs ; badge Créateur ; type « Vidéo » accepté. Plan CR et PR audité et réécrit (`docs/ADMIN.md`).
- Livré : `app/admin/comptes.py`, migration `b6e02d94f1a8`, écrans Comptes, Avis, Journal filtrable. Empreinte du jeu : `304e03b2…`. Preuves : PLAN-BETA ligne AD3.

## Erreurs → cause → solution (lot AD3)
- L'oracle « désactivé = supprimé » a trouvé des compteurs d'abonnés qui comptaient les comptes désactivés → jointure sur `is_active`.
- **Piège transverse : décider d'après un écran déjà vieux.** L'admin retirait un avis que son auteur venait de corriger → la requête porte l'empreinte de ce qui a été lu.
- **Piège transverse : un champ de recherche dont la valeur entre dans l'URL finit dans les journaux** du proxy et du serveur → adresse refusée dans ce champ, requête et `Referer` retirés des journaux de la console.
- **Piège transverse : une course jouée au hasard ne prouve rien.** Six tours de `gather` passaient sans verrou → transaction ouverte à la main, action lancée pendant, puis validation : la mutation est vue à chaque fois.
- **Un nettoyage de test qui remet « tous actifs, tous publiés »** lèverait de vraies sanctions → remettre l'état relevé avant.
- **Casse-tests sur une base à part** (`personae_mut`, copie) : un test muté qui s'arrête en route abîme la base partagée (vu à l'audit, réparé).
- Parcours : lire une ligne pendant que la liste change → attendre la disparition de l'ancien contenu.

## 28/12/2026 — lot AD4 (tâches, projets, notes) et réponses de Kévin sur les créateurs
- Kévin : lui et son associé peuvent être créateurs ; la demande attend si l'un est absent ; pas de note sur ses propres œuvres ; pas de badge sur les avis d'un profil privé ; badges Vidéo plus tard. Plan CR complété.
- Livré : `app/admin/organisation.py`, migration `d94c7be15a20` (préremplit « Bêta Personae »), écrans Tâches, Projets, Notes. La console fait foi pour l'organisation, le dépôt pour la technique.

## Erreurs → cause → solution (lot AD4)
- **Piège transverse : une réponse lente change l'objet d'une fenêtre déjà ouverte.** La saisie restait, l'identifiant et l'empreinte devenaient ceux d'un autre : écrasement sans refus → une réponse n'ouvre rien si une fenêtre est ouverte, et la fiche garde son empreinte avec sa saisie (`useFiche`). À tester avec une route retenue.
- **Piège transverse : une fenêtre `<dialog>` rend inerte l'écran de connexion** quand la session expire (depuis AD2) → elle s'efface pendant la reconnexion.
- **Piège transverse : Chrome ne laisse pas refuser Échap indéfiniment** (`cancel` finit par fermer) → intercepter la touche, et rouvrir sur `close` non voulu.
- Un refus 409 sans issue fait perdre la saisie → « Reprendre la dernière version » ; ce qui est tapé pendant l'attente compte aussi.
- Un filtre qui désigne un élément absent de sa liste affichait « Tous » → « Introuvable ».
- `date` de Pydantic lève hors validation sur l'année 0 (500) → type `Jour`.
- Tests : 11 défauts injectés sur 13 passaient inaperçus. Un test par protection, avec transaction ouverte à la main pour les verrous.
- Parcours : « Qui » trouvait aussi « Équipe » → expression ancrée au début.

## 28/12/2026 — lots F1 (catalogue réel) et AD5 (tableau de bord)
- Kévin : sa liste Notion « Base data primaire » sert à éprouver les API, les résumés et la charge ; corriger et importer pour la bêta fermée (lui, son associé, quelques invités).
- Livré : `app/imports/`, migration `a3f58c21d7e4`, service Docker `import`, `app/core/exploitation.py`, `app/admin/tableau.py`. 11 genres ajoutés. Empreinte du jeu : `dab0b647…`.
- RG-27 révisée : un résumé peut être un extrait de Wikipédia, article et licence cités.

## Erreurs → cause → solution (lots F1 et AD5)
- **Explorer s'arrêtait à 48 œuvres, sans suite** : invisible avec 47 œuvres de démonstration. **Piège transverse : un jeu de test plus petit qu'une page cache l'absence de pagination** → toujours un jeu plus grand qu'une page.
- Une fiche renvoyait tous ses avis (1,7 Mo à 5 000 avis) → pages de 30. `similarity() > x` n'utilise pas l'index trigramme, l'opérateur `%` si.
- **Piège transverse : un cache garde ce qu'on ne regarde pas.** Un candidat à l'import peut être une personne, avec sa religion → liste blanche des propriétés AVANT d'écrire sur le disque. Le premier test passait à tort : la personne n'y était pas candidate.
- **Piège transverse : une classe CSS au nom banal** (`.tableau`) existait déjà : cinq écrans rétrécis → chercher le nom avant de le créer ; un parcours mesure maintenant la largeur.
- **Annoncer après la validation, jamais avant** : interrompu entre les deux, le rapport comptait une œuvre absente.
- Un lien entre deux œuvres se crée à l'arrivée du second bout, dans la même transaction ; sinon une reprise le perd pour toujours.
- Une attente polie se compte pour tout l'import, pas par requête : 35 s répétées faisaient 50 minutes.
- Gestionnaire d'erreurs imprévues : le serveur écrit quand même la trace AVEC le message → filtre sur `uvicorn.error`.
- Banc : un script qui lance des services et dont la sortie est lue par `| tail` ne rend jamais la main → sortie vers un fichier.

## 28/12 (soir) — F1 : premier contact avec les vraies API
- Essai de Kévin (Docker, son PC) : 20 films sur 20, titres français, résumés, équipes et genres justes (un film sans genre). Service `import`, écriture du dossier et rapport : prouvés.
- Import complet : arrêté à la première des recherches restantes par `cirrussearch-too-busy-error` (moteur de recherche de Wikidata surchargé), alors que 461 œuvres étaient déjà reconnues.
- **Erreur → cause → solution** : un refus passager inconnu de la liste était pris pour définitif, et un refus sur la recherche arrêtait tout → code ajouté aux refus passagers ; recherche refusée = lignes « à relancer », le reste entre. **Piège transverse : une étape accessoire ne doit jamais retenir le résultat principal.**
- L'année de la liste, vérifiée à la main, l'emporte sur une date fausse de Wikidata (« Here, My Dear » : 1970 au lieu de 1978).
- 14 lignes tranchées avec les vraies réponses ; « Scenes from a Marriage » devient la mini-série de 1973 (seule fiche avec article). « Doctor Who » 2005 (Q39243484) : choisi sur la description, fiche NON TESTÉE.
- Niveau d'audit : Léger, sans auditeur. Tests : suite complète verte avant l'ajout du code d'erreur, puis 62 tests d'import après. NON TESTÉ : l'import complet réel.

## 28/12 (soir) — Import réel réussi, lot V (visuels) ouvert
- Import complet sur le PC de Kévin : **466 importées, 17 déjà au catalogue, 16 à vérifier** (surtout des documentaires sans fiche Wikidata). 513 œuvres en tout, 509 avec résumé. « Doctor Who » 2005 est entré sans genre, résumé ni équipe : à compléter dans la console.
- Constat sur le vrai catalogue : 21 genres sur 31 n'avaient ni couleur ni motif ; les albums et les 89 documentaires partageaient une couverture.
- Décision de Kévin : images libres et jaquettes maison ; les quatre chantiers visuels. Plan : `docs/VISUELS.md`.
- **Piège transverse : un composant réglé sur le jeu de démonstration se juge sur les vraies données** → rejouer les réponses gardées dans `import/cache` donne le catalogue réel sur le banc.
- Tests : 77 (images et import) ; point d'entrée passé sur la base réelle avec un faux réseau. NON TESTÉ : l'inventaire contre le vrai Commons.
- Retour de Kévin sur les jaquettes : « inspire-toi quand même des films et séries, et pour les livres et musiques tu peux reprendre des choses » → 47 scènes tirées des récits, instruments pour la musique, vraies images anciennes pour les livres du domaine public.
- **Erreur → cause → solution** : au premier inventaire réel, 107 images refusées pour « adresse inattendue » : les vignettes ne viennent pas toutes de `upload.wikimedia.org` → tout hôte `*.wikimedia.org` en https, et l'hôte refusé est écrit dans le rapport. **Piège transverse : une liste blanche écrite de mémoire se vérifie sur une vraie réponse.**

## 28/12 (nuit) — Couvertures style cinéma (V1) et bandeaux (V3)
- Livré : 57 ambiances (228 images), `app/services/couverture.py`, migration `b6e19d04f3a8`, `Jaquette.tsx` + `jaquette.css`, champ dans la console. Empreinte du jeu : `1cfc0c40…` (la colonne `ambiance` y entre).
- « documentaire » ne vient plus de Wikidata mais de la liste : « Il était une fois en Amérique » y était classé documentaire. **La base déjà importée garde l'erreur** : à retirer dans la console, c'est la seule des 89 fiches (contrôlé contre la liste).
- **Erreur → cause → solution** : en vue liste, « Musique · 2025 » passait sous la couverture ; le style visait `svg[role='img']`, or la couverture n'est plus un SVG. **Piège transverse : changer la nature d'un composant casse les sélecteurs qui visaient son ancienne balise** → chercher l'ancienne balise dans tous les styles et tests ; viser une classe.
- **Erreur → cause → solution** : pile de cinq pochettes rognée dans sa carte ; mesurer à 5 éléments, pas à 3.
- **Piège transverse : une image absente ne fait échouer aucun test de texte** → le parcours vérifie `naturalWidth > 0`.
- Tests : pytest complet, E2E 181 + 158, axe, 193 contrastes, 8 défauts injectés sur 8 attrapés. Poids : 284 Ko au plus par page. Audit du plan : GO sous conditions, 1 bloquant levé. Audit final : 0 bloquant, 3 importants corrigés, mineurs corrigés.
- NON TESTÉ : `docker compose up --build` avec le nouveau montage, sur Windows.
- Banc : ne jamais lancer pytest et les parcours en même temps, ils se gênent et donnent de faux échecs.

## 29/12 — Créateurs, partie serveur (lot CR1)
- Livré : 3 tables, migration `c7d15a92e0b4`, `services/createurs.py`, `api/createurs.py`, `admin/createurs.py`, commande `fondateur`, règle « pas de note sur ses propres œuvres » dans `notation.avis_qui_compte`. Détail : `docs/ADMIN.md`.
- **Erreur → cause → solution** : la console échouait en lisant l'accord du membre ; `exists()` écrit `SELECT *`, qui exige le droit sur TOUTES les colonnes → nommer la colonne. **Piège transverse : des tests lancés avec le propriétaire de la base ne voient aucune erreur de droits** → ces tests tournent avec le rôle `personae_app`.
- **Piège transverse : un consentement redonné réactive ce qu'il couvrait avant** → comparer sa date à celle de la validation.
- **Piège transverse : un défaut injecté écrit pour de vrai.** « Il peut noter » a écrasé un avis de démonstration → la remise en état du test couvre aussi ce que le code sain interdit ; vérifier l'empreinte après chaque série. Lancer les séries par petits lots : une coupure laisse un défaut dans le fichier.
- Tests : pytest complet, 21 défauts injectés sur 21 attrapés, E2E 181 (Personae) et 91 (console : rangement, comptes, catalogue). Audit : GO sous conditions, 0 bloquant, 4 importants et les mineurs corrigés.
- NON TESTÉ : migration sur la base de Kévin (Docker).
