'use client'

import Link from 'next/link'
import { useParams, useRouter, useSearchParams } from 'next/navigation'
import { useEffect, useState } from 'react'
import { MettreALaCorbeille } from '@/components/Dialogue'
import { FormulaireOeuvre } from '@/components/FormulaireOeuvre'
import { useEtat } from '@/components/Garde'
import { api, ErreurApi, jour, TYPES, type Fiche, type References } from '@/lib/api'

const ACTIONS: Record<string, string> = {
  oeuvre_ajoutee: 'ajout',
  oeuvre_modifiee: 'modification',
  oeuvre_corbeille: 'mise à la corbeille',
  oeuvre_restauree: 'restauration',
}
const quand = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium', timeStyle: 'short' })

export default function Modifier() {
  const { id } = useParams<{ id: string }>()
  const router = useRouter()
  const etat = useEtat()
  const nouvelle = useSearchParams().get('ajoutee')
  const [fiche, setFiche] = useState<Fiche | null>(null)
  const [references, setReferences] = useState<References | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [message, setMessage] = useState('')
  const [confirmer, setConfirmer] = useState(false)
  const [ids] = useState([id])

  useEffect(() => {
    Promise.all([api<Fiche>('GET', `/oeuvres/${id}`), api<References>('GET', '/references')])
      .then(([f, r]) => {
        setFiche(f)
        setReferences(r)
        if (nouvelle) setMessage('Œuvre ajoutée. Elle est visible dans Personae.')
      })
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [id, nouvelle])

  if (erreur)
    return (
      <>
        <h1>Œuvre indisponible</h1>
        <p role="alert">{erreur}</p>
        <p>
          <Link href="/oeuvres">Revenir aux œuvres</Link>
        </p>
      </>
    )
  if (!fiche || !references) return <p role="status">Chargement…</p>

  return (
    <>
      <p className="fil">
        <Link href="/oeuvres">Œuvres</Link>
      </p>
      <div className="tete">
        <div>
          <h1>{fiche.titre}</h1>
          <p className="sous-titre">
            {TYPES[fiche.type]}
            {fiche.date_sortie && ` · ${Number(fiche.date_sortie.slice(0, 4))}`}
          </p>
        </div>
        {!fiche.supprimee_le && (
          <div className="actions">
            {etat?.personae_url && (
              <a className="bouton trait" href={`${etat.personae_url}/oeuvres/${fiche.slug}`} target="_blank" rel="noopener noreferrer">
                Voir sur Personae<span className="sr-only"> (nouvel onglet)</span>
              </a>
            )}
            <button className="bouton danger-trait" onClick={() => setConfirmer(true)}>
              Mettre à la corbeille
            </button>
          </div>
        )}
      </div>
      <p role="status" className={message ? 'alerte' : 'sr-only'}>
        {message}
      </p>
      {fiche.supprimee_le ? (
        <p className="alerte">
          Cette œuvre est à la corbeille et sera effacée le {jour(fiche.effacee_le!)}. Pour la modifier,{' '}
          <Link href="/corbeille">restaurez-la</Link>.
        </p>
      ) : (
        <FormulaireOeuvre
          fiche={fiche}
          references={references}
          onEnregistre={(f) => {
            setFiche(f)
            setMessage('Fiche enregistrée.')
          }}
        >
          <section className="panneau">
            <h2>Historique</h2>
            {fiche.historique.length === 0 && <p>Aucune modification depuis la console.</p>}
            <ul className="historique">
              {fiche.historique.map((h, i) => (
                <li key={i}>
                  <time dateTime={h.moment}>{quand.format(new Date(h.moment))}</time>
                  <span>
                    {h.acteur} : {h.detail ?? ACTIONS[h.action] ?? h.action}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        </FormulaireOeuvre>
      )}
      {confirmer && (
        <MettreALaCorbeille ids={ids} titre={`« ${fiche.titre} »`} onFermer={() => setConfirmer(false)} onFait={() => router.push('/corbeille')} />
      )}
    </>
  )
}
