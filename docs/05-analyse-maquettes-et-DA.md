---
projet: Personae
document: Analyse des maquettes HTML + extraction de Direction Artistique
mission: PERSONAE-001 — volet HUMAN
auteur: Division Humanisateur (Colonelle Camille) — appui UX Researcher (Jade)
date: 2026-08-19
statut: ANALYSE — aucune décision produit, aucun engagement, aucune production lancée
---

# Personae — Analyse des maquettes et DA extraite du code

> **Ce document ne valide rien et ne propose rien à construire.** Il constate ce que la matière
> déposée par Kévin contient réellement, et ce qu'elle ne contient pas. Toute décision de périmètre,
> de rattachement de marque ou de production reste ouverte.

---

## 1. Méthode et périmètre d'analyse

### 1.1 Ce que j'ai lu

| Fichier | Lu | Comment |
|---|---|---|
| `contexte\ex.txt` | ✅ intégralement | notes brutes de Kévin — **seule source fonctionnelle réelle** |
| `contexte\00-brief-personae.md` | ✅ intégralement | **gabarit VIDE**, aucune section remplie |
| `page-html\Personae Accueil.html` | ✅ intégralement | 539 lignes |
| `page-html\Personae Explorer.html` | ✅ intégralement | 539 lignes |
| `page-html\Personae Collection.html` | ✅ intégralement | 507 lignes |
| `page-html\Personae Fiche Oeuvre.html` | ✅ intégralement | 643 lignes |
| `page-html\Personae Fiche Personne.html` | ✅ extraits ciblés + greps exhaustifs | 615 lignes |
| `page-html\Personae Profil.html` | ✅ extraits ciblés + greps exhaustifs | 645 lignes |
| `page-html\Personae Debats.html` | ✅ extraits ciblés + greps exhaustifs | 675 lignes |
| `page-html\Personae Quiz.html` | ✅ extraits ciblés + greps exhaustifs | 687 lignes |
| `page-html\Personae Accueil-print.html` | ✅ par `diff` contre `Accueil.html` | 568 lignes |
| `logo\ChatGPT Image 22 juin 2026…png` | ✅ affichée | image regardée |
| `contexte\ChatGPT Image 25 avr. 2026…png` | ✅ affichée | image regardée |

### 1.2 Ce que je n'ai PAS lu — et pourquoi

- **`Personae - Fiche Oeuvre (standalone).html` (1,8 Mo)** : non ouverte, sur consigne. Assets base64
  embarqués. Aucune affirmation de ce document ne porte sur ce fichier. **[INCONNU]** — il est
  vraisemblable qu'il s'agisse d'un export autoportant de `Personae Fiche Oeuvre.html`, mais ce n'est
  **pas vérifié**.
- **Aucune donnée réelle de Kévin** : les 9 maquettes ne contiennent que des données de démonstration
  codées en dur.

### 1.3 Avertissement de méthode — P-VERITE

> ⚠️ **AUCUNE de ces maquettes n'a jamais été affichée dans un navigateur, ni par moi ni par personne
> dans cette chaîne.** Ce document est une **analyse statique de code source**. Ce n'est **pas** un
> rendu visuel, ce n'est **pas** un jugement esthétique sur le résultat à l'écran, et ce n'est **pas**
> un test d'accessibilité en conditions réelles.
>
> Les maquettes sont des fichiers React/JSX transpilés **dans le navigateur** par Babel standalone,
> depuis 3 CDN externes (`unpkg.com` × 3 + Google Fonts). **Sans réseau, elles n'affichent rien du
> tout** — page blanche. Ce point n'est pas théorique : il conditionne toute tentative future de les
> ouvrir. [PROUVÉ 19/08]

**Moyens réellement employés** (règle des moyens déclarés) : lecture de code, `grep`/`diff`/`sed`,
calcul de contraste WCAG sur fonds composés, affichage des 2 images. **Navigateur : NON.**
Exécution : NON. Lecteur d'écran : NON. Test clavier : NON. Un second regard indépendant a été
mobilisé sur le volet parcours (UX Researcher), dont chaque constat repris ici a été **re-vérifié sur
disque** avant intégration.

**Convention d'étiquetage appliquée à chaque affirmation :**

| Étiquette | Sens |
|---|---|
| **[PROUVÉ 19/08]** | lu littéralement dans le code source / vu dans l'image |
| **[CALCULÉ 19/08]** | dérivé par calcul déterministe des valeurs du code (ex. ratios de contraste) |
| **[DÉDUIT]** | inférence raisonnée à partir du code, non observée |
| **[INCONNU]** | non vérifiable sans exécution ou sans décision de Kévin |

---

## 2. Parcours utilisateur reconstitué

### 2.1 Les 9 écrans existants

| # | Fichier | Écran | Rôle dans le produit | `<h1>` |
|---|---|---|---|---|
| 1 | `Personae Accueil.html` | Accueil | tableau de bord personnel : reco, univers, tendances, activité amis | ✅ 1 |
| 2 | `Personae Accueil-print.html` | Accueil (impression) | **doublon technique** d'Accueil | ✅ 1 |
| 3 | `Personae Explorer.html` | Explorer | recherche + filtres + sélection éditoriale + nouveautés | ✅ 1 |
| 4 | `Personae Collection.html` | Ma Collection | bibliothèque perso par média + analyse de goûts | ❌ **0** |
| 5 | `Personae Fiche Oeuvre.html` | Fiche œuvre (*La La Land*) | la page-cœur : note, avis, casting, débat | ✅ 1 |
| 6 | `Personae Fiche Personne.html` | Fiche personne (*Damien Chazelle*) | filmographie, recos croisées, avis, personnes liées | ✅ 1 |
| 7 | `Personae Profil.html` | Mon Profil | épingles 48 h, stats, badges, timeline, amis | ✅ 1 |
| 8 | `Personae Debats.html` | Débats | débats publics / privés / populaires + chat | ✅ 1 |
| 9 | `Personae Quiz.html` | Quiz & Défis | quiz 5 questions, historique, classement | ✅ 1 |

**`Personae Accueil-print.html` n'est pas un écran produit** : `diff` prouve qu'il est identique à
`Accueil.html` à deux ajouts près — un bloc `@media print` (format `1440px × 1900px`, forçage des
couleurs, `position:absolute` sur `aside`/`header`) et un script qui **déclenche `window.print()`
automatiquement 800 ms après le chargement des polices**. C'est un utilitaire d'export d'image, pas
une page. [PROUVÉ 19/08]

### 2.2 La navigation entre écrans n'existe pas

C'est le constat structurant de tout le corpus.

- **Sur 9 fichiers, il y a exactement 2 liens `<a href>` inter-pages**, tous deux dans
  `Fiche Oeuvre.html`, tous deux pointant vers `Personae Fiche Personne.html` (composants `CastPerson`
  et `PersonLink`). [PROUVÉ 19/08]
- **La barre latérale n'a AUCUN gestionnaire de clic.** Les 6 entrées (`Accueil`, `Explorer`,
  `Ma Collection`, `Débats`, `Quiz & Défis`, `Activité`) + `Mon Profil` sont des `<div>` avec
  `cursor:'pointer'`, `onMouseEnter` et `onMouseLeave` — **et rien d'autre**. Elles changent de couleur
  au survol et ne mènent nulle part. Identique sur les 9 pages. [PROUVÉ 19/08]
- **Aucune carte d'œuvre n'est cliquable.** `RecoCard`, `TrendCard`, `NouveauteCard`,
  `CollectionCard`, `ThemeCard`, `FilmoCard`, `PinnedCard` : tous ont `cursor:'pointer'` et un effet
  de survol, **aucun `onClick`**. On ne peut donc pas atteindre la fiche œuvre depuis un écran de
  navigation. [PROUVÉ 19/08]
- Compte des `onClick` par page : Accueil **1** (les flèches du carrousel), Profil **0**,
  Collection 4, Fiche Personne 3, Débats 4, Quiz 6, Fiche Œuvre 7, Explorer 6. [PROUVÉ 19/08]

**Conséquence :** le seul déplacement possible dans tout le corpus est
`Fiche Œuvre → Fiche Personne`, plus le retour arrière (`BackBtn` → `window.history.back()`, présent
uniquement sur les deux fiches). Le reste s'ouvre fichier par fichier, à la main.

### 2.3 Le flux principal implicite

Le parcours n'est pas *câblé*, mais il est **lisible** dans la structure et les libellés — chaque
écran désigne le suivant sans l'atteindre. Reconstitution :

```
                 ┌──────────────────────────────────────────────┐
                 │  (aucun écran d'entrée : ni accueil public,   │
                 │   ni inscription, ni connexion)              │
                 └──────────────────┬───────────────────────────┘
                                    ▼
   ACCUEIL ─── "Tout voir" ▶ ??? ───┐
   (reco / univers /                │
    tendances / amis)               │
        │                           ▼
        └── "Explorer" ▶ ─────► EXPLORER ──► (résultats) ──┐
                                    │                      │
   COLLECTION ◄── "Ma Collection"   │                      │
   (par média, filtres perso)       │                      ▼
        │                           └──────────────► FICHE ŒUVRE  ★ page-cœur
        │                                                  │  (note, avis, débat, casting)
        │                                                  │
        │                          ┌───────────────────────┼──────────────────┐
        ▼                          ▼                       ▼                  ▼
   "Ajouter une œuvre"      FICHE PERSONNE          "Rejoindre le        "Épingler sur
        ✖ nulle part        ✔ SEUL LIEN RÉEL         débat public"        mon profil"
                                   │                   ✖ nulle part           │
                                   │                       │                  ▼
                                   └── filmographie ───────┼────────────► PROFIL
                                       "Dans votre         │              (épingles 48 h,
                                        collection"        ▼               badges, amis,
                                                        DÉBATS             timeline)
                                                     (public / privé)
                                                           │
                                                           ▼
                                                    "Créer un débat"
                                                       ✖ nulle part

   QUIZ ── écran isolé, atteignable par aucun lien depuis aucune page.
```

**Lecture :** le produit tel que les maquettes le dessinent est une boucle
**découverte → fiche → geste (noter / épingler / débattre) → profil social**, exactement l'intention
du brief. La fiche œuvre est bien le pivot : c'est le seul écran qui offre *toutes* les actions du
brief au même endroit. Mais **aucun de ces enchaînements n'est réalisé** — ils sont dessinés, pas
branchés. [DÉDUIT, sur la base des libellés et de la structure — PROUVÉ 19/08 pour l'absence de
gestionnaires]

