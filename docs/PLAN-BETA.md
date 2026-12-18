# Plan de la bêta Personae — établi le 17/12/2026 (charte chef de projet v8)

**Objectif** : ouvrir une bêta gratuite sur invitation (quelques centaines de testeurs), comptes réels,
social, catalogue réel minimal, conforme RGPD / DSA / LCEN, hébergée sur un VPS OVH.

## Décisions de Kévin (17/12/2026)
| Sujet | Décision |
|---|---|
| Statut | Démo validée par le client final. Devis signé (projet + livraison) ; le reste est à la charge de l'équipe. Société Personae en création (officielle prévue juin 2027), Kévin détient 50 %. Bêta gratuite ; version payante seulement après |
| Stack | **FastAPI + PostgreSQL + Next + Caddy (Docker)** — reprise de cette version, pas du portage Supabase |
| Hébergement | Final : VPS OVH (domaine, sauvegardes). Dev : homelab, **données fictives uniquement**. Les données des testeurs n'existent que sur OVH |
| Accès | Inscription par lien d'invitation, liste encadrée |
| Périmètre ajouté | Social (abonnements, fil, profils) ; catalogue réel minimal (noms, dates, liens) depuis Wikidata (CC0), MusicBrainz (cœur CC0), OpenLibrary (via identifiants Wikidata) ; musique |
| Profils | **Privés par défaut**, option public |
| Conformité | Tout écrit noir sur blanc : confidentialité, cookies, CGU, mentions légales, registre |

## Lots
| Lot | Contenu | État |
|---|---|---|
| **A** | Socle backend durci : défaut A (sonde = révision de schéma), `hide_parameters` + gestionnaire d'erreurs base sans message, limite de connexion, contrôle d'origine, RG-12 partout | ✅ 17/12 — 64 tests, casse-tests : 5 défauts injectés, 2 détectés puis 3 tests ajoutés (+1 accueil), tous re-prouvés |
| **B** | Front : Next 14.2.15 → **16.5.3** + React 19 (`npm audit` prod : 0), CSP à nonce par requête sans `unsafe-eval` (`src/proxy.ts`), polices auto-hébergées (@fontsource, OFL), `public/` versionné, parcours E2E sur le banc commun | ✅ 17/12 — 28 vérifications E2E. **Écarts déclarés** : responsive absent (socle passé à 1440 px seulement → lot R), image Docker du front **NON TESTÉE** (pas de démon Docker sur le banc) |
| **R** | **Retours de Kévin sur les captures + comparatif** (6 sites : Letterboxd, Goodreads, SensCritique, IMDb, Babelio, AlloCiné ; Trakt et StoryGraph bloqués par un contrôle anti-robot) : responsive 375→1440 (onglets en bas < 1024), fil compact, type écrit sur les cartes, jaquettes typographiques par genre et par type, « Auteur » / « Équipe et distribution », pied des sources calculé (`GET /sources`), retour contextuel, « Annuler » fidèle par instantané signé (`POST /annulations`), histogramme qui filtre les avis, filtres d'Explorer dans l'adresse (le lien de genre ne filtrait rien), synopsis/genres repliables, changer de statut ne vide plus les coups de cœur | ✅ 17/12 — 75 tests API, 69 vérifications E2E aux 4 largeurs, empreinte intacte. **Ouvert** : provenance TMDB des 25 fiches démo (décision Kévin), variante B des jaquettes non présentée |
| **P** | **Profil et personnalisation** (17/12, demande de Kévin) : profil privé par défaut / public, nom affiché, bio, bannière par genre, vitrine « mes 4 », statistiques de goûts, goûts déclarés, suggestions expliquées (« Pour vous »), réglages d'affichage (notes /10 ou /5, mouvement réduit, cartes compactes) enregistrés sur le compte | ✅ 17/12 — 31 tests API (lot), E2E 100/100. Audit : fuite d'un compte privé par le fil d'accueil corrigée (+ refus de s'abonner à un compte privé). **Reste pour G** : demandes d'abonnement à un compte privé. **Reste pour H** : politique de confidentialité (nouvelles données, profilage sans effet juridique, base 6.1.b, avis toujours publics, droit d'opposition aux suggestions — interrupteur à prévoir) |
| **K** | **Badges, classement entre amis, profil allégé** (17/12, demande de Kévin) : badges par domaine (film, série, livre, musique) aux paliers 1/10/25/50/100/250, une œuvre comptant si elle est **terminée ET notée** ; 5 badges épinglables ; classement entre amis **mutuels** (mois + total), réglage `classement_amis` auto/oui/non (auto = selon la visibilité) ; date de première qualification en table **en ajout seul** (`qualification`) ; profil réduit à chiffres, badges, vitrine, étagère des genres, coups de cœur ; graphiques détaillés sur `/profil/[id]/statistiques` | ✅ 17/12 — 20 tests API (lot), 3+1 défauts injectés détectés, E2E. Audit : re-datage de l'historique pour truquer le mois (corrigé par `qualification`), épingle fantôme, verrou du retrait, texte du réglage incomplet, date trop précise — tous corrigés. **Reste pour H** : traitement « badges et classement » (finalité, base 6.1.b ou 6.1.f à trancher par le juriste, destinataires = amis mutuels, opposition par « Non », pas de décision automatisée, conservation = durée du compte, export art. 15/20 à inclure, registre, âge minimum). **Proposé, non fait** : limiter le débit d'écriture des avis puis plafonner les qualifications comptées par jour (notes bâclées en série) |
| **T** | **Thèmes de profil, bannières et badges redessinés** (18/12, demande de Kévin, d'après le canevas Claude Design « Personae — badges et bannières ») : bannière dessinée par genre (11 motifs recadrés à droite, `Banniere.tsx`) ; badges dont le dessin suit le palier (détail à 10, objet empilé à 25 puis 50, cadre à 100, rampe d'ampoules à 250) ; réglage `theme_profil` personae/banniere écrit avec le profil, public seulement si le profil l'est | ✅ 18/12 — 5 tests API (lot), 1 défaut injecté détecté, E2E 115 aux 4 largeurs, contrastes 105 paires (33 du thème). Audit : 0 bloquant, 0 majeur, 7 mineurs corrigés (réglages qui écrasaient le thème, test profil privé, effet visible en E2E, lisibilité des badges, texte « reste cuivre », commentaire jetons dérivés, cosmétique). **T2** (18/12, choix de Kévin « A + C ») : fond du thème assorti = fondu de la couleur de la bannière en haut de page (`--fondu-force` 55 % ≤ `--halo-force`) + pellicule du haut et filet sous la bannière à l'encre ; audit 0 bloquant, 0 majeur, mineurs corrigés |
| **U** | **Avatar du compte** (18/12, demande de Kévin) : rond sur le profil (au coin de la bannière) et dans l'en-tête ; 10 motifs dessinés aux couleurs des genres (masque, bobine, plume, vinyle, clap, loupe, lune, cœur, casque, caméra), motif par défaut tiré du compte ; import d'une photo (PNG/JPEG/WebP, recadrée et réduite par le navigateur, **réencodée** par le serveur en WebP 256 px **sans métadonnées**, Pillow hors boucle d'événements) ; photo visible seulement là où le profil l'est ; retrait motivé et journalisé par le super admin ; corps de requête bornés (Caddy et API : 64 Ko, 3 Mo pour l'import) | ✅ 18/12 — 13 tests API (lot), 2 défauts injectés détectés (métadonnées conservées, photo d'un profil privé servie), E2E 122 aux 4 largeurs (stable 3/3). Audit : **2 bloquants pour l'ouverture, consignés au registre CDC §6bis** (signalement/modération LCEN-DSA, CGU droit à l'image, registre RGPD, export) — **à traiter avant qu'une photo soit vue par une personne réelle** ; 4 majeurs corrigés (décodage bloquant, corps non bornés, flèches qui supprimaient la photo, focus du bouton d'import) ; mineurs corrigés (formats, Pillow 11.3.0, motif dans le corps, `no-store` en privé, contrainte, `avatar_path` supprimée, tests). Corrigé en passant : course du classement (réponse du mois affichée sous « Depuis le début ») |
| **C** | Comptes réels : invitations nominatives à usage unique révocables, CAPTCHA (Turnstile), âge minimum, consentement horodaté, quotas d'écriture, e-mails via fournisseur UE sur le domaine | ⬜ |
| **D** | RGPD : export, effacement self-service en cascade prouvé (contrôle négatif), conservation LCEN 1 an en table séparée, registre (incl. fiches de personnes réelles) | ⬜ |
| **E** | Modération DSA : signalement, file admin, retrait motivé, blocage entre utilisateurs, interrupteur d'urgence, délai écrit, suppléant nommé | ⬜ |
| **F** | Catalogue réel : `slug` en vraie colonne unique, type musique, import Wikidata/MusicBrainz/OpenLibrary par liste blanche de champs, pivot via P144, 2 000–5 000 œuvres, sondage d'exactitude | ⬜ |
| **G** | Social : abonnements, visibilité (privé par défaut), fil, profil d'autrui, une seule fonction de contrôle d'accès, matrice de tests à 3 comptes (A / B ami / C bloqué) | ⬜ |
| **H** | Documents : politique de confidentialité, politique cookies, CGU, mentions légales — **à faire valider par un juriste** | ⬜ |
| **I** | Exploitation OVH : compose de prod (service `migrate`), Caddy TLS + en-têtes, sauvegardes hors VPS restaurées une fois, sonde, runbook | ⬜ |
| **J** | Audit Complet final (casse-tests, auditeur, client exigeant), test vrai appareil, ouverture | ⬜ |

