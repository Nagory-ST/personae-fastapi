/**
 * Badge (lot K, 17/12/2026).
 *
 * Références capturées avant d'écrire (§7 bis, non republiées) : badges de
 * TMDB (familles de paliers, « 3/11 », non obtenus grisés, date d'obtention),
 * TMDB Leaderboard, Goodreads Reading Challenge, Steam (succès cachés, rareté),
 * succès épinglés de GitHub (métal selon le niveau).
 *
 * Ce qu'on y met de Personae : une forme par domaine, tirée de l'objet du
 * domaine (ticket de cinéma, écran à clap, ex-libris, disque), le palier écrit
 * en chiffres au centre, le métal selon le niveau. Le chiffre et le nom
 * portent l'information : la couleur et le dessin ne font que la redoubler.
 * Lot T : le dessin gagne en richesse avec le palier (voir MedailleBadge).
 */

import { formaterDate } from '@/lib/api'
import type { Badge as TypeBadge, Domaine } from '@/lib/types'

const UNITE: Record<Domaine, [string, string]> = {
  film: ['film', 'films'],
  serie: ['série', 'séries'],
  book: ['livre', 'livres'],
  album: ['album', 'albums'],
}

export function unite(domaine: Domaine, n: number): string {
  return UNITE[domaine][n > 1 ? 1 : 0]
}

/** « 10 séries terminées et notées » — accord en genre (série) et en nombre. */
export function critere(domaine: Domaine, n: number): string {
  const accord = (domaine === 'serie' ? 'e' : '') + (n > 1 ? 's' : '')
  return `${n} ${unite(domaine, n)} terminé${accord} et noté${accord}`
}

export function metal(palier: number): 'bronze' | 'argent' | 'or' {
  return palier >= 100 ? 'or' : palier >= 25 ? 'argent' : 'bronze'
}

type Forme = {
  /** Corps de l'objet (rempli : il masque les exemplaires empilés derrière). */
  corps: string
  /** Second élément rempli (talon, clap, cadre intérieur, sillon). */
  second: string
  secondFin?: boolean
  pointille?: boolean
  /** Traits sans remplissage (hachures du clap, étiquette du disque). */
  traits?: string
  /** Détail ajouté à partir du palier 10. */
  detail: string
  /** Centre du chiffre. */
  x: number
  y: number
}

const FORMES: Record<Domaine, Forme> = {
  // Ticket : encoches latérales, talon détachable ; au palier 10, perforations.
  film: {
    corps: 'M6 14h52v13a5 5 0 0 0 0 10v13H6V37a5 5 0 0 0 0-10Z',
    second: 'M45 17v30',
    pointille: true,
    detail: 'M51 21v0M51 27v0M51 37v0M51 43v0',
    x: 25,
    y: 32,
  },
  // Écran surmonté d'un clap ; au palier 10, le pied de l'écran.
  serie: {
    corps: 'M7 22h50v32H7Z',
    second: 'M7 13h50v9H7Z',
    traits: 'M17 13l-6 9M29 13l-6 9M41 13l-6 9M53 13l-6 9',
    detail: 'M24 59h16M32 54v5',
    x: 32,
    y: 38,
  },
  // Ex-libris à fronton arrondi ; au palier 10, le ruban marque-page.
  book: {
    corps: 'M12 58V18a20 12 0 0 1 40 0v40Z',
    second: 'M16 54V19a16 9 0 0 1 32 0v35Z',
    secondFin: true,
    detail: 'M40 56v8l3-3l3 3v-8',
    x: 32,
    y: 37,
  },
  // Disque, sillon et étiquette ; au palier 10, le bras de la platine.
  album: {
    corps: 'M5 32a27 27 0 1 0 54 0a27 27 0 1 0-54 0Z',
    second: 'M11 32a21 21 0 1 0 42 0a21 21 0 1 0-42 0Z',
    secondFin: true,
    traits: 'M18 32a14 14 0 1 0 28 0a14 14 0 1 0-28 0Z',
    detail: 'M61 3v11l-9 12M61 3v0',
    x: 32,
    y: 32,
  },
}

/** Rang du palier (0 à 5) : il décide de ce que l'objet gagne. */
function rang(palier: number): number {
  return Math.max(0, PALIERS.indexOf(palier))
}
const PALIERS = [1, 10, 25, 50, 100, 250]

