/** Fenêtre de confirmation : `<dialog>` natif (focus piégé, Échap, retour du focus). */

'use client'

import { useEffect, useId, useLayoutEffect, useRef, useState } from 'react'
import { api, ErreurApi, jour, pluriel, type Impact } from '@/lib/api'
import { useSessionFermee } from './Garde'
import { useRetenir } from './Saisie'

export function Dialogue({
  titre,
  large = false,
  onFermer,
  children,
}: {
  titre: string
  large?: boolean
  onFermer: () => void
  children: React.ReactNode
}) {
  const id = useId()
  const ref = useRef<HTMLDialogElement>(null)
  // `Layout` : la fermeture passe AVANT le retrait du DOM, seule façon pour le
  // navigateur de rendre le focus au bouton qui a ouvert la fenêtre.
  // Une fenêtre ouverte rend inerte tout le reste, écran de connexion compris : si
  // la session expire, elle s'efface et revient ensuite, saisie intacte.
  const fermee = useSessionFermee()
  useLayoutEffect(() => {
    if (fermee) return
    const d = ref.current
    d?.showModal()
    return () => d?.close()
  }, [fermee])
  return (
    <dialog
      ref={ref}
      aria-labelledby={id}
      className={large ? 'dialogue large' : 'dialogue'}
      // C'est la page qui ferme : elle peut d'abord demander confirmation.
      onKeyDown={(e) => {
        if (e.key !== 'Escape' || e.nativeEvent.isComposing) return
        e.preventDefault()
        onFermer()
      }}
      onCancel={(e) => {
        e.preventDefault()
        onFermer()
      }}
      // Après quelques refus, le navigateur ferme sans demander (geste Retour d'Android
      // compris) : la fenêtre revient, la page décide toujours.
      onClose={() => {
        if (fermee || !ref.current || ref.current.open) return
        ref.current.showModal()
        onFermer()
      }}
    >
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
  const fermer = () => {
    if (!motif.trim() || window.confirm('Fermer sans envoyer ce motif ?')) onFermer()
  }
  const [erreur, setErreur] = useState<string | null>(null)
  const [enCours, setEnCours] = useState(false)
  return (
    <Dialogue titre={titre} onFermer={fermer}>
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
          <button type="button" className="bouton trait" onClick={fermer}>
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

/** Créer ou modifier une fiche courte sans quitter la page. */
export function Fiche({
  titre,
  modifie,
  bouton,
  suppression,
  onEnvoyer,
  onSupprimer,
  onReprendre,
  onFermer,
  children,
}: {
  titre: string
  modifie: boolean
  bouton: string
  /** Ce qui se passe si on supprime. Demandé avant, dans la même fenêtre. */
  suppression?: string
  onEnvoyer: () => Promise<void>
  onSupprimer?: () => Promise<void>
  /** Fiche changée ailleurs : repartir de la dernière version. Rend ce qu'il faut dire. */
  onReprendre?: () => Promise<string>
  onFermer: () => void
  children: React.ReactNode
}) {
  const [erreur, setErreur] = useState<string | null>(null)
  const [enCours, setEnCours] = useState(false)
  const [perimee, setPerimee] = useState(false)
  const [reprise, setReprise] = useState('')
  // `undefined` : pas encore demandé. `false` : « Garder », et le focus revient au bouton.
  const [supprimer, setSupprimer] = useState<boolean>()
  const envoyer = useRef<HTMLButtonElement>(null)
  useRetenir(modifie)
  // Le bouton « Reprendre » disparaît avec le focus : il passe au suivant logique.
  useEffect(() => {
    if (reprise && document.activeElement === document.body) envoyer.current?.focus()
  }, [reprise])

  async function faire(action: () => Promise<void>) {
    if (enCours) return
    setErreur(null)
    setPerimee(false)
    setReprise('')
    setEnCours(true)
    try {
      await action()
    } catch (e) {
      setErreur((e as ErreurApi).message)
      setPerimee((e as ErreurApi).statut === 409)
      setEnCours(false)
    }
  }
  const reprendre = async () => {
    setReprise(await onReprendre!())
    setSupprimer(false)
    setEnCours(false)
  }

  const fermer = () => {
    if (!modifie || window.confirm('Fermer sans enregistrer vos modifications ?')) onFermer()
  }

  return (
    <Dialogue titre={titre} large onFermer={fermer}>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          if (modifie) void faire(onEnvoyer)
        }}
      >
        {children}
        <p role="alert" className="erreur">
          {erreur}
        </p>
        {perimee && onReprendre && (
          <button type="button" className="bouton trait" onClick={() => void faire(reprendre)}>
            Reprendre la dernière version et garder ma saisie
          </button>
        )}
        <p role="status" className={reprise ? 'alerte' : 'sr-only'}>
          {reprise}
        </p>
        {supprimer && onSupprimer ? (
          <div className="alerte">
            <p>{suppression}</p>
            <div className="actions">
              <button type="button" autoFocus className="bouton trait" onClick={() => setSupprimer(false)}>
                Garder
              </button>
              <button type="button" className="bouton danger" disabled={enCours} onClick={() => void faire(onSupprimer)}>
                Supprimer définitivement
              </button>
            </div>
          </div>
        ) : (
          <div className="actions">
            {onSupprimer && (
              <button type="button" autoFocus={supprimer === false} className="bouton danger-trait a-gauche" onClick={() => setSupprimer(true)}>
                Supprimer
              </button>
            )}
            <button type="button" className="bouton trait" onClick={fermer}>
              Fermer
            </button>
            <button ref={envoyer} className="bouton plein" disabled={enCours} aria-disabled={!modifie}>
              {bouton}
            </button>
          </div>
        )}
      </form>
    </Dialogue>
  )
}
