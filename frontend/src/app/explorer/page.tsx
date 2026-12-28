/**
 * Explorer — écran 2 du scénario.
 *
 * Lot Y (21/12/2026, planche « Explorer réagencé » validée par Kévin) : le
 * domaine en grand sélecteur avec son nombre d'œuvres, une colonne de filtres
 * à gauche (genres comptés, période en histogramme des décennies), les
 * filtres actifs en puces au-dessus de la grille, tri et vue grille ou liste.
 * Références : Bandcamp et Discogs (filtres compacts et comptés), Letterboxd.
 *
 * Arborescence **plate**, comme le demande le brief : les facettes remplacent
 * les sous-catégories. Les comptes viennent de `/facettes` : chacun annonce ce
 * que la liste renverra (jamais un filtre qui mène à une liste vide).
 */

'use client'

import Link from 'next/link'
import { useSearchParams } from 'next/navigation'
import { useCallback, useEffect, useState } from 'react'
import { EtatChargement, EtatErreur, EtatVide } from '@/components/Etats'
import { useHalo } from '@/components/Halo'
import { IconeType } from '@/components/Icon'
import { Jaquette } from '@/components/Jaquette'
import { majHrefCourant, useTitrePage } from '@/components/Navigation'
import { GrilleOeuvres } from '@/components/WorkCard'
import { api, formaterNote } from '@/lib/api'
import type { Liste, WorkBref } from '@/lib/types'

type Facettes = {
  total: number
  types: { code: string; label: string; nombre: number }[]
  genres: { slug: string; label: string; nombre: number }[]
  decennies: { decennie: number; nombre: number }[]
}

const TRIS = [
  { code: 'recent', libelle: 'Plus récent' },
  { code: 'ancien', libelle: 'Plus ancien' },
  { code: 'note', libelle: 'Mieux noté' },
  { code: 'titre', libelle: 'A → Z' },
  { code: 'titre_desc', libelle: 'Z → A' },
] as const

// Libellés des domaines au pluriel, dans le sélecteur.
const PLURIELS: Record<string, string> = { film: 'Films', serie: 'Séries', book: 'Livres', album: 'Musique' }
const GENRES_VISIBLES = 8

