'use client'

import Link from 'next/link'
import { useParams, useRouter } from 'next/navigation'
import { useEffect, useMemo, useState } from 'react'
import { Chercheur } from '@/components/Chercheur'
import { Dialogue } from '@/components/Dialogue'
import { useEtat } from '@/components/Garde'
import { Historique, Pied, useEnvoi, useRetenir } from '@/components/Saisie'
import { api, dateEcrite, dateLue, ErreurApi, pluriel, TYPES, type FichePersonne, type Suggestion } from '@/lib/api'

const ACTIONS = { personne_fusionnee: 'fusion' }
const depuis = (f: FichePersonne | null) => ({
  nom: f?.nom ?? '',
  bio: f?.bio ?? '',
  naissance: dateEcrite(f?.naissance ?? null),
  deces: dateEcrite(f?.deces ?? null),
})

export default function Personne() {
  const { id } = useParams<{ id: string }>()
  const router = useRouter()
  const etat = useEtat()
  const [fiche, setFiche] = useState<FichePersonne | null>(null)
  const [introuvable, setIntrouvable] = useState<string | null>(null)
  const depart = useMemo(() => depuis(fiche), [fiche])
  const [s, setS] = useState(depart)
  const [erreur, setErreur] = useState<string | null>(null)
  const [message, setMessage] = useState('')
  const [enCours, setEnCours] = useEnvoi()
  const [double, setDouble] = useState<string | null>(null)
  const [supprimer, setSupprimer] = useState(false)
  const modifie = JSON.stringify(s) !== JSON.stringify(depart)
  useRetenir(modifie)

  useEffect(() => {
    api<FichePersonne>('GET', `/personnes/${id}`)
      .then((f) => {
        setFiche(f)
        // Fiche fusionnée : l'ancienne adresse mène à celle qui a été gardée.
        if (f.id !== id) router.replace(`/personnes/${f.id}`)
      })
      .catch((e: ErreurApi) => setIntrouvable(e.message))
  }, [id, router])
  useEffect(() => setS(depart), [depart])

  async function envoyer() {
    if (!fiche || enCours || !modifie) return
    setMessage('')
    const naissance = dateLue(s.naissance)
    const deces = dateLue(s.deces)
    if (naissance === undefined || deces === undefined) {
      setErreur('Écrivez une date comme 31/10/1961, ou l’année seule : 1961.')
      return
    }
    setErreur(null)
    setEnCours(true)
    try {
      setFiche(await api<FichePersonne>('PUT', `/personnes/${id}`, { nom: s.nom, bio: s.bio || null, naissance, deces, empreinte: fiche.empreinte }))
      setMessage('Fiche enregistrée.')
    } catch (e) {
      setErreur((e as ErreurApi).message)
    } finally {
      setEnCours(false)
    }
  }

  if (introuvable)
    return (
      <>
        <h1>Personne indisponible</h1>
        <p role="alert">{introuvable}</p>
        <p>
          <Link href="/personnes">Revenir aux personnes</Link>
        </p>
      </>
    )
  if (!fiche) return <p role="status">Chargement…</p>

  return (
    <>
      <p className="fil">
        <Link href="/personnes">Personnes</Link>
      </p>
      <div className="tete">
        <h1>{fiche.nom}</h1>
        <div className="actions">
          {fiche.visible && etat?.personae_url && (
            <a className="bouton trait" href={`${etat.personae_url}/personnes/${fiche.id}`} target="_blank" rel="noopener noreferrer">
              Voir sur Personae<span className="sr-only"> (nouvel onglet)</span>
            </a>
          )}
          {fiche.participations.length === 0 && (
            <button className="bouton danger-trait" onClick={() => setSupprimer(true)}>
              Supprimer la fiche
            </button>
          )}
        </div>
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
              <h2>Informations</h2>
              <div className="grille">
                <label className="champ deux">
                  <span>Nom</span>
                  <input required maxLength={300} value={s.nom} onChange={(e) => setS({ ...s, nom: e.target.value })} />
                </label>
                <label className="champ">
                  <span>Naissance</span>
                  <input inputMode="numeric" placeholder="31/10/1961 ou 1961" value={s.naissance} onChange={(e) => setS({ ...s, naissance: e.target.value })} />
                </label>
                <label className="champ">
                  <span>Décès</span>
                  <input inputMode="numeric" placeholder="jour ou année" value={s.deces} onChange={(e) => setS({ ...s, deces: e.target.value })} />
                </label>
              </div>
              <label className="champ">
                <span>Biographie</span>
                <textarea rows={5} maxLength={2000} value={s.bio} onChange={(e) => setS({ ...s, bio: e.target.value })} />
                <small>
                  À écrire nous-mêmes, sur son travail et jamais sur sa vie privée. {s.bio.length} caractères sur 2 000.
                </small>
              </label>
            </section>
            <section className="panneau">
              <h2>{pluriel(new Set(fiche.participations.map((p) => p.oeuvre_id)).size, 'œuvre')} au catalogue</h2>
              {fiche.participations.length === 0 && <p>Aucune œuvre ne cite cette personne : elle est invisible dans Personae.</p>}
              <ul className="liste-simple">
                {fiche.participations.map((p, i) => (
                  <li key={i}>
                    <Link href={`/oeuvres/${p.oeuvre_id}`}>{p.titre}</Link>
                    <small>
                      {[TYPES[p.type], p.annee, p.role, p.personnage, p.corbeille && 'à la corbeille'].filter(Boolean).join(' · ')}
                    </small>
                  </li>
                ))}
              </ul>
              <p>Pour changer un rôle ou retirer la personne, ouvrez l’œuvre.</p>
            </section>
          </div>
          <div className="edition-cote">
            <section className="panneau">
              <h2>Réunir un double</h2>
              {fiche.proches.length > 0 ? (
                <ul className="liste-simple">
                  {fiche.proches.map((p) => (
                    <li key={p.id}>
                      <strong>{p.nom}</strong>
                      <small>{p.oeuvres.join(', ') || 'aucune œuvre'}</small>
                      <button type="button" className="lien" disabled={modifie} aria-label={`Comparer avec ${p.nom}`} onClick={() => setDouble(p.id)}>
                        Comparer
                      </button>
                    </li>
                  ))}
                </ul>
              ) : (
                <p>Aucun nom ressemblant au catalogue.</p>
              )}
              {modifie ? (
                <p>Enregistrez d’abord vos modifications.</p>
              ) : (
                <Chercheur
                  libelle="Chercher une autre fiche"
                  chercher={async (q) =>
                    (await api<Suggestion[]>('GET', `/personnes/suggestions?q=${encodeURIComponent(q)}`))
                      .filter((p) => p.id !== fiche.id)
                      .map((p) => ({ cle: p.id, nom: p.nom, detail: p.oeuvres.join(', ') }))
                  }
                  onChoisir={(c) => setDouble(c.cle)}
                />
              )}
            </section>
            <Historique lignes={fiche.historique} actions={ACTIONS} />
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

      {double && (
        <Fusion
          garde={fiche}
          double={double}
          onFermer={() => setDouble(null)}
          onFait={(f, nom) => {
            setDouble(null)
            setFiche(f)
            setErreur(null)
            setMessage(`La fiche « ${nom} » a rejoint celle-ci. Le détail est dans l’historique.`)
            // Le bouton qui a ouvert la fenêtre n'existe plus : le focus va au contenu.
            requestAnimationFrame(() => document.getElementById('contenu')?.focus())
          }}
        />
      )}
      {supprimer && (
        <Dialogue titre={`Supprimer la fiche de ${fiche.nom} ?`} onFermer={() => setSupprimer(false)}>
          <p>Aucune œuvre ne la cite. La suppression est définitive.</p>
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
                api('POST', `/personnes/${id}/supprimer`, { empreinte: fiche.empreinte })
                  .then(() => router.push('/personnes'))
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

/** Les deux fiches côte à côte, AVANT de réunir : c'est définitif. */
function Fusion({
  garde,
  double,
  onFermer,
  onFait,
}: {
  garde: FichePersonne
  double: string
  onFermer: () => void
  onFait: (f: FichePersonne, nom: string) => void
}) {
  const [autre, setAutre] = useState<FichePersonne | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [enCours, setEnCours] = useState(false)
  useEffect(() => {
    api<FichePersonne>('GET', `/personnes/${double}`)
      .then(setAutre)
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [double])

  async function confirmer() {
    if (!autre) return
    setEnCours(true)
    try {
      onFait(
        await api<FichePersonne>('POST', `/personnes/${garde.id}/fusionner`, {
          double,
          empreinte: garde.empreinte,
          empreinte_double: autre.empreinte,
        }),
        autre.nom,
      )
    } catch (e) {
      setErreur((e as ErreurApi).message)
      setEnCours(false)
    }
  }

  return (
    <Dialogue titre="Est-ce la même personne ?" onFermer={onFermer}>
      {!autre && !erreur && <p role="status">Chargement…</p>}
      {autre && (
        <>
          <div className="cote-a-cote">
            {[garde, autre].map((f, i) => (
              <section key={f.id}>
                <small>{i === 0 ? 'Fiche gardée' : 'Fiche effacée'}</small>
                <h3>{f.nom}</h3>
                <p>{[dateEcrite(f.naissance) || 'naissance inconnue', dateEcrite(f.deces)].filter(Boolean).join(' – ')}</p>
                <p>{f.bio ?? 'Pas de biographie.'}</p>
                <p>{[...new Set(f.participations.map((p) => p.titre))].join(', ') || 'Aucune œuvre.'}</p>
              </section>
            ))}
          </div>
          <p>
            Les œuvres de la seconde rejoignent la première. Sa biographie n’est reprise que si la fiche gardée n’en a pas ; ses
            dates, si elles manquent ou sont plus précises. <strong>C’est définitif.</strong>
          </p>
        </>
      )}
      <p role="alert" className="erreur">
        {erreur}
      </p>
      <div className="actions">
        <button type="button" className="bouton trait" onClick={onFermer}>
          Annuler
        </button>
        <button type="button" className="bouton danger" disabled={!autre || enCours} onClick={confirmer}>
          Réunir les deux fiches
        </button>
      </div>
    </Dialogue>
  )
}
