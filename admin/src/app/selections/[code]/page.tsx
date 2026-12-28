'use client'

import Link from 'next/link'
import { useParams, useRouter } from 'next/navigation'
import { useEffect, useMemo, useState } from 'react'
import { Chercheur } from '@/components/Chercheur'
import { Dialogue } from '@/components/Dialogue'
import { deplacer, Historique, Ordre, Pied, quitterLigne, useEnvoi, useRetenir } from '@/components/Saisie'
import { api, ErreurApi, oeuvresPour, pluriel, TYPES, type OeuvreRangee, type Selection } from '@/lib/api'

const ACTIONS = { selection_creee: 'création' }
const depuis = (s: Selection | null) => ({
  label: s?.label ?? '',
  description: s?.description ?? '',
  publiee: s?.publiee ?? false,
  oeuvres: s?.oeuvres ?? [],
})

export default function PageSelection() {
  const { code } = useParams<{ code: string }>()
  const router = useRouter()
  const [lue, setLue] = useState<Selection | null>(null)
  const [introuvable, setIntrouvable] = useState<string | null>(null)
  const depart = useMemo(() => depuis(lue), [lue])
  const [s, setS] = useState(depart)
  const [erreur, setErreur] = useState<string | null>(null)
  const [message, setMessage] = useState('')
  const [enCours, setEnCours] = useEnvoi()
  const [supprimer, setSupprimer] = useState(false)
  const modifie = JSON.stringify(s) !== JSON.stringify(depart)
  useRetenir(modifie)

  useEffect(() => {
    api<Selection>('GET', `/selections/${encodeURIComponent(code)}`)
      .then(setLue)
      .catch((e: ErreurApi) => setIntrouvable(e.message))
  }, [code])
  useEffect(() => setS(depart), [depart])

  async function envoyer() {
    if (!lue || enCours || !modifie) return
    setMessage('')
    setErreur(null)
    setEnCours(true)
    try {
      const r = await api<Selection>('PUT', `/selections/${code}`, {
        label: s.label,
        description: s.description || null,
        publiee: s.publiee,
        oeuvres: s.oeuvres.map((o) => o.id),
        empreinte: lue.empreinte,
      })
      setLue(r)
      setMessage(
        !r.publiee
          ? 'Sélection enregistrée, masquée sur l’accueil.'
          : r.oeuvres.some((o) => !o.corbeille)
            ? 'Sélection enregistrée. Elle est sur l’accueil de Personae.'
            : 'Sélection enregistrée. Elle apparaîtra sur l’accueil dès qu’elle aura une œuvre.',
      )
    } catch (e) {
      setErreur((e as ErreurApi).message)
    } finally {
      setEnCours(false)
    }
  }

  if (introuvable)
    return (
      <>
        <h1>Sélection indisponible</h1>
        <p role="alert">{introuvable}</p>
        <p>
          <Link href="/selections">Revenir aux sélections</Link>
        </p>
      </>
    )
  if (!lue) return <p role="status">Chargement…</p>

  return (
    <>
      <p className="fil">
        <Link href="/selections">Sélections</Link>
      </p>
      <div className="tete">
        <h1>{lue.label}</h1>
        <button className="bouton danger-trait" onClick={() => setSupprimer(true)}>
          Supprimer la sélection
        </button>
      </div>
      <p role="status" className={message ? 'alerte' : 'sr-only'}>
        {message}
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          void envoyer()
        }}
      >
        <fieldset className="edition" disabled={enCours}>
          <div className="edition-corps">
            <section className="panneau">
              <h2>Texte</h2>
              <label className="champ">
                <span>Nom</span>
                <input required maxLength={100} value={s.label} onChange={(e) => setS({ ...s, label: e.target.value })} />
              </label>
              <label className="champ">
                <span>Phrase d’accroche</span>
                <textarea rows={2} maxLength={300} value={s.description} onChange={(e) => setS({ ...s, description: e.target.value })} />
              </label>
              <label className="case">
                <input type="checkbox" checked={s.publiee} onChange={(e) => setS({ ...s, publiee: e.target.checked })} />
                Publiée sur l’accueil
              </label>
            </section>
            <section className="panneau">
              <h2>{pluriel(s.oeuvres.length, 'œuvre')}</h2>
              <p>L’accueil montre les cinq premières couvertures. Si toutes forment des paires livre et adaptation, il montre toutes les paires.</p>
              {s.oeuvres.length > 0 && (
                <ol className="rangees">
                  {s.oeuvres.map((o, i) => (
                    <li key={o.id}>
                      <span className="rang">{i + 1}</span>
                      <span>
                        <Link href={`/oeuvres/${o.id}`} className="fort">
                          {o.titre}
                        </Link>
                      </span>
                      <small>{[TYPES[o.type], o.annee, o.corbeille && 'à la corbeille'].filter(Boolean).join(' · ')}</small>
                      <span className="outils">
                        <Ordre nom={o.titre} i={i} total={s.oeuvres.length} onDeplacer={(pas) => setS({ ...s, oeuvres: deplacer(s.oeuvres, i, pas) })} />
                        <button type="button" aria-label={`Retirer ${o.titre}`} onClick={(e) => { quitterLigne(e.currentTarget); setS({ ...s, oeuvres: s.oeuvres.filter((x) => x.id !== o.id) }) }}>
                          Retirer
                        </button>
                      </span>
                    </li>
                  ))}
                </ol>
              )}
              <Chercheur
                libelle="Ajouter une œuvre"
                chercher={async (q) =>
                  (await oeuvresPour(q))
                    .filter((o) => !s.oeuvres.some((x) => x.id === o.id))
                    .slice(0, 8)
                    .map((o) => ({
                      cle: JSON.stringify({ id: o.id, titre: o.titre, type: o.type, annee: o.annee, corbeille: false } satisfies OeuvreRangee),
                      nom: o.titre,
                      detail: [TYPES[o.type], o.annee].filter(Boolean).join(' · '),
                    }))
                }
                onChoisir={(c) => setS({ ...s, oeuvres: [...s.oeuvres, JSON.parse(c.cle)] })}
              />
            </section>
          </div>
          <div className="edition-cote">
            <Historique lignes={lue.historique} actions={ACTIONS} />
          </div>
        </fieldset>
        <Pied
          modifie={modifie}
          enCours={enCours}
          erreur={erreur}
          onAnnuler={() => {
            setS(depart)
            setErreur(null)
          }}
        />
      </form>
      {supprimer && (
        <Dialogue titre={`Supprimer « ${lue.label} » ?`} onFermer={() => setSupprimer(false)}>
          <p>Elle quitte l’accueil. Ses œuvres restent au catalogue. La suppression est définitive.</p>
          <p role="alert" className="erreur">
            {erreur}
          </p>
          <div className="actions">
            <button type="button" className="bouton trait" onClick={() => setSupprimer(false)}>
              Annuler
            </button>
            <button
              type="button"
              className="bouton danger"
              onClick={() =>
                api('POST', `/selections/${code}/supprimer`, { empreinte: lue.empreinte })
                  .then(() => router.push('/selections'))
                  .catch((e: ErreurApi) => setErreur(e.message))
              }
            >
              Supprimer
            </button>
          </div>
        </Dialogue>
      )}
    </>
  )
}
