/**
 * Bande de navigation (lot X, 21/12/2026), d'après les planches « Interface »
 * v4 à v7 validées par Kévin.
 *
 * Une bande d'un seul tenant, le menu au centre, et une seule animation : une
 * vague de proximité qui suit la souris sur toute la longueur (références :
 * effets de proximité de Codrops et GSAP, agrandissement du Dock du Mac), dans
 * l'une des quatre ambiances :
 *   cinéma   pellicule ; une lampe suit la souris et révèle les images,
 *   musique  spectre posé au bord ; les colonnes sautent, les crêtes retombent,
 *   lecture  rayonnage ; les dos de livres se soulèvent en vague,
 *   séries   mur d'écrans ; ils s'allument comme un vieux poste.
 *
 * Le motif est calculé côté navigateur, à la longueur réelle de la bande
 * (rien au rendu serveur : pas de décalage d'hydratation). Chaque élément
 * porte sa position `--a` (en px depuis le centre) ; la bande porte `--x` (la
 * souris, même repère) et `--f` (présence de la souris, 0 à 1). La feuille de
 * style en déduit la proximité de chaque élément.
 *
 * Mouvement réduit : rien ne bouge. Sans souris (téléphone, tablette) : les
 * liens passent dans la barre d'onglets et la vague avance avec le défilement.
 */

'use client'

import Link from 'next/link'
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import type { Ambiance, PositionBarre } from '@/lib/types'

export type EntreeBande = {
  href: string
  libelle: string
  actif: boolean
  sous?: { href: string; libelle: string; vignette: Vignette }[]
}

type Vignette =
  | 'films'
  | 'series'
  | 'livres'
  | 'musique'
  | 'catalogue'
  | 'a-decouvrir'
  | 'terminees'
  | 'abandonnees'
  | 'coups-de-coeur'

/* --------------------------------------------------------------------------
 * Motif
 * ------------------------------------------------------------------------ */

