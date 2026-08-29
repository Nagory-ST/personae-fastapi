# Direction Artistique — Personae

> **Lot L2 · 30/08/2026 · Porte de vérification V-2 (bloquante — P-DA).**
> Standard **P-DA v2, les 10 points.** ⛔ **Aucune ligne de front ne s'écrit avant la validation de Kévin.**
>
> **Cette DA n'est pas inventée : elle est EXTRAITE du code réel des 10 maquettes.** Chaque valeur ci-dessous
> porte son origine — relevée dans le code, ou introduite pour combler un manque, et alors dit comme tel.
> Les maquettes contiennent déjà un objet `C` de 8 tokens, identique dans les 9 écrans : le socle existe,
> il s'agit de le systématiser, pas de le remplacer.
>
> **Deux corrections sont obligatoires** et sont le vrai apport de ce lot : le token `mauve` échoue au
> contraste AA (§3.4), et l'échelle typographique compte 15 tailles dont du 7 px (§4.2).

---

## 1. Identité — ce que Personae doit donner à voir

**Personae est une bibliothèque personnelle, pas un flux.** On y revient pour retrouver ce qu'on a aimé
et pour tirer un fil d'une œuvre à une autre. La DA sert cette idée par trois partis pris, tous déjà
présents dans les maquettes :

| Parti pris | Comment il se traduit | Pourquoi |
|---|---|---|
| **Nuit, pas noir** | Fond `#0B132B` — un bleu nuit profond, jamais `#000` | Le noir pur écrase les visuels et durcit le texte clair. Le bleu nuit laisse respirer les jaquettes |
| **Cuivre, pas or** | Accent `#E9B1A6` — un rosé cuivré, chaud et bas en saturation | L'or dit « premium clinquant ». Le cuivre dit « objet qu'on a chez soi ». C'est une bibliothèque, pas une vitrine |
| **Éditorial, pas applicatif** | Playfair Display sur les titres (179 occurrences), Inter sur le reste (64) | Une sérif de caractère sur les titres d'œuvres pose le registre culturel. Tout en Inter donnerait un tableau de bord |

**Ce que la DA refuse** : le dégradé violet-rose saturé du SaaS générique · les ombres portées partout ·
les coins arrondis systématiques à 16 px · les icônes pleines multicolores · l'animation qui rebondit.
Ce sont les signaux de « template IA » que `hum-anti-ia` rejette, et les maquettes y échappent déjà.

### 1.1 Le logo — point de substitution unique (contrainte D-10)

L'identité visuelle **se décide avec le commanditaire** (décision de Kévin, 30/08). En attendant :

