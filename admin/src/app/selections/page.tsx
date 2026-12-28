'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useEffect, useMemo, useState } from 'react'
import { Dialogue } from '@/components/Dialogue'
import { deplacer, Ordre, Pied, useEnvoi, useRetenir } from '@/components/Saisie'
import { api, ErreurApi, pluriel, type Selection, type Selections } from '@/lib/api'

export default function PageSelections() {
  const [lue, setLue] = useState<Selections | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const depart = useMemo(() => lue?.selections ?? [], [lue])
  const [ordre, setOrdre] = useState(depart)
  const [enCours, setEnCours] = useEnvoi()
  const [message, setMessage] = useState('')
  const [creer, setCreer] = useState(false)
  const modifie = ordre.some((s, i) => s !== depart[i])
  useRetenir(modifie)
  useEffect(() => setOrdre(depart), [depart])

  useEffect(() => {
    api<Selections>('GET', '/selections')
      .then(setLue)
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [])

  async function envoyer() {
    if (!lue || enCours || !modifie) return
    setErreur(null)
    setMessage('')
    setEnCours(true)
    try {
      setLue(await api<Selections>('PUT', '/selections', { codes: ordre.map((s) => s.code), empreinte: lue.empreinte }))
      setMessage('Ordre enregistré. L’accueil de Personae le suit déjà.')
    } catch (e) {
      setErreur((e as ErreurApi).message)
    } finally {
      setEnCours(false)
    }
  }

  return (
    <>
      <div className="tete">
        <div>
          <h1>Sélections</h1>
          <p className="sous-titre">Les parcours proposés sur l’accueil de Personae, dans cet ordre.</p>
        </div>
        <button className="bouton plein" disabled={modifie} onClick={() => setCreer(true)}>
          Créer une sélection
        </button>
      </div>
      <p role="status" className={message ? 'alerte' : 'sr-only'}>
        {message}
      </p>
      {!lue && erreur && <p role="alert" className="erreur">{erreur}</p>}
      {!lue && !erreur && <p>Chargement…</p>}
      {lue?.selections.length === 0 && <p className="vide">Aucune sélection : l’accueil n’affiche pas cette partie.</p>}
      {lue && lue.selections.length > 0 && (
        <form
          onSubmit={(e) => {
            e.preventDefault()
            void envoyer()
          }}
        >
          <ol className="panneau rangees">
            {ordre.map((s, i) => (
              <li key={s.code}>
                <span className="rang">{i + 1}</span>
                <span>
                  <Link href={`/selections/${s.code}`} className="fort">
                    {s.label}
                  </Link>
                  <small>{s.description}</small>
                </span>
                <span>
                  {pluriel(s.oeuvres, 'œuvre')}
                  <small>{!s.publiee ? 'Masquée' : s.oeuvres ? 'Publiée' : 'Publiée, mais vide : non affichée'}</small>
                </span>
                <span className="outils">
                  <Ordre nom={s.label} i={i} total={ordre.length} onDeplacer={(pas) => setOrdre(deplacer(ordre, i, pas))} />
                </span>
              </li>
            ))}
          </ol>
          <Pied
            modifie={modifie}
            enCours={enCours}
            erreur={erreur}
            onAnnuler={() => {
              setOrdre(depart)
              setErreur(null)
            }}
          />
        </form>
      )}
      {creer && <Creer onFermer={() => setCreer(false)} />}
    </>
  )
}

function Creer({ onFermer }: { onFermer: () => void }) {
  const router = useRouter()
  const [label, setLabel] = useState('')
  const [description, setDescription] = useState('')
  const [erreur, setErreur] = useState<string | null>(null)
  const [enCours, setEnCours] = useState(false)
  const fermer = () => {
    if (!(label + description).trim() || window.confirm('Fermer sans créer cette sélection ?')) onFermer()
  }
  return (
    <Dialogue titre="Créer une sélection" onFermer={fermer}>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          setErreur(null)
          setEnCours(true)
          api<Selection>('POST', '/selections', { label, description: description || null })
            .then((s) => router.push(`/selections/${s.code}`))
            .catch((x: ErreurApi) => {
              setErreur(x.message)
              setEnCours(false)
            })
        }}
      >
        <label className="champ">
          <span>Nom</span>
          <input required autoFocus maxLength={100} value={label} onChange={(e) => setLabel(e.target.value)} />
        </label>
        <label className="champ">
          <span>Phrase d’accroche</span>
          <input maxLength={300} value={description} onChange={(e) => setDescription(e.target.value)} />
        </label>
        <p>Elle reste masquée tant que vous ne la publiez pas.</p>
        <p role="alert" className="erreur">
          {erreur}
        </p>
        <div className="actions">
          <button type="button" className="bouton trait" onClick={fermer}>
            Annuler
          </button>
          <button className="bouton plein" disabled={enCours}>
            Créer
          </button>
        </div>
      </form>
    </Dialogue>
  )
}
