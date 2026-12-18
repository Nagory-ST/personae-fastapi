/**
 * Bannière de profil (lot T, 18/12/2026) — dessinée, sans image tierce.
 *
 * Références capturées avant d'écrire (§7 bis, non republiées) : profils
 * Letterboxd, Mastodon, Bluesky, YouTube (A24), Behance, Spotify. Ce qu'on en
 * garde : un grand motif RECADRÉ (on n'en voit qu'une partie), placé à droite,
 * qui laisse le coin bas gauche libre ; un trait en retrait, qui ne dispute pas
 * la lecture au nom posé dessous.
 *
 * Lot U2 : une image importée peut remplacer le motif (voir `Banniere`).
 *
 * Un motif par genre coloré (mêmes jetons `--genre-<clé>-fond/-encre` que les
 * jaquettes) ; les autres genres prennent la pellicule (`defaut`). Les tracés
 * sont calculés une fois par genre, dans un repère 1200 × 400.
 */

import { urlApi } from '@/lib/api'

import { cleGenre } from './Jaquette'

type Traces = { d1: string; d2: string; d3: string }

const f = (n: number) => Math.round(n * 10) / 10
const ell = (cx: number, cy: number, rx: number, ry: number, deg: number) => {
  const t = (deg * Math.PI) / 180
  const a = [cx - rx * Math.cos(t), cy - rx * Math.sin(t)]
  const b = [cx + rx * Math.cos(t), cy + rx * Math.sin(t)]
  return `M${f(a[0])} ${f(a[1])}A${rx} ${ry} ${deg} 1 0 ${f(b[0])} ${f(b[1])}A${rx} ${ry} ${deg} 1 0 ${f(a[0])} ${f(a[1])}`
}
const points = (p: number[][]) => p.map(([x, y]) => `M${f(x)} ${f(y)}v0`).join('')
const ligne = (p: number[][]) => 'M' + p.map(([x, y]) => `${f(x)} ${f(y)}`).join('L')
const pas = (a: number, b: number, s: number) => {
  const r: number[] = []
  for (let x = a; x <= b + 1e-9; x += s) r.push(x)
  return r
}
/** Alterne les tracés entre trait principal (pairs) et trait secondaire (impairs). */
const alterner = (traces: string[]) => ({
  d1: traces.filter((_, i) => i % 2 === 0).join(''),
  d2: traces.filter((_, i) => i % 2 === 1).join(''),
})

