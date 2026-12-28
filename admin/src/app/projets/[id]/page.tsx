'use client'

import Link from 'next/link'
import { useParams, useRouter } from 'next/navigation'
import { useCallback, useEffect, useState } from 'react'
import { FicheProjet, type SaisieProjet } from '@/components/FicheProjet'
import { useRetourSession } from '@/components/Garde'
import { deplacer, Ordre, useRendreFocus } from '@/components/Saisie'
import { api, ErreurApi, ETATS, pluriel, type Lot, type Projet } from '@/lib/api'

const fiche = (p: Projet) => ({ saisie: champs(p), empreinte: p.empreinte })
const ficheLot = (l: Lot) => ({ saisie: { ...champs(l), etat: l.etat }, empreinte: l.empreinte })
const champs = ({ nom, description, echeance }: SaisieProjet) => ({ nom, description, echeance })

export default function PageProjet() {
  const { id } = useParams<{ id: string }>()
  const router = useRouter()
  const [projet, setProjet] = useState<Projet | null>(null)
  const [introuvable, setIntrouvable] = useState<string | null>(null)
  const [message, setMessage] = useState('')
  const [erreur, setErreur] = useState<string | null>(null)
  const [enCours, setEnCours] = useState(false)
  const [ouverte, setOuverte] = useState<'projet' | 'nouveau' | Lot | null>(null)

  const rendreFocus = useRendreFocus(projet)
  const lire = useCallback(async () => {
    const p = await api<Projet>('GET', `/projets/${id}`)
    setProjet(p)
    return p
  }, [id])
  const relire = useCallback(() => void lire().catch((e: ErreurApi) => e.statut !== 401 && setIntrouvable(e.message)), [lire])
  useEffect(relire, [relire])
  useRetourSession(relire)

  // Supprimé ailleurs pendant une saisie : la fiche reste, l'enregistrement le dira.
  if (introuvable && !(projet && ouverte))
    return (
      <>
        <h1>Projet indisponible</h1>
        <p role="alert">{introuvable}</p>
        <p>
          <Link href="/projets">Revenir aux projets</Link>
        </p>
      </>
    )
  if (!projet) return <p role="status">Chargement…</p>

  const fait = (p: Projet, m: string) => {
    if (typeof ouverte === 'object' && ouverte) rendreFocus(`[data-lot="${ouverte.id}"]`)
    setProjet(p)
    setMessage(m)
    setErreur(null)
    setOuverte(null)
  }
  async function agir(action: () => Promise<Projet>, m: string) {
    if (enCours) return
    setEnCours(true)
    setMessage('')
    try {
      fait(await action(), m)
    } catch (e) {
      setErreur((e as ErreurApi).message)
      relire()
    } finally {
      setEnCours(false)
    }
  }
  const fermer = () => {
    setOuverte(null)
    relire()
  }
  const lus = projet.lots.map((l) => l.id)

  return (
    <>
      <p className="fil">
        <Link href="/projets">Projets</Link>
      </p>
      <div className="tete">
        <div>
          <h1>{projet.nom}</h1>
          <p className="sous-titre">
            {[projet.archive && 'Archivé', projet.lots.length ? `${projet.lots.filter((l) => l.etat === 'fait').length} sur ${pluriel(projet.lots.length, 'lot')}` : 'Aucun lot', projet.echeance].filter(Boolean).join(' · ')}
          </p>
          {projet.description && <p>{projet.description}</p>}
        </div>
        <div className="actions">
          <button className="bouton trait" disabled={enCours} onClick={() => void agir(() => api('PUT', `/projets/${id}`, { ...champs(projet), archive: !projet.archive, empreinte: projet.empreinte }), projet.archive ? 'Projet rouvert.' : 'Projet archivé. Ses lots ne sont plus proposés pour les nouvelles tâches.')}>
            {projet.archive ? 'Rouvrir' : 'Archiver'}
          </button>
          <button className="bouton trait" onClick={() => setOuverte('projet')}>
            Modifier
          </button>
          {!projet.archive && (
            <button className="bouton plein" onClick={() => setOuverte('nouveau')}>
              Ajouter un lot
            </button>
          )}
        </div>
      </div>
      <p role="status" className={message ? 'alerte' : 'sr-only'}>
        {message}
      </p>
      <p role="alert" className="erreur">
        {erreur}
      </p>

      {projet.bloquants.length > 0 && (
        <section className="bloque" aria-labelledby="bloque">
          <h2 id="bloque">Bloque l’ouverture</h2>
          <ul>
            {projet.bloquants.map((t) => (
              <li key={t.id}>
                <Link href={`/taches?tache=${t.id}`}>{t.titre}</Link>
                <small>{[t.lot, t.responsable ?? 'personne ne s’en charge'].join(' · ')}</small>
              </li>
            ))}
          </ul>
        </section>
      )}

      {projet.lots.length === 0 ? (
        <p className="vide">Aucun lot. Ajoutez la première étape de ce projet.</p>
      ) : (
        <ol className="panneau rangees lots">
          {projet.lots.map((l, i) => (
            <li key={l.id}>
              <span className="etat" data-etat={l.etat}>
                {ETATS[l.etat]}
              </span>
              <span>
                <button className="lien fort" data-lot={l.id} onClick={() => setOuverte(l)}>
                  {l.nom}
                </button>
                <small>{l.description}</small>
              </span>
              <span>
                {l.taches > 0 && <Link href={`/taches?lot=${l.id}`}>{`${l.taches_faites} sur ${pluriel(l.taches, 'tâche')}`}</Link>}
                <small>{l.echeance}</small>
              </span>
              <span className="outils">
                <Ordre nom={l.nom} i={i} total={projet.lots.length} onDeplacer={(pas) => void agir(() => api('PUT', `/projets/${id}/ordre`, { ids: deplacer(lus, i, pas), lus }), `« ${l.nom} » est en place ${i + pas + 1}.`)} />
              </span>
            </li>
          ))}
        </ol>
      )}

      {ouverte === 'projet' && (
        <FicheProjet
          titre="Modifier le projet"
          depart={fiche(projet)}
          relire={async () => fiche(await lire())}
          bouton="Enregistrer"
          suppression="Le projet disparaît pour vous deux."
          onFermer={fermer}
          onEnvoyer={async (s, empreinte) => fait(await api('PUT', `/projets/${id}`, { ...s, archive: projet.archive, empreinte }), 'Projet enregistré.')}
          onSupprimer={
            projet.lots.length
              ? undefined
              : async (empreinte) => {
                  await api('POST', `/projets/${id}/supprimer`, { empreinte })
                  router.push('/projets')
                }
          }
        />
      )}
      {ouverte === 'nouveau' && (
        <FicheProjet
          titre="Nouveau lot"
          depart={{ saisie: { nom: '', description: null, echeance: null, etat: 'a_venir' } }}
          bouton="Ajouter le lot"
          onFermer={fermer}
          onEnvoyer={async (s) => fait(await api('POST', `/projets/${id}/lots`, s), 'Lot ajouté à la fin.')}
        />
      )}
      {ouverte && typeof ouverte === 'object' && (
        <FicheProjet
          titre="Modifier le lot"
          depart={ficheLot(ouverte)}
          relire={async () => {
            const lot = (await lire()).lots.find((l) => l.id === ouverte.id)
            if (!lot) throw new ErreurApi(404, 'Ce lot n’existe plus.')
            return ficheLot(lot)
          }}
          bouton="Enregistrer"
          suppression={ouverte.taches ? `${ouverte.taches > 1 ? `Ses ${ouverte.taches} tâches restent` : 'Sa tâche reste'}, sans lot. Le lot disparaît pour vous deux.` : 'Le lot disparaît pour vous deux.'}
          onFermer={fermer}
          onEnvoyer={async (s, empreinte) => fait(await api('PUT', `/lots/${ouverte.id}`, { ...s, empreinte }), 'Lot enregistré.')}
          onSupprimer={async (empreinte) => fait(await api('POST', `/lots/${ouverte.id}/supprimer`, { empreinte }), 'Lot supprimé.')}
        />
      )}
    </>
  )
}
