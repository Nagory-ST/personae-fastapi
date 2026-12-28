'use client'

import Link from 'next/link'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Fiche } from '@/components/Dialogue'
import { useRetourSession } from '@/components/Garde'
import { useFiche, useRendreFocus } from '@/components/Saisie'
import { api, ErreurApi, jour, type Note, type Notes, type Tache } from '@/lib/api'
import { useFiltres } from '@/lib/filtres'

export default function PageNotes() {
  const { params, requete, filtrer, recherche, setRecherche } = useFiltres()
  const [notes, setNotes] = useState<Notes | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [message, setMessage] = useState<React.ReactNode>('')
  const [ouverte, setOuverte] = useState<Note | 'nouvelle' | null>(null)
  const [enCours, setEnCours] = useState(false)
  const tour = useRef(0)
  const etiquette = params.get('etiquette') ?? ''

  const lire = useCallback(() => {
    const moi = ++tour.current
    return api<Notes>('GET', `/notes?${requete}`)
      .then((r) => {
        if (moi !== tour.current) return
        setNotes(r)
        setErreur(null)
      })
      .catch((e: ErreurApi) => moi === tour.current && setErreur(e.message))
  }, [requete])
  useEffect(() => void lire(), [lire])
  useRetourSession(lire)
  const rendreFocus = useRendreFocus(notes)

  async function enTache(n: Note) {
    if (enCours) return
    setEnCours(true)
    setMessage('')
    try {
      const t = await api<Tache>('POST', `/notes/${n.id}/tache`, { empreinte: n.empreinte })
      setMessage(
        <>
          Tâche créée dans « À faire ». <Link href={`/taches?tache=${t.id}`}>La compléter</Link>
        </>,
      )
    } catch (e) {
      setMessage((e as ErreurApi).message)
    }
    await lire()
    setEnCours(false)
  }

  return (
    <>
      <div className="tete">
        <h1>Notes et idées</h1>
        <button className="bouton plein" onClick={() => setOuverte('nouvelle')}>
          Nouvelle note
        </button>
      </div>
      <div className="filtres">
        <label className="champ large">
          <span>Titre ou texte</span>
          <input type="search" value={recherche} onChange={(e) => setRecherche(e.target.value)} />
        </label>
      </div>
      {notes && notes.etiquettes.length > 0 && (
        <div className="onglets" role="group" aria-label="Étiquette">
          {['', ...notes.etiquettes].map((e) => (
            <button key={e} aria-pressed={etiquette === e} onClick={() => filtrer('etiquette', e)}>
              {e || 'Toutes'}
            </button>
          ))}
        </div>
      )}
      <p role="status" className={message ? 'alerte' : 'sr-only'}>
        {message || (notes ? `${notes.items.length} note${notes.items.length > 1 ? 's' : ''}` : '')}
      </p>
      <p role="alert" className="erreur">
        {erreur}
      </p>
      {!notes && !erreur && <p>Chargement…</p>}
      {notes?.items.length === 0 && <p className="vide">{requete ? 'Aucune note ne correspond.' : 'Aucune note. Écrivez la première idée, à trier plus tard.'}</p>}
      <ul className="notes">
        {notes?.items.map((n) => (
          <li key={n.id} className="panneau">
            {n.etiquette && <small className="etiquette">{n.etiquette}</small>}
            <h2>
              <button className="lien" data-note={n.id} onClick={() => setOuverte(n)}>
                {n.titre}
              </button>
            </h2>
            {n.texte && <p className="texte">{n.texte}</p>}
            <div className="bas">
              <small>
                {n.auteur ? `${n.auteur}, ` : ''}
                {jour(n.creee_le)}
              </small>
              {n.tache_id ? (
                <Link href={`/taches?tache=${n.tache_id}`} aria-label={`Voir la tâche tirée de « ${n.titre} »`}>
                  Voir la tâche
                </Link>
              ) : (
                <button className="lien" aria-label={`Transformer en tâche : ${n.titre}`} onClick={() => void enTache(n)}>
                  Transformer en tâche
                </button>
              )}
            </div>
          </li>
        ))}
      </ul>
      {ouverte && (
        <FicheNote
          note={ouverte === 'nouvelle' ? undefined : ouverte}
          etiquettes={notes?.etiquettes ?? []}
          defaut={etiquette}
          onFermer={() => {
            setOuverte(null)
            void lire()
          }}
          onFait={(m) => {
            if (ouverte !== 'nouvelle') rendreFocus(`[data-note="${ouverte.id}"]`)
            setOuverte(null)
            setMessage(m)
            void lire()
          }}
        />
      )}
    </>
  )
}

type SaisieNote = Pick<Note, 'titre' | 'texte' | 'etiquette'>
const lireNote = ({ titre, texte, etiquette, empreinte }: Note) => ({ saisie: { titre, texte, etiquette }, empreinte })

function FicheNote({ note, etiquettes, defaut, onFermer, onFait }: { note?: Note; etiquettes: string[]; defaut: string; onFermer: () => void; onFait: (m: string) => void }) {
  const { s, empreinte, modifie, maj, reprendre } = useFiche<SaisieNote>(
    note ? lireNote(note) : { saisie: { titre: '', texte: null, etiquette: defaut || null } },
    (c, a) => ({ titre: `titre « ${a.titre} »`, texte: `texte « ${a.texte ?? ''} »`, etiquette: `étiquette « ${a.etiquette ?? ''} »` })[c],
    note && (async () => lireNote(await api<Note>('GET', `/notes/${note.id}`))),
  )
  return (
    <Fiche
      titre={note ? 'Note' : 'Nouvelle note'}
      modifie={modifie}
      bouton={note ? 'Enregistrer' : 'Garder la note'}
      suppression={note?.tache_id ? 'La note disparaît pour vous deux. La tâche tirée de la note est gardée.' : 'La note disparaît pour vous deux.'}
      onFermer={onFermer}
      onReprendre={reprendre}
      onEnvoyer={async () => {
        if (note) await api('PUT', `/notes/${note.id}`, { ...s, empreinte })
        else await api('POST', '/notes', s)
        onFait(note ? 'Note enregistrée.' : 'Note gardée.')
      }}
      onSupprimer={
        note &&
        (async () => {
          await api('POST', `/notes/${note.id}/supprimer`, { empreinte })
          onFait('Note supprimée.')
        })
      }
    >
      <label className="champ">
        <span>Titre</span>
        <input required autoFocus maxLength={200} value={s.titre} onChange={(e) => maj({ titre: e.target.value })} />
      </label>
      <label className="champ">
        <span>Texte</span>
        <textarea rows={8} maxLength={8000} value={s.texte ?? ''} onChange={(e) => maj({ texte: e.target.value || null })} />
      </label>
      <label className="champ">
        <span>Étiquette</span>
        <input maxLength={40} list="etiquettes" placeholder="Idée, Juridique, Société…" value={s.etiquette ?? ''} onChange={(e) => maj({ etiquette: e.target.value || null })} />
        <datalist id="etiquettes">
          {etiquettes.map((e) => (
            <option key={e} value={e} />
          ))}
        </datalist>
      </label>
    </Fiche>
  )
}
