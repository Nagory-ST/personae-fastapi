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
 * Lot W (20/12/2026) : 56 badges en 4 groupes ; la forme et le rang viennent
 * de l'API (catalogue déclaratif du backend), le dessin de chaque forme d'ici.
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

const s = (n: number) => (n > 1 ? 's' : '')

/** Où en est le compte dans une famille (sous le titre de la famille). */
export function resumeFamille(cle: string, n: number): string {
  if (cle in UNITE) return critere(cle as Domaine, n)
  switch (cle) {
    case 'explorateur':
      return `${n} genre${s(n)} différent${s(n)}`
    case 'temps':
      return `œuvres de ${n} décennie${s(n)}`
    case 'fidelite':
      return n === 0 ? 'aucune œuvre de créateur' : `jusqu'à ${n} œuvre${s(n)} d'un même créateur`
    case 'saga':
      return `${n} saga${s(n)} terminée${s(n)} en entier`
    case 'adaptation':
      return `${n} œuvre${s(n)} avec ${n > 1 ? 'leur' : 'son'} adaptation`
    case 'cercle':
      return `${n} ami${s(n)} mutuel${s(n)}`
    case 'vitrine':
      return `${n} œuvre${s(n)} sur 4 dans la vitrine`
    case 'avant-premiere':
      return n > 0 ? 'compte créé pendant la bêta' : 'compte créé après la bêta'
    default:
      return String(n)
  }
}

/** Métal selon le rang visuel (0 à 7) : bronze, argent, or, platine au palier 1000. */
export function metal(rang: number): 'bronze' | 'argent' | 'or' | 'platine' {
  return rang >= 7 ? 'platine' : rang >= 4 ? 'or' : rang >= 2 ? 'argent' : 'bronze'
}

type Forme = {
  /** Corps de l'objet (rempli : il masque les exemplaires empilés derrière). */
  corps: string
  /** Second élément rempli (talon, clap, cadre intérieur, sillon). */
  second?: string
  secondFin?: boolean
  pointille?: boolean
  /** Traits sans remplissage (hachures du clap, étiquette du disque). */
  traits?: string
  traitsFins?: boolean
  /** Détail ajouté à partir du rang 1. */
  detail?: string
  /** Centre du chiffre. */
  x: number
  y: number
}

// Repère 64 × 64. Lot W : dessins des nouvelles familles, repris du canevas
// « Nouveaux badges » validé par Kévin le 20/12/2026.
const FORMES: Record<string, Forme> = {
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
  // Diversité : genres explorés (boussole), décennies traversées (sablier).
  boussole: {
    corps: 'M6 32a26 26 0 1 0 52 0a26 26 0 1 0-52 0Z',
    second: 'M11 32a21 21 0 1 0 42 0a21 21 0 1 0-42 0Z',
    secondFin: true,
    traits: 'M32 11l5 13h-10Z',
    detail: 'M32 3v5M61 32h-5M32 61v-5M3 32h5',
    x: 32,
    y: 38,
  },
  sablier: {
    corps: 'M15 7h34v7c0 10-11 13-11 18s11 8 11 18v7H15v-7c0-10 11-13 11-18s-11-8-11-18Z',
    second: 'M11 7h42M11 57h42',
    traits: 'M24 50l8-6 8 6Z',
    traitsFins: true,
    detail: 'M32 30v8',
    x: 32,
    y: 20,
  },
  // Créateurs et sagas : signature (fidélité), tomes (saga), livre et écran (adaptation).
  signature: {
    corps: 'M7 14h50v36H7Z',
    second: 'M11 18h42v28H11Z',
    secondFin: true,
    traits: 'M15 40c4-9 8 4 12-3s6-10 10 0 6 4 12-5',
    detail: 'M40 26h9',
    x: 20,
    y: 27,
  },
  saga: {
    corps: 'M8 12h14v42H8ZM25 12h14v42H25ZM42 12h14v42H42Z',
    traits: 'M8 20h14M25 20h14M42 20h14M8 46h14M25 46h14M42 46h14',
    traitsFins: true,
    detail: 'M49 54v7l2-2 2 2v-7',
    x: 32,
    y: 33,
  },
  adaptation: {
    corps: 'M4 18c8-4 19-4 28 2c9-6 20-6 28-2v32c-8-4-19-4-28 2c-9-6-20-6-28-2Z',
    traits: 'M32 20v32M38 27h16v13H38Z',
    traitsFins: true,
    detail: 'M41 44v0M45 44v0M49 44v0',
    x: 18,
    y: 35,
  },
  // Social et ponctuels : anneaux (cercle d'amis), étagère (vitrine), clé (avant-première).
  cercle: {
    corps: 'M4 32a16 16 0 1 0 32 0a16 16 0 1 0-32 0Z',
    second: 'M26 32a17 17 0 1 0 34 0a17 17 0 1 0-34 0Z',
    detail: 'M12 20v0M12 44v0',
    x: 43,
    y: 32,
  },
  vitrine: {
    corps: 'M8 8h48v48H8Z',
    traits: 'M8 32h48M32 8v48M14 26h12M38 26h12M14 50h12M38 50h12',
    traitsFins: true,
    x: 32,
    y: 32,
  },
  cle: {
    corps: 'M6 32a12 12 0 1 0 24 0a12 12 0 1 0-24 0ZM30 29h28v6h-4v8h-6v-8h-4v5h-6v-5h-8Z',
    traits: 'M13 32a5 5 0 1 0 10 0a5 5 0 1 0-10 0',
    traitsFins: true,
    x: 18,
    y: 32,
  },
}

