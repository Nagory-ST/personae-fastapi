'use client'

import Link from 'next/link'
import { useEffect, useMemo, useState } from 'react'
import { deplacer, Ordre, Pied, useEnvoi, useRetenir } from '@/components/Saisie'
import { api, ErreurApi, pluriel, type Genres } from '@/lib/api'

export default function PageGenres() {
  const [lue, setLue] = useState<Genres | null>(null)
  const depart = useMemo(() => lue?.genres ?? [], [lue])
  const [genres, setGenres] = useState(depart)
  const [erreur, setErreur] = useState<string | null>(null)
  const [message, setMessage] = useState('')
  const [enCours, setEnCours] = useEnvoi()
  const modifie = JSON.stringify(genres) !== JSON.stringify(depart)
  useRetenir(modifie)

  useEffect(() => {
    api<Genres>('GET', '/genres')
      .then(setLue)
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [])
  useEffect(() => setGenres(depart), [depart])

  async function envoyer() {
    if (!lue || enCours || !modifie) return
    setMessage('')
    setErreur(null)
    setEnCours(true)
    try {
      setLue(await api<Genres>('PUT', '/genres', { genres: genres.map(({ code, label }) => ({ code, label })), empreinte: lue.empreinte }))
      setMessage('Genres enregistrés. Personae les affiche déjà.')
    } catch (e) {
      setErreur((e as ErreurApi).message)
    } finally {
      setEnCours(false)
    }
  }

  return (
    <>
      <h1>Genres</h1>
      <p className="sous-titre">
        L’ordre compte : quand une œuvre a plusieurs genres, le plus haut dans cette liste donne ses couleurs à la couverture.
      </p>
      <p role="status" className={message ? 'alerte' : 'sr-only'}>
        {message}
      </p>
      {!lue && !erreur && <p>Chargement…</p>}
      {!lue && erreur && <p role="alert" className="erreur">{erreur}</p>}
      {lue && (
        <form
          onSubmit={(e) => {
            e.preventDefault()
            void envoyer()
          }}
        >
          <fieldset className="nu" disabled={enCours}>
            <ol className="panneau rangees">
              {genres.map((g, i) => {
                const nom = depart.find((d) => d.code === g.code)?.label ?? g.label
                return (
                  <li key={g.code}>
                    <span className="rang">{i + 1}</span>
                    <input
                      aria-label={`Nom du genre ${nom}`}
                      required
                      maxLength={60}
                      value={g.label}
                      onChange={(e) => setGenres(genres.map((x, j) => (j === i ? { ...x, label: e.target.value } : x)))}
                    />
                    <Link href={`/oeuvres?genre=${g.code}`}>{pluriel(g.oeuvres, 'œuvre')}</Link>
                    <span className="outils">
                      <Ordre nom={nom} i={i} total={genres.length} onDeplacer={(pas) => setGenres(deplacer(genres, i, pas))} />
                    </span>
                  </li>
                )
              })}
            </ol>
          </fieldset>
          <Pied
            modifie={modifie}
            enCours={enCours}
            erreur={erreur}
            onAnnuler={() => {
              setGenres(depart)
              setErreur(null)
            }}
          />
        </form>
      )}
    </>
  )
}
