# Visuels de la bêta (demande de Kévin, 28/12)

Décision : **images libres quand il y en a, jaquettes maison sinon**. Pas d'affiche protégée, même fournie par une API : une licence d'accès ne donne aucun droit sur l'affiche (CDC §8).

| Lot | Contenu | État |
|---|---|---|
| **V1** | Jaquettes maison : une couverture par œuvre, dessinée d'après type, genres, auteur, année. Planches « Jaquettes maison » et « Explorer avec les jaquettes » du canevas | dessin fait, **à valider par Kévin**, rien dans l'application |
| **V2** | Images libres : inventaire, tri à la main, puis affichage avec auteur et licence | outil d'inventaire prêt |
| **V3** | Accueil : scènes de films, qui changent à chaque visite, prises dans les images libres de V2 | attend V2 |
| **V4** | Look général des écrans avec le vrai catalogue | après V1 |
| **V5** | Badges et bannières : reprise avec les décors des jaquettes | après V1 |

## V1 : ce que le code devra respecter
- Prototype : `docs/maquettes/jaquettes.mjs` (une fonction, aucune dépendance). À porter dans `Jaquette.tsx`.
- Même œuvre, même dessin. Mesuré sur le vrai catalogue : 513 dessins différents sur 513, aucun titre coupé, encre sur fond de 4,7:1 au moins, 2,5 Ko en moyenne (22 Ko au plus, trame de points).
- L'API des listes ne rend qu'un genre par œuvre et pas l'auteur : `WorkBref` devra porter les genres, le premier créateur et l'année.
- Pochette carrée : les listes alignent les couvertures par le bas, dans une hauteur fixe.
- Police à ajouter : Barlow Condensed 500 et 700 (OFL), auto-hébergée, avec le latin étendu.
- Pas de motif qui illustre un sujet grave à contresens : la cible a été retirée des documentaires.

## V2 : faire l'inventaire
```
docker compose run --rm --entrypoint python import -m app.imports.images
```
Ne touche pas à la base. Écrit `import/images/inventaire.csv` et une vignette par image gardée. Gardées : domaine public, CC0, CC BY, CC BY-SA. Une image attachée à une œuvre peut montrer son auteur ou un concert : **un humain choisit avant tout affichage**. Le domaine public américain n'est pas toujours celui de la France : à relire pour les affiches, avec le juriste avant l'ouverture.