/** Un exemplaire de l'objet, dans le repère 64 × 64 de la forme, placé à (x, y) en px. */
function Exemplaire({ forme, x, y, arriere }: { forme: Forme; x: number; y: number; arriere?: 1 | 2 }) {
  return (
    <g transform={`translate(${x} ${y}) scale(1.25)`} className={arriere ? `badge-arriere badge-arriere-${arriere}` : undefined}>
      <path d={forme.corps} className="badge-corps" />
      <path
        d={forme.second}
        className={`badge-corps${forme.secondFin ? ' badge-fin' : ''}${forme.pointille ? ' badge-pointille' : ''}`}
      />
      {!arriere && forme.traits && <path d={forme.traits} className="badge-trait" />}
    </g>
  )
}

/**
 * Médaille dessinée (lot T, 18/12/2026, d'après le canevas « badges et
 * bannières »). Le palier se lit au chiffre ET au dessin : détail au palier 10,
 * objet empilé à 25 puis 50, cadre octogonal à 100, rampe d'ampoules à 250.
 */
export function MedailleBadge({ badge, taille = 88 }: { badge: TypeBadge; taille?: number }) {
  const obtenu = badge.obtenu_le !== null
  const forme = FORMES[badge.domaine]
  const r = rang(badge.palier)
  const couches = r >= 3 ? 3 : r >= 2 ? 2 : 1
  const devant = couches === 3 ? 33 : couches === 2 ? 30 : 26
  const taillePolice = badge.palier >= 100 ? (badge.domaine === 'album' ? 13 : 15) : badge.palier >= 10 ? 18 : 22
  return (
    <svg
      viewBox="0 0 132 132"
      width={taille}
      height={taille}
      aria-hidden="true"
      className="badge-medaille"
      data-metal={metal(badge.palier)}
      data-obtenu={obtenu || undefined}
    >
      {r >= 4 && (
        <g className="badge-cadre">
          <path d="M38 3h56l35 35v56l-35 35H38L3 94V38Z" />
          {r >= 5 && <path d="M41 10h50l31 31v50l-31 31H41L10 91V41Z" className="badge-fin" />}
          {r >= 5 && <path d="M46 3v0M56 3v0M66 3v0M76 3v0M86 3v0" className="badge-ampoules" />}
        </g>
      )}
      {couches === 3 && <Exemplaire forme={forme} x={19} y={19} arriere={2} />}
      {couches >= 2 && <Exemplaire forme={forme} x={couches === 3 ? 26 : 22} y={couches === 3 ? 26 : 22} arriere={1} />}
      <Exemplaire forme={forme} x={devant} y={devant} />
      <g transform={`translate(${devant} ${devant}) scale(1.25)`}>
        {r >= 1 && <path d={forme.detail} className="badge-detail-trait" />}
        <text
          x={forme.x}
          y={forme.y}
          textAnchor="middle"
          dominantBaseline="central"
          className="badge-chiffre"
          style={{ fontSize: taillePolice }}
        >
          {badge.palier}
        </text>
      </g>
    </svg>
  )
}

/** Badge avec sa légende. `progression` : nombre actuel du domaine, pour un badge non obtenu. */
export function CarteBadge({
  badge,
  progression,
  action,
}: {
  badge: TypeBadge
  progression?: number
  action?: React.ReactNode
}) {
  const obtenu = badge.obtenu_le !== null
  return (
    <li className="badge-carte" data-obtenu={obtenu || undefined}>
      <MedailleBadge badge={badge} />
      <div className="badge-legende">
        <span className="badge-nom">{badge.nom}</span>
        <span className="badge-detail">{critere(badge.domaine, badge.palier)}</span>
        {obtenu ? (
          <span className="badge-date">Obtenu le {formaterDate(badge.obtenu_le)}</span>
        ) : (
          progression !== undefined && (
            <span className="badge-progression">
              <span className="badge-jauge" aria-hidden="true">
                <span style={{ width: `${Math.min(progression / badge.palier, 1) * 100}%` }} />
              </span>
              {progression} sur {badge.palier}
            </span>
          )
        )}
        {action}
      </div>
    </li>
  )
}