- Le composant `Logo` **existe déjà** dans les maquettes : il reste **le seul endroit** où l'identité est dessinée.
- **Règle dure** : aucun écran n'importe une image de logo ni ne redessine la marque. Tout passe par `<Logo/>`.
- Changer d'identité doit coûter **un fichier**, jamais une reprise des 9 écrans.
- Les deux pistes au dossier — **monogramme « P » cuivre** (celui qu'implémentent les maquettes) et
  **masque de théâtre doré** (`logo/`, utilisé par aucun écran) — restent ouvertes jusqu'à cette décision.

---

## 2. Tokens — trois niveaux

Les maquettes définissent les couleurs **dans chaque fichier**, en objets JS recopiés. Une correction de
couleur y coûte 9 modifications, et rien ne garantit qu'on ne les oublie pas. On passe donc à trois niveaux :
**global** (la valeur brute) → **sémantique** (son rôle) → **composant** (son usage local).

> Un composant ne lit **jamais** un token global. Il lit un token sémantique. C'est ce qui permettra de
> retoucher la palette sans relire l'application.

### 2.1 Niveau 1 — global (valeurs brutes, aucune signification d'usage)

```css
:root {
  /* Relevés tels quels dans l'objet C des 9 maquettes */
  --p-night:        #0B132B;   /* fond de l'application */
  --p-dark:         #1C2541;   /* surfaces surélevées */
  --p-rose:         #F2D6D6;
  --p-copper:       #E9B1A6;   /* l'accent — 253 occurrences dans le code */
  --p-text:         #F0E6E6;

  /* CORRIGÉ (§3.4) : le #6D5B6E d'origine échoue au contraste AA */
  --p-mauve:        #9C889D;   /* même teinte 297°, même saturation, luminosité 39% -> 57% */
  --p-mauve-decor:  #6D5B6E;   /* la valeur d'origine, RÉSERVÉE au non-textuel */

  /* Relevés dans Quiz.html, seul écran à les définir */
  --p-green:        #34D399;
  --p-red:          #F87171;
  /* Introduit : il manquait une couleur d'avertissement (aucune dans le code) */
  --p-amber:        #FCD34D;   /* déjà présent en valeur brute, jamais nommé */

  /* Voiles — relevés tels quels */
  --p-glass:        rgba(255, 255, 255, 0.05);
  --p-glass-border: rgba(233, 177, 166, 0.12);
}
```

### 2.2 Niveau 2 — sémantique (le rôle, ce que lisent les composants)

```css
:root {
  /* Fonds */
  --color-bg:              var(--p-night);
  --color-surface:         var(--p-dark);
  --color-surface-glass:   var(--p-glass);
  --color-border:          var(--p-glass-border);

  /* Texte */
  --color-text:            var(--p-text);      /* 15.03:1 — AAA */
  --color-text-secondary:  var(--p-mauve);     /*  5.62:1 — AA  (corrigé) */
  --color-text-accent:     var(--p-copper);    /*  9.90:1 — AAA */
  --color-text-soft:       var(--p-rose);      /* 13.45:1 — AAA */

  /* Interaction */
  --color-accent:          var(--p-copper);
  --color-accent-hover:    var(--p-rose);      /* le hover ÉCLAIRCIT (relevé dans le code) */
  --color-focus-ring:      var(--p-copper);

  /* États sémantiques */
  --color-success:         var(--p-green);
  --color-danger:          var(--p-red);
  --color-warning:         var(--p-amber);

  /* Décoratif — JAMAIS de texte dessus ni avec */
  --color-decor-muted:     var(--p-mauve-decor);
}
```

### 2.3 Niveau 3 — composant (dérivé du sémantique, jamais du global)

```css
:root {
  --card-bg:            var(--color-surface-glass);
  --card-border:        var(--color-border);
  --card-radius:        10px;
  --card-padding:       16px 20px;      /* relevé : 11 occurrences */

  --btn-padding:        10px 14px;      /* relevé : 26 occurrences, le plus fréquent */
  --btn-radius:         8px;
  --btn-bg-primary:     var(--color-accent);
  --btn-fg-primary:     var(--p-night);  /* texte sombre SUR le cuivre : 9.90:1 */

  --tag-padding:        3px 8px;        /* relevé : 9 occurrences */
  --tag-radius:         6px;

  --sidebar-width:      240px;          /* relevé : 10 occurrences */
  --content-max-width:  1100px;         /* relevé : 2 occurrences */
  --rating-color:       var(--color-accent);
}
```

---

## 3. Palette, états, et les corrections d'accessibilité

### 3.1 Contrastes mesurés — sur les fonds réels, pas en théorie

Calculés selon WCAG 2.1 sur les deux fonds réellement utilisés. **Aucune estimation** :

| Couleur | sur `night` #0B132B | sur `dark` #1C2541 | Verdict |
|---|---|---|---|
| `text` #F0E6E6 | **15.03** | **12.35** | AAA partout |
| `rose` #F2D6D6 | **13.45** | **11.05** | AAA partout |
| `copper` #E9B1A6 | **9.90** | **8.13** | AAA partout |
| `green` #34D399 | **9.56** | **7.86** | AAA partout |
| `red` #F87171 | **6.65** | **5.46** | AA (AAA non atteint) |
| ~~`mauve` #6D5B6E~~ | **2.95** ❌ | **2.43** ❌ | **ÉCHEC — sous le seuil de 3.0, même pour du texte large** |
| **`mauve` corrigé #9C889D** | **5.62** ✅ | **4.62** ✅ | **AA sur les deux fonds** |

### 3.2 États d'interaction — complets, comme l'exige P-DA v2

Les maquettes gèrent le `hover` (via un état React `hov`), **jamais le focus clavier**. C'est le trou
d'accessibilité le plus courant, et il condamne la navigation au clavier.

| État | Règle | Origine |
|---|---|---|
| `default` | Token sémantique nominal | Relevé |
| `hover` | Le texte **éclaircit** vers `--color-accent-hover` ; le fond passe au voile `--color-surface-glass` | Relevé (`hov==='profile'?C.rose:C.mauve`) |
| `focus-visible` | **Anneau `2px solid var(--color-focus-ring)` + `outline-offset: 2px`** | **INTRODUIT — absent des maquettes** |
| `active` | Assombrissement de 8 %, aucun déplacement de la mise en page | **INTRODUIT** |
| `disabled` | `opacity: 0.45`, `cursor: not-allowed`, **jamais** un gris qui casserait le contraste | **INTRODUIT** |
| `selected` | Bordure gauche 2 px en `--color-accent` + fond voilé | Relevé (barre latérale) |

> **Règle non négociable** : `outline: none` sans anneau de remplacement est **interdit**. Un clavier doit
> toujours voir où il est.

### 3.3 Le voile (« glass ») — l'effet signature, et sa limite

`rgba(255,255,255,0.05)` sur bordure `rgba(233,177,166,0.12)`. C'est ce qui donne sa profondeur à
l'interface. **Limite dure** : un voile ne se pose **jamais sur un autre voile** — deux couches
empilées produisent un gris sale et font tomber le contraste du texte qu'elles portent.

### 3.4 La correction `mauve` — pourquoi elle est bloquante

`mauve` sert **au texte**, et au plus petit : relevé sur des `fontSize` de **9, 10, 11 et 12 px**
(≈ 90 occurrences). Un contraste de **2.43:1** à 10 px est illisible pour une partie réelle des gens —
et c'est le texte qui porte les métadonnées : années, genres, noms de rôles, compteurs.

**Correction retenue** : `#9C889D`. Teinte (297°) et saturation (9 %) **inchangées** — seule la
luminosité monte de 39 % à 57 %. L'intention chromatique de Kévin est préservée ; seule la lisibilité change.

**La valeur d'origine n'est pas supprimée** : elle devient `--color-decor-muted`, réservée aux
séparateurs, traits d'icônes décoratifs et fonds — **jamais du texte, jamais une icône porteuse de sens**.

---

## 4. Typographie

### 4.1 Les deux familles (relevées)

| Rôle | Famille | Usage |
|---|---|---|
| Titres, noms d'œuvres et de personnes, notes | **Playfair Display** (400 / 600 / 700) | Le registre éditorial. 179 occurrences |
| Interface, texte courant, métadonnées | **Inter** (400 / 500 / 600) | Lisibilité en petit corps. 64 occurrences |

**Contrainte de lot L9** : ces deux polices sont chargées depuis Google Fonts dans les maquettes. Elles
devront être **servies en local** — c'est la dernière dépendance réseau du front, et la démo est hors ligne.

### 4.2 L'échelle — 15 tailles ramenées à 7

Le code utilise **7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 20, 22, 32 et 38 px**. Quinze tailles ne
forment pas une hiérarchie : elles forment un empilement d'ajustements ponctuels. Et **7 px et 8 px sont
sous tout seuil de lisibilité acceptable**.

| Token | Taille | Graisse | Famille | Usage |
|---|---|---|---|---|
| `--text-display` | 38 px | 700 | Playfair | Titre d'une fiche Œuvre |
| `--text-title` | 22 px | 700 | Playfair | Titre de section, nom de personne |
| `--text-heading` | 18 px | 600 | Playfair | Sous-titre, titre de carte |
| `--text-body` | 14 px | 400 | Inter | Texte courant, avis |
| `--text-ui` | 13 px | 500 | Inter | Libellés, boutons, navigation |
| `--text-meta` | 12 px | 400 | Inter | Métadonnées — **plancher pour un texte porteur de sens** |
| `--text-micro` | 11 px | 600 | Inter | Étiquettes courtes, en majuscules, `letter-spacing: 0.04em` |

**Plancher absolu : 11 px.** Les valeurs 7, 8, 9 et 10 px sont **supprimées**. Le 10 px du code
correspondait à des métadonnées : elles montent à 12 px (`--text-meta`).

**Interlignage** : 1.5 pour le texte courant (exigence WCAG), 1.2 pour les titres.
**Interlettrage** : `-0.3px` sur les grands titres uniquement (relevé), `0` ailleurs.

---

## 5. Grille et espacement

### 5.1 Gabarit (relevé)

```
┌────────────┬──────────────────────────────────────────┐
│  Sidebar   │  Contenu — largeur max 1100 px, centré   │
│   240 px   │                                          │
│   fixe     │  Gouttières latérales : 32 px            │
└────────────┴──────────────────────────────────────────┘
```

**Largeur minimale de la fenêtre : 1440 px.** Les maquettes portent `min-width: 1440px` sur les 10
fichiers : Personae est **desktop uniquement** pour la démo. C'est **assumé par écrit**, pas subi — le
responsive est un chantier de production, et le bâcler produirait une démo cassée sur trois formats
plutôt qu'une démo juste sur un.

### 5.2 Échelle d'espacement — base 4 px

Le code emploie des valeurs libres (`10px 14px`, `9px 16px`, `28px 24px 24px`, `2px 7px`…). On les
ramène à une échelle de 4, en conservant les valeurs dominantes relevées :

| Token | Valeur | Usage |
|---|---|---|
| `--space-1` | 4 px | Écart intra-composant |
| `--space-2` | 8 px | Icône ↔ libellé |
| `--space-3` | 12 px | Espacement interne serré |
| `--space-4` | 16 px | Padding de carte (vertical) |
| `--space-5` | 20 px | Padding de carte (horizontal) — relevé `16px 20px` |
| `--space-6` | 24 px | Écart entre cartes |
| `--space-8` | 32 px | Gouttières, écart entre sections — relevé `0 32px` |
| `--space-12` | 48 px | Séparation de blocs majeurs |

Le padding de bouton `10px 14px` (26 occurrences) devient `--space-3` vertical (12 px) / `--space-4`
horizontal (16 px) : l'écart visuel est imperceptible, la régularité est acquise.

### 5.3 Rayons

Le code n'emploie presque que `50%` (69 occurrences — les avatars), et trois rayons ponctuels.
Échelle retenue : `--radius-sm: 6px` (étiquettes) · `--radius-md: 8px` (boutons, champs) ·
`--radius-lg: 10px` (cartes) · `--radius-full: 50%` (avatars, pastilles).
**Jamais au-delà de 12 px** : c'est le signal visuel du template générique.

---

## 6. Bibliothèque de composants

Les maquettes déclarent **51 composants**. Beaucoup sont le même objet sous des noms différents.

### 6.1 La fusion qui compte : 9 cartes → 1 composant paramétré

`CollectionCard` · `DebatCard` · `FilmoCard` · `NouveauteCard` · `PinnedCard` · `PrivateCard` ·
`RecoCard` · `ThemeCard` · `TrendCard` — neuf implémentations de la même chose : une jaquette, un titre,
des métadonnées, parfois une note.

> **Un seul composant `WorkCard`**, avec une variante (`default | compact | highlight`) et des emplacements
> optionnels. Neuf composants, c'est neuf endroits où corriger une couleur, et neuf occasions de diverger —
> c'est exactement ce qui a produit les chiffres incohérents (124 / 127 / 342) entre écrans.

### 6.2 Inventaire retenu

| Famille | Composants | Note |
|---|---|---|
| **Structure** | `AppShell`, `Sidebar`, `Header`, `Section`, `SectionHeader` | Relevés |
| **Contenu** | **`WorkCard`** (fusion des 9), `PersonCard` (fusion `CastPerson`+`RelatedPerson`+`PersonLink`), `Carousel` | Fusion |
| **Notation** | `Rating` (fusion `ScoreStars`+`StarRating`+`Stars`+`Star`), `RatingInput`, `RatingDistribution` | Fusion |
| **Données** | `DonutChart`, `MiniDonut`, `StatCard`, `TimelineItem` | Relevés |
| **Social** | `ReviewCard`, `AvatarStack`, `FriendItem`, `Avatar` | Relevés |
| **Contrôles** | `Button` (fusion `ActionBtn`+`BackBtn`), `Select`, `RangeSlider`, `Tag`, `TypeBadge` | Fusion |
| **États** | **`EmptyState`, `LoadingState`, `ErrorState`, `OutOfScopeState`** | **INTRODUITS — absents des maquettes** |
| **Identité** | `Logo` | Point de substitution unique (§1.1) |

### 6.3 Les quatre états introduits — pourquoi ils sont indispensables

Les maquettes ne montrent **que le cas nominal, toujours rempli**. Or la démo se déroule devant quelqu'un
qui cliquera à côté du scénario.

- **`EmptyState`** — une collection vide dit quoi faire, elle n'affiche pas un cadre vide sous un compteur
  qui annonce « 58 séries ». C'est le défaut relevé dans les maquettes.
- **`LoadingState`** — squelette aux dimensions du contenu attendu, pas un spinner centré qui fait sauter la page.
- **`ErrorState`** — message en français, sans code technique, avec une action de sortie.
- **`OutOfScopeState`** — **propre à cette démo** : un écran hors périmètre (Débats, Quiz) affiche
  « Prévu — hors périmètre de cette démonstration », jamais une 404 brute. Le commanditaire doit lire un
  choix assumé, pas un bug.

---

## 7. Motion

Les durées relevées s'étalent sur `0.16s`, `0.18s`, `0.2s`, `0.22s` — quatre valeurs pour un même effet.

| Token | Durée | Courbe | Usage |
|---|---|---|---|
| `--motion-fast` | 120 ms | `ease-out` | Retour immédiat : survol, focus |
| `--motion-base` | **180 ms** | `ease-out` | Transitions courantes (la valeur dominante du code, 33 occurrences) |
| `--motion-slow` | 280 ms | `cubic-bezier(0.4, 0, 0.2, 1)` | Apparition de panneau |

**Règles** : on anime `opacity` et `transform`, **jamais** une propriété qui recalcule la mise en page.
Aucun rebond, aucun ressort. Aucune animation en boucle hors chargement.

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

> **Absent des maquettes, obligatoire ici** : `prefers-reduced-motion` n'est pas une option de confort,
> c'est une exigence pour les personnes sujettes au malaise vestibulaire.

---

## 8. Iconographie

Set **maison**, déjà cohérent dans les maquettes — c'est un point fort à conserver :

- **15 icônes** : `home` `explore` `collection` `debate` `quiz` `activity` `profile` `bell` `star`
  `film` `tv` `music` `book` `mic` `video` `theater`
- **Traits, jamais pleins.** `stroke-width: 1.5`, `stroke-linecap: round`, `fill: none`, `currentColor`.
- Grille **24×24**, rendues à 12 / 18 / 24 px.
- **Aucune bibliothèque tierce** : cohérence garantie, et zéro dépendance réseau (contrainte hors ligne).

**Règle** : une icône seule porteuse d'action a **toujours** un `aria-label`. Une icône décorative est
`aria-hidden="true"`. Jamais d'icône seule pour transmettre une information sans texte équivalent.

---

## 9. Do / Don't

| ✅ À faire | ❌ À ne pas faire |
|---|---|
| Lire un token **sémantique** (`--color-text-secondary`) | Écrire `#6D5B6E` ou lire un token global dans un composant |
| Utiliser `--text-meta` (12 px) pour une métadonnée | Descendre sous 11 px, quelle que soit la raison |
| Poser un anneau de focus visible | `outline: none` sans remplacement |
| Fond voilé **sur** une surface pleine | Empiler deux voiles |
| Un `WorkCard` paramétré | Créer une dixième variante de carte |
| Afficher un `EmptyState` explicite | Un cadre vide sous un compteur qui annonce du contenu |
| Animer `opacity` / `transform` en 180 ms | Animer `height` / `width` ; ajouter un rebond |
| **Tout chiffre vient d'une requête** | **Un seul chiffre en dur dans un composant** |
| Playfair sur les titres, Inter sur l'interface | Playfair sur du texte courant en 12 px |
| `--color-decor-muted` pour un séparateur | `--color-decor-muted` pour du texte |

---

## 10. Accessibilité — intégrée, pas ajoutée

**Cible : WCAG 2.1 AA en blocage dur.** AAA sur le texte est visé et déjà atteint par 4 couleurs sur 6.

| Exigence | État | Action |
|---|---|---|
| Contraste texte ≥ 4.5:1 | ⚠️ **1 échec** | `mauve` corrigé en `#9C889D` (§3.4) — **bloquant** |
| Contraste non-textuel ≥ 3:1 | ⚠️ À vérifier | Les bordures `rgba(233,177,166,0.12)` sont sous le seuil : elles ne doivent **jamais** être le seul indicateur d'un état |
| Focus visible | ❌ **Absent** | Anneau introduit (§3.2) — **bloquant** |
| Taille de texte | ❌ **7 px et 8 px** | Plancher à 11 px (§4.2) — **bloquant** |
| `prefers-reduced-motion` | ❌ Absent | Introduit (§7) |
| Navigation clavier complète | À construire | Ordre de tabulation logique, lien d'évitement vers le contenu |
| Icônes seules | À reprendre | `aria-label` systématique (§8) |
| Interlignage ≥ 1.5 | À appliquer | §4.2 |

> **Réserve de méthode, à conserver telle quelle** : ces verdicts sont issus d'une **analyse statique**
> des valeurs et du code. Ils ne remplacent pas un contrôle en conditions réelles — lecteur d'écran,
> navigation clavier sur l'application qui tourne. Ce contrôle aura lieu au lot **L11**, et tant qu'il n'a
> pas eu lieu, la mention **« non vérifié en conditions réelles »** accompagne toute conclusion d'accessibilité.

---

## Ce que ce document engage

**Trois corrections sont bloquantes** et doivent être appliquées avant tout écran : le contraste de
`mauve`, l'anneau de focus, le plancher typographique à 11 px. Elles ne relèvent pas du goût : elles
conditionnent le passage de la porte d'accessibilité au lot L11.

**Le reste est de la systématisation** : la palette, les familles typographiques, l'iconographie et
l'esprit visuel de Kévin sont **conservés intacts**. Neuf cartes deviennent une, quinze tailles en
deviennent sept, quatre durées d'animation en deviennent trois.

**Ce qui reste ouvert** : l'identité visuelle définitive (§1.1) — décision à prendre avec le commanditaire.
Le composant `Logo` isole ce choix pour qu'il ne coûte rien plus tard.

---

*Porte V-2 — en attente de : verdict anti-IA (Max) et **validation de Kévin**. Aucun front avant.*
