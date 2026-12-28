# Importer le catalogue de la bêta (lot F1)

## Lancer
```
docker compose up -d --build
docker compose run --rm import --essai --limite 20
docker compose run --rm import
```
- Sous Linux (VPS), avant la première fois : `sudo chown 1000 import`.
- `--essai` cherche sans rien écrire en base ; `--limite 20` s'arrête aux 20 premières. **Commencer par là** : c'est le premier contact avec les vraies API.
- Compter quelques minutes. Les réponses reçues sont gardées dans `import/cache` : relancer la même liste ne redemande presque rien (une liste modifiée redemande en partie).
- Le rapport est dans `import/rapport-<date>.csv`, ou `essai-<date>.csv` (s'ouvre dans Excel). Le tableau de bord de la console montre le dernier import.

## Ce que dit le rapport
| État | Sens |
|---|---|
| importée | au catalogue ; le détail dit s'il manque un genre, un résumé, une équipe ou une date |
| déjà au catalogue, à la corbeille | laissée telle quelle |
| à vérifier | rien d'assez sûr, avec les candidats trouvés |
| échec | cette fiche n'a pas pu être écrite, les autres sont passées ; le détail donne le type d'erreur |

**Trancher une œuvre « à vérifier »** : dans `backend/app/imports/liste_beta.tsv`, colonne `wikidata`, écrire l'identifiant choisi (`Q…`), ou `-` pour ne jamais l'importer. Puis relancer.

## Ce qui est importé
Wikidata (CC0) : titre français, titre original, première sortie, équipe, genres, durée, saisons. Wikipédia (CC BY-SA 4.0) : l'introduction de l'article français, sinon anglais, coupée à 1 500 caractères.
**Ni image, ni charge brute des personnes** : une entité Wikidata peut porter religion ou orientation, seules les propriétés utiles sont gardées, et le cache ne garde d'une personne que ses noms : ni date de vie, ni donnée sensible. D'une personne, on garde nom, naissance et décès.

## Règles
1. **Une œuvre n'est importée que si nature, titre, créateur et année concordent**, et qu'une seule entité les réunit. Livre d'avant 1800 : l'année est une estimation (± 60 ans).
2. **Rien n'est écrasé ni supprimé.** Une correction faite dans la console reste, un lien retiré ne revient pas. Exception : une œuvre **effacée définitivement** revient au prochain import ; pour l'éviter, mettre `-` dans la colonne `wikidata`.
3. **Deux homonymes restent deux fiches**, sauf même année de naissance : la console sait réunir, pas séparer.
4. **Un résumé de Wikipédia cite toujours son article et sa licence**, « texte modifié » s'il l'est. Entièrement réécrit : cocher la case dans la fiche, la mention part (refusé si le texte est encore celui de l'article).
5. Une requête à la fois, contact dans l'en-tête, attente demandée respectée. Quota atteint : arrêt propre, relancer plus tard. Recherche refusée ou surchargée : les œuvres déjà reconnues entrent, les autres sont notées « à relancer ». Un seul import à la fois.
6. Le service `import` lit des sites tiers : il ne reçoit ni `JWT_SECRET`, ni les mots de passe des deux autres rôles. Il garde le compte propriétaire de la base : un rôle plus étroit est à prévoir au lot I.

## La liste
`liste_beta.tsv` : 499 œuvres de la page Notion « Base data primaire », corrigées à la main (32 dates ou auteurs, notés dans la colonne `correction`). Le Notion n'est pas modifié ; il lui manque le livre n° 46.
`titres_en_attente.tsv` : les 100 titres de musique, corrigés (14), **non importés** : Personae n'a pas de type « Titre ».
Écart avec la décision du 17/12 : MusicBrainz et OpenLibrary ne sont pas interrogés, Wikidata suffit pour ces champs.

## Montée en charge (mesurée sur l'atelier : 2 cœurs, un seul processus)
Temps en ms, seul / 95e centile à 20 lectures simultanées.
| Écran | 10 000 œuvres, 139 000 avis | 50 000 œuvres, 299 000 avis |
|---|---|---|
| Accueil connecté | 57 / 830 | 173 / 2 186 |
| Explorer | 26 / 295 | 81 / 781 |
| Explorer trié par note | 105 / 1 651 | 268 / 4 010 |
| Recherche | 69 / 714 | 183 / 2 205 |
| Fiche ordinaire | 51 / 610 | 108 / 1 400 |
| Fiche à 5 000 avis | 66 / 827 | 176 / 1 830 |
| Collection de 2 000 œuvres | 194 / 3 801 | 250 / 4 730 |

Corrigé grâce à ces mesures : fiche à 5 000 avis (342 ms et 1,7 Mo avant), accueil (116 ms avant), et **Explorer qui s'arrêtait à 48 œuvres sans suite**.
À revoir avant une ouverture large : plusieurs processus d'API, tri par note, collection par pages. À refaire sur le VPS (lot I).