### 2.4 Trous du parcours — destinations manquantes

Actions présentes à l'écran **sans aucune destination ni gestionnaire**. C'est de la matière directe
pour le CDC : chacune est soit un écran à cadrer, soit une fonction à retirer du périmètre.

| Écran | Élément déclencheur | Ce qu'il promet | État |
|---|---|---|---|
| Débats | bouton **« Créer un débat »** (en-tête) | l'écran de création de débat | aucun `onClick` |
| Débats | bouton **« + Nouveau débat privé »** | création de groupe privé max 10 | aucun `onClick` |
| Débats | bouton **« Inviter (max 10) »** | sélection d'amis à inviter | aucun `onClick` |
| Fiche Œuvre | **« Rejoindre le débat public »** | bascule vers le débat de l'œuvre | aucun `onClick` |
| Fiche Œuvre | **« Créer un débat privé (max 10) »** | même écran manquant | aucun `onClick` |
| Fiche Œuvre | **« Écrire un avis »** | formulaire de rédaction d'avis | aucun `onClick` |
| Fiche Œuvre | **« Modifier »** (ma note) | sélecteur de note | aucun `onClick` ; `notePerso` est figé à `9.2` **sans setter** |
| Fiche Œuvre | **« Partager »** | partage par message (au brief) | aucun `onClick` |
| Fiche Œuvre | **« Utile (47) »** et **« Répondre »** sur chaque avis | vote d'utilité, fil de réponses | aucun `onClick` |
| Fiche Personne | **« Partager »** | idem | aucun `onClick` |
| Fiche Personne | **« Voir Babylon → »** | fiche de l'œuvre citée | aucun `onClick` |
| Profil | bouton **« Modifier le profil »** | paramètres de compte | aucun `onClick` |
| Collection | bouton **« Ajouter une œuvre »** | ajout manuel au catalogue | aucun `onClick` |
| Collection | bouton **« Explorer → »** (état vide) | renvoi vers Explorer | aucun `onClick` |
| Collection | **« Votre rapport complet / Voir »** | écran d'analyse de goûts détaillée | aucun `onClick` |
| Collection | tri **« Date d'ajout / Note / Titre A–Z… »** | tri de la grille | `setSort` change le libellé, **ne trie rien** |
| Explorer | **« Découvrir la sélection »** (bannière éditoriale) | page de sélection curatée | aucun `onClick` |
| Explorer | **« Tous les thèmes »** | index des thèmes | aucun `onClick` |
| Explorer | **« Trier : Date »** | tri des résultats | `<div>` sans gestionnaire |
| Accueil | **« Tout voir »**, **« Explorer »**, **« Voir tout »** (3 en-têtes de section) | pages de listing | aucun `onClick` |
| Accueil / toutes | barre de recherche de l'en-tête | recherche globale | **c'est un `<span>`, pas un `<input>`** — décor |
| Accueil / toutes | cloche de notifications (+ pastille) | centre de notifications | aucun `onClick` |
| Accueil / toutes | avatar en haut à droite | menu compte / déconnexion | aucun `onClick` |
| Fiche Œuvre | zone **« Votre message… »** du panneau débat | saisie d'un message | **c'est un `<span>`, pas un champ** |
| Quiz | **« Voir les explications »** | correction commentée | aucun `onClick` ; aucune explication n'existe pour aucune des 5 questions |
| Quiz | **« Revoir »** (× 4, résultats passés) | revoir un quiz archivé | aucun `onClick` |
| Quiz | **« Rappel »** (prochain quiz) | notification hebdomadaire | aucun `onClick` |
| Fiche Œuvre | **fil d'Ariane « Ma Collection / Films / La La Land »** | remontée d'arborescence | `<span cursor:pointer>` sans gestionnaire |
| Fiche Personne | **fil d'Ariane « Explorer / Personnes / Damien Chazelle »** | idem | idem — et « Personnes » **n'existe pas** dans les filtres d'Explorer (voir §7.1) |
| Fiche Personne | `RelatedPerson` × 4 (Ryan Gosling, Emma Stone…) | fiche de la personne liée | `<div>` sans gestionnaire — **alors que `CastPerson`, pour le même objet, est un vrai `<a>` une page plus tôt** |
| Débats | `PrivateCard` × 2 (débats privés existants) | ouvrir le débat privé | aucun `onClick` — **alors que `DebatCard`, son équivalent public, en a un** |
| Débats | bouton **« Rejoint »** du panneau | quitter / rejoindre | aucun `onClick`, **libellé figé** : affiché « Rejoint » y compris pour les 4 débats où `joined:false` |
| Profil | `FriendCard` × 9, `BadgeItem` × 8, `PinnedCard` × 4, `TimelineItem` × 6 | profil d'ami, détail de badge, œuvre épinglée | aucun gestionnaire, sur aucun des 27 éléments |
| Sidebar (9 pages) | entrée **« Activité »** | un 6ᵉ écran **qui n'existe pas** | aucun fichier correspondant |

**Cas particulier — « Activité » :** l'entrée figure dans la navigation des 9 pages, l'Accueil a une
section « Activité de vos amis » avec un lien « Voir tout », le Profil affiche une timeline
d'activité, et la planche de DA (§5) montre « Activité » dans la barre d'onglets mobile.
**Aucune maquette ne correspond.** C'est l'écran explicitement annoncé par la navigation et absent
du corpus. [PROUVÉ 19/08]

**Cas plus grave — le profil d'un autre utilisateur n'existe pas.**
`Personae Profil.html` est *mon* profil. Or le produit affiche des utilisateurs tiers partout :
9 cartes d'amis (Profil), 5 lignes d'activité d'amis (Accueil), les auteurs des 4 avis (Fiche Œuvre),
les 5 participants d'un débat, les 5 lignes du classement du quiz. **Aucun de ces noms ne mène nulle
part, et surtout : il n'existe aucune maquette de destination.** Ce n'est pas un lien oublié, c'est
un **écran manquant** — dans un produit dont la moitié du brief est sociale (suivi, amis, amis
proches, recommandation de comptes par affinité). [PROUVÉ 19/08 — absence constatée sur les 9 fichiers]

### 2.5 Trous du parcours — états manquants

Aucune maquette ne montre : **chargement**, **erreur**, **hors ligne**, **non connecté**, **résultat
de recherche vide**, **permission refusée**. [PROUVÉ 19/08]

Un seul état vide existe, sur `Collection.html` — et il est **détourné** : il ne sert pas à dire
« vous n'avez rien ici », il sert à **masquer l'absence de données de démonstration**. 6 des 7
onglets (`Séries`, `Musique`, `Livres`, `Podcasts`, `Documentaires`, `Vidéos`) affichent
« Votre collection {onglet} / Commencez à explorer pour enrichir votre collection »… alors que
l'en-tête du même onglet annonce « 58 séries dans votre collection », « 203 albums dans votre
collection ». **L'écran se contredit lui-même en un seul clic.** [PROUVÉ 19/08]

### 2.6 Incohérences d'état de navigation

- `Fiche Oeuvre.html` rend `<Sidebar active="collection"/>` : consulter une fiche allume
  « Ma Collection » dans la navigation.
- `Fiche Personne.html` rend `<Sidebar active="explore"/>` : consulter une personne allume
  « Explorer ».

Ces deux fiches sont atteignables depuis n'importe où : leur état actif est arbitraire. [PROUVÉ 19/08]

---

## 3. Inventaire des composants UI

Base de travail pour une future bibliothèque (P-DA v2 en exige 20-30 primitives). **31 composants
distincts** identifiés, dont **12 dupliqués à l'identique ou avec dérive** entre fichiers.

### 3.1 Structure et chrome applicatif

| Composant | Rôle | Présent sur | Remarque |
|---|---|---|---|
| `Logo` | monogramme « P » + étoile 4 branches + mot-symbole `PERSONAE` (`letterSpacing:6`) | **9/9** | dupliqué 9 fois, identique |
| `Sidebar` | rail fixe 240 px, 6 entrées + Mon Profil + pied utilisateur | **9/9** | dupliqué 9 fois, **2 contrats de données divergents** (`item.icon` sur Accueil, `item.d` ailleurs) |
| `Header` | barre fixe 60 px : recherche + cloche + avatar | **9/9** | dupliqué 9 fois ; recherche non fonctionnelle partout |
| `BackBtn` | retour navigateur, `aria-label="Retour"` | Fiche Œuvre, Fiche Personne | **seul composant accessible du corpus** |
| `SectionHeader` / `Section` | titre `<h2>` Playfair + action à droite | Accueil, Explorer, Fiche Œuvre, Fiche Personne | 4 implémentations différentes du même motif |

### 3.2 Cartes de contenu (7 variantes du même objet)

| Composant | Écran | Format | Ce qui la distingue |
|---|---|---|---|
| `RecoCard` | Accueil | 200 px, cover 126 px | badge type, note /10 |
| `RecoCard` | Fiche Œuvre | 180 px, cover 110 px | note en surimpression sur la cover |
| `RecoCard` | Fiche Personne | variante à icône de type | note optionnelle (`note:null` possible) |
| `TrendCard` | Accueil | ligne horizontale, mini-cover 42×56 | ruban « TREND » |
| `NouveauteCard` | Explorer | grille 4 col., cover 140 px | pastille « NOUVEAU » |
| `CollectionCard` | Collection | grille 3 col., cover 148 px | badges « Vu »/« À voir », cœur, « ★ Favori » |
| `FilmoCard` | Fiche Personne | grille 5 col. | année + récompense |
| `PinnedCard` | Profil | épingle avec compte à rebours | `Timer` intégré |
| `ThemeCard` | Explorer | tuile 130 px, dégradé plein | libellé Playfair en bas |

> **7 cartes d'œuvre pour un seul objet métier.** Aucune n'est partagée. C'est le premier chantier
> de factorisation d'une bibliothèque.

### 3.3 Notation

| Composant | Écran | Forme |
|---|---|---|
| `StarRating` | Accueil | 1 étoile + score + `/10` |
| `Star` | Explorer, Fiche Personne | idem, tailles différentes (10/11/12/13 px) |
| `Stars` | Fiche Œuvre | **5 étoiles** remplies/vides, échelle /10 divisée par 2 |
| `ScoreStars` | Quiz | N étoiles = N questions |
| Barres de distribution | Fiche Œuvre | 5 lignes 10/8/6/4/2 avec pourcentages |