## Bloquants pour l'OUVERTURE (pas pour le développement)
1. **Éditeur légal et responsable de traitement avant juin 2027** (société en formation ou Kévin en nom propre) — à faire valider par l'expert-comptable / l'avocat de la création.
2. **Écrit client** sur la PI, la marque et les rôles RGPD (le devis ne couvre que projet + livraison).
3. **Modérateur suppléant** nommé, délai de traitement écrit.
4. Recherche d'antériorité « Personae » (INPI/EUIPO) avant l'achat du domaine.

## Audit
Niveau **Complet** (exposition Internet + données personnelles). Modules : socle, web exposé, données
personnelles, données et chiffres, visuel (nouveaux écrans), marque réelle, contenus d'utilisateurs /
modération, licences des sources, authentification et délivrabilité des e-mails.
Audit du plan du 17/12 : NON GO levé sur la stack et l'hébergement ; restent les 4 bloquants d'ouverture.

## Lancer le parcours de bout en bout (banc)
API sur :8000 (base migrée + seedée), front `next build` puis `.next/standalone/server.js` sur :3001,
`uvicorn proxy_banc:app --port 8080` dans `frontend/tests/e2e/` (reproduit le Caddyfile), puis :
`CHARTE_SCRIPTS=<skill charte>/scripts python3 frontend/tests/e2e/parcours.py`.
Contrôle de propreté : `python -m app.seed.seed --hash` doit valoir `549968e4…` (lot U ; `b091f4ea…` au lot T ; `e39230c8…` au lot K ; `0a9214c1…` au lot P ; `15b2a70b…` au lot M ; `d0fff76b…` jusqu'au lot V2) avant ET après.
