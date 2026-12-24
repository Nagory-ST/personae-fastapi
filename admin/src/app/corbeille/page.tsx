'use client'

import Link from 'next/link'
import { useCallback, useEffect, useState } from 'react'
import { Dialogue } from '@/components/Dialogue'
import { api, ErreurApi, jour, pluriel, TYPES, type Ligne, type PageOeuvres } from '@/lib/api'

const restants = (d: string) => Math.max(0, Math.ceil((new Date(d).getTime() - Date.now()) / 86_400_000))

export default function Corbeille() {
  const [numero, setNumero] = useState(1)
  const [page, setPage] = useState<PageOeuvres | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [message, setMessage] = useState('')
  const [effacer, setEffacer] = useState<Ligne | null>(null)

  const lire = useCallback(() => {
    api<PageOeuvres>('GET', `/oeuvres?corbeille=true&page=${numero}`)
      .then((r) => {
        // Dernière ligne de la page restaurée ou effacée : reculer d'une page.
        if (!r.items.length && r.total) setNumero(Math.ceil(r.total / 25))
        else setPage(r)
      })
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [numero])
  useEffect(lire, [lire])

  async function restaurer(o: Ligne) {
    setErreur(null)
    try {
      await api('POST', '/oeuvres/restaurer', { ids: [o.id] })
      setMessage(`« ${o.titre} » est de retour dans Personae.`)
    } catch (e) {
      setErreur((e as ErreurApi).message)
    }
    lire()
  }

  return (
    <>
      <h1>Corbeille</h1>
      <p className="sous-titre">Invisible dans Personae. Effacement définitif et automatique au bout de 30 jours.</p>
      <p role="status" className={message ? 'alerte' : 'sr-only'}>
        {message}
      </p>
      <p role="alert" className="erreur">
        {erreur}
      </p>
      {page?.items.length === 0 && (
        <p className="vide">
          La corbeille est vide. <Link href="/oeuvres">Voir les œuvres</Link>
        </p>
      )}
      {page && page.items.length > 0 && (
        <div className="tableau" role="region" aria-label="Œuvres à la corbeille" tabIndex={0}>
          <table>
            <thead>
              <tr>
                <th scope="col">Titre</th>
                <th scope="col">Type</th>
                <th scope="col" className="n">Avis</th>
                <th scope="col" className="n">Collections</th>
                <th scope="col">Effacée le</th>
                <th scope="col">Actions</th>
              </tr>
            </thead>
            <tbody>
              {page.items.map((o) => (
                <tr key={o.id}>
                  <td>
                    <strong>{o.titre}</strong> <small>{o.annee}</small>
                  </td>
                  <td>{TYPES[o.type]}</td>
                  <td className="n">{o.avis}</td>
                  <td className="n">{o.collections}</td>
                  <td>
                    {jour(o.effacee_le!)} <small>dans {pluriel(restants(o.effacee_le!), 'jour')}</small>
                  </td>
                  <td>
                    <span className="actions">
                      <button className="bouton trait" onClick={() => restaurer(o)} aria-label={`Restaurer ${o.titre}`}>
                        Restaurer
                      </button>
                      <button className="bouton danger-trait" onClick={() => setEffacer(o)} aria-label={`Effacer ${o.titre}`}>
                        Effacer
                      </button>
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {page && page.total > 25 && (
        <nav className="pages" aria-label="Pages">
          <button className="bouton trait" disabled={numero <= 1} onClick={() => setNumero(numero - 1)}>
            Précédente
          </button>
          <button className="bouton trait" disabled={numero * 25 >= page.total} onClick={() => setNumero(numero + 1)}>
            Suivante
          </button>
        </nav>
      )}
      {effacer && (
        <Effacer
          oeuvre={effacer}
          onFermer={() => setEffacer(null)}
          onFait={() => {
            setMessage(`« ${effacer.titre} » est effacée définitivement.`)
            setEffacer(null)
            lire()
          }}
        />
      )}
    </>
  )
}

function Effacer({ oeuvre, onFermer, onFait }: { oeuvre: Ligne; onFermer: () => void; onFait: () => void }) {
  const [code, setCode] = useState('')
  const [erreur, setErreur] = useState<string | null>(null)
  const [enCours, setEnCours] = useState(false)
  return (
    <Dialogue titre={`Effacer « ${oeuvre.titre} » définitivement ?`} onFermer={onFermer}>
      <form
        onSubmit={async (e) => {
          e.preventDefault()
          setErreur(null)
          setEnCours(true)
          try {
            await api('POST', `/oeuvres/${oeuvre.id}/effacer`, { code })
            onFait()
          } catch (x) {
            setErreur((x as ErreurApi).message)
            setCode('')
            setEnCours(false)
          }
        }}
      >
        <p>
          La fiche, {pluriel(oeuvre.avis, 'avis', 'avis')} et{' '}
          {pluriel(oeuvre.collections, 'entrée de collection', 'entrées de collection')} seront supprimés.{' '}
          <strong>Rien ne pourra les ramener.</strong>
        </p>
        <label className="champ">
          <span>Code à 6 chiffres de votre application</span>
          <input className="code" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" title="6 chiffres" required value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))} />
        </label>
        <p role="alert" className="erreur">
          {erreur}
        </p>
        <div className="actions">
          <button type="button" className="bouton trait" onClick={onFermer}>
            Annuler
          </button>
          <button className="bouton danger" disabled={enCours}>
            Effacer définitivement
          </button>
        </div>
      </form>
    </Dialogue>
  )
}