const MOTIFS: Record<string, () => Traces> = {
  // Planète et orbites.
  'science-fiction': () => ({
    d1: ell(1030, 470, 280, 280, 0) + ell(1030, 470, 600, 190, -16),
    d2: ell(1030, 470, 760, 260, -16) + ell(1030, 470, 470, 140, -16),
    d3: points([[130, 70], [250, 140], [380, 55], [505, 115], [600, 40], [690, 160], [175, 215], [820, 70], [455, 215], [330, 300], [90, 320]]),
  }),
  // Carte au trésor : courbes de niveau, chemin en pointillé, croix.
  fantasy: () => {
    const chemin: number[][] = []
    for (let t = 0; t <= 1; t += 0.028) {
      const u = 1 - t
      chemin.push([
        u * u * u * 150 + 3 * u * u * t * 420 + 3 * u * t * t * 620 + t * t * t * 925,
        u * u * u * 350 + 3 * u * u * t * 250 + 3 * u * t * t * 360 + t * t * t * 185,
      ])
    }
    return {
      d1: [46, 92, 140, 190].map((r, i) => ell(960, 170, r * 1.5, r, -18 + i * 5)).join('') + 'M940 165l40 40M980 165l-40 40',
      d2: [245, 305, 370].map((r, i) => ell(960, 170, r * 1.5, r, -2 + i * 5)).join(''),
      d3: points(chemin),
    }
  },
  // Rideau de scène.
  drame: () => {
    const plis = alterner(pas(600, 1200, 44).map((x) => `M${x} 0C${x + 22} 140 ${x - 22} 270 ${x + 6} 400`))
    return { d1: 'M520 0Q860 170 1200 30' + plis.d1, d2: plis.d2, d3: '' }
  },
  // Lumière à travers un store.
  thriller: () => ({ ...alterner(pas(0, 16, 1).map((i) => `M${420 + i * 52} 0L${800 + i * 52} 400`)), d3: '' }),
  // Empreinte digitale.
  policier: () => ({
    ...alterner(
      pas(0, 14, 1).map((i) => {
        const r = 30 + i * 21
        const a0 = ((150 - (i % 3) * 10) * Math.PI) / 180
        const a1 = ((30 + (i % 4) * 9) * Math.PI) / 180
        return `M${f(990 + r * Math.cos(a0))} ${f(250 + r * Math.sin(a0))}A${r} ${f(r * 1.12)} 0 1 1 ${f(990 + r * Math.cos(a1))} ${f(250 + r * Math.sin(a1))}`
      }),
    ),
    d3: '',
  }),
  // Toile d'araignée dans le coin haut droit.
  horreur: () => {
    const angles = pas(92, 178, 11).map((a) => (a * Math.PI) / 180)
    let d1 = angles.map((a) => `M1200 0L${f(1200 + 760 * Math.cos(a))} ${f(760 * Math.sin(a))}`).join('')
    let d2 = ''
    ;[90, 170, 260, 360, 470, 590].forEach((r, k) => {
      const tour = angles
        .map((a, j) => {
          const x = f(1200 + r * Math.cos(a))
          const y = f(r * Math.sin(a))
          if (j === 0) return `M${x} ${y}`
          const m = (a + angles[j - 1]) / 2
          return `Q${f(1200 + r * 0.86 * Math.cos(m))} ${f(r * 0.86 * Math.sin(m))} ${x} ${y}`
        })
        .join('')
      if (k >= 3) d1 += tour
      else d2 += tour
    })
    return { d1, d2, d3: '' }
  },
  // Fil rouge.
  romance: () => {
    const a: number[][] = []
    const b: number[][] = []
    for (let t = 0; t <= 19; t += 0.04) {
      a.push([360 + 46 * t - 82 * Math.sin(t), 205 - 82 * Math.cos(t)])
      b.push([340 + 46 * t - 70 * Math.sin(t + 0.6), 225 - 70 * Math.cos(t + 0.6)])
    }
    return { d1: ligne(a), d2: ligne(b), d3: '' }
  },
  // Viseur de caméra.
  documentaire: () => {
    const [x0, y0, x1, y1, l] = [560, 60, 1140, 340, 46]
    const w = (x1 - x0) / 3
    const h = (y1 - y0) / 3
    return {
      d1: `M${x0} ${y0 + l}V${y0}H${x0 + l}M${x1 - l} ${y0}H${x1}V${y0 + l}M${x1} ${y1 - l}V${y1}H${x1 - l}M${x0 + l} ${y1}H${x0}V${y1 - l}M850 176v48M826 200h48`,
      d2: `M${f(x0 + w)} ${y0}V${y1}M${f(x0 + 2 * w)} ${y0}V${y1}M${x0} ${f(y0 + h)}H${x1}M${x0} ${f(y0 + 2 * h)}H${x1}`,
      d3: points([[x1 - 20, y0 + 20]]),
    }
  },
  // Portée et notes.
  'bande-originale': () => {
    const y = (x: number) => 110 + 60 * Math.sin((x - 300) / 170)
    const portee = [0, 1, 2, 3, 4].map((k) => ligne(pas(300, 1210, 10).map((x) => [x, y(x) + k * 24]))).join('')
    const notes = [[470, 1], [560, 3], [650, 2], [760, 0], [850, 2], [960, 4], [1050, 1], [1140, 3]].map(([x, k]) => [x, y(x) + k * 24])
    return { d1: portee, d2: notes.map(([x, yy]) => `M${x + 6} ${f(yy)}v-70`).join(''), d3: points(notes) }
  },
  // Pavillon de trompette.
  jazz: () => ({ ...alterner(pas(0, 8, 1).map((i) => ell(1060 - i * 22, 200, 30 + i * 40, 30 + i * 40, 0))), d3: '' }),
  // Pellicule (genres sans couleur propre).
  defaut: () => {
    const [a, b, t, u] = [520, 1200, 80, 300]
    return {
      d1: `M${a} ${t}H${b}M${a} ${u}H${b}` + pas(560, 1200, 170).map((x) => `M${x} ${t + 34}V${u - 34}`).join(''),
      d2: pas(a + 12, b, 36).map((x) => `M${x} ${t + 10}h16v14h-16ZM${x} ${u - 24}h16v14h-16Z`).join(''),
      d3: '',
    }
  },
}

const CACHE = new Map<string, Traces>()
function traces(cle: string): Traces {
  let t = CACHE.get(cle)
  if (!t) {
    t = MOTIFS[cle]()
    CACHE.set(cle, t)
  }
  return t
}

/**
 * Bannière décorative : le nom du genre est déjà dit ailleurs (réglages).
 * Lot U2 : avec une image importée (`utilisateurId` + `version`), l'image
 * remplace le motif ; le genre garde ses couleurs (fond sous l'image, thème).
 */
export function Banniere({
  genre,
  utilisateurId,
  version,
}: {
  genre: string | null | undefined
  utilisateurId?: string
  version?: string | null
}) {
  const cle = cleGenre(genre)
  const { d1, d2, d3 } = traces(cle)
  const image = utilisateurId && version ? urlApi(`/users/${utilisateurId}/banniere?v=${version}`) : null
  return (
    <div
      className="profil-banniere"
      aria-hidden="true"
      data-genre={cle}
      data-image={image ? '' : undefined}
      style={{ '--fond': `var(--genre-${cle}-fond)`, '--encre': `var(--genre-${cle}-encre)` } as React.CSSProperties}
    >
      {image ? (
        <img src={image} alt="" />
      ) : (
        <svg viewBox="0 0 1200 400" preserveAspectRatio="xMaxYMid slice">
          <path d={d1} className="banniere-trait" />
          <path d={d2} className="banniere-trait banniere-fin" />
          {d3 && <path d={d3} className="banniere-points" />}
        </svg>
      )}
    </div>
  )
}
