# Visuels de la bêta (demande de Kévin, 28/12)

Décision : **images libres quand il y en a, jaquettes maison sinon**. Pas d'affiche protégée, même fournie par une API : une licence d'accès ne donne aucun droit sur l'affiche (CDC §8).

| Lot | Contenu | État |
|---|---|---|
| **V1** | Jaquettes maison : une couverture par œuvre, qui montre un lieu ou un objet du récit (47 scènes), sinon un décor de genre. Planches « Jaquettes maison » et « Explorer avec les jaquettes » du canevas | dessin fait, **à valider par Kévin**, rien dans l'application |
| **V2** | Images libres : inventaire, tri à la main, puis affichage avec auteur et licence | outil d'inventaire prêt |
| **V3** | Accueil : scènes de films, qui changent à chaque visite, prises dans les images libres de V2 | attend V2 |
| **V4** | Look général des écrans avec le vrai catalogue | après V1 |
| **V5** | Badges et bannières : reprise avec les décors des jaquettes | après V1 |

## V1 : ce que le code devra respecter
- Prototype : `docs/maquettes/jaquettes.mjs` et `scenes.mjs` (aucune dépendance). L'attribution œuvre → scène est une table faite à la main : dans l'application, un champ de l'œuvre, modifiable dans la console ; une œuvre sans scène prend un décor de genre.
- **S'inspirer du récit, jamais de l'affiche, de la pochette ou d'un personnage** (demande de Kévin du 28/12, cadrée) : pas de passage piéton pour Abbey Road, pas de mur pour The Wall.
- **Marques de type, à garder sur chaque couverture** (demande de Kévin du 28/12 : c'est ce qui distingue Personae) : film = pellicule perforée ; musique = portée et notes ; livre = tranche reliée ; série = quatre cases d'épisodes ; documentaire = pellicule et coins de viseur, sans point central. Testées à 92 px de large (planche « Sélections avec les jaquettes »).
- Musique : l'instrument du genre, un album sur quatre reste abstrait.
- Livre ancien : la même maquette, avec l'image d'époque de V2 à la place de la scène. À porter dans `Jaquette.tsx`.
- Même œuvre, même dessin. Mesuré sur le vrai catalogue : 513 dessins différents sur 513 avec les décors de genre (à remesurer avec les scènes), un titre d'album coupé (Ziggy Stardust), encre sur fond de 4,7:1 au moins, 2,5 Ko en moyenne (22 Ko au plus, trame de points).
- L'API des listes ne rend qu'un genre par œuvre et pas l'auteur : `WorkBref` devra porter les genres, le premier créateur et l'année.
- Pochette carrée : les listes alignent les couvertures par le bas, dans une hauteur fixe.
- Police à ajouter : Barlow Condensed 500 et 700 (OFL), auto-hébergée, avec le latin étendu.
- Pas de motif qui illustre un sujet grave à contresens : la cible a été retirée des documentaires.

## V2 : faire l'inventaire
```
docker compose run --rm --entrypoint python import -m app.imports.images
```
Ne touche pas à la base. Écrit `import/images/inventaire.csv` et une vignette par image gardée. Gardées : domaine public, CC0, CC BY, CC BY-SA. 

**Premier passage (28/12) : « Public domain » sur Commons ne suffit pas.** Il classe ainsi la pochette d'Abbey Road ou la jaquette de Beloved (1987), au mieux libres aux États-Unis. Règle retenue : pour un livre, seulement une image dont l'auteur est mort depuis plus de 70 ans, ou une page d'avant 1890 ; aucune pochette, aucune affiche ; pas de photo d'acteurs. Films, séries et albums restent donc en jaquette maison.

Une image attachée à une œuvre peut montrer son auteur ou un concert : **un humain choisit avant tout affichage**. Le domaine public américain n'est pas toujours celui de la France : à relire pour les affiches, avec le juriste avant l'ouverture.

## Style à trancher (28/12)
Kévin a demandé des reproductions des vraies affiches : **refusé**, une affiche redessinée reste protégée. Proposition à la place : le **style cinéma**, des images d'ambiance originales (lumière, brume, grain), 6 essais sur la planche « Jaquettes, style cinéma », générateur dans `docs/maquettes/cine.mjs`. Contrairement aux jaquettes dessinées, ce sont des fichiers WebP (12 à 31 Ko pièce) à produire scène par scène. Les vraies affiches ne passent que par une source autorisée (décision et coût : Kévin, son associé et un juriste).
