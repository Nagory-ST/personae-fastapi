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
 * portent l'information : la couleur ne fait que la redoubler.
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

function Forme({ domaine }: { domaine: Domaine }) {
  switch (domaine) {
    case 'film':
      // Ticket : deux encoches latérales, talon détachable en pointillé.
      return (
        <>
          <path d="M6 14h52v13a5 5 0 0 0 0 10v13H6V37a5 5 0 0 0 0-10Z" className="badge-trait" />
          <path d="M45 17v30" className="badge-trait badge-pointille" />
        </>
      )
    case 'serie':
      // Écran surmonté d'un clap.
      return (
        <>
          <rect x="7" y="22" width="50" height="32" rx="3" className="badge-trait" />
          <path d="M7 14h50v8H7Z" className="badge-trait" />
          <path d="M17 14l-6 8M29 14l-6 8M41 14l-6 8M53 14l-6 8" className="badge-trait" />
        </>
      )
    case 'book':
      // Ex-libris : double cadre au fronton arrondi.
      return (
        <>
          <path d="M12 58V18a20 12 0 0 1 40 0v40Z" className="badge-trait" />
          <path d="M16 54V19a16 9 0 0 1 32 0v35Z" className="badge-trait badge-fin" />
        </>
      )
    case 'album':
      // Disque : sillons et étiquette.
      return (
        <>
          <circle cx="32" cy="32" r="27" className="badge-trait" />
          <circle cx="32" cy="32" r="21" className="badge-trait badge-fin" />
          <circle cx="32" cy="32" r="14" className="badge-trait" />
        </>
      )
  }
}

export function MedailleBadge({ badge, taille = 64 }: { badge: TypeBadge; taille?: number }) {
  const obtenu = badge.obtenu_le !== null
  // Le chiffre du ticket se centre sur la partie gauche, avant le talon.
  const x = badge.domaine === 'film' ? 25 : 32
  const y = badge.domaine === 'serie' ? 39 : badge.domaine === 'book' ? 38 : 33
  return (
    <svg
      viewBox="0 0 64 64"
      width={taille}
      height={taille}
      aria-hidden="true"
      className="badge-medaille"
      data-metal={metal(badge.palier)}
      data-obtenu={obtenu || undefined}
    >
      <Forme domaine={badge.domaine} />
      <text x={x} y={y} textAnchor="middle" dominantBaseline="middle" className="badge-chiffre">
        {badge.palier}
      </text>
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
