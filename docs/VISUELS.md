# Visuels de la bêta (demande de Kévin, 28/12)

Décision : **images libres quand il y en a, jaquettes maison sinon**. Pas d'affiche protégée, même fournie par une API : une licence d'accès ne donne aucun droit sur l'affiche (CDC §8).

| Lot | Contenu | État |
|---|---|---|
| **V1** | Jaquettes, style cinéma, partout dans Personae et la console | ✅ construit 28/12 |
| **V2** | Images libres : inventaire, tri à la main, livres anciens seulement | outil prêt, inventaire à relancer par Kévin |
| **V3** | Bandeaux larges : fiche et une de l'Accueil (V1) ; bannières de profil proposées en planche | ✅ fiche et Accueil ; bannières de profil : accord de Kévin attendu |
| **V4, V5** | Look général, badges et bannières | après V1 |

## Décisions de Kévin (28/12)
- **Bêta fermée : style cinéma.** Bêta ouverte et lancement : vraies affiches, une fois les licences signées. `work.poster_path` est déjà au modèle pour elles ; rien n'est construit avant.
- Reproduire une affiche, même redessinée : refusé. On s'inspire du récit, jamais de l'affiche, de la pochette ou d'un personnage.
- Marques de type sur chaque couverture : pellicule (film), portée et notes (musique), tranche (livre), cases d'épisodes (série), coins de viseur en plus pour un documentaire, sans point central.
- « Prépare les bandeaux » : compris comme les images larges de la fiche et de l'Accueil. La page Profil ne change pas sans son accord (21/12).

## V1 et V3 : ce qui est construit
**Images.** 57 ambiances calculées par `docs/maquettes/` (`node ambiances.mjs <dossier>` puis `rendre.py`), en 3 lumières (nuit, crépuscule, brume) et un format large : 228 fichiers WebP, 2,7 Mo, dans `medias/ambiances/`. Montés en lecture seule dans `web` et `admin-web` : une seule copie, même origine, CSP inchangée. Cache 7 jours ; quand une image est refaite, augmenter `VERSION` dans `Jaquette.tsx`. Après un ajout d'images : redémarrer `web` et `admin-web`.

**Quelle ambiance pour quelle œuvre.** `app/services/couverture.py`, seul endroit, dans l'ordre :
1. `work.ambiance`, choisie dans la console (fiche d'œuvre, « Ambiance de la couverture ») ;
2. `ambiances.tsv` : 409 œuvres attribuées à la main ;
3. le type et les genres, tirage stable d'après l'adresse de l'œuvre.
Une valeur inconnue passe à l'étape suivante. La colonne `ambiance` entre dans l'empreinte du jeu.

**API.** `WorkBrefOut.couverture` et `WorkDetailOut.couverture` : `ambiance`, `createur`, `annee`, `documentaire`. Deux requêtes par liste, quel que soit le nombre d'œuvres.

**Front.** `Jaquette.tsx` et `jaquette.css`, identiques dans `frontend/` et `admin/`. Tout est en unités de conteneur ; texte masqué sous 70 px ; images chargées à l'approche. Le voile couvre toujours tout le texte : lisible même sur une image blanche (`check_contrast.py`).
L'image large sert de bandeau à la fiche (150 px sur téléphone, 260 sur ordinateur) et à la une de l'Accueil, où elle remplace la mosaïque. Sur téléphone, la une met l'image au-dessus du texte.

**Assumé.** Le bandeau et la couverture d'une même œuvre n'ont pas toujours la même lumière (une seule image large par ambiance). La page Profil garde sa mise en page, mais ses couvertures changent : elle utilise la même carte que le reste.

**Plafond de poids** : 400 Ko d'ambiances à l'ouverture d'une page. Mesuré au 28/12 : 284 Ko au plus (Explorer, ordinateur, 513 œuvres).

**Relecture des couples délicats (28/12).** Changés : Chernobyl et 9-11 : Press for Truth (volcan, tours → horizon), Trainspotting (train → ville), Le Cauchemar de Darwin (volcan → voilier), The Florida Project (hôtel enneigé → route), Downton Abbey (→ château), The Jew in the Lotus (temple grec → montagnes), Sex Positive (cocktail → ville), 2001 (station → horizon), Whiplash (tambours → horloge). Dune : la silhouette dans le désert est retirée, trop proche de l'affiche. Shoah, Tarnation, 4 Little Girls, Katrina : horizon vide (silhouette retirée après l'audit). Blade Runner, Shining, Parasite : gardés, aucun personnage ni composition d'affiche.

## V2 : faire l'inventaire
```
docker compose run --rm --entrypoint python import -m app.imports.images
```
Ne touche pas à la base. Écrit `import/images/inventaire.csv` et une vignette par image gardée. Gardées : domaine public, CC0, CC BY, CC BY-SA. 

**Premier passage (28/12) : « Public domain » sur Commons ne suffit pas.** Il classe ainsi la pochette d'Abbey Road ou la jaquette de Beloved (1987), au mieux libres aux États-Unis. Règle retenue : pour un livre, seulement une image dont l'auteur est mort depuis plus de 70 ans, ou une page d'avant 1890 ; aucune pochette, aucune affiche ; pas de photo d'acteurs. Films, séries et albums restent donc en jaquette maison.

Une image attachée à une œuvre peut montrer son auteur ou un concert : **un humain choisit avant tout affichage**. Le domaine public américain n'est pas toujours celui de la France : à relire pour les affiches, avec le juriste avant l'ouverture.