export default function PageExplorer() {
  const [typeActif, setTypeActif] = useState<string | null>(null)
  const [genreActif, setGenreActif] = useState<string | null>(null)
  const [decennieActive, setDecennieActive] = useState<number | null>(null)
  const [tri, setTri] = useState<string>('recent')
  const [vue, setVue] = useState<'grille' | 'liste'>('grille')
  const [facettes, setFacettes] = useState<Facettes | null>(null)
  const [tousGenres, setTousGenres] = useState(false)
  const [resultat, setResultat] = useState<Liste<WorkBref> | null>(null)
  const [enSuite, setEnSuite] = useState(false)
  const [suiteEnPanne, setSuiteEnPanne] = useState<string | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [pret, setPret] = useState(false)

  const libelleGenre = facettes?.genres.find((g) => g.slug === genreActif)?.label
  useTitrePage(libelleGenre ? `Explorer · ${libelleGenre}` : 'Explorer')
  // Filtrer par genre teinte la lumière de la page à sa couleur.
  useHalo(genreActif)

  // Les filtres vivent dans l'adresse : un lien « Science-fiction » d'une
  // fiche ouvre l'exploration déjà filtrée, un retour arrière retrouve la
  // sélection, et les raccourcis de la bande (lot X) suivis depuis cette page
  // même la mettent à jour.
  const adresse = useSearchParams().toString()
  useEffect(() => {
    const q = new URLSearchParams(adresse)
    setTypeActif(q.get('type'))
    setGenreActif(q.get('genre'))
    const d = Number(q.get('decennie'))
    setDecennieActive(Number.isInteger(d) && d % 10 === 0 && d >= 1800 && d <= 2100 ? d : null)
    setTri(TRIS.some((t) => t.code === q.get('tri')) ? (q.get('tri') as string) : 'recent')
    setVue(q.get('vue') === 'liste' ? 'liste' : 'grille')
    setPret(true)
  }, [adresse])

  useEffect(() => {
    if (!pret) return
    const q = new URLSearchParams()
    if (typeActif) q.set('type', typeActif)
    if (genreActif) q.set('genre', genreActif)
    if (decennieActive) q.set('decennie', String(decennieActive))
    if (tri !== 'recent') q.set('tri', tri)
    if (vue === 'liste') q.set('vue', 'liste')
    const cible = q.toString() ? `?${q}` : window.location.pathname
    window.history.replaceState(null, '', cible)
    majHrefCourant()
  }, [pret, typeActif, genreActif, decennieActive, tri, vue, libelleGenre])

  // Comptes de la colonne de filtres. Un filtre qui n'existe plus avec les
  // autres (genre absent du domaine choisi…) est relâché, sinon la liste
  // resterait vide sans que l'on comprenne pourquoi.
  useEffect(() => {
    if (!pret) return
    const q = new URLSearchParams()
    if (typeActif) q.set('type', typeActif)
    if (genreActif) q.set('genre', genreActif)
    if (decennieActive) q.set('decennie', String(decennieActive))
    let perime = false
    api
      .get<Facettes>(`/facettes?${q}`)
      .then((f) => {
        if (perime) return
        setFacettes(f)
        if (typeActif && !f.types.some((t) => t.code === typeActif)) setTypeActif(null)
        if (genreActif && !f.genres.some((g) => g.slug === genreActif)) setGenreActif(null)
        if (decennieActive && !f.decennies.some((d) => d.decennie === decennieActive)) setDecennieActive(null)
      })
      // Sans les comptes, la liste reste utilisable : la colonne attend.
      .catch(() => {
        if (!perime) setFacettes(null)
      })
    return () => {
      perime = true
    }
  }, [pret, typeActif, genreActif, decennieActive])

  const chercher = useCallback(
    (decalage: number) => {
      const parametres = new URLSearchParams({ tri, limite: '48', decalage: String(decalage) })
      if (typeActif) parametres.set('type', typeActif)
      if (genreActif) parametres.set('genre', genreActif)
      if (decennieActive) parametres.set('decennie', String(decennieActive))
      return api.get<Liste<WorkBref>>(`/works?${parametres}`)
    },
    [typeActif, genreActif, decennieActive, tri],
  )

  useEffect(() => {
    if (!pret) return
    let perime = false
    setResultat(null)
    setSuiteEnPanne(null)
    chercher(0)
      .then((r) => {
        if (!perime) setResultat(r)
      })
      .catch((e) => setErreur(e.message))
    return () => {
      perime = true
    }
  }, [pret, chercher])

  async function voirPlus() {
    if (!resultat || enSuite) return
    setEnSuite(true)
    setSuiteEnPanne(null)
    try {
      const r = await chercher(resultat.items.length)
      // Filtre changé pendant l'attente : cette suite n'est plus la sienne.
      setResultat((x) => (x === resultat ? { ...r, items: [...x.items, ...r.items.filter((o) => !x.items.some((y) => y.id === o.id))] } : x))
    } catch (e) {
      setSuiteEnPanne((e as Error).message)
    } finally {
      setEnSuite(false)
    }
  }

  if (erreur) return <EtatErreur message={erreur} />

  // « Tout » se compte comme les autres domaines, avec le genre et la période
  // en cours : la somme des domaines (une œuvre n'a qu'un domaine).
  const domaines = facettes
    ? [{ code: '', label: 'Tout', nombre: facettes.types.reduce((n, t) => n + t.nombre, 0) }, ...facettes.types]
    : []
  const genres = facettes?.genres ?? []
  const genresMontres = tousGenres || genres.length <= GENRES_VISIBLES + 1 ? [...genres] : genres.slice(0, GENRES_VISIBLES)
  // Le genre choisi reste visible même s'il est au-delà des huit premiers.
  if (genreActif && !genresMontres.some((g) => g.slug === genreActif)) {
    const g = genres.find((x) => x.slug === genreActif)
    if (g) genresMontres.push(g)
  }
  const decennies = facettes?.decennies ?? []
  const plusHaute = Math.max(1, ...decennies.map((d) => d.nombre))
  const puces = [
    genreActif && { cle: 'genre', libelle: libelleGenre ?? genreActif, retirer: () => setGenreActif(null) },
    decennieActive && { cle: 'periode', libelle: `Années ${decennieActive}`, retirer: () => setDecennieActive(null) },
  ].filter(Boolean) as { cle: string; libelle: string; retirer: () => void }[]

  return (
    <div>
      <header className="explorer-tete">
        <h1 className="titre-page">Explorer</h1>
        {facettes && <span className="explorer-total">{facettes.total} œuvres au catalogue</span>}
        <div className="domaines" role="group" aria-label="Domaine">
          {domaines.map((d) => {
            const choisi = (typeActif ?? '') === d.code
            return (
              <button key={d.code || 'tout'} type="button" aria-pressed={choisi} onClick={() => setTypeActif(d.code || null)}>
                <span className="domaine-nom">
                  {d.code && <IconeType type={d.code} />}
                  {d.code ? (PLURIELS[d.code] ?? d.label) : d.label}
                </span>
                <small>
                  {d.nombre} œuvre{d.nombre > 1 ? 's' : ''}
                </small>
              </button>
            )
          })}
        </div>
      </header>

      <div className="explorer-corps">
        <aside className="filtres" aria-label="Filtres">
          <section>
            <h2 className="filtres-titre" id="titre-genres">
              Genre
            </h2>
            <ul className="filtres-genres" aria-labelledby="titre-genres">
              {genresMontres.map((g) => (
                <li key={g.slug}>
                  <button
                    type="button"
                    aria-pressed={g.slug === genreActif}
                    onClick={() => setGenreActif(g.slug === genreActif ? null : g.slug)}
                  >
                    <span>{g.label}</span>
                    <span className="filtre-nombre">{g.nombre}</span>
                  </button>
                </li>
              ))}
            </ul>
            {genres.length > GENRES_VISIBLES + 1 && (
              <button type="button" className="filtres-plus" aria-expanded={tousGenres} onClick={() => setTousGenres(!tousGenres)}>
                {tousGenres ? 'Moins de genres' : `Tous les genres (${genres.length})`}
              </button>
            )}
          </section>

          {decennies.length > 1 && (
            <section>
              <h2 className="filtres-titre" id="titre-periode">
                Période
              </h2>
              <div className="histogramme" role="group" aria-labelledby="titre-periode">
                {decennies.map((d) => (
                  <button
                    key={d.decennie}
                    type="button"
                    aria-pressed={d.decennie === decennieActive}
                    aria-label={`Années ${d.decennie} : ${d.nombre} œuvre${d.nombre > 1 ? 's' : ''}`}
                    title={`Années ${d.decennie} : ${d.nombre}`}
                    onClick={() => setDecennieActive(d.decennie === decennieActive ? null : d.decennie)}
                  >
                    <span style={{ height: `${Math.max(8, (d.nombre / plusHaute) * 100)}%` }} />
                  </button>
                ))}
              </div>
              <div className="histogramme-bornes" aria-hidden="true">
                <span>{decennies[0].decennie}</span>
                <span>{decennies[decennies.length - 1].decennie}</span>
              </div>
              <p className="histogramme-aide">
                {decennieActive ? `Années ${decennieActive}.` : 'Toutes les périodes.'} Une barre par décennie : cliquer pour choisir.
              </p>
            </section>
          )}
        </aside>

        <div>
          <div className="outils">
            {puces.map((p) => (
              <button key={p.cle} type="button" className="puce" onClick={p.retirer} aria-label={`Retirer le filtre ${p.libelle}`}>
                {p.libelle}
                <span aria-hidden="true">✕</span>
              </button>
            ))}
            {/* Le compteur porte sur ce qui est RÉELLEMENT affiché (défaut des
                maquettes : « 58 séries » au-dessus d'une liste vide). */}
            {/* Région d'annonce toujours présente : seul son texte change (une
                région montée au moment du changement n'est pas lue, cf. Toast). */}
            <span className="outils-compte" role="status">
              {resultat &&
                `${resultat.total} œuvre${resultat.total > 1 ? 's' : ''}${
                  typeActif || genreActif || decennieActive ? ' correspondant à ces filtres' : ' au catalogue'
                }`}
            </span>
            <label className="outils-tri">
              Trier par
              <select value={tri} onChange={(e) => setTri(e.target.value)}>
                {TRIS.map((t) => (
                  <option key={t.code} value={t.code}>
                    {t.libelle}
                  </option>
                ))}
              </select>
            </label>
            <div className="vues" role="group" aria-label="Affichage">
              <button type="button" aria-pressed={vue === 'grille'} onClick={() => setVue('grille')} aria-label="En grille">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
                  <rect x="1" y="1" width="6" height="6" rx="1" />
                  <rect x="9" y="1" width="6" height="6" rx="1" />
                  <rect x="1" y="9" width="6" height="6" rx="1" />
                  <rect x="9" y="9" width="6" height="6" rx="1" />
                </svg>
              </button>
              <button type="button" aria-pressed={vue === 'liste'} onClick={() => setVue('liste')} aria-label="En liste">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
                  <rect x="1" y="2" width="14" height="2" rx="1" />
                  <rect x="1" y="7" width="14" height="2" rx="1" />
                  <rect x="1" y="12" width="14" height="2" rx="1" />
                </svg>
              </button>
            </div>
          </div>

          {!resultat ? (
            <EtatChargement lignes={3} />
          ) : resultat.items.length === 0 ? (
            <EtatVide titre="Aucune œuvre pour ces filtres" message="Essayez un autre genre, ou élargissez le domaine." />
          ) : vue === 'grille' ? (
            <GrilleOeuvres oeuvres={resultat.items} />
          ) : (
            <ul className="liste-oeuvres">
              {resultat.items.map((o) => (
                <li key={o.id}>
                  <Link href={`/oeuvres/${o.slug}`}>
                    <Jaquette titre={o.title} type={o.type} genre={o.genre} largeur={48} hauteur={70} />
                    <span className="liste-titre">{o.title}</span>
                    <span className="liste-meta">
                      <IconeType type={o.type} /> {o.type_label} · {o.release_year ?? o.date_libelle ?? '—'}
                    </span>
                    <span className="liste-note">{o.rating_count > 0 ? formaterNote(o.rating_average) : '—'}</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
          {suiteEnPanne && (
            <p role="alert" style={{ color: 'var(--color-danger)' }}>
              {suiteEnPanne}
            </p>
          )}
          {resultat && resultat.items.length < resultat.total && (
            <button type="button" className="bouton-trait" aria-disabled={enSuite} onClick={() => void voirPlus()} style={{ marginTop: 'var(--space-6)' }}>
              {enSuite ? 'Chargement…' : `Voir d’autres œuvres (${resultat.items.length} sur ${resultat.total})`}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