/** Générateur pseudo-aléatoire à graine : le même motif à chaque affichage. */
function graine(n: number) {
  return () => {
    n = (n + 0x6d2b79f5) | 0
    let t = Math.imul(n ^ (n >>> 15), 1 | n)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

/** Petites scènes de la pellicule et des écrans (repère 150 × 32). */
const SCENES = [
  '<rect x="0" y="20" width="150" height="12" fill="#2a2540"/><path d="M6 20V9h10v11M20 20V4h12v16M36 20v-8h8v8M48 20V7h14v13M66 20V12h9v8M80 20V2h11v18M96 20v-9h12v9M112 20V6h10v14M126 20v-7h16v7" fill="#3d3656"/><circle cx="118" cy="6" r="2" fill="#8f7f95"/>',
  '<circle cx="104" cy="11" r="6" fill="#6b5560"/><path d="M0 32 30 10l18 14 22-20 30 28Z" fill="#3a3552"/><path d="M60 32l28-16 24 16Z" fill="#2c2944"/>',
  '<circle cx="40" cy="12" r="5" fill="#8f7f95" opacity=".7"/><path d="M0 20h150v12H0Z" fill="#26304a"/><path d="M0 23q6-3 12 0t12 0 12 0 12 0 12 0 12 0 12 0 12 0 12 0 12 0 12 0 12 0 12 0M0 28q6-3 12 0t12 0 12 0 12 0 12 0 12 0 12 0 12 0 12 0 12 0 12 0 12 0 12 0" stroke="#3d4a66" fill="none"/>',
  '<path d="M78 6a10 10 0 1 0 8 16a8 8 0 1 1-8-16Z" fill="#8f7f95" opacity=".75"/><g fill="#8f7f95" opacity=".6"><circle cx="20" cy="8" r="1"/><circle cx="44" cy="20" r="1"/><circle cx="120" cy="10" r="1"/><circle cx="132" cy="24" r="1"/><circle cx="104" cy="26" r="1"/></g>',
  '<rect y="16" width="150" height="16" fill="#2a2540"/><path d="M60 32 74 16h2l14 16Z" fill="#3a3552"/><path d="M75 18v3M75 24v4" stroke="#8f7f95"/><path d="M0 16h150" stroke="#4a3f5c"/>',
  '<path d="M0 26h150v6H0Z" fill="#26304a"/><path d="M38 26l3-16h6l3 16Z" fill="#3d3656"/><rect x="40" y="6" width="8" height="4" fill="#8f7f95"/><path d="M48 8 120 2v12Z" fill="#8f7f95" opacity=".18"/>',
]

const TEINTES_DOS = ['#3a3552', '#2f3a55', '#46324a', '#3b3046', '#2a3b4a']

type Piece = { cle: string; classe: string; style: React.CSSProperties; scene?: string; enfants?: 'barre' | 'dos' }

/**
 * Pièces du motif sur une demi-longueur `demi` (px), de part et d'autre du
 * centre. `--a` place la pièce le long de l'axe (px depuis le centre, bord
 * gauche ou haut) ; `--i` est le point dont on mesure la proximité à la souris.
 */
function motif(ambiance: Ambiance, horizontal: boolean, demi: number): Piece[] {
  const alea = graine((horizontal ? 7 : 13) + ambiance.length * 101)
  const out: Piece[] = []
  const pose = (cle: string, classe: string, a: number, centre: number, style: React.CSSProperties = {}) =>
    out.push({ cle, classe, style: { ...style, ['--a' as string]: `${a}px`, ['--i' as string]: centre.toFixed(1) } })

  if (ambiance === 'cinema') {
    for (let a = -demi, k = 0; a < demi; a += 14, k++) {
      pose(`p${k}`, 'perf perf-1', a + 3, a + 7)
      pose(`q${k}`, 'perf perf-2', a + 3, a + 7)
    }
    const pas = horizontal ? 128 : 62
    for (let a = -demi + 6, k = 0; a + pas < demi; a += pas, k++) {
      out.push({
        cle: `i${k}`,
        classe: 'image',
        scene: SCENES[(k * 5) % SCENES.length],
        style: { ['--a' as string]: `${a}px`, ['--i' as string]: (a + pas / 2).toFixed(1) },
      })
    }
  } else if (ambiance === 'musique') {
    for (let a = -demi, k = 0; a < demi; a += 5, k++) {
      out.push({
        cle: `c${k}`,
        classe: 'col',
        enfants: 'barre',
        style: {
          ['--a' as string]: `${a}px`,
          ['--i' as string]: (a + 1.5).toFixed(1),
          ['--b' as string]: (0.1 + 0.22 * (0.5 + 0.5 * alea())).toFixed(2),
          ['--v' as string]: (0.55 + 0.45 * alea()).toFixed(2),
          ['--t' as string]: `${260 + Math.round(alea() * 260)}ms`,
          ['--r' as string]: `-${Math.round(alea() * 500)}ms`,
        },
      })
    }
  } else if (ambiance === 'lecture') {
    for (let a = -demi, k = 0; a < demi; k++) {
      const ep = [6, 7, 8, 9, 10, 12][Math.floor(alea() * 6)]
      const lg = horizontal ? 22 + Math.floor(alea() * 15) : 64 + Math.floor(alea() * 37)
      out.push({
        cle: `d${k}`,
        classe: 'dos',
        enfants: 'dos',
        style: {
          ['--a' as string]: `${a}px`,
          ['--i' as string]: (a + ep / 2).toFixed(1),
          ['--ep' as string]: `${ep}px`,
          ['--lg' as string]: `${lg}px`,
          background: TEINTES_DOS[Math.floor(alea() * TEINTES_DOS.length)],
        },
      })
      a += ep + 1 + (alea() < 0.05 ? 5 : 0)
    }
  } else {
    const pas = horizontal ? 46 : 34
    for (let a = -demi, k = 0; a + pas < demi; a += pas, k++) {
      // Noms de classe écrits en entier (Tailwind retire ceux qu'il ne voit pas).
      const colonnes = horizontal ? ['ecran'] : ['ecran ecran-0', 'ecran ecran-1']
      for (const [c, classe] of colonnes.entries()) {
        out.push({
          cle: `e${k}-${c}`,
          classe,
          scene: SCENES[Math.floor(alea() * SCENES.length)],
          style: { ['--a' as string]: `${a}px`, ['--i' as string]: (a + (horizontal ? 20 : 14)).toFixed(1) },
        })
      }
    }
  }
  return out
}

/* --------------------------------------------------------------------------
 * Vignettes des sous-menus (40 × 26, trait à l'encre courante)
 * ------------------------------------------------------------------------ */

const VIGNETTES: Record<Vignette, string> = {
  films: '<path d="M5 6h30v5a2.5 2.5 0 0 0 0 5v5H5v-5a2.5 2.5 0 0 0 0-5Z"/><path d="M28 8v11" stroke-dasharray="2 2"/>',
  series: '<rect x="7" y="9" width="26" height="14"/><path d="M7 4h26v5H7Z"/><path d="M13 4l-3 5M20 4l-3 5M27 4l-3 5"/>',
  livres: '<path d="M4 7c5-2 11-2 16 1c5-3 11-3 16-1v15c-5-2-11-2-16 1c-5-3-11-3-16-1Z"/><path d="M20 8v15"/>',
  musique: '<circle cx="20" cy="13" r="10"/><circle cx="20" cy="13" r="5.5" stroke-width=".8"/><circle cx="20" cy="13" r="1.8" fill="currentColor"/>',
  catalogue: '<rect x="8" y="3" width="10" height="9"/><rect x="22" y="3" width="10" height="9"/><rect x="8" y="14" width="10" height="9"/><rect x="22" y="14" width="10" height="9"/>',
  'a-decouvrir': '<path d="M14 3h12v20l-6-5-6 5Z"/>',
  terminees: '<rect x="8" y="15" width="24" height="7"/><rect x="10" y="9" width="20" height="6"/><rect x="12" y="4" width="16" height="5"/>',
  abandonnees: '<path d="M4 7c5-2 11-2 16 1c5-3 11-3 16-1v15c-5-2-11-2-16 1c-5-3-11-3-16-1Z"/><path d="M9 22 31 4"/>',
  'coups-de-coeur': '<path d="M20 22c-7-5-11-8.5-11-12.5a5 5 0 0 1 11-1.8a5 5 0 0 1 11 1.8c0 4-4 7.5-11 12.5Z"/>',
}

function VignetteSvg({ nom }: { nom: Vignette }) {
  return (
    <svg
      className="vignette"
      width="40"
      height="26"
      viewBox="0 0 40 26"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      aria-hidden="true"
      dangerouslySetInnerHTML={{ __html: VIGNETTES[nom] }}
    />
  )
}

const CHIFFRES_ROMAINS = ['I', 'II', 'III', 'IV', 'V']

/** Sous-menu habillé selon l'ambiance : ticket, pochette, sommaire, liste d'épisodes. */
function SousMenu({ ambiance, entree }: { ambiance: Ambiance; entree: EntreeBande }) {
  const sous = entree.sous ?? []
  const lignes = sous.map((s, k) => (
    <li key={s.href} style={{ ['--k' as string]: k }}>
      <Link href={s.href} className="sm-lien">
        {ambiance === 'musique' && <span className="sm-num" aria-hidden="true">{k + 1}</span>}
        {ambiance === 'series' && <span className="sm-num" aria-hidden="true">É{k + 1}</span>}
        <VignetteSvg nom={s.vignette} />
        <span>{s.libelle}</span>
        {ambiance === 'cinema' && <span className="sm-fleche" aria-hidden="true">→</span>}
        {ambiance === 'lecture' && (
          <>
            <span className="sm-points" aria-hidden="true" />
            <span className="sm-chap" aria-hidden="true">{CHIFFRES_ROMAINS[k]}</span>
          </>
        )}
      </Link>
    </li>
  ))
  const tete = {
    cinema: (
      <div className="sm-tete">
        <span className="sm-titre">{entree.libelle}</span>
        <span className="sm-mentions" aria-hidden="true">
          <span>Personae</span>
          <span>séance libre</span>
        </span>
      </div>
    ),
    musique: (
      <div className="sm-tete">
        <span className="sm-sur" aria-hidden="true">Face A</span>
        <span className="sm-titre">{entree.libelle}</span>
      </div>
    ),
    lecture: (
      <div className="sm-tete">
        <span className="sm-titre">{entree.libelle}</span>
        <span className="sm-sur" aria-hidden="true">Sommaire</span>
      </div>
    ),
    series: (
      <div className="sm-tete">
        <span className="sm-sur" aria-hidden="true">Épisodes</span>
        <span className="sm-titre">{entree.libelle}</span>
      </div>
    ),
  }[ambiance]
  return (
    <div className="sous-menu">
      {tete}
      <ul aria-label={`${entree.libelle} : raccourcis`}>{lignes}</ul>
    </div>
  )
}

/* --------------------------------------------------------------------------
 * La bande
 * ------------------------------------------------------------------------ */

export function Bande({
  ambiance,
  position,
  entrees,
  attente = false,
}: {
  ambiance: Ambiance
  position: PositionBarre
  entrees: EntreeBande[]
  /** Réglages pas encore lus : le motif reste caché, le menu est déjà là. */
  attente?: boolean
}) {
  const ref = useRef<HTMLDivElement>(null)
  const horizontal = position === 'haut' || position === 'bas'
  const [demi, setDemi] = useState(0)
  // Sous-menu refermé à la touche Échap, jusqu'à ce que la souris ou le
  // focus quitte l'entrée.
  const [ferme, setFerme] = useState<string | null>(null)
  // Entrée sous la souris : Échap referme aussi un sous-menu ouvert au survol,
  // où que soit le focus (WCAG 1.4.13).
  const survol = useRef<string | null>(null)
  useEffect(() => {
    const echap = (ev: KeyboardEvent) => {
      if (ev.key === 'Escape' && survol.current) setFerme(survol.current)
    }
    document.addEventListener('keydown', echap)
    return () => document.removeEventListener('keydown', echap)
  }, [])

  // Longueur réelle de la bande : le motif la couvre juste.
  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    const mesurer = () => {
      const l = horizontal ? el.clientWidth : el.clientHeight
      setDemi(Math.ceil(l / 2 / 64) * 64 + 64)
    }
    mesurer()
    const obs = new ResizeObserver(mesurer)
    obs.observe(el)
    return () => obs.disconnect()
  }, [horizontal])

  // La vague : la souris (ou le défilement, sans souris) donne une cible ; la
  // bande la rejoint avec un amorti, image par image, puis s'arrête.
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const souris = window.matchMedia('(hover: hover) and (pointer: fine)')
    const calme = window.matchMedia('(prefers-reduced-motion: reduce)')
    const reduit = () => calme.matches || document.documentElement.dataset.mouvement === 'reduit'
    const cible = { x: 0, f: 0 }
    const cour = { x: 0, f: 0, xc: 0, fc: 0 }
    let image = 0
    const ecrire = () => {
      el.style.setProperty('--x', cour.x.toFixed(1))
      el.style.setProperty('--f', cour.f.toFixed(3))
      el.style.setProperty('--xc', cour.xc.toFixed(1))
      el.style.setProperty('--fc', cour.fc.toFixed(3))
    }
    const boucle = () => {
      cour.x += (cible.x - cour.x) * 0.22
      cour.f += (cible.f - cour.f) * 0.16
      // Crêtes du spectre : elles suivent plus lentement, et retombent.
      cour.xc += (cible.x - cour.xc) * 0.07
      cour.fc += (cible.f - cour.fc) * 0.045
      ecrire()
      const encore =
        Math.abs(cible.x - cour.x) > 0.3 ||
        Math.abs(cible.f - cour.f) > 0.002 ||
        Math.abs(cible.x - cour.xc) > 0.3 ||
        Math.abs(cible.f - cour.fc) > 0.002
      image = encore ? requestAnimationFrame(boucle) : 0
    }
    const relancer = () => {
      if (!image) image = requestAnimationFrame(boucle)
    }
    const depuisCentre = (cx: number, cy: number) => {
      const r = el.getBoundingClientRect()
      return horizontal ? cx - r.left - r.width / 2 : cy - r.top - r.height / 2
    }
    const bouger = (e: PointerEvent) => {
      if (e.pointerType !== 'mouse' || reduit()) return
      cible.x = depuisCentre(e.clientX, e.clientY)
      if (cour.f < 0.02) cour.x = cour.xc = cible.x // on entre : la vague naît sous la souris
      cible.f = 1
      el.dataset.actif = ''
      relancer()
    }
    const quitter = () => {
      cible.f = 0
      delete el.dataset.actif
      relancer()
    }
    const focus = (e: FocusEvent) => {
      if (reduit() || !(e.target instanceof HTMLElement)) return
      const r = e.target.getBoundingClientRect()
      cible.x = depuisCentre(r.left + r.width / 2, r.top + r.height / 2)
      cible.f = 1
      relancer()
    }
    const defiler = () => {
      if (souris.matches || reduit() || !horizontal) return
      // Aller-retour d'un bout à l'autre, sans saut quand on arrive au bout.
      const l = el.clientWidth
      const t = (window.scrollY * 0.5) % (2 * l)
      cible.x = (t < l ? t : 2 * l - t) - l / 2
      cible.f = window.scrollY > 4 ? 0.6 : 0
      if (cour.f < 0.02) cour.x = cour.xc = cible.x
      relancer()
    }
    el.addEventListener('pointermove', bouger)
    el.addEventListener('pointerleave', quitter)
    el.addEventListener('focusin', focus)
    el.addEventListener('focusout', quitter)
    window.addEventListener('scroll', defiler, { passive: true })
    ecrire()
    return () => {
      el.removeEventListener('pointermove', bouger)
      el.removeEventListener('pointerleave', quitter)
      el.removeEventListener('focusin', focus)
      el.removeEventListener('focusout', quitter)
      window.removeEventListener('scroll', defiler)
      if (image) cancelAnimationFrame(image)
    }
  }, [horizontal])

  // Calculé une fois par ambiance, orientation et longueur, pas à chaque page.
  const elements = useMemo(() => (demi ? motif(ambiance, horizontal, demi) : []), [ambiance, horizontal, demi])

  return (
    <div
      ref={ref}
      className="bande"
      data-ambiance={ambiance}
      data-position={position}
      data-orientation={horizontal ? 'h' : 'v'}
      data-attente={attente || undefined}
    >
      <div className="bande-motif" aria-hidden="true">
        {ambiance === 'cinema' && <span className="lumiere" />}
        {elements.map((m) =>
          m.scene ? (
            m.classe.startsWith('ecran') ? (
              <span key={m.cle} className={m.classe} style={m.style}>
                <span className="allume">
                  <svg viewBox="0 0 150 32" preserveAspectRatio="xMidYMid slice" dangerouslySetInnerHTML={{ __html: `<rect width="150" height="32" fill="#22203a"/>${m.scene}` }} />
                </span>
              </span>
            ) : (
              <svg
                key={m.cle}
                className={m.classe}
                style={m.style}
                viewBox="0 0 150 32"
                preserveAspectRatio="xMidYMid slice"
                dangerouslySetInnerHTML={{ __html: `<rect width="150" height="32" fill="#1d1b30"/>${m.scene}` }}
              />
            )
          ) : (
            <span key={m.cle} className={m.classe} style={m.style}>
              {m.enfants === 'barre' && (
                <>
                  <b className="barre" />
                  <b className="crete" />
                </>
              )}
              {m.enfants === 'dos' && <b />}
            </span>
          ),
        )}
        {ambiance === 'lecture' && <span className="tablette" />}
      </div>
      <nav aria-label="Navigation principale" className="bande-nav">
        <ul>
          {entrees.map((e) => (
            <li
              key={e.href}
              className="bande-entree"
              data-ferme={ferme === e.href || undefined}
              onPointerEnter={() => {
                survol.current = e.sous ? e.href : null
              }}
              onPointerLeave={() => {
                survol.current = null
                setFerme(null)
              }}
              onBlur={(ev) => {
                if (!ev.currentTarget.contains(ev.relatedTarget as Node)) setFerme(null)
              }}
              onKeyDown={(ev) => {
                if (ev.key === 'Escape' && e.sous) {
                  setFerme(e.href)
                  ;(ev.currentTarget.querySelector('a') as HTMLElement | null)?.focus()
                }
              }}
            >
              <Link href={e.href} aria-current={e.actif ? 'page' : undefined} className="bande-lien">
                {e.libelle}
              </Link>
              {e.sous && <SousMenu ambiance={ambiance} entree={e} />}
            </li>
          ))}
        </ul>
      </nav>
      <span className="bande-grain" aria-hidden="true" />
    </div>
  )
}
