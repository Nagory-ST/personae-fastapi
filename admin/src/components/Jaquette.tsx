/**
 * Jaquette dessinée — **aucune image tierce** (ADR D-19, révisée le 30/08).
 *
 * Lot R (17/12) : les initiales sur dégradé ne distinguaient ni les œuvres
 * (« Dune » le livre et « Dune » le film avaient la même) ni leur nature. La
 * jaquette est maintenant une **couverture de collection** :
 *   - le TITRE composé en entier, comme sur un dos de collection ;
 *   - une couleur et un motif par GENRE (orbites pour la SF, arche pour la
 *     fantasy, horizon pour le drame…) ;
 *   - une marque par TYPE : tranche reliée pour le livre, perforations pour le
 *     film, rangée d'épisodes pour la série — plus le mot écrit en bas.
 *
 * Toujours déterministe et sans requête sortante : la même œuvre produit la
 * même jaquette, et la CSP `img-src 'self' data:` reste intacte.
 */

/** Genres qui ont leur couleur dans les tokens (`--genre-<clé>-fond/-encre`). */
const GENRES_COLORES = new Set([
  'science-fiction',
  'fantasy',
  'drame',
  'thriller',
  'policier',
  'horreur',
  'romance',
  'documentaire',
  'bande-originale',
  'jazz',
])

/** Clé de couleur d'un genre : la sienne s'il en a une, sinon `defaut`. */
export function cleGenre(genre: string | null | undefined): string {
  return genre && GENRES_COLORES.has(genre) ? genre : 'defaut'
}

/** Couleurs d'un genre, lues dans les tokens (vérifiées par check_contrast.py). */
export function couleursGenre(genre: string | null | undefined) {
  const cle = cleGenre(genre)
  return { fond: `var(--genre-${cle}-fond)`, encre: `var(--genre-${cle}-encre)` }
}

const LIBELLES_TYPE: Record<string, string> = {
  book: 'Livre',
  film: 'Film',
  serie: 'Série',
  album: 'Musique',
}

/** Motif de genre, dans la moitié basse de la couverture. */
export function Motif({ genre, couleur }: { genre: string | null; couleur: string }) {
  const trait = { stroke: couleur, strokeWidth: 1.2, fill: 'none' }
  switch (genre) {
    case 'science-fiction':
      return (
        <g {...trait} opacity="0.55">
          <circle cx="98" cy="150" r="14" />
          <ellipse cx="98" cy="150" rx="40" ry="12" transform="rotate(-18 98 150)" />
          <ellipse cx="98" cy="150" rx="58" ry="20" transform="rotate(-18 98 150)" opacity="0.6" />
        </g>
      )
    case 'fantasy':
      return (
        <g {...trait} opacity="0.55">
          <path d="M45 190 V150 Q75 105 105 150 V190" />
          <path d="M57 190 V155 Q75 125 93 155 V190" opacity="0.6" />
        </g>
      )
    case 'drame':
      return (
        <g {...trait} opacity="0.6">
          <path d="M18 150 H132" />
          <path d="M18 160 H132" opacity="0.7" />
          <path d="M18 170 H132" opacity="0.45" />
          <circle cx="104" cy="140" r="9" />
        </g>
      )
    case 'thriller':
      return (
        <g {...trait} opacity="0.55">
          <path d="M20 190 L70 120 M45 190 L95 120 M70 190 L120 120" />
        </g>
      )
    case 'policier':
      return (
        <g {...trait} opacity="0.55">
          <rect x="40" y="125" width="70" height="60" />
          <path d="M75 125 V185 M40 155 H110" />
        </g>
      )
    case 'horreur':
      return (
        <g {...trait} opacity="0.5">
          <path d="M30 120 V180 M48 120 V165 M66 120 V188 M84 120 V158 M102 120 V176 M120 120 V168" />
        </g>
      )
    case 'romance':
      return (
        <g {...trait} opacity="0.55">
          <circle cx="62" cy="155" r="24" />
          <circle cx="88" cy="155" r="24" />
        </g>
      )
    case 'documentaire':
      // Coins de viseur : le cadre de la prise de vue sur le réel.
      return (
        <g {...trait} opacity="0.6">
          <path d="M36 112 H52 M36 112 V128 M114 112 H98 M114 112 V128 M36 172 H52 M36 172 V156 M114 172 H98 M114 172 V156" />
          <circle cx="75" cy="142" r="4" />
        </g>
      )
    case 'bande-originale':
      // Portée et deux notes.
      return (
        <g {...trait} opacity="0.55">
          <path d="M18 138 H132 M18 148 H132 M18 158 H132 M18 168 H132 M18 178 H132" opacity="0.6" />
          <ellipse cx="62" cy="168" rx="7" ry="5" transform="rotate(-20 62 168)" />
          <path d="M69 166 V130" />
          <ellipse cx="98" cy="158" rx="7" ry="5" transform="rotate(-20 98 158)" />
          <path d="M105 156 V122" />
        </g>
      )
    case 'jazz':
      // Une ligne qui improvise.
      return (
        <g {...trait} opacity="0.6">
          <path d="M16 170 C36 120 52 200 72 150 S108 110 134 160" />
          <path d="M16 182 C40 150 60 196 84 170 S118 150 134 176" opacity="0.6" />
        </g>
      )
    default:
      return <path d="M18 160 H132" stroke={couleur} strokeWidth="1.2" opacity="0.5" />
  }
}

