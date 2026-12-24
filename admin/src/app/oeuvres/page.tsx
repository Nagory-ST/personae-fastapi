'use client'

import Link from 'next/link'
import { useRouter, useSearchParams } from 'next/navigation'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { MettreALaCorbeille } from '@/components/Dialogue'
import { Jaquette } from '@/components/Jaquette'
import { api, ErreurApi, pluriel, TYPES, type PageOeuvres, type References } from '@/lib/api'

const PAR_PAGE = 25
const TRIS: [string, string][] = [
  ['titre', 'Titre, de A à Z'],
  ['-titre', 'Titre, de Z à A'],
  ['-annee', 'Plus récentes d’abord'],
  ['annee', 'Plus anciennes d’abord'],
  ['-modif', 'Modifiées récemment'],
]

export default function Oeuvres() {
  const router = useRouter()
  const params = useSearchParams()
  const [page, setPage] = useState<PageOeuvres | null>(null)
  const [genres, setGenres] = useState<References['genres']>([])
  const [erreur, setErreur] = useState<string | null>(null)
  const [recherche, setRecherche] = useState(params.get('q') ?? '')
  const [choix, setChoix] = useState<string[]>([])
  const [confirmer, setConfirmer] = useState(false)
  const [message, setMessage] = useState('')
  const requete = params.toString()
  const numero = Number(params.get('page') ?? 1)

  // Les filtres vivent dans l'adresse : revenir d'une fiche retrouve la liste telle quelle.
  const filtrer = useCallback(
    (cle: string, valeur: string) => {
      const p = new URLSearchParams(requete)
      if (valeur) p.set(cle, valeur)
      else p.delete(cle)
      if (cle !== 'page') p.delete('page')
      router.replace(`/oeuvres?${p}`, { scroll: cle === 'page' })
    },
    [requete, router],
  )

  const lire = useCallback(() => {
    let perime = false
    api<PageOeuvres>('GET', `/oeuvres?${requete}`)
      .then((r) => {
        if (perime) return
        if (!r.items.length && r.total) {
          filtrer('page', String(Math.ceil(r.total / PAR_PAGE)))
          return
        }
        setPage(r)
        setErreur(null)
        setChoix([])
      })
      .catch((e: ErreurApi) => !perime && setErreur(e.message))
    return () => {
      perime = true
    }
  }, [requete, filtrer])
  useEffect(lire, [lire])
  useEffect(() => {
    api<References>('GET', '/references')
      .then((r) => setGenres(r.genres))
      .catch(() => {})
  }, [])
  // L'adresse a changé sans nous (menu « Œuvres », bouton Précédent) : le champ suit.
  const q = params.get('q') ?? ''
  const envoyee = useRef(q)
  useEffect(() => {
    if (q === envoyee.current) return
    envoyee.current = q
    setRecherche(q)
  }, [q])
  useEffect(() => {
    if (recherche.trim() === envoyee.current) return
    const t = setTimeout(() => {
      envoyee.current = recherche.trim()
      filtrer('q', recherche.trim())
    }, 250)
    return () => clearTimeout(t)
  }, [recherche, filtrer])

  const type = params.get('type') ?? ''
  const toutes = page ? Object.values(page.par_type).reduce((a, b) => a + b, 0) : 0
  const pages = page ? Math.max(1, Math.ceil(page.total / PAR_PAGE)) : 1
  const titreLot = useMemo(
    () => (choix.length === 1 ? `« ${page?.items.find((o) => o.id === choix[0])?.titre} »` : `${choix.length} œuvres`),
    [choix, page],
  )

  return (
    <>
      <div className="tete">
        <h1>Œuvres</h1>
        <Link href="/oeuvres/nouvelle" className="bouton plein">
          Ajouter une œuvre
        </Link>
      </div>

      <div className="filtres">
        <label className="champ large">
          <span>Titre, personne ou année</span>
          <input type="search" value={recherche} onChange={(e) => setRecherche(e.target.value)} />
        </label>
        <label className="champ">
          <span>Genre</span>
          <select value={params.get('genre') ?? ''} onChange={(e) => filtrer('genre', e.target.value)}>
            <option value="">Tous</option>
            {genres.map((g) => (
              <option key={g.code} value={g.code}>
                {g.label}
              </option>
            ))}
          </select>
        </label>
        <label className="champ">
          <span>Trier</span>
          <select value={params.get('tri') ?? 'titre'} onChange={(e) => filtrer('tri', e.target.value)}>
            {TRIS.map(([c, l]) => (
              <option key={c} value={c}>
                {l}
              </option>
            ))}
          </select>
        </label>
        <label className="case">
          <input type="checkbox" checked={params.get('a_completer') === 'true'} onChange={(e) => filtrer('a_completer', e.target.checked ? 'true' : '')} />
          À compléter
        </label>
      </div>
      <div className="onglets" role="group" aria-label="Type">
        {[['', 'Toutes', toutes] as const, ...Object.entries(TYPES).map(([c, l]) => [c, `${l}s`, page?.par_type[c] ?? 0] as const)].map(([c, l, n]) => (
          <button key={c} aria-pressed={type === c} onClick={() => filtrer('type', c)}>
            {l} <small>{n}</small>
          </button>
        ))}
      </div>

      <p role="status" className={message ? 'alerte' : 'sr-only'}>
        {message || (page ? pluriel(page.total, 'œuvre') : '')}
      </p>
      {erreur && <p role="alert" className="erreur">{erreur}</p>}
      {choix.length > 0 && (
        <div className="lot">
          <strong>{pluriel(choix.length, 'sélectionnée')}</strong>
          <button className="bouton danger-trait" onClick={() => setConfirmer(true)}>
            Mettre à la corbeille
          </button>
        </div>
      )}

      {page && page.items.length === 0 && <p className="vide">Aucune œuvre ne correspond à ces filtres.</p>}
      {page && page.items.length > 0 && (
        <div className="tableau" role="region" aria-label="Œuvres" tabIndex={0}>
          <table>
            <thead>
              <tr>
                <th scope="col">
                  <input
                    type="checkbox"
                    aria-label="Tout sélectionner sur cette page"
                    checked={choix.length === page.items.length}
                    onChange={(e) => setChoix(e.target.checked ? page.items.map((o) => o.id) : [])}
                  />
                </th>
                <th scope="col">Titre</th>
                <th scope="col">Type</th>
                <th scope="col" className="n">Année</th>
                <th scope="col">Genre</th>
                <th scope="col" className="n">Avis</th>
                <th scope="col" className="n">Collections</th>
                <th scope="col">À compléter</th>
              </tr>
            </thead>
            <tbody>
              {page.items.map((o) => (
                <tr key={o.id} data-choisie={choix.includes(o.id) || undefined}>
                  <td>
                    <input
                      type="checkbox"
                      aria-label={`Sélectionner ${o.titre}`}
                      checked={choix.includes(o.id)}
                      onChange={(e) => setChoix(e.target.checked ? [...choix, o.id] : choix.filter((x) => x !== o.id))}
                    />
                  </td>
                  <td>
                    <Link href={`/oeuvres/${o.id}`} className="titre-ligne">
                      <span aria-hidden="true">
                        <Jaquette titre={o.titre} type={o.type} genre={o.genre} largeur={30} hauteur={44} />
                      </span>
                      <span>
                        {o.titre}
                        {o.manuelle && <small>Saisie par nous</small>}
                      </span>
                    </Link>
                  </td>
                  <td>{TYPES[o.type]}</td>
                  <td className="n">{o.annee}</td>
                  <td>{o.genre_label}</td>
                  <td className="n">{o.avis}</td>
                  <td className="n">{o.collections}</td>
                  <td>{o.manque.join(', ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {pages > 1 && (
        <nav className="pages" aria-label="Pages">
          <button className="bouton trait" disabled={numero <= 1} onClick={() => filtrer('page', numero > 2 ? String(numero - 1) : '')}>
            Précédente
          </button>
          <span>
            Page {numero} sur {pages}
          </span>
          <button className="bouton trait" disabled={numero >= pages} onClick={() => filtrer('page', String(numero + 1))}>
            Suivante
          </button>
        </nav>
      )}
      {confirmer && (
        <MettreALaCorbeille
          ids={choix}
          titre={titreLot}
          onFermer={() => setConfirmer(false)}
          onFait={() => {
            setConfirmer(false)
            setMessage(`${choix.length > 1 ? `${choix.length} œuvres mises` : 'Œuvre mise'} à la corbeille.`)
            lire()
          }}
        />
      )}
    </>
  )
}
