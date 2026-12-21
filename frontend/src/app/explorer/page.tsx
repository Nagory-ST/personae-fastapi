/**
 * Explorer — écran 2 du scénario.
 *
 * Navigation par domaine et par genre, avec des tris de facettes légers.
 * Arborescence **plate**, conformément au brief qui demande explicitement de
 * ne pas l'alourdir : les facettes remplacent les sous-catégories.
 */

'use client'

import { useSearchParams } from 'next/navigation'
import { useEffect, useState } from 'react'
import { EtatChargement, EtatErreur, EtatVide } from '@/components/Etats'
import { useHalo } from '@/components/Halo'
import { majHrefCourant, useTitrePage } from '@/components/Navigation'
import { GrilleOeuvres } from '@/components/WorkCard'
import { api } from '@/lib/api'
import type { Genre, Liste, WorkBref } from '@/lib/types'

type TypeOeuvre = { code: string; label: string }

const TRIS = [
  { code: 'recent', libelle: 'Plus récent' },
  { code: 'ancien', libelle: 'Plus ancien' },
  { code: 'note', libelle: 'Mieux noté' },
  { code: 'titre', libelle: 'A → Z' },
  { code: 'titre_desc', libelle: 'Z → A' },
] as const

export default function PageExplorer() {
  const [types, setTypes] = useState<TypeOeuvre[]>([])
  const [genres, setGenres] = useState<Genre[]>([])
  const [typeActif, setTypeActif] = useState<string | null>(null)
  const [genreActif, setGenreActif] = useState<string | null>(null)
  const [decennies, setDecennies] = useState<{ decennie: number; nombre: number }[]>([])
  const [decennieActive, setDecennieActive] = useState<number | null>(null)
  const [tri, setTri] = useState<string>('recent')
  const [resultat, setResultat] = useState<Liste<WorkBref> | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [pret, setPret] = useState(false)

  const libelleGenre = genres.find((g) => g.slug === genreActif)?.label
  useTitrePage(libelleGenre ? `Explorer · ${libelleGenre}` : 'Explorer')
  // Filtrer par genre teinte la lumière de la page à sa couleur.
  useHalo(genreActif)

  useEffect(() => {
    api.get<TypeOeuvre[]>('/types').then(setTypes).catch(() => setTypes([]))
  }, [])

  // Les filtres vivent dans l'adresse : le lien « Science-fiction » d'une
  // fiche ouvre l'exploration DÉJÀ filtrée (il ne filtrait rien avant le
  // 17/12), et un retour arrière retrouve la sélection. Lot X : relue à chaque
  // changement d'adresse, pour les raccourcis de la bande (Films, Séries…)
  // suivis depuis cette page même.
  const adresse = useSearchParams().toString()
  useEffect(() => {
    const q = new URLSearchParams(adresse)
    setTypeActif(q.get('type'))
    setGenreActif(q.get('genre'))
    const d = Number(q.get('decennie'))
    if (Number.isInteger(d) && d % 10 === 0 && d >= 1800 && d <= 2100) setDecennieActive(d)
    else setDecennieActive(null)
    setTri(TRIS.some((t) => t.code === q.get('tri')) ? (q.get('tri') as string) : 'recent')
    setPret(true)
  }, [adresse])

  useEffect(() => {
    if (!pret) return
    const q = new URLSearchParams()
    if (typeActif) q.set('type', typeActif)
    if (genreActif) q.set('genre', genreActif)
    if (decennieActive) q.set('decennie', String(decennieActive))
    if (tri !== 'recent') q.set('tri', tri)
    const cible = q.toString() ? `?${q}` : window.location.pathname
    window.history.replaceState(null, '', cible)
    majHrefCourant()
  }, [pret, typeActif, genreActif, decennieActive, tri, libelleGenre])

  // Périodes réellement présentes pour le domaine et le genre choisis : on ne
  // propose jamais une décennie qui mènerait à une liste vide.
  useEffect(() => {
    if (!pret) return
    const q = new URLSearchParams()
    if (typeActif) q.set('type', typeActif)
    if (genreActif) q.set('genre', genreActif)
    let perime = false
    api
      .get<{ decennie: number; nombre: number }[]>(`/decennies?${q}`)
      .then((liste) => {
        if (perime) return
        setDecennies(liste)
        setDecennieActive((actuelle) =>
          actuelle && liste.some((d) => d.decennie === actuelle) ? actuelle : null,
        )
      })
      .catch(() => setDecennies([]))
    return () => {
      perime = true
    }
  }, [pret, typeActif, genreActif])

  useEffect(() => {
    if (!pret) return
    // Paramètre venu de l'adresse : encodé, jamais recopié tel quel.
    const requete = typeActif ? `/genres?type=${encodeURIComponent(typeActif)}` : '/genres'
    let perime = false
    api.get<Genre[]>(requete).then((liste) => {
      // Une réponse plus lente d'un type précédent ne doit pas écraser la bonne.
      if (perime) return
      setGenres(liste)
      // Un genre qui n'existe plus dans le domaine choisi doit être relâché,
      // sinon la liste reste vide sans que l'utilisateur comprenne pourquoi.
      setGenreActif((actuel) =>
        actuel && liste.some((g) => g.slug === actuel) ? actuel : null,
      )
    })
    return () => {
      perime = true
    }
  }, [pret, typeActif])

  useEffect(() => {
    if (!pret) return
    const parametres = new URLSearchParams({ tri, limite: '48' })
    if (typeActif) parametres.set('type', typeActif)
    if (genreActif) parametres.set('genre', genreActif)
    if (decennieActive) parametres.set('decennie', String(decennieActive))
    setResultat(null)
    api
      .get<Liste<WorkBref>>(`/works?${parametres}`)
      .then(setResultat)
      .catch((e) => setErreur(e.message))
  }, [pret, typeActif, genreActif, decennieActive, tri])

  if (erreur) return <EtatErreur message={erreur} />

  return (
    <div className="flex flex-col" style={{ gap: 'var(--space-6)' }}>
      <h1 className="titre-page">Explorer</h1>

      <div className="flex flex-col" style={{ gap: 'var(--space-3)' }}>
        <Facettes
          libelle="Domaine"
          options={[{ code: '', label: 'Tout' }, ...types.map((t) => ({ code: t.code, label: t.label }))]}
          actif={typeActif ?? ''}
          onChoisir={(code) => setTypeActif(code || null)}
        />
        <Facettes
          libelle="Genre"
          options={[{ code: '', label: 'Tous' }, ...genres.map((g) => ({ code: g.slug, label: g.label }))]}
          actif={genreActif ?? ''}
          onChoisir={(code) => setGenreActif(code || null)}
        />
        {decennies.length > 1 && (
          <Facettes
            libelle="Période"
            options={[
              { code: '', label: 'Toutes' },
              ...decennies.map((d) => ({
                code: String(d.decennie),
                label: `Années ${d.decennie}`,
              })),
            ]}
            actif={decennieActive ? String(decennieActive) : ''}
            onChoisir={(code) => setDecennieActive(code ? Number(code) : null)}
          />
        )}
        <Facettes
          libelle="Trier par"
          options={TRIS.map((t) => ({ code: t.code, label: t.libelle }))}
          actif={tri}
          onChoisir={setTri}
        />
      </div>

      {/* Le compteur porte sur ce qui est RÉELLEMENT affiché, pas sur un total
          global : c'est le défaut relevé dans les maquettes (« 58 séries »
          au-dessus d'une liste vide). */}
      {resultat && (
        <p style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-secondary)' }}>
          {resultat.total} œuvre{resultat.total > 1 ? 's' : ''}
          {typeActif || genreActif || decennieActive
            ? ' correspondant à ces filtres'
            : ' au catalogue'}
        </p>
      )}

      {!resultat ? (
        <EtatChargement lignes={3} />
      ) : resultat.items.length === 0 ? (
        <EtatVide
          titre="Aucune œuvre pour ces filtres"
          message="Essayez un autre genre, ou élargissez le domaine."
        />
      ) : (
        <GrilleOeuvres oeuvres={resultat.items} />
      )}
    </div>
  )
}

