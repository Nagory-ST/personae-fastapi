/**
 * Couverture d'une œuvre, style cinéma (lot V1, docs/VISUELS.md).
 *
 * Une image d'ambiance calculée par nous, un voile, le titre, le créateur, l'année,
 * et la marque du type : pellicule, portée, tranche, épisodes, viseur. L'API choisit
 * l'image (`couverture.ambiance`) : même œuvre, même couverture, sur tous les écrans.
 * Même fichier dans frontend/ et admin/.
 */

import './jaquette.css'

export type Couverture = {
  /** Fichier de medias/ambiances/, sans l'extension : « desert-2 ». */
  ambiance: string
  createur: string | null
  annee: string | null
  documentaire: boolean
}

/** À augmenter quand une image est refaite : son adresse est gardée 7 jours. */
const VERSION = 1
export const adresseAmbiance = (fichier: string) => `/ambiances/${fichier}.webp?v=${VERSION}`
/** Le bandeau large de la même ambiance. */
export const adresseBandeau = (c: Couverture) => adresseAmbiance(c.ambiance.replace(/-\d$/, '-large'))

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

/** Place du titre par type, en centièmes de la largeur : [large, haut maximal, départ,
 *  largeur moyenne d'une lettre, interligne, tailles essayées]. */
const TITRE: Record<string, [number, number, number, number, number, number[]]> = {
  film: [86, 44, 13, 0.475, 1, [22, 19, 16.5, 14, 12, 10, 8.5]],
  serie: [86, 44, 15, 0.43, 1, [20, 17.5, 15, 13, 11, 9.5, 8]],
  book: [79, 52, 6, 0.565, 1.08, [16.5, 14.5, 12.5, 11, 9.5, 8]],
  album: [86, 26, 6, 0.43, 1, [16.5, 14, 12, 10, 8.5, 7.5]],
}

/** Taille du titre et nombre de lignes : la plus grande qui tient sans couper un mot. */
function composer(titre: string, type: string): { corps: number; fin: number; lignes: number } {
  const [large, haut, depart, lettre, interligne, tailles] = TITRE[type] ?? TITRE.film
  const mots = titre.split(/\s+/)
  const plusLong = Math.max(...mots.map((m) => m.length))
  let corps = tailles[tailles.length - 1]
  let lignes = 1
  for (const t of tailles) {
    const parLigne = large / (t * lettre)
    lignes = 1
    let place = 0
    for (const m of mots) {
      if (place && place + 1 + m.length > parLigne) {
        lignes += 1
        place = m.length
      } else place += (place ? 1 : 0) + m.length
    }
    corps = t
    if (plusLong <= parLigne && lignes * t * interligne <= haut) break
  }
  // Au-delà (500 caractères possibles), la fin est masquée : le titre entier est sous la carte.
  lignes = Math.min(lignes, Math.floor(haut / (corps * interligne)))
  return { corps, lignes, fin: depart + lignes * corps * interligne + 12 }
}

/** Hachage stable d'une chaîne : même entrée, même sortie, toujours. */
function empreinte(valeur: string): number {
  let h = 0
  for (let i = 0; i < valeur.length; i += 1) {
    h = (h << 5) - h + valeur.charCodeAt(i)
    h |= 0
  }
  return Math.abs(h)
}

/** Cinq notes sur la portée, propres à l'album. */
function Portee({ titre }: { titre: string }) {
  const g = empreinte(titre)
  const y = [0, 1, 2, 3, 4].map((i) => 15 + (Math.floor(g / 7 ** i) % 7) * 2.1)
  const liee = g % 4
  const barre = Math.min(y[liee], y[liee + 1]) - 13
  return (
    <svg className="jq-portee" viewBox="0 0 150 34" fill="none" stroke="currentColor">
      <path d="M0 13H150M0 17.2H150M0 21.4H150M0 25.6H150M0 29.8H150" strokeWidth="0.7" opacity="0.6" />
      {y.map((v, i) => {
        const x = 20 + i * 28
        return (
          <g key={x}>
            <ellipse cx={x} cy={v} rx="4" ry="2.9" transform={`rotate(-20 ${x} ${v})`} fill="currentColor" stroke="none" />
            <path d={`M${x + 3.4} ${v - 1}V${i === liee || i === liee + 1 ? barre : v - 14}`} strokeWidth="1.3" />
          </g>
        )
      })}
      <path d={`M${22.8 + liee * 28} ${barre + 1}h29.2`} strokeWidth="3" />
    </svg>
  )
}

export function Jaquette({
  titre,
  type,
  couverture,
  largeur = 150,
  immediate = false,
}: {
  titre: string
  type: string
  couverture: Couverture
  largeur?: number
  /** Image de la première vue (la fiche) : chargée tout de suite. */
  immediate?: boolean
}) {
  const { corps, lignes, fin } = composer(titre, type)
  const film = type === 'film'
  return (
    <span
      className="jaquette"
      role="img"
      aria-label={`Couverture : ${titre} (${(LIBELLES_TYPE[type] ?? type).toLowerCase()})`}
      data-type={type}
      style={{ '--largeur': `${largeur}px`, '--fin': `${fin}cqw` } as React.CSSProperties}
    >
      <img src={adresseAmbiance(couverture.ambiance)} alt="" loading={immediate ? 'eager' : 'lazy'} decoding="async" draggable={false} />
      <span className="jq-voile" />
      <span className="jq-texte">
        <span className="jq-titre" style={{ fontSize: `${corps}cqw`, maxHeight: `${lignes * (type === 'book' ? 1.08 : 1)}em`, overflow: 'clip', overflowClipMargin: '0.2em' }}>
          {titre}
        </span>
        <span className="jq-pied">
          <span>{couverture.createur ? `${film ? 'de ' : ''}${couverture.createur}` : ''}</span>
          <span>{type === 'book' ? '' : couverture.annee}</span>
        </span>
      </span>
      {film && (
        <>
          <span className="jq-pellicule" data-bord="haut" />
          <span className="jq-pellicule" data-bord="bas" />
        </>
      )}
      {type === 'serie' && (
        <svg className="jq-episodes" viewBox="0 0 37 7" fill="none" stroke="currentColor" strokeWidth="1.1">
          <rect x="0.6" y="0.6" width="5.8" height="5.8" fill="currentColor" />
          <path d="M10.6 0.6h5.8v5.8h-5.8zM20.6 0.6h5.8v5.8h-5.8zM30.6 0.6h5.8v5.8h-5.8z" />
        </svg>
      )}
      {type === 'book' && <span className="jq-tranche" />}
      {type === 'album' && <Portee titre={titre} />}
      {couverture.documentaire && (
        <svg className="jq-viseur" viewBox="0 0 150 90" fill="none" stroke="currentColor" strokeWidth="2.2">
          <path d="M12 16V5H23M127 5H138V16M12 74V85H23M127 85H138V74" />
        </svg>
      )}
    </span>
  )
}