> **4 composants de notation** pour la même donnée. `Stars` contient un bug : la demi-étoile
> (`half`) n'est jamais atteinte car tous les appels passent une valeur paire
> (`Math.round(note/2)*2`), et le dégradé `<linearGradient id="half">` est **redéclaré 5 fois avec le
> même identifiant** dans le même document. [PROUVÉ 19/08]

### 3.4 Filtres, contrôles, navigation secondaire

| Composant | Écran | Fonctionne réellement ? |
|---|---|---|
| Onglets média (7 : Films→Vidéos) | Collection | ✅ change d'onglet |
| Onglets débats (public/privé/populaires) | Débats | ✅ |
| Pastilles de filtre (`Tout`/`Vu`/`À voir`/`Favoris`/`Coups de cœur`) | Collection | ✅ **seul filtre réellement appliqué aux données** |
| Pastilles de type (`Tous`/`Films`/…/`Vidéos`) | Explorer | ❌ change la couleur, **ne filtre rien** |
| Pastilles de catégorie | Débats | ❌ **pilotées par `onMouseEnter`, pas par `onClick`** — et l'actif est figé sur `Tous` en dur (`i===0`) |
| `CustomSelect` (Genre, Langue) | Explorer | ⚠️ le menu s'ouvre et retient la valeur, **sans effet sur les résultats** |
| `RangeSlider` (année, note min) | Explorer | ⚠️ idem — 4 `<input type="range">`, **les seuls vrais champs de saisie du corpus avec le chat** |
| Bascule grille/liste | Explorer | ✅ |
| Tri (Collection, Explorer, Débats) | 3 écrans | ❌ décoratif partout |
| Bascule tri Date/Note | Fiche Personne | ✅ **seul tri réellement appliqué** |
| `Carousel` (flèches ±220 px) | Accueil | ✅ |

### 3.5 Social, avis, débat

| Composant | Écran | Note |
|---|---|---|
| `FriendItem` | Accueil | ligne « X a noté *Œuvre* ★ 9.5 · il y a 2h » |
| `FriendCard` + `relationMeta` | Profil | 4 niveaux : `suivi` / `ami` / `proche` / `favori` + pastille de présence |
| `AvatarStack` | Débats | 4 avatars superposés + reste |
| `ReviewCard` | Fiche Œuvre, Fiche Personne | 2 implémentations divergentes |
| `DebateMsg` | Fiche Œuvre | bulle en lecture seule |
| `DebatCard` | Débats | titre, description, tags `#`, compteurs, « à chaud » |
| `DebatePanel` | Débats | **chat fonctionnel** (voir §6.2) |
| `PrivateCard` | Débats | groupe privé avec `n/10 participants` |
| `TrendingItem` | Débats | classement avec « flammes » |
| `RelatedPerson` | Fiche Personne | personne liée + œuvres communes |
| `CastPerson` | Fiche Œuvre | **le seul lien de navigation du corpus** |
| `PersonLink` | Fiche Œuvre | lien texte souligné vers la fiche personne |

### 3.6 Données, mesure, jeu

| Composant | Écran | État |
|---|---|---|
| `MiniDonut` | Profil | ✅ SVG 128 px, 5 segments + légende |
| `DonutChart` | Collection | 🔴 **fonction VIDE — corps réduit à un commentaire, aucun `return`** |
| `StatCard` | Profil | conteneur de statistique |
| Blocs de 4 statistiques | Collection, Débats, Profil | 3 implémentations du même motif |
| `Timer` | Profil | compte à rebours d'épingle 48 h, bascule rouge sous 6 h |
| `BadgeItem` | Profil | 8 badges, 7 débloqués + 1 verrouillé à `opacity:0.35` |
| `AnswerOption` | Quiz | A/B/C/D avec états correct / faux / révélé |
| `QuizComplete` | Quiz | anneau de score animé + message par palier |
| Barre de progression | Quiz | `transition:'width 0.5s ease'` |

**Détail sur `DonutChart` :** le composant est déclaré, appelé dans le rendu (`<DonutChart/>`), et son
corps ne contient que deux lignes de commentaire — dont **les proportions exactes de la planche de DA**
(`Cinema 85%, Music 72%, Theatre 68%, Series 55%, Books 40%`). Le graphique n'a jamais été implémenté :
le widget « Analyse de vos goûts » affichera un vide entre son titre et son pied. React 18 tolère un
composant qui retourne `undefined` (pas de plantage), donc **l'échec est silencieux**. [PROUVÉ 19/08 /
DÉDUIT pour le rendu, non observé]

---

## 4. Direction Artistique extraite du code réel

> Ce qui suit **n'est pas une DA au sens P-DA v2** — c'est le **relevé de ce qui existe** dans le code,
> qui servira de fondation le jour où une DA sera commandée. La méthode validée sur SoloGrind
> s'applique : *une DA se formalise à partir des tokens en place, elle ne se réinvente pas.*

### 4.1 Le socle : 7 tokens, répliqués 9 fois

Identique dans les 9 fichiers, au caractère près :

```js
const C = {
  night:       '#0B132B',              // fond de page
  dark:        '#1C2541',              // sidebar, panneaux, menus
  mauve:       '#6D5B6E',              // TEXTE SECONDAIRE  ⚠️ voir §6.4
  rose:        '#F2D6D6',              // initiales d'avatar, accent clair
  copper:      '#E9B1A6',              // ACCENT PRINCIPAL — actif, notes, CTA
  text:        '#F0E6E6',              // texte principal
  glass:       'rgba(255,255,255,0.05)',
  glassBorder: 'rgba(233,177,166,0.12)',
};
```

`Quiz.html` seul ajoute deux tokens sémantiques : `green:'#34D399'`, `red:'#f87171'`. **Aucune autre
page n'a de couleur d'erreur, de succès, d'alerte ou d'information.** [PROUVÉ 19/08]

**Le socle est remarquablement discipliné.** 7 couleurs, un accent unique, une identité assumée
(nuit bleutée + cuivre rosé). C'est la vraie force du corpus.

### 4.2 Palette étendue observée

**Couleurs de type de média** — utilisées en pastille (fond translucide + texte) et en cerclage
d'univers :

| Média | Hex texte | Fond de pastille |
|---|---|---|
| Film | `#E9B1A6` (copper) | `rgba(233,177,166,0.15)` |
| Série | `#C4AEC5` | `rgba(109,91,110,0.25)` |
| Musique | `#F2D6D6` (rose) | `rgba(242,214,214,0.10)` |
| Livre | `#93C5FD` | `rgba(100,149,200,0.15)` |
| Podcast | `#FCD34D` | `rgba(250,200,100,0.12)` |
| Vidéo / Documentaire | `#6EE7B7` | `rgba(100,220,150,0.12)` |
| Livres (univers Accueil) | `#86EFAC` | — |
| Podcasts (univers Accueil) | `#FCA5A5` | — |
| Documentaires (univers Accueil) | `#FCD34D` | — |
| Théâtre (univers Accueil) | `#D8B4FE` | — |

> ⚠️ **Dérive avérée.** Les couleurs de média changent de définition selon l'écran. « Livre » vaut
> `#93C5FD` (bleu) en pastille sur Explorer/Fiche Œuvre… et `#86EFAC` (vert) dans les univers de
> l'Accueil. « Documentaire » vaut `#6EE7B7` (vert) en pastille et `#FCD34D` (jaune) en univers.
> Il existe **4 tables de correspondance différentes** (`typeColors`, `typeBadge`, `TypeBadge`,
> `typeStyle`, `typeMeta`) réparties sur 5 fichiers, avec **des jeux de clés incompatibles** :
> Explorer filtre sur `'Films'`, `'Séries'`, `'Docs'` (pluriel) alors que les données portent
> `'Film'`, `'Série'`, `'Documentaire'` (singulier). Aucun filtrage n'était possible. [PROUVÉ 19/08]
>
> `#FCD34D`, `#6EE7B7` et `#93C5FD` sont par ailleurs des valeurs **Tailwind par défaut**
> (`amber-300`, `emerald-300`, `blue-300`) : elles n'ont pas été choisies pour cette palette, elles
> ont été empruntées. C'est le point où l'identité se dilue. [DÉDUIT]

**Couleurs sémantiques observées** (jamais tokenisées) : `#34D399` vert de succès / « Vu » / présence
en ligne (avec la variante `rgba(16,185,129,…)` sur Collection — **encore un vert différent**),
`#F87171` rouge de danger / échec de quiz / expiration d'épingle < 6 h, `#FCD34D` jaune de quiz.

**Dégradés de couverture** — 12 dégradés à 155° servent de **substituts d'affiches** :
`linear-gradient(155deg, <très sombre> 0%, <intermédiaire> 45-50%, <saturé> 100%)`. Ils sont
répliqués sur 6 fichiers avec des longueurs variables (5, 6, 8, 12 entrées) et **des index qui ne
désignent pas la même chose d'un fichier à l'autre**. [PROUVÉ 19/08]

**Dégradés d'ambiance** — les héros (Fiche Œuvre, Fiche Personne, Profil) partagent une même rampe
nuit→prune→cuivre :
`#050210 → #0E0428 → #1A0A3E → #3D1060 → #C87060` (Fiche Œuvre et Profil, identique au hex près),
`#050210 → #0E0428 → #1A0A3E → #2A0F58` (Fiche Personne). Trois voiles radiaux
(`rgba(233,177,166,0.06-0.08)`, `rgba(100,50,200,0.07-0.10)`) sont superposés en `pointerEvents:'none'`.
C'est le geste visuel le plus abouti du corpus. [PROUVÉ 19/08]

### 4.3 Typographie

| Point | Valeur | Étiquette |
|---|---|---|
| Familles | **Playfair Display** (400/500/600/700 + italiques 400/600) et **Inter** (300/400/500/600) | [PROUVÉ 19/08] |
| Chargement | Google Fonts CDN, `display=swap`, un seul `<link>` identique sur les 9 pages | [PROUVÉ 19/08] |
| Rôle Playfair | titres, titres d'œuvre, **tous les chiffres remarquables** (notes, statistiques, scores), citations d'avis en italique, initiales d'avatar | [PROUVÉ 19/08] |
| Rôle Inter | corps, libellés, métadonnées, boutons, navigation | [PROUVÉ 19/08] |
| 3ᵉ famille | `monospace` (non spécifiée) pour le raccourci `⌘K` | [PROUVÉ 19/08] |
| Graisses réellement employées | **700** (108×), **600** (66×), **500** (27×), **400** (1×) | [PROUVÉ 19/08] |

