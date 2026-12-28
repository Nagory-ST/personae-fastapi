/** Fenêtre de confirmation : `<dialog>` natif (focus piégé, Échap, retour du focus). */

'use client'

import { useEffect, useId, useLayoutEffect, useRef, useState } from 'react'
import { api, ErreurApi, jour, pluriel, type Impact } from '@/lib/api'

export function Dialogue({
  titre,
  onFermer,
  children,
}: {
  titre: string
  onFermer: () => void
  children: React.ReactNode
}) {
  const id = useId()
  const ref = useRef<HTMLDialogElement>(null)
  // `Layout` : la fermeture passe AVANT le retrait du DOM, seule façon pour le
  // navigateur de rendre le focus au bouton qui a ouvert la fenêtre.
  useLayoutEffect(() => {
    const d = ref.current
    d?.showModal()
    return () => d?.close()
  }, [])
  return (
    <dialog ref={ref} aria-labelledby={id} onCancel={onFermer} className="dialogue">
      <h2 id={id}>{titre}</h2>
      {children}
    </dialog>
  )
}

/** Annonce ce qui va disparaître AVANT de mettre à la corbeille. */
export function MettreALaCorbeille({
  ids,
  titre,
  onFermer,
  onFait,
}: {
  ids: string[]
  titre: string
  onFermer: () => void
  onFait: () => void
}) {
  const [impact, setImpact] = useState<Impact | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [enCours, setEnCours] = useState(false)

  useEffect(() => {
    api<Impact>('POST', '/oeuvres/impact', { ids })
      .then(setImpact)
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [ids])

  async function confirmer() {
    setEnCours(true)
    try {
      await api('POST', '/oeuvres/corbeille', { ids })
      onFait()
    } catch (e) {
      setErreur((e as ErreurApi).message)
      setEnCours(false)
    }
  }

  return (
    <Dialogue titre={`Mettre ${titre} à la corbeille ?`} onFermer={onFermer}>
      {!impact && !erreur && <p role="status">Calcul des conséquences…</p>}
      {impact && (
        <>
          <p>
            {ids.length > 1 ? 'Ces œuvres disparaissent' : 'Elle disparaît'} de Personae tout de suite, avec{' '}
            {pluriel(impact.avis, 'avis', 'avis')} et{' '}
            {pluriel(impact.collections, 'entrée de collection', 'entrées de collection')}.
          </p>
          {impact.personnes.length > 0 && (
            <p>
              Sans autre œuvre au catalogue, {impact.personnes.length > 1 ? 'ces personnes sont masquées' : 'cette personne est masquée'}{' '}
              aussi : {impact.personnes.join(', ')}.
            </p>
          )}
          <p>
            Tout peut être restauré jusqu’au <strong>{jour(impact.limite)}</strong>. Ensuite, l’effacement est
            définitif.
          </p>
          {impact.epingles > 0 && (
            <p>
              Seule exception : {pluriel(impact.epingles, 'épingle')} en vitrine{' '}
              {impact.epingles > 1 ? 'seront retirées et ne reviendront' : 'sera retirée et ne reviendra'} pas.
            </p>
          )}
        </>
      )}
      <p role="alert" className="erreur">
        {erreur}
      </p>
      <div className="actions">
        <button type="button" className="bouton trait" onClick={onFermer}>
          Annuler
        </button>
        <button type="button" className="bouton danger" disabled={!impact || enCours} onClick={confirmer}>
          Mettre à la corbeille
        </button>
      </div>
    </Dialogue>
  )
}

/** Une action de modération : ce qu'elle fait, puis un motif obligatoire. */
export function AvecMotif({
  titre,
  explication,
  lecteur,
  bouton,
  danger = false,
  onEnvoyer,
  onFermer,
}: {
  titre: string
  explication: string
  /** Qui lira le motif : à dire AVANT de l'écrire. */
  lecteur: string
  bouton: string
  danger?: boolean
  onEnvoyer: (motif: string) => Promise<void>
  onFermer: () => void
}) {
  const [motif, setMotif] = useState('')
  const [erreur, setErreur] = useState<string | null>(null)
  const [enCours, setEnCours] = useState(false)
  return (
    <Dialogue titre={titre} onFermer={onFermer}>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          setErreur(null)
          setEnCours(true)
          onEnvoyer(motif).catch((x: ErreurApi) => {
            setErreur(x.message)
            setEnCours(false)
          })
        }}
      >
        <p>{explication}</p>
        <label className="champ">
          <span>Motif</span>
          <textarea required autoFocus rows={3} minLength={3} maxLength={500} value={motif} onChange={(e) => setMotif(e.target.value)} />
          <small>{lecteur}</small>
        </label>
        <p role="alert" className="erreur">
          {erreur}
        </p>
        <div className="actions">
          <button type="button" className="bouton trait" onClick={onFermer}>
            Annuler
          </button>
          <button className={danger ? 'bouton danger' : 'bouton plein'} disabled={enCours}>
            {bouton}
          </button>
        </div>
      </form>
    </Dialogue>
  )
}
