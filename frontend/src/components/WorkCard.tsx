/**
 * Carte d'œuvre — **le composant qui remplace neuf variantes** (DA §6.1).
 *
 * Les maquettes déclaraient `CollectionCard`, `DebatCard`, `FilmoCard`,
 * `NouveauteCard`, `PinnedCard`, `PrivateCard`, `RecoCard`, `ThemeCard` et
 * `TrendCard` : neuf implémentations du même objet. Neuf endroits où corriger
 * une couleur, et neuf occasions de diverger — c'est exactement ce qui a
 * produit des compteurs contradictoires d'un écran à l'autre.
 *
 * **La note affichée ici vient toujours de l'API**, jamais d'un calcul local
 * ni d'une valeur écrite en dur (CA-D3).
 */

'use client'

import Link from 'next/link'
import { useEffect, useRef, useState } from 'react'
import { formaterNote } from '@/lib/api'
import { reglagesCourants } from '@/lib/reglages'
import type { WorkBref } from '@/lib/types'
import { IconeType } from './Icon'
import { Icon } from './Icon'
import { couleursGenre, Jaquette } from './Jaquette'

type Variante = 'default' | 'compact'

export function WorkCard({
  oeuvre,
  variante = 'default',
  complement,
  rang = 0,
}: {
  oeuvre: WorkBref
  variante?: Variante
  /** Position dans la liste : décale légèrement l'apparition (plafonnée). */
  rang?: number
  /** Emplacement libre : statut de collection, rôle tenu, date de lecture… */
  complement?: React.ReactNode
}) {
  const compacte = variante === 'compact'
  // Densité « compacte » (réglage du compte) : cartes standard plus petites,
  // pour voir plus d'œuvres d'un coup d'œil.
  const serre = reglagesCourants().densite === 'compacte'
  const largeur = compacte ? 104 : serre ? 120 : 150

  return (
    <Link
      href={`/oeuvres/${oeuvre.slug}`}
      className="carte-oeuvre group flex flex-col rounded-lg"
      style={
        {
          gap: 'var(--space-2)',
          width: largeur,
          '--encre': couleursGenre(oeuvre.genre).encre,
          animationDelay: `${Math.min(rang, 10) * 35}ms`,
        } as React.CSSProperties
      }
    >
      <span className="carte-jaquette" style={{ '--largeur': `${largeur}px` } as React.CSSProperties}>
        <Jaquette
          titre={oeuvre.title}
          type={oeuvre.type}
          couverture={oeuvre.couverture}
          largeur={largeur}
        />
      </span>

      <span
        className="carte-titre font-display"
        style={{
          fontSize: compacte ? 'var(--text-ui)' : 'var(--text-heading)',
          lineHeight: 'var(--leading-title)',
          color: 'var(--color-text)',
        }}
      >
        {oeuvre.title}
      </span>

      <span
        className="flex flex-wrap items-center"
        style={{
          gap: '0 var(--space-2)',
          fontSize: 'var(--text-meta)',
          color: 'var(--color-text-secondary)',
        }}
      >
        {!compacte && <IconeType type={oeuvre.type} />}
        {/* Le type en toutes lettres : « Dune » le livre et « Dune » le film
            doivent se distinguer sans survol ni clic (retour du 17/12). */}
        <span>
          {oeuvre.type_label} · {oeuvre.release_year ?? oeuvre.date_libelle ?? '—'}
        </span>
        {/* Une note absente s'écrit « — » : ne jamais afficher 0, qui se lirait
            comme une très mauvaise note plutôt que comme une absence. */}
        {oeuvre.rating_count > 0 && (
          <span style={{ color: 'var(--color-text-accent)' }}>
            {formaterNote(oeuvre.rating_average)}
          </span>
        )}
      </span>

      {complement}
    </Link>
  )
}

/** Grille de cartes, avec l'espacement de la DA. */
export function GrilleOeuvres({
  oeuvres,
  variante,
}: {
  oeuvres: WorkBref[]
  variante?: Variante
}) {
  return (
    <div className="grille-oeuvres flex flex-wrap" style={{ gap: 'var(--space-6)' }}>
      {oeuvres.map((oeuvre, i) => (
        <WorkCard key={oeuvre.id} oeuvre={oeuvre} variante={variante} rang={i} />
      ))}
    </div>
  )
}

/**
 * Rangée horizontale défilante — sélections de l'accueil.
 *
 * Lot V : arrêt net sur chaque carte (scroll-snap) et, sur ordinateur, deux
 * flèches qui avancent d'un écran (Netflix, Apple TV, Letterboxd). Les flèches
 * n'existent que si la rangée déborde, et s'éteignent en bout de course.
 */
export function RangeeOeuvres({
  oeuvres,
  complements,
}: {
  oeuvres: WorkBref[]
  /** Contenu sous une carte, par identifiant d'œuvre (raison d'une suggestion…). */
  complements?: Record<string, React.ReactNode>
}) {
  const zone = useRef<HTMLDivElement>(null)
  const [bords, setBords] = useState({ debut: true, fin: true })

  useEffect(() => {
    const el = zone.current
    if (!el) return
    const mesurer = () =>
      setBords({
        debut: el.scrollLeft <= 2,
        fin: el.scrollLeft + el.clientWidth >= el.scrollWidth - 2,
      })
    mesurer()
    el.addEventListener('scroll', mesurer, { passive: true })
    window.addEventListener('resize', mesurer)
    return () => {
      el.removeEventListener('scroll', mesurer)
      window.removeEventListener('resize', mesurer)
    }
  }, [oeuvres])

  const defiler = (sens: 1 | -1) =>
    zone.current?.scrollBy({ left: sens * zone.current.clientWidth * 0.85, behavior: 'smooth' })

  return (
    <div className="rangee">
      <div
        ref={zone}
        className="rangee-zone sans-barre flex overflow-x-auto"
        style={{ gap: 'var(--space-5)', paddingBottom: 'var(--space-2)' }}
      >
        {oeuvres.map((oeuvre, i) => (
          <div key={oeuvre.id} style={{ flex: '0 0 auto', scrollSnapAlign: 'start' }}>
            <WorkCard oeuvre={oeuvre} rang={i} complement={complements?.[oeuvre.id]} />
          </div>
        ))}
      </div>
      {!(bords.debut && bords.fin) && (
        <>
          <button
            type="button"
            className="rangee-fleche rangee-fleche-g"
            onClick={() => defiler(-1)}
            disabled={bords.debut}
            aria-label="Œuvres précédentes"
          >
            <Icon nom="back" taille={18} />
          </button>
          <button
            type="button"
            className="rangee-fleche rangee-fleche-d"
            onClick={() => defiler(1)}
            disabled={bords.fin}
            aria-label="Œuvres suivantes"
          >
            <span style={{ display: 'inline-flex', transform: 'scaleX(-1)' }}>
              <Icon nom="back" taille={18} />
            </span>
          </button>
        </>
      )}
    </div>
  )
}