**Il n'y a pas d'échelle typographique.** 24 tailles distinctes en dur sur le corpus :

```
7  8  9  10 11 12 13 14 15 16 17 18 20 22 26 28 32 34 36 38 40 44 48 52
```

Les 5 tailles les plus fréquentes sont **11 px (84×)**, **13 px (75×)**, **12 px (61×)**, **10 px
(37×)**, **9 px (25×)** — soit **282 occurrences de texte entre 9 et 13 px**, et **6 occurrences à 7-8 px**.
Le produit est écrit **très petit**. Combiné au §6.4, c'est le principal risque de lisibilité.

Aucun `lineHeight` systématique (valeurs relevées : 1, 1.1, 1.15, 1.3, 1.35, 1.5, 1.6, 1.65, 1.7,
1.85). Aucune unité relative (`rem`) : **tout est en pixels absolus**, donc **insensible au réglage de
taille de police du navigateur** — un obstacle d'accessibilité structurel. [PROUVÉ 19/08]

Une seule règle typographique est parfaitement tenue sur les 9 pages : **le titre d'une œuvre est
toujours en Playfair, la métadonnée toujours en Inter.** C'est la signature du produit.

### 4.4 Grille, espacement, gabarit

| Point | Valeur | Étiquette |
|---|---|---|
| Largeur minimale | `min-width: 1440px` sur `<body>` + `overflow-x: hidden` | [PROUVÉ 19/08] |
| **Responsive** | **AUCUN.** Zéro `@media` de largeur, zéro point de rupture, zéro unité fluide | [PROUVÉ 19/08] |
| Rail latéral | 240 px fixe (`position:fixed`), contenu décalé de `marginLeft:240` | [PROUVÉ 19/08] |
| En-tête | 60 px fixe, `left:240`, `backdropFilter:blur(12px)` | [PROUVÉ 19/08] |
| Gouttière de page | `48px` (Accueil, Explorer, Collection, Débats, Quiz) / `52px` (Fiche Œuvre, Fiche Personne, Profil) | [PROUVÉ 19/08] |
| Largeur de contenu | `maxWidth:1100` centré (Accueil uniquement) ; pleine largeur ailleurs | [PROUVÉ 19/08] |
| Colonne latérale droite | `300px` (Collection, Débats) / `320px` (Fiche Œuvre, Quiz) / `340px` (Fiche Personne) | [PROUVÉ 19/08] |
| Ancrage collant | `position:sticky, top:121` (= 60 en-tête + 61) sur 4 écrans | [PROUVÉ 19/08] |

**Espacements** : le pas dominant est **4 px** (gaps 2/4/6/8/10/12/14/16/20/28/32, marges de section
36/44/48/56), mais il est appliqué **de mémoire, pas par système** — d'où les collisions (300 vs 320
vs 340 px pour la même colonne, 48 vs 52 px pour la même gouttière).

**Rayons de bordure** — 13 valeurs distinctes, sans logique de palier :

| Rayon | Occurrences | Usage dominant |
|---|---|---|
| `10` | 49 | boutons, lignes de liste, entrées de navigation |
| `12` | 26 | cartes |
| `9` | 22 | boutons d'action, icônes carrées |
| `2` | 22 | barres de progression |
| `8` | 16 | menus, contrôles |
| `16` | 12 | grands panneaux |
| `4` | 11 | pastilles de type |
| `20` | 10 | pastilles de filtre (forme allongée) |
| `7`, `6`, `14`, `5`, `3` | 9, 8, 7, 6, 3 | dispersion |

**Ombres** : jamais tokenisées. 6 familles relevées — `0 0 24px rgba(233,177,166,0.12)` (lueur cuivre
au survol), `0 8px 24-28px rgba(0,0,0,0.3-0.5)` (élévation), `0 12px 32px rgba(0,0,0,0.4)` (menus),
`0 4px 32-40px rgba(0,0,0,0.2-0.3)` (panneaux), `0 0 28px rgba(233,177,166,0.25)` (avatar de profil),
`0 2px 8-24px rgba(0,0,0,0.4-0.6)` en `textShadow` sur les titres de héros.

**Verre dépoli** : `backdropFilter: blur(6/8/12/14/16px)` — 5 intensités, ~30 occurrences. C'est un
parti-pris central, pas un accident. Il faudra qu'une DA le justifie ou le réduise (P-DA v2 :
« glassmorphism sans raison » figure dans les signaux à bannir — ici il y a une raison possible, la
profondeur nocturne, mais elle n'est écrite nulle part).

### 4.5 Motion

| Point | Constat |
|---|---|
| Animations nommées | **4, sur `Quiz.html` uniquement** : `fadeIn` (opacité + `translateY(8px)`), `scaleIn` (0.95→1), `pulse`, `shimmer` |
| `shimmer` | **déclarée et jamais utilisée** — code mort [PROUVÉ 19/08] |
| Transitions | 21 déclarations distinctes ; durées **0.15 / 0.16 / 0.18 / 0.2 / 0.22 / 0.3 / 0.5 / 0.8 / 1 s** |
| Durée dominante | `all 0.18s` (27×) puis `all 0.2s` (11×) — le geste d'interface est bien calibré |
| Courbe | `ease` ou implicite. **Aucun cubic-bezier personnalisé nulle part.** Signal de motion non travaillé |
| Propriété animée | massivement `all` — coûteux, et non maîtrisé |
| Gestes de survol | `translateY(-2px)` / `-3px` / `-4px` + `scale(1.01)` sur les cartes, bordure cuivre, lueur |
| **`prefers-reduced-motion`** | **ABSENT des 9 fichiers.** 0 occurrence. [PROUVÉ 19/08] |

L'absence totale de `prefers-reduced-motion` est un manquement WCAG 2.2 connu et **déjà consigné dans
la mémoire de la division** (piège relevé sur SoloGrind : les classes utilitaires ne couvrent pas les
`transition` CSS pures). Ici il n'y a même pas d'utilitaire.

### 4.6 Iconographie

- **Système unique et cohérent** : SVG en ligne, `viewBox="0 0 24 24"`, `fill="none"`,
  `stroke="currentColor"`, `strokeWidth` **1.5** en navigation/décor et **1.8–2.5** en action,
  `strokeLinecap="round"`, `strokeLinejoin="round"`. Tailles : 9, 10, 11, 12, 13, 14, 15, 16, 17, 18,
  20, 22, 28, 48 px. [PROUVÉ 19/08]
- **Origine** : les tracés sont ceux de **Feather / Lucide** (maison, loupe, cloche, étoile, chevrons,
  micro, livre, envoyer, cœur, cadenas, partager…), recopiés en dur dans chaque fichier plutôt
  qu'importés. [DÉDUIT — correspondance des tracés, non tracé à une source]
- **Aucune icône propre au produit.** Le masque, le monogramme, l'étoile à 4 branches de l'identité
  (§5) n'ont **aucune déclinaison** dans le jeu d'icônes.
- **Emojis employés comme éléments d'interface** : `🔥` en tête de section « Tendances cette semaine »
  (Débats), `🎉` dans un `<h2>` de fin de quiz, séries de flammes dans `TrendingItem`. C'est un signal
  explicitement banni par le standard de la division. [PROUVÉ 19/08]
- **Zéro `<img>` dans tout le corpus. Zéro attribut `alt`.** Toutes les affiches, couvertures et
  photos sont des dégradés CSS ; tous les avatars sont des initiales sur dégradé. [PROUVÉ 19/08]
  L'imagerie réelle du produit — un produit **culturel**, dont l'objet est l'affiche, la pochette, la
  couverture — **n'a jamais été traitée.**

### 4.7 Ce que la DA a déjà de solide, en une ligne chacun

1. Un socle chromatique restreint et identifiable (nuit bleutée + cuivre rosé), tenu sur 9 écrans.
2. Une règle typographique claire et respectée : Playfair pour l'œuvre et le chiffre, Inter pour le reste.
3. Un gabarit applicatif stable (rail 240 + en-tête 60 + colonne latérale contextuelle).
4. Un langage de survol homogène (élévation légère + bordure cuivre + lueur douce, 0,18 s).
5. Une famille de héros atmosphériques réellement composée (dégradé + voiles radiaux + surimpressions).

### 4.8 Ce qui manque pour atteindre le standard P-DA v2