function Facettes({
  libelle,
  options,
  actif,
  onChoisir,
}: {
  libelle: string
  options: { code: string; label: string }[]
  actif: string
  onChoisir: (code: string) => void
}) {
  return (
    <div className="flex flex-col md:flex-row md:items-center" style={{ gap: 'var(--space-2) var(--space-3)' }}>
      <span
        className="uppercase"
        style={{
          fontSize: 'var(--text-micro)',
          letterSpacing: 'var(--tracking-micro)',
          color: 'var(--color-text-secondary)',
          minWidth: 76,
        }}
      >
        {libelle}
      </span>
      {/* Sur téléphone, une rangée qui défile au doigt plutôt que quatre lignes
          de genres qui repoussent les résultats hors de l'écran. */}
      <div
        className="sans-barre bord-fondu flex overflow-x-auto md:flex-wrap md:pr-0 md:[mask-image:none]"
        style={{ gap: 'var(--space-2)', paddingBottom: 2 }}
      >
        {options.map((option) => {
          const choisi = option.code === actif
          return (
            <button
              key={option.code || 'tout'}
              type="button"
              onClick={() => onChoisir(option.code)}
              aria-pressed={choisi}
              className="rounded-sm border transition-colors"
              style={{
                flex: '0 0 auto',
                padding: 'var(--tag-padding)',
                fontSize: 'var(--text-meta)',
                borderColor: choisi ? 'var(--color-accent)' : 'var(--color-border)',
                color: choisi ? 'var(--color-accent)' : 'var(--color-text-secondary)',
                background: choisi ? 'var(--color-surface-glass)' : 'transparent',
              }}
            >
              {option.label}
            </button>
          )
        })}
      </div>
    </div>
  )
}
