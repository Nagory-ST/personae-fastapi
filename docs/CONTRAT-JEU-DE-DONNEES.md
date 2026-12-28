# Contrat du jeu de données — ce que le chargeur attend

> **Établi le 30/08/2026, suite à D-11** : Kévin fournira sa propre base, retravaillée pour la démo.
> Ce document décrit ce que le chargeur sait lire **aujourd'hui**, pour que l'écart soit connu à
> l'avance et non découvert la veille d'une présentation.
>
> **Ce n'est pas une contrainte imposée à Kévin.** S'il fournit un autre format, l'écart se traite par
> un adaptateur d'import — c'est du travail chiffrable, à condition de le voir venir. Ce qui coûte cher,
> c'est de le découvrir à la livraison.

---

## Ce qui est négociable, et ce qui ne l'est pas

| | |
|---|---|
| **Négociable** | Le **format** (JSON, CSV, dump SQL, tableur), les noms de champs, la découpe en fichiers, le volume. Un adaptateur se écrit. |
| **Non négociable** | Les **règles de conformité** ci-dessous (§4) et les **contraintes du schéma** (§3). Elles ne viennent pas du chargeur mais du CDC et de la base : un jeu qui les viole ne se charge pas, quel que soit son format. |

---

## 1. Les trois fichiers actuels

`backend/app/seed/dataset/` :

| Fichier | Contenu |
|---|---|
| `reference.json` | Types d'œuvre, rôles, genres, types de relation, sources et leur mention d'attribution, correspondances de genres |
| `persons.json` | Personnes : nom, dates, biographie |
| `works.json` | Œuvres, leurs genres, leur distribution, et les **relations entre œuvres** (dont le pivot livre ↔ adaptation) |
| `community.json` | Comptes fictifs, follows, avis, collections, sélections éditoriales |

Le seul champ **obligatoirement unique et stable** est le `slug` : c'est lui qui produit l'identifiant
(UUID v5) de chaque entité. Un slug qui change casse les liens et les URL de la démo.

## 2. Champs attendus

### Une œuvre

```json
{
  "slug": "dune-2021",                       // unique, stable, sans accent ni espace
  "type": "film",                            // film | serie | book
  "title": "Dune",                           // obligatoire
  "original_title": "Dune",                  // facultatif
  "release_date": "2021-09-15",              // AAAA-MM-JJ, ou null
  "date_precision": "day",                   // day | year — voir §3
  "original_language": "en",                 // code ISO 639-1, ou null
  "runtime_minutes": 155,                    // films/séries, facultatif
  "source": "tmdb",                          // tmdb | openlibrary | manuel
  "genres": ["science-fiction", "aventure"], // slugs déclarés dans reference.json
  "synopsis": "…",                           // 40 caractères minimum, RÉDIGÉ (§4)
  "attributes": { "pages": 412 },            // libre : pages, ISBN, saisons, épisodes…
  "credits": [
    { "person": "denis-villeneuve", "role": "realisateur", "order": 0 },
    { "person": "timothee-chalamet", "role": "acteur", "character": "Paul Atréides", "order": 1 }
  ]
}
```

### Une personne

```json
{
  "slug": "denis-villeneuve",
  "full_name": "Denis Villeneuve",
  "birth_date": "1967-10-03",   // ou null si incertaine — voir §4
  "death_date": null,
  "bio": "…"                    // RÉDIGÉE (§4)
}
```

### Une relation entre œuvres

```json
{ "from": "dune-2021", "to": "dune-livre", "type": "adapte_de" }
```

## 3. Ce que la base refusera d'enregistrer

Ces règles sont dans le schéma : un jeu qui les viole **échoue au chargement**, sans discussion possible.

- Une note en dehors de **0 à 10**, au pas de 0,1.
- **Deux avis** du même compte sur la même œuvre.
- Deux comptes dont le pseudo ou l'adresse ne diffèrent que par la casse.
- Une œuvre **liée à elle-même**.
- Un statut « vu » **sans date** de consommation, ou l'inverse.
- Une date de décès **antérieure** à la naissance.
- Une référence de source pointant à la fois une œuvre et une personne.

**Sur la précision des dates** : un livre dont on ne connaît que l'année se déclare
`"release_date": "1968-01-01"` avec `"date_precision": "year"`. L'affichage montrera **1968**, pas le
1er janvier. On ne fabrique pas une précision qu'on n'a pas — et on ne perd pas la possibilité de trier.

## 4. Les règles de conformité — elles s'appliquent au jeu de Kévin aussi

Elles ne viennent pas du chargeur mais du CDC, et les contrôles automatiques les vérifieront sur
n'importe quel jeu :

| Règle | Origine | Contrôle |
|---|---|---|
| **Zéro photo de personne** — `photo_url` et `photo_path` restent nuls | Droit à l'image, CDC §8 | Automatique, bloquant |
| **Synopsis et biographies rédigés**, jamais copiés d'une source | RG-27 | Partiel : la duplication interne est détectée, la copie externe ne se vérifie pas hors ligne |
| **Toute œuvre déclare sa source**, avec sa mention d'attribution | RG-23, condition de licence | Automatique, bloquant |
| **Comptes fictifs, zéro donnée personnelle réelle** | CDC §6bis | Adresses en `example.org` (RFC 2606) |
| **Aucune image tierce** | D-19 révisée | Les couvertures sont calculées par nous (`docs/VISUELS.md`) |
| **Une date incertaine vaut `null`** | Exactitude | Un trou assumé vaut mieux qu'une approximation qui passe pour un fait |

## 5. Ce que le chargeur garantit, quel que soit le jeu

- **Reseed déterministe** : deux chargements donnent une empreinte identique. C'est ce qui rend le reset
  avant présentation fiable.
- **22 contrôles d'intégrité** rejoués à chaque chargement, intégrés à la CI.
- **Export de relecture** régénéré à la commande : `python -m app.seed.export_relecture`.

## 6. Volume

Le jeu provisoire compte 40 œuvres et 71 personnes. Le chargeur n'a pas de limite pratique à cette
échelle. Deux remarques si le jeu de Kévin est nettement plus gros :

- **Le pivot compte plus que le volume.** Six à huit paires livre ↔ adaptation démontrables valent mieux
  que trois cents œuvres sans lien entre elles : c'est le pivot qui porte la promesse du produit.
- **La relecture factuelle est proportionnelle au volume**, et c'est un travail humain. 40 œuvres
  représentent déjà 123 lignes à vérifier. Un jeu de 400 œuvres demande un autre plan de contrôle —
  à décider ensemble le moment venu, pas à improviser.

---

*Établi au lot L6. Il s'ajustera quand le jeu de Kévin arrivera — c'est son objet.*