Grille formalisée · échelle typographique · états `hover`/`focus`/`active`/**`disabled`** (aucun état
`focus` n'existe dans le corpus) · palette sémantique tokenisée · bibliothèque unifiée (31 composants,
12 doublons) · tokens à 3 niveaux · courbes de motion · `prefers-reduced-motion` · traitement de
l'imagerie réelle · do/don't écrits · accessibilité intégrée. **10 des 10 points sont à produire.**

---

## 5. Logo, planche de contexte, et écart avec la charte NSG

### 5.1 `logo\ChatGPT Image 22 juin 2026, 14_50_29.png` — description factuelle

Image carrée (~2,1 Mo). Sur fond **bleu nuit très sombre**, un **médaillon circulaire** cerné de deux
filets fins dorés avec quatre petites étoiles cardinales. À l'intérieur, un **masque de théâtre
stylisé, vu de face**, tracé en **lignes dorées** sur le même fond sombre — le visage est composé de
volutes qui se dédoublent en symboles culturels :

- en haut à gauche, une **bobine de film** déroulée ;
- en haut à droite, un **livre ouvert** ;
- au centre haut, une **étoile à longue pointe** au sommet du front ;
- à gauche, une **clé de sol** et des **notes de musique** ;
- à droite, un **micro de studio** avec ondes ;
- en bas à gauche, un **bouton lecture** dans un cercle ;
- en bas à droite, une **bulle de dialogue** à trois points.

Le masque a deux yeux en amande évidés et un profil de visage humain se détache sur son bord droit.
Semis d'étoiles à quatre branches en fond. Sous le médaillon, le mot-symbole **« PERSONAE »** en
capitales sérif dorées très espacées, puis la baseline **« L'APPLICATION DE CULTURE PAR DÉFAUT »** en
petites capitales, encadrée de deux filets.

**Couleurs dominantes** : or / doré chaud sur bleu nuit quasi noir. **Aucun rose, aucun cuivre rosé.**

### 5.2 `contexte\ChatGPT Image 25 avr. 2026, 17_39_10.png` — description factuelle

**Ce n'est pas une « image de contexte » : c'est une planche de direction artistique complète**
(~2,2 Mo, format paysage), organisée en blocs :

- **Bloc identité** (haut gauche) : monogramme **« P »** sérif avec une **étoile à 4 branches**
  accolée en haut à droite, en **cuivre rosé**, sur fond nuit ; dessous « P E R S O N A E » espacé,
  la baseline **« CULTURE. ÉMOTIONS. INSPIRATION. »**, puis **« Votre univers culturel, à votre
  image. »** en italique sérif.
- **Bloc COULEURS** : cinq pastilles **avec leurs hex écrits** — `#0B132B`, `#1C2541`, `#6D5B6E`,
  `#F2D6D6`, `#E9B1A6`. **Ce sont exactement les 5 premiers tokens du code.** [PROUVÉ 19/08]
- **Bloc TYPOGRAPHIE** : un « Aa » cuivré légendé **« Playfair Display »** + un spécimen d'alphabet.
  ⚠️ Le spécimen affiché est **typographiquement corrompu** (glyphes inventés du type
  `ABCDEFGURDℬ&6009ᶴEWWXYZ`, `abcdefgulijkmnoaoddgeyyyz`) — artefact caractéristique d'une image
  générée. **La planche ne peut pas servir de spécimen typographique.**
- **Bloc ICONOGRAPHIE** : 7 icônes au trait cuivre — clap, masques de théâtre, note de musique, livre,
  image, étoile, cœur.
- **Visuel d'ambiance** : portrait féminin de profil en tons rosés/prune, fondu dans des cercles
  contenant des scènes (théâtre, concert).
- **Widget « Analyse de vos goûts »** : anneau **78 % « Affinité globale »**, avec Cinéma 85 %,
  Musique 72 %, Théâtre 68 %, Séries 55 %, Livres 40 %, et un lien « Voir le rapport complet ».
- **Deux écrans de téléphone** : « Bienvenue, Alexandre / Que voulez-vous découvrir aujourd'hui ? »,
  champ de recherche, « Recommandé pour vous » avec **La La Land · Film - Comédie musicale ★ 8.9**,
  rangée « Vos univers » (Cinéma, Théâtre, Musique, Livres, Expos) ; second écran « Ma Collection »
  (onglets Films/Séries/Théâtre/Musique/Livres, filtres Tout/Vu/À voir/Favoris) listant Inception 9.2,
  The Grand Budapest Hotel 8.6, The Piano 8.4, Whiplash 9.0, Black Swan 8.7, avec un bouton **+**
  flottant.
- **Barre d'onglets mobile** : **Découvrir · Explorer · Ma Collection · Activité · Profil**.
- **Déclinaisons** : cartes de visite et pochettes noires marquées du monogramme.

### 5.3 Constats d'écart

**(a) Il y a DEUX identités visuelles distinctes dans le dossier.**

| | Fichier `logo\` | Planche `contexte\` + code |
|---|---|---|
| Signe | médaillon + masque de théâtre ornementé | monogramme « P » + étoile 4 branches |
| Couleur | **or / doré** | **cuivre rosé `#E9B1A6`** |
| Style | très chargé, illustratif, symétrique | épuré, typographique |
| Baseline | « L'application de culture par défaut » | « Culture. Émotions. Inspiration. » + « Votre univers culturel, à votre image. » |

**Le code implémente la seconde, pas la première.** Le composant `Logo` des 9 maquettes dessine un
« P » en Playfair italique 700 + une étoile à 4 branches, en `C.copper`, avec le mot-symbole
`PERSONAE` en `letterSpacing:6`. Le fichier rangé dans `logo\` **n'est utilisé nulle part**.
[PROUVÉ 19/08] — Arbitrage Kévin requis : ce sont deux directions incompatibles, et **trois baselines
circulent** pour un produit qui n'a pas encore de périmètre.

**(b) La planche est la vraie source de la DA du code.** Les 5 hex sont repris à l'identique, Playfair
est repris, le prénom « Alexandre » est repris, « La La Land ★ 8.9 » est repris, le widget « Analyse
de vos goûts » est repris — **jusqu'à ses proportions, laissées en commentaire dans le `DonutChart`
vide de `Collection.html`** (§3.6). La chaîne planche → code est prouvée. [PROUVÉ 19/08]

**(c) Trois écarts planche ↔ code, à trancher :**

1. **Mobile vs desktop.** La planche est conçue **mobile** (deux téléphones, barre d'onglets 5 items).
   Le code est **exclusivement desktop**, `min-width:1440px`, **sans une seule media query**. Les deux
   ne décrivent pas le même produit.
2. **Le rail latéral remplace la barre d'onglets**, et la nomenclature change : planche = `Découvrir ·
   Explorer · Ma Collection · Activité · Profil` (5) ; code = `Accueil · Explorer · Ma Collection ·
   Débats · Quiz & Défis · Activité` + `Mon Profil` (7). « Découvrir » devient « Accueil » ; « Débats »
   et « Quiz » n'existent pas sur la planche.
3. **Les univers divergent.** Planche : Cinéma, Théâtre, Musique, Livres, **Expos**. Code : Cinéma,
   Séries, Musique, Livres, Podcasts, Documentaires, **Théâtre**. `ex.txt` : Films/Séries, Vidéo,
   Musique, Livres, Documentaires, Podcast, **Personnes**. **Aucune des trois listes ne coïncide.**
   « Théâtre » et « Expos » ne sont nulle part au brief ; « Vidéo » est au brief et absent de la
   planche ; « Personnes » est au brief, absent des deux listes d'univers, et pourtant **il existe un
   écran complet de fiche personne**.

### 5.4 Écart avec la charte NSG — constat factuel

| Élément | Charte NSG (`CLAUDE.md`) | Personae (code + planche) | Écart |
|---|---|---|---|
| Couleur principale | `#0F2A52` navy | `#0B132B` nuit bleutée | **Proche mais distinct.** Personae est plus sombre et plus froid (Δ notable sur le rouge : 0F→0B, et sur le vert : 2A→13) |
| Couleur secondaire | `#2E75B6` bleu | `#E9B1A6` cuivre rosé | **Opposition chromatique franche.** Bleu franc ↔ rose-orangé. Teintes quasi complémentaires |
| Couleur claire | `#DCE9F4` bleu clair | `#F2D6D6` rose pâle | **Divergent** |
| Police | **Arial** | **Playfair Display + Inter** | **Aucun recouvrement.** Personae repose sur une sérif éditoriale, absente de la charte |
| ADN visuel | réseau / constellation, nœuds connectés, dark tech, gradient cyan→bleu | masque / monogramme / médaillon, nuit + cuivre, univers culturel | **Registres différents** — l'un est technique, l'autre est éditorial et sensible |

**Constat :** Personae possède **une identité propre, cohérente et déjà appliquée sur 9 écrans**, qui
**n'est pas** la charte NSG et ne s'en approche que sur le fond sombre. L'ordre de mission indique que
le rattachement du projet à la marque NSG **n'est pas confirmé**. Ce document ne recommande rien sur
ce point : **c'est un arbitrage de Kévin.** Il faut seulement savoir que le coût de l'alignement
serait une refonte de palette et de typographie, c'est-à-dire de l'identité entière.

---

## 6. Lecture critique HUMAN

### 6.1 Forces réelles

1. **La fiche œuvre est une bonne page.** Elle rassemble note communauté / note personnelle,
   synopsis, recommandations croisées, distribution des notes, avis, casting **et** un panneau de
   débat vivant — au même endroit, sans onglet. C'est la meilleure démonstration du produit :
   on comprend Personae en regardant cet écran.
2. **La cohérence visuelle sur 9 écrans est réelle.** Sept tokens tenus, un gabarit stable, un même
   langage de survol. C'est rare sur des maquettes produites indépendamment.
3. **Le vocabulaire du brief est respecté.** « Épingler sur mon profil » avec « (48h) », « Créer un
   débat privé (max 10) », « Inviter (max 10) », les 4 niveaux de relation (`suivi` / `ami` /
   `proche` / `favori`), « Quiz de la semaine · Chaque lundi · 5 questions » — les contraintes de
   `ex.txt` ont été lues et transposées dans l'interface, pas seulement dans une note.
4. **Le chat de débat est réellement fonctionnel** (saisie, `Entrée` pour envoyer, `Maj+Entrée` pour
   la ligne, désactivation du bouton si le message est vide, message propre aligné à droite avec un
   rayon de bulle inversé). C'est le seul endroit du corpus où quelqu'un a pensé à un détail
   d'interaction fine.
5. **Le quiz est jouable de bout en bout** : 5 questions, révélation de la bonne réponse, score,
   écran de fin avec anneau animé, rejouer.
6. **Les héros atmosphériques sont composés, pas décoratifs** : trois voiles radiaux superposés,
   surimpressions directionnelles, affiches inclinées à −6° / +2° / −3°. Quelqu'un a cadré ces images.

### 6.2 Frictions UX étayées par le code

| # | Friction | Preuve dans le code |
|---|---|---|
| F1 | **Rien n'est cliquable.** Le produit se regarde, il ne se parcourt pas. | 2 `<a href>` sur 9 fichiers ; 0 `onClick` sur la navigation et sur les 7 cartes d'œuvre |
| F2 | **La recherche est un décor.** Barre présente en haut des 9 écrans — c'est un `<span>`. Le raccourci `⌘K` est affiché mais aucun écouteur clavier n'existe. | `Header` : `<span>Rechercher un film…</span>` ; 0 `addEventListener` |
| F3 | **Sur Explorer, la recherche existe mais ne cherche pas.** `searchVal` est saisi et stocké ; `allCards` ne dépend que de `showMore`. | `const allCards = showMore ? [...nouveautes, ...extra] : nouveautes;` |
| F4 | **Les filtres d'Explorer ne filtrent rien.** Type, genre, langue, année, note minimale : 5 contrôles, 5 états React, **zéro utilisation** dans le calcul des résultats. Le compteur « 8 résultats » ne bouge jamais. | ibid. + clés incompatibles (`'Films'` pluriel vs `'Film'` singulier) |
| F5 | **Les filtres de Débats réagissent au SURVOL, pas au clic.** Aucun `onClick`, seulement `onMouseEnter`/`onMouseLeave` ; et l'état actif est figé en dur sur le premier élément (`i===0`). | `<button onMouseEnter={()=>setFilterHov(f)} …>` ; `background: i===0 ? C.copper : …` |
| F6 | **Le panneau de débat affiche toujours la conversation du débat n°1.** On ouvre « Dune 2 : fidèle ou trahison ? », le titre change, **les messages restent ceux de « Nolan est-il surcôté ? »**, et l'en-tête affiche « 142 en ligne · 387 messages » — les chiffres du débat n°1 — quel que soit le débat ouvert (le n°3 en compte 203 et 621). | `useState(openDebat.messages)` au lieu de `debat.messages` ; « 142 » et « 387 » écrits en dur |
| F7 | **Le chat ne défile pas.** `bottomRef` est déclaré et attaché, mais aucun `useEffect`/`scrollIntoView` ne l'utilise : les nouveaux messages arrivent hors du champ visible. | `const bottomRef = useRef(null)` jamais consommé |
| F8 | **Les tris sont des menus qui ne trient pas** (Collection, Explorer, Débats). Seul le tri Date/Note de Fiche Personne est appliqué. | `setSort(opt)` sans `.sort()` sur `filtered` |
| F9 | **Le widget phare de Collection est vide.** « Analyse de vos goûts » — le graphique n'existe pas. | `DonutChart` = fonction sans `return` |
| F10 | **Les compteurs mentent à l'écran, dans la même vue.** Collection affiche « Vu · 8 » sur la pastille et **9 cartes** en dessous ; « Favoris · 6 » et **7 cartes**. | `filterCounts` en dur vs `filmData.filter(…)` |
| F11 | **Un clic d'onglet détruit la crédibilité de l'écran.** Onglet « Séries » : l'en-tête dit « 58 séries dans votre collection », le corps dit « Commencez à explorer pour enrichir votre collection ». | `countLabel[activeTab]` vs `activeTab === 'Films' ? … : <étatVide/>` |
| F12 | **Le champ le plus important de la fiche œuvre est un `<span>`.** « Votre message… » dans le panneau de débat n'est pas saisissable. | Fiche Œuvre, panneau latéral |
| F13 | **La note personnelle est en lecture seule.** `const [notePerso] = useState(9.2)` — pas de setter. Le bouton « Modifier » n'a pas de gestionnaire. **Noter une œuvre — la fonction n°1 du brief — n'est possible nulle part.** | Fiche Œuvre |
| F14 | **Aucun retour à la page précédente hors des 2 fiches.** `BackBtn` n'existe que là. Et `window.history.back()` ne fonctionne que si l'on est arrivé par le lien. | — |
| F15 | **Texte très petit, partout.** 282 déclarations de taille entre 9 et 13 px, dont 6 à 7-8 px. | relevé §4.3 |
| F16 | **Le contenu est enfermé à 1440 px.** Sous cette largeur, `overflow-x:hidden` **coupe le contenu** au lieu de le rendre défilable. | `body { min-width:1440px; overflow-x:hidden }` |
| F17 | **Rien ne distingue à l'écran ce qui marche de ce qui ne marche pas.** Sur la barre d'actions de la fiche œuvre, « Vu », « Coup de cœur » et « Épingler » répondent ; « Partager » et « Modifier » sont inertes — **même composant, même style, même curseur**. L'utilisateur apprend l'échec en cliquant. | `ActionBtn` appelé avec et sans `onClick` |
| F18 | **Le même objet métier a deux comportements à une page d'écart.** Une personne liée est un lien cliquable dans `CastPerson` (Fiche Œuvre) et un `<div>` mort dans `RelatedPerson` (Fiche Personne). Idem `DebatCard` (cliquable) vs `PrivateCard` (mort). | comparaison des deux composants |
| F19 | **Un état affiché qui contredit la donnée.** Le bouton « Rejoint » du panneau de débat est un libellé **constant** : il s'affiche pour les 4 débats sur 6 où `joined:false`. | `debats[…].joined` jamais lu |
| F20 | **Le compte à rebours des épingles ne tourne pas.** `Timer` reçoit `hours` en propriété statique : aucun `setInterval`, aucun `useEffect`. « Expire dans 12h » est un texte, pas un décompte. Et le bouton « Épingler » de la fiche œuvre n'est relié à rien : les deux moitiés de la fonction 48 h sont deux décors indépendants. | Profil + Fiche Œuvre |
| F21 | **Un seul menu de genres pour tous les médias.** Explorer propose une liste plate mélangeant `Action`, `Jazz`, `Roman policier`, `Poésie`, `Horreur`, `Biographie`… alors que le brief impose des genres **propres à chaque média**. Choisir « Films » puis « Jazz » est possible. | `const genres = [...]` unique |
| F22 | **La promesse du quiz n'est pas tenable par sa donnée.** L'écran annonce « 5 questions sur **vos œuvres notées** » ; les 5 questions sont des constantes de culture générale (Proust, Miles Davis, Bong Joon-ho), sans aucun lien avec une collection. | `const questions = [...]` en dur |

### 6.3 Regard anti-IA — signaux relevés

> Grille appliquée : mandat visuel étendu de la division (magic numbers non justifiés, easing par
> défaut, symétrie mécanique, palettes empruntées, boilerplate dupliqué, emojis en puces,
> squelettes de phrases répétés, données plausibles mais fausses).

**Signaux forts (traces de génération laissées dans le livrable) :**

1. **Un raisonnement d'auteur laissé dans le code.** `Quiz.html` contient **deux** fonctions de
   calcul d'état : `getAnswerState`, écrite puis **jamais appelée**, et `getState`, précédée du
   commentaire `// Refined state: if chosen == correct → correct, else chosen → wrong, correct →
   revealed`. La première version, sa correction et le commentaire d'auto-correction ont été livrés
   ensemble. C'est la signature la plus nette du corpus. [PROUVÉ 19/08]
2. **Un artefact d'outil de génération** : `Fiche Oeuvre.html` se termine par
   `<template id="__bundler_thumbnail" data-bg-color="#0B132B">` contenant un SVG de vignette
   (un « P » + un « + » en Georgia). Ce n'est pas du code produit. [PROUVÉ 19/08]
3. **Un composant annoncé, commenté et jamais écrit** : `DonutChart` (§3.6).
4. **Une animation déclarée et jamais utilisée** : `@keyframes shimmer` (Quiz).
5. **Un `useEffect` importé et jamais employé** (Collection, Débats).
6. **Magic number non justifié** : `MiniDonut` calcule `dash = pct * circ * 0.87`. Le `0.87` n'est
   commenté nulle part. Conséquence lisible dans le code : les 5 segments totalisent 1,00 mais ne
   couvriront que 87 % de l'anneau — **le donut ne se referme jamais**, sans que rien n'explique
   pourquoi. Même composant : `<text y={cx+8}>` utilise `cx` au lieu de `cy` (sans effet ici car
   `cx === cy === 64`, mais c'est une faute recopiée). [PROUVÉ 19/08]
7. **Style CSS invalide, recopié deux fois** : `'::placeholder':{color:C.mauve}` dans un objet de
   style React (Explorer et Débats). Le pseudo-élément n'est pas exprimable ainsi — **la propriété est
   silencieusement ignorée**, et les placeholders gardent la couleur par défaut du navigateur.
   Le fait qu'elle apparaisse deux fois prouve la duplication sans relecture. [PROUVÉ 19/08]
8. **Une couleur appelée mais jamais définie.** `Fiche Personne.html` écrit
   `background: f.vu ? C.green : 'rgba(255,255,255,0.15)'` (ligne 551) — or son objet de tokens `C`
   **ne contient aucune clé `green`** (seul `Quiz.html` la définit). React ignorant silencieusement
   une valeur de style `undefined`, la pastille « vu » perdra tout simplement son fond : l'échec est
   invisible en relecture et invisible à l'exécution. C'est la preuve la plus nette que les 9 fichiers
   ont été écrits séparément, en recopiant du code d'un fichier à l'autre sans en recopier les
   dépendances. [PROUVÉ 19/08]
9. **Palette partiellement empruntée** : `#FCD34D`, `#6EE7B7`, `#93C5FD`, `#86EFAC`, `#FCA5A5`,
   `#D8B4FE`, `#34D399`, `#F87171` sont des valeurs Tailwind par défaut, déposées telles quelles dans
   une palette par ailleurs sur mesure. [DÉDUIT]
10. **Emojis employés comme composants** : `🔥` en tête de section, `🎉` dans un `<h2>`, `🏆` sur les
    cartes de filmographie, flammes de classement (§4.6).
11. **Aucune courbe d'accélération personnalisée** sur 21 transitions et 4 animations — easing par
    défaut non retouché, exactement le signal listé dans notre grille.
12. **Anglicisme non traduit dans une interface française** : « Streak en cours » (Profil),
    « TREND » (Accueil). Le reste du produit est en français soigné — ces deux mots trahissent une
    reprise de vocabulaire d'outil. [PROUVÉ 19/08]

**Signaux de fabrication dans les données de démonstration** — c'est-à-dire des faits culturels
plausibles et **faux**, ce qui est particulièrement grave pour un produit dont l'objet *est* la
culture :

| Donnée affichée | Problème |
|---|---|
| « **La Honte** — Livre — 1968 — *Ingmar Bergman* » (Accueil) | *La Honte* (1968) est un **film** de Bergman. Rangé en « Livre » avec son réalisateur comme auteur |
| « **Normal People** — Série — 2020 — *Sally Rooney* » (Accueil) | Rooney est la **romancière** ; la série est réalisée par L. Abrahamson. Auteur du livre attribué à la série |
| « **Chantons sous la pluie : L'art du musical** — Livre — *Donald O'Connor · 1995* » (Fiche Œuvre) | O'Connor est un **acteur** du film. Ouvrage et attribution non identifiables |
| « **Shogun — Saison 1** — *Rachel Kondo* » (Explorer) vs « **Shogun** — *Jesse Armstrong* »… | *Succession* est de Jesse Armstrong ; les attributions de séries oscillent entre créateur, acteur et romancier selon la carte |
| Quiz Q5 : « **Quel est le vrai nom de scène de l'auteure de *Normal People* ?** » | Formulation absurde : une romancière n'a pas de « nom de scène », et « vrai nom de scène » est un oxymore. La bonne réponse attendue est simplement son nom |
| Quiz Q4 : *Parasite* — réponses « La cave » / « **Le sous-sol secret** » | Les deux propositions désignent la même chose. Question non départageable |
| Classement Quiz : « moyenne **9.2** » | Le quiz est noté **sur 5**. L'échelle du classement ne correspond à rien |
| Profil : « A complété le quiz *Maîtres du noir américain* avec un score de **18/20** » | Le quiz fait **5 questions** (annoncé sur l'écran Quiz, et `pastResults` est bien en `/5`). Contradiction directe |
| « Émilia Pérez » (Explorer) vs « Emilia Pérez » (Accueil) | Même titre, deux orthographes |
| « Le meilleur album de **2025** », « pertinent en **2025** » (Débats) vs curseur d'année max **2026** (Explorer) | Le produit ne se situe pas dans le même temps selon la page |

**Le squelette de phrase dupliqué** — anti-pattern déjà attrapé quatre fois par la division — **est
présent** : sur Collection, `countLabel` décline sept fois `« {n} {média} dans votre collection »`
sans aucune variation ; les cinq états vides sont rigoureusement identiques à l'onglet près.

**Incohérences de chiffres entre écrans — le constat le plus visible.** Le même utilisateur fictif,
Alexandre, n'a pas la même bibliothèque selon la page qu'il regarde :

| Compteur | Accueil (univers) | Collection | Profil (héros) | Profil (donut) | Badges |
|---|---|---|---|---|---|
| Films | **124** | **127** | **342** | — | **124** |
| Séries | 58 | 58 | — | — | — |
| Albums | 203 | 203 | **89** | — | **203** |
| Livres | 37 | 37 | **45** | — | **37** |
| Podcasts | 22 | 22 | **23** | — | — |
| **Total œuvres** | — | **247** | — | **342** | **342** |

« 342 » désigne **les films** dans le héros du profil et **le total des œuvres** dans le donut de la
même page. La répartition par média existe en **trois versions** : donut du Profil (42/23/16/12/7 %),
commentaire mort du `DonutChart` de Collection (85/72/68/55/40) et planche de DA (85/72/68/55/40 —
mais avec « Théâtre » à la place de « Livres »). Enfin la note personnelle d'Alexandre sur *La La
Land* vaut **9.2** (Fiche Œuvre), **9.0** (encart « Dans votre collection » de Fiche Personne) et
**8.9** (Collection). [PROUVÉ 19/08]

> **Ce que cela dit vraiment.** Ces maquettes sont **9 fichiers indépendants** produits en parallèle,
> jamais confrontés entre eux. C'est acceptable pour une maquette — mais cela signifie que **le corpus
> n'est pas un prototype cohérent**, et qu'on ne peut pas le donner à un développeur comme
> spécification. Le modèle de données doit être écrit avant, pas déduit après.

**À décharge, ce qui n'est PAS générique :** la palette nuit + cuivre rosé n'est pas
l'indigo/violet SaaS par défaut ; la sérif éditoriale est un vrai parti-pris ; les avis rédigés
(« Techniquement époustouflant, émotionnellement frustrant », « Il ne filme pas la musique, il filme
ce que la musique fait à l'âme ») et les sujets de débat (« La nostalgie tue-t-elle la création ? »)
ont un ton, un point de vue et une longueur variable — ils ne sonnent pas comme du remplissage. Le
contenu éditorial est la partie la plus humaine du corpus.

### 6.4 Accessibilité — analyse statique

> ⚠️ **NON VÉRIFIÉ EN CONDITIONS RÉELLES.** Aucune page n'a été affichée, aucun lecteur d'écran,
> aucun test clavier. Ce qui suit est un relevé de code et un calcul de contraste. Formulation
> conforme à la doctrine de division : **constats sur code**, pas verdict de conformité.

**Relevé brut sur les 8 écrans produit :**

| Indicateur | Total corpus |
|---|---|
| Attributs `aria-*` | **2** (`aria-label="Retour"` × 2, sur `BackBtn`) |
| Attributs `role` | **0** |
| `<label>` | **0** |
| `<img>` / `alt` | **0 / 0** |
| `tabIndex` | **0** |
| `prefers-reduced-motion` | **0** |
| `<h1>` | 1 par page **sauf Collection : 0** |
| `<button>` | 37 au total |
| Éléments avec `cursor:'pointer'` **non focalisables** (`<div>`/`<span>`) | **104** |

**(a) 104 zones interactives inaccessibles au clavier.** La navigation entière, les 7 types de carte,
les menus déroulants personnalisés (`CustomSelect`), les tris, les liens « Tout voir » sont des
`<div>` avec `cursor:'pointer'`. Ni tabulables, ni activables par `Entrée`/`Espace`, ni annoncés.
Sur la seule Fiche Œuvre : 18. **Un utilisateur au clavier ne peut atteindre que 8 boutons sur une
page qui en présente plus de trente.** [PROUVÉ 19/08]

**(b) `mauve #6D5B6E` — le texte secondaire du produit — échoue le contraste AA partout.**
[CALCULÉ 19/08, formule WCAG 2.x sur fonds composés]

| Fond réel | Ratio | Seuil AA (4,5:1 texte < 24 px) |
|---|---|---|
| fond de page `#0B132B` | **2,95:1** | ❌ |
| panneau `rgba(28,37,65,0.55)` sur fond → `#141D37` | **2,67:1** | ❌ |
| barre latérale `#1C2541` | **2,43:1** | ❌ — échoue même le seuil 3:1 du grand texte |

Cette couleur porte : les métadonnées d'œuvre (auteur, année), tous les compteurs, les libellés de
navigation **au repos**, les libellés de statistique, les horodatages, les rôles du casting, les
descriptions de débat. **En 10 à 12 px.** C'est le défaut d'accessibilité structurel de la palette —
et c'est exactement le piège déjà consigné dans notre base : *calculer sur le fond réel, pas sur le
fond de page* — sauf qu'ici la couleur échoue **sur les trois fonds à la fois**.

**(c) Autres contrastes calculés :**

| Élément | Fond composé | Ratio | Verdict |
|---|---|---|---|
| Placeholder de recherche `rgba(240,230,230,0.30)` | `#19213D` | **2,41:1** | ❌ |
| Raccourci `⌘K` `rgba(240,230,230,0.18)` | `#19213D` | **1,66:1** | ❌ quasi invisible |
| « Votre message… » `rgba(240,230,230,0.25)` | `#0E162F` | **2,04:1** | ❌ |
| `glassBorder rgba(233,177,166,0.12)` — bordure de **champs et boutons** | `#0B132B` | **1,24:1** | ❌ WCAG 1.4.11 (3:1 requis sur bordure fonctionnelle) |
| Badge verrouillé (`opacity:0.35`) | `#0B132B` | **≈1,36:1** | ❌ illisible |
| Texte courant `#F0E6E6` | fond / panneau | **15,03:1 / 13,62:1** | ✅ AAA |
| Accent `copper #E9B1A6` | fond / panneau | **9,90:1 / 8,97:1** | ✅ AAA |
| `night` sur bouton plein `copper` | — | **9,90:1** | ✅ AAA |
| Couleurs de média (`#C4AEC5`…`#D8B4FE`) | fond | **8,94 → 13,09:1** | ✅ AA/AAA |
| `#F87171` (danger) | fond | **6,65:1** | ✅ AA |

> **La palette n'est pas le problème — une seule couleur l'est.** Tout le reste passe largement, y
> compris en AAA. Corriger `mauve` (et les opacités très basses) réglerait l'essentiel du contraste.

**(d) Autres manquements relevés dans le code :**

- **Aucun état de focus visible** — aucune règle `:focus` / `:focus-visible` dans les 9 fichiers ;
  plusieurs champs portent explicitement `outline:'none'` (recherche Explorer, `textarea` du chat).
  Le seul indicateur de focus par défaut du navigateur est donc **désactivé sur les 5 vrais champs de
  saisie du corpus**. [PROUVÉ 19/08]
- **Aucun `<label>`, aucun `autocomplete`.** Les 4 curseurs d'Explorer ont un libellé visuel dans un
  `<span>` voisin, non associé programmatiquement. Le `textarea` du chat n'a qu'un `placeholder`.
- **`Collection.html` n'a pas de `<h1>`** : sa hiérarchie de titres démarre à `<h3>`.
- **Toutes les valeurs en `px`** : le texte ne réagit pas au réglage de taille de police du
  navigateur (échec 1.4.4 « Redimensionnement du texte »).
- **`min-width:1440px` + `overflow-x:hidden`** : le contenu est **coupé** sous 1440 px au lieu d'être
  défilable (échec 1.4.10 « Redistribution » — 320 px requis).
- **`prefers-reduced-motion` absent** alors que le corpus anime : élévations au survol, anneau de
  score, barres de progression, `fadeIn`/`scaleIn`/`pulse`.
- **Information portée par la couleur seule** en plusieurs endroits : pastille de présence en ligne
  (point vert, sans texte), point de couleur « vu / non vu » dans l'encart collection de Fiche
  Personne, « à chaud » sur les débats.
- **Identifiants SVG dupliqués** : `id="half"` déclaré 5 fois dans le même document (Fiche Œuvre).

**Section obligatoire — NON VÉRIFIABLE SANS RENDU :** ordre réel de tabulation, comportement effectif
des lecteurs d'écran, lisibilité perçue du texte 9-11 px, rendu des `backdropFilter` empilés, respect
réel des polices distantes en cas d'échec CDC, comportement du `@media print`, contraste réel des
textes posés sur les **dégradés de héros** (fond non uniforme — non calculable statiquement),
et l'existence même d'un affichage (les 3 CDN doivent répondre).

---

## 7. Ce que les maquettes NE montrent PAS

Confrontation `ex.txt` (brief réel) ↔ 9 maquettes. **C'est la section la plus utile pour le périmètre V1.**

### 7.1 Au brief, avec zéro surface dans les maquettes

| # | Fonction du brief | Statut dans les maquettes |
|---|---|---|
| 1 | **Inscription / connexion** | ❌ aucun écran. L'utilisateur « Alexandre » est déjà là, partout |
| 2 | **Onboarding** (déclaration de goûts initiale) | ❌ aucun écran — or c'est ce qui alimente les recommandations |
| 3 | **Paramètres de compte** | ❌ « Modifier le profil » ne mène nulle part |
| 4 | **Messagerie privée** — « partager à d'autres **par message** » | ❌ **rien.** 3 boutons « Partager » sans destination. Pas de boîte de réception, pas de fil, pas de destinataire |
| 5 | **Création d'un débat** (public ou privé) | ❌ 3 boutons, 0 écran. Le brief impose « groupe créé au préalable, max 10, sur invitation » — le formulaire n'existe pas |
| 6 | **Invitation d'amis à un groupe** | ❌ bouton « Inviter (max 10) » sans écran de sélection |
| 7 | **Ajout d'un ami / demande / acceptation** | ❌ le Profil **affiche** des amis avec 4 niveaux de relation ; aucun écran ne permet d'en ajouter un, d'accepter ou de refuser |
| 8 | **Notifications** | ❌ cloche avec pastille non cliquable sur les 9 pages. Or le brief en fait le cœur du statut « ami proche » (« notification sur action réalisée de sa part ») |
| 9 | **Écran « Activité »** | ❌ **présent dans la navigation des 9 pages, aucun fichier** |
| 10 | **Écrire un avis** | ❌ les avis sont lus, jamais écrits. Bouton sans écran |
| 11 | **Noter une œuvre** | ❌ **la fonction n°1 du brief.** `notePerso` est figée sans setter, « Modifier » est inerte |
| 12 | **Ajouter une œuvre à sa collection** | ❌ bouton « Ajouter une œuvre » inerte. Rien ne dit comment une œuvre entre dans le catalogue |
| 13 | **Recherche fonctionnelle** | ❌ décorative sur 8 écrans, saisissable mais sans effet sur Explorer |
| 14 | **Recommandation de comptes par affinité de goûts** | ❌ absente. Le brief la demande explicitement (« match entre goûts, sans obligation ») |
| 15 | **Suppression de compte / droit à l'effacement (RGPD art. 17)** | ❌ **rien.** Aucun écran, aucun réglage. Or le produit stocke avis, débats, relations sociales, historique — que des données personnelles |
| 16 | **Consentement, confidentialité, réglages de visibilité** | ❌ rien — alors que le Profil affiche une section explicitement nommée « **Statistiques publiques** », sans aucun moyen de la rendre privée |
| 17 | **Modération / signalement** | ❌ **rien.** Un produit à débats publics ouverts, sans bouton signaler, sans blocage, sans règles affichées, sans modérateur |
| 18 | **Blocage d'un utilisateur** | ❌ rien |
| 19 | **Traduction / multilingue** | ❌ rien (le brief a une section « Traduction » vide). Un filtre « Langue » existe sur Explorer, sans effet |
| 19b | **Genres propres à chaque média** — le brief l'exige explicitement, média par média | ❌ Explorer n'a **qu'une seule liste plate** mélangeant `Action`, `Jazz`, `Roman policier`, `Poésie`, `Horreur`… pour tous les médias confondus |
| 19c | **Profil public d'un autre utilisateur** | ❌ **écran inexistant**, alors que 30+ noms d'utilisateurs sont affichés dans le corpus (voir §2.4) |
| 20 | **Sous-catégories** (« albums live, extraits de concert… ») | ❌ non traitées |
| 21 | **Jeux vidéo** (« à ajouter ? ») | ❌ absents — cohérent, c'était une question ouverte |
| 22 | **API de recommandation et ses règles strictes** | ❌ hors interface par nature, mais **rien n'indique à l'utilisateur ce qui est recommandé automatiquement** vs choisi par un humain |
| 23 | **Historique de création** des fiches personnes | ⚠️ partiellement : filmographie oui, « historique de création » au sens du brief non |
| 24 | **Détail des univers non-film** | ⚠️ 6 des 7 onglets de Collection sont vides ; aucune fiche œuvre pour un livre, un album, un podcast, un documentaire. **On ne sait pas à quoi ressemble Personae pour la musique ou la lecture** |
| 25 | **Fiche « Personne » non-cinéma** | ⚠️ la seule fiche personne est un réalisateur, avec une section « Filmographie » codée en dur. Le brief prévoit acteurs, influenceurs, auteurs, musiciens |

### 7.2 Dans les maquettes, mais absent du brief

Ces éléments sont apparus au fil du dessin. Ils **doivent être arbitrés** : ils élargissent le
périmètre sans avoir été demandés.

| Élément | Où | Portée |
|---|---|---|
| **Système de niveaux** (« Cinéphile · Niv. 8 », pastille de niveau sur l'avatar) | 9 pages | mécanique de progression complète à concevoir |
| **8 badges** (« Cinéphile 100+ », « Quiz Master », « Top Critique », « Activiste »…) | Profil, Quiz | le brief mentionne un « système de badge » **en titre vide** — ici il est déjà dessiné |
| **Sélection éditoriale curatée** — « Édition curatée par **l'équipe Personae** » | Explorer | ⚠️ suppose une **rédaction humaine permanente**. Promesse lourde pour un produit d'une personne |
| **Analyse de goûts / affinité** (donut, « Votre rapport complet », « 78 % d'affinité globale ») | Collection, Profil, planche DA | fonctionnalité entière, jamais mentionnée au brief, **et jamais implémentée** (§3.6) |
| **« Score culturel — 94 — Percentile 94e »** | Profil, bloc « Rythme culturel » | ⚠️ **classement de l'utilisateur contre toute la base.** Suppose une population, une méthode de calcul et une justification. Un score qui juge le goût de quelqu'un n'est pas une décision d'interface, c'est une décision de produit |
| **« Rythme culturel »** : 12 œuvres ce mois-ci · 30 jours actifs (« Streak en cours ») · note moyenne 8.7 · histogramme d'activité 7 jours | Profil | mécanique d'assiduité (série de jours) empruntée aux applications d'habitudes, sans rapport avec le brief |
| **« En ligne il y a 2h »** affiché sur son propre profil | Profil | statut de présence exposé publiquement, sans réglage |
| **Classement (leaderboard) hebdomadaire + séries** | Quiz | compétition sociale, non demandée |
| **Votes / « Utile » sur les avis** — « 47 votes reçus » | Fiche Œuvre, Débats | système de réputation implicite |
| **Statistiques de notoriété d'une personne** (« 2 841 dans des collections », « 156 personnes suivent ») | Fiche Personne | belle idée, hors brief |
| **Tendances / « à chaud » / « TREND »** | Accueil, Explorer, Débats | classement algorithmique de popularité |
| **Thèmes transverses** (« Dystopie », « Jazz & Soul », « Épopées spatiales ») | Explorer | taxonomie éditoriale supplémentaire |
| **Univers « Théâtre »** (9 spectacles) et **« Expos »** (planche) | Accueil, planche | médias non prévus au brief |
| **Statut de relation à 4 niveaux** avec « favori » | Profil | le brief en prévoit 3 (suivi / ami / proche) ; « favori » est un 4ᵉ non défini |
| **Présence en ligne** (pastille verte) | Profil, Débats | temps réel — implication technique majeure |
| **« 12 450 avis communauté », « 142 en ligne »** | Fiche Œuvre, Débats | ⚠️ **preuve sociale d'un produit sans utilisateur.** Aucun de ces chiffres ne doit survivre hors maquette |

### 7.3 Les 5 questions que ce corpus pose au cadrage

1. **Le catalogue vient d'où ?** Aucune maquette ne montre l'entrée d'une œuvre dans le système
   (import d'API ? saisie communautaire ? les deux ?). C'est la question qui détermine tout : le
   modèle de données, la modération, le coût, la faisabilité d'une V1 locale.
2. **Desktop ou mobile ?** Le code dit desktop 1440 px sans repli ; la planche de DA dit mobile.
   Trancher avant qu'une seule ligne ne soit écrite.
3. **Combien d'univers en V1 ?** Sept onglets dessinés, un seul rempli. Un produit crédible sur les
   films seuls vaut mieux que sept onglets vides — c'est exactement le constat F11.
4. **Le social est-il dans la V1 ?** Débats, amis, groupes privés, notifications, présence en ligne,
   modération : c'est un produit entier à lui seul, et c'est **la moitié des trous** de la §7.1.
5. **Qui modère ?** Un espace de débat public sans modération n'est pas livrable, même en local, dès
   qu'il y a un deuxième utilisateur.

---

## 8. Synthèse

**Ce que la matière prouve.** Il existe une **identité visuelle Personae réelle, propre, appliquée
avec constance sur 9 écrans** — nuit bleutée `#0B132B`, cuivre rosé `#E9B1A6`, Playfair pour l'œuvre
et le chiffre, Inter pour le reste, rail 240 + en-tête 60. Elle descend d'une planche de DA existante
dont les hex sont repris au caractère près. Elle n'est **pas** la charte NSG, et c'est un arbitrage
ouvert.

**Ce que la matière n'est pas.** Ce ne sont pas des maquettes cliquables : **2 liens sur 9 fichiers**,
la navigation ne fonctionne pas, la recherche est un `<span>`, les filtres ne filtrent pas, noter une
œuvre est impossible. Ce n'est pas non plus un prototype cohérent : les 9 fichiers ont été produits
séparément et **se contredisent sur les chiffres, les catégories, la palette de médias et la note du
même film**. Ce sont **9 illustrations d'intention, de très bon niveau graphique** — et il faut les
traiter comme telles.

**Ce qu'il faut en retenir pour la suite.** Le corpus donne une DA à formaliser (le socle est bon, il
manque les 10 points du standard), une bibliothèque à unifier (31 composants dont 12 doublons), un
défaut d'accessibilité chiffré et corrigeable (une couleur à 2,4–3,0:1, 104 zones non focalisables),
et surtout **une liste de plus de 25 fonctions du brief sans aucune surface dessinée** — dont
l'inscription, la messagerie, la création de débat, la notation d'une œuvre, l'ajout d'un ami, les
notifications, le profil d'un autre utilisateur, la modération et l'effacement RGPD.

**Le trou le plus coûteux n'est pas un lien manquant, c'est un écran manquant.** Personae affiche des
dizaines d'utilisateurs tiers — amis, auteurs d'avis, participants aux débats, classement du quiz —
et **aucune maquette ne montre ce qu'on voit quand on clique sur l'un d'eux.** Pour un produit dont la
moitié du brief est sociale, c'est la pièce à cadrer en premier.

---

*Document produit en analyse statique de code, sans exécution, sans rendu navigateur, sans
modification d'aucune matière source. Aucune date n'est promise, aucun statut « existant » n'est
attribué à ce qui n'existe pas. — Division Humanisateur, 19/08/2026.*