/** Marque de type : se lit même quand le titre est trop petit pour l'être. */
function MarqueType({ type, couleur }: { type: string; couleur: string }) {
  if (type === 'book') {
    // Tranche reliée sur le bord gauche.
    return (
      <g>
        <rect x="0" y="0" width="9" height="220" fill={couleur} opacity="0.22" />
        <path d="M9 0 V220" stroke={couleur} strokeWidth="1" opacity="0.5" />
      </g>
    )
  }
  if (type === 'film') {
    // Perforations de pellicule, en haut et en bas.
    const trous = Array.from({ length: 9 }, (_, i) => 9 + i * 16)
    return (
      <g fill={couleur} opacity="0.35">
        {trous.map((x) => (
          <rect key={`h${x}`} x={x} y="4" width="8" height="5" rx="1" />
        ))}
        {trous.map((x) => (
          <rect key={`b${x}`} x={x} y="211" width="8" height="5" rx="1" />
        ))}
      </g>
    )
  }
  if (type === 'album') {
    // Disque qui dépasse de la pochette, à droite.
    return (
      <g fill="none" stroke={couleur} opacity="0.5">
        <circle cx="150" cy="110" r="46" strokeWidth="1.2" />
        <circle cx="150" cy="110" r="34" strokeWidth="0.6" />
        <circle cx="150" cy="110" r="22" strokeWidth="0.6" />
        <circle cx="150" cy="110" r="6" fill={couleur} />
      </g>
    )
  }
  // Série : une rangée d'épisodes, le premier plein.
  return (
    <g>
      {[0, 1, 2, 3].map((i) => (
        <rect
          key={i}
          x={102 + i * 9}
          y="12"
          width="6"
          height="6"
          fill={i === 0 ? couleur : 'none'}
          stroke={couleur}
          strokeWidth="1"
          opacity="0.6"
        />
      ))}
    </g>
  )
}

/** Hachage stable d'une chaîne — même entrée, même sortie, toujours. */
function empreinte(valeur: string): number {
  let h = 0
  for (let i = 0; i < valeur.length; i += 1) {
    h = (h << 5) - h + valeur.charCodeAt(i)
    h |= 0
  }
  return Math.abs(h)
}

/** Découpe un titre en lignes, sans couper un mot. */
function lignes(titre: string, maxCaracteres: number, maxLignes: number): string[] {
  const resultat: string[] = []
  let courante = ''
  for (const mot of titre.split(/\s+/)) {
    const essai = courante ? `${courante} ${mot}` : mot
    if (essai.length <= maxCaracteres || !courante) {
      courante = essai
    } else {
      resultat.push(courante)
      courante = mot
    }
  }
  if (courante) resultat.push(courante)
  if (resultat.length > maxLignes) {
    const tronque = resultat.slice(0, maxLignes)
    tronque[maxLignes - 1] = `${tronque[maxLignes - 1].replace(/[\s,.;:]+$/, '')}…`
    return tronque
  }
  return resultat
}

export function Jaquette({
  titre,
  type,
  genre = null,
  largeur = 150,
  hauteur = 220,
}: {
  titre: string
  type: string
  genre?: string | null
  largeur?: number
  hauteur?: number
}) {
  const { fond, encre: motif } = couleursGenre(genre)
  const corps = titre.length <= 10 ? 22 : titre.length <= 28 ? 18 : 15
  // Sur une pochette, le disque occupe le bord droit : le titre se resserre.
  const largeurTexte = type === 'album' ? 88 : 118
  const texte = lignes(titre, Math.floor(largeurTexte / (corps * 0.5)), 4)
  const marge = type === 'book' ? 22 : 16
  const haut = type === 'serie' ? 40 : 34
  const libelleType = LIBELLES_TYPE[type] ?? type
  const graine = empreinte(`${titre}:${type}`)
  const rotation = (graine % 25) - 12
  const decalage = (Math.floor(graine / 25) % 29) - 14

  return (
    <svg
      width={largeur}
      height={hauteur}
      viewBox="0 0 150 220"
      role="img"
      aria-label={`Couverture : ${titre} (${libelleType.toLowerCase()})`}
      style={{ borderRadius: 'var(--radius-md)', display: 'block', flex: '0 0 auto' }}
    >
      <rect width="150" height="220" rx="8" fill={fond} />
      <MarqueType type={type} couleur={motif} />
      {/* Même genre, même motif — mais jamais deux fois exactement à la même
          place : l'empreinte du titre le tourne et le décale un peu, sans
          aucun aléatoire (une rangée de SF ne montre pas six copies). */}
      <g transform={`translate(${decalage} 0) rotate(${rotation} 75 155)`}>
        {/* Groupe animé au survol de la carte (globals.css, .jaquette-motif) :
            le transform CSS vit ici, pas sur le groupe placé juste au-dessus. */}
        <g className="jaquette-motif">
          <Motif genre={genre} couleur={motif} />
        </g>
      </g>
      <text
        fontFamily="var(--font-display)"
        fontWeight="600"
        fontSize={corps}
        fill="var(--color-text)"
      >
        {texte.map((ligne, i) => (
          <tspan key={i} x={marge} y={haut + i * corps * 1.15}>
            {ligne}
          </tspan>
        ))}
      </text>
      <text
        x={marge}
        y="200"
        fontFamily="var(--font-ui)"
        fontSize="11"
        fill={motif}
      >
        {libelleType}
      </text>
      <rect
        x="0.5"
        y="0.5"
        width="149"
        height="219"
        rx="8"
        fill="none"
        stroke="var(--color-border)"
      />
    </svg>
  )
}