/** Un exemplaire de l'objet, dans le repère 64 × 64 de la forme, placé à (x, y) en px. */
function Exemplaire({ forme, x, y, arriere }: { forme: Forme; x: number; y: number; arriere?: 1 | 2 }) {
  return (
    <g transform={`translate(${x} ${y}) scale(1.25)`} className={arriere ? `badge-arriere badge-arriere-${arriere}` : undefined}>
      <path d={forme.corps} className="badge-corps" />
      {forme.second && (
        <path
          d={forme.second}
          className={`badge-corps${forme.secondFin ? ' badge-fin' : ''}${forme.pointille ? ' badge-pointille' : ''}`}
        />
      )}
      {!arriere && forme.traits && (
        <path d={forme.traits} className={`badge-trait${forme.traitsFins ? ' badge-trait-fin' : ''}`} />
      )}
    </g>
  )
}

/**
 * Médaille dessinée (lot T, 18/12/2026, d'après le canevas « badges et
 * bannières » ; lot W, 20/12 : nouvelles formes et rangs 6 et 7). Le niveau se
 * lit au chiffre ET au dessin : détail au rang 1, objet empilé aux rangs 2
 * puis 3, cadre octogonal au rang 4, rampe d'ampoules au rang 5, étoile au
 * rang 6 (palier 500), platine et laurier au rang 7 (palier 1000).
 */
export function MedailleBadge({ badge, taille = 88 }: { badge: TypeBadge; taille?: number }) {
  const obtenu = badge.obtenu_le !== null
  const forme = FORMES[badge.forme] ?? FORMES.film
  const r = Math.max(0, Math.min(7, badge.rang))
  const couches = r >= 3 ? 3 : r >= 2 ? 2 : 1
  const devant = couches === 3 ? 33 : couches === 2 ? 30 : 26
  const chiffres = badge.chiffre ? String(badge.palier).length : 0
  const serre = ['album', 'sablier', 'saga'].includes(badge.forme)
  const taillePolice = chiffres >= 4 ? 11 : chiffres === 3 ? (serre ? 12 : 15) : chiffres === 2 ? 17 : 21
  return (
    <svg
      viewBox="0 0 132 132"
      width={taille}
      height={taille}
      aria-hidden="true"
      className="badge-medaille"
      data-metal={metal(r)}
      data-obtenu={obtenu || undefined}
      overflow="visible"
    >
      {r >= 4 && (
        <g className="badge-cadre">
          <path d="M38 3h56l35 35v56l-35 35H38L3 94V38Z" />
          {r >= 5 && <path d="M41 10h50l31 31v50l-31 31H41L10 91V41Z" className="badge-fin" />}
          {r >= 5 && <path d="M46 3v0M56 3v0M66 3v0M76 3v0M86 3v0" className="badge-ampoules" />}
          {r >= 6 && (
            <path
              d="M66 -9l3.2 6.6 7.3 1-5.3 5.1 1.3 7.2L66 7.5l-6.5 3.4 1.3-7.2-5.3-5.1 7.3-1Z"
              className="badge-etoile"
            />
          )}
          {r >= 7 && <path d="M30 136q36 12 72 0M38 134q-6-6-2-12M48 138q-6-6-2-12M94 134q6-6 2-12M84 138q6-6 2-12" />}
        </g>
      )}
      {couches === 3 && <Exemplaire forme={forme} x={19} y={19} arriere={2} />}
      {couches >= 2 && <Exemplaire forme={forme} x={couches === 3 ? 26 : 22} y={couches === 3 ? 26 : 22} arriere={1} />}
      <Exemplaire forme={forme} x={devant} y={devant} />
      <g transform={`translate(${devant} ${devant}) scale(1.25)`}>
        {r >= 1 && forme.detail && <path d={forme.detail} className="badge-detail-trait" />}
        {badge.chiffre && (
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
        )}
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
        <span className="badge-detail">{badge.critere}</span>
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
