'use client'

import Link from 'next/link'
import { useParams } from 'next/navigation'
import { useEffect, useState } from 'react'
import { AvecMotif } from '@/components/Dialogue'
import { useEtat } from '@/components/Garde'
import { Historique } from '@/components/Saisie'
import { api, ErreurApi, FORMULES, jour, pluriel, type Compte } from '@/lib/api'

const ACTIONS = {
  membre_desactive: 'désactivation.',
  membre_reactive: 'réactivation.',
  membre_email: 'adresse e-mail consultée',
  membre_cherche: 'trouvé par son adresse e-mail',
  avatar_retire: 'photo retirée.',
  banniere_retiree: 'bannière retirée.',
  avis_retire: 'avis retiré.',
  avis_republie: 'avis republié.',
}
const INTERNE = 'Lu par vous deux seulement, dans le journal.'

const MODERATIONS = {
  desactiver: {
    titre: 'Désactiver ce compte ?',
    explication: 'Sa session est coupée, il ne peut plus se connecter, et son profil comme ses avis disparaissent de Personae. Rien n’est effacé : tout revient si vous le réactivez.',
    bouton: 'Désactiver',
    danger: true,
    fait: 'Compte désactivé.',
  },
  reactiver: {
    titre: 'Réactiver ce compte ?',
    explication: 'Il peut de nouveau se connecter. Son profil et ses avis reviennent comme avant.',
    bouton: 'Réactiver',
    danger: false,
    fait: 'Compte réactivé.',
  },
  'avatar/retirer': {
    titre: 'Retirer la photo de profil ?',
    explication: 'Elle est effacée et remplacée par un motif dessiné. Le membre peut en importer une autre.',
    bouton: 'Retirer la photo',
    danger: true,
    fait: 'Photo retirée.',
  },
  'banniere/retirer': {
    titre: 'Retirer la bannière importée ?',
    explication: 'Elle est effacée et remplacée par la bannière dessinée de son genre. Le membre peut en importer une autre.',
    bouton: 'Retirer la bannière',
    danger: true,
    fait: 'Bannière retirée.',
  },
}

const focaliser = (n: HTMLElement | null) => n?.focus()

export default function FicheCompte() {
  const { id } = useParams<{ id: string }>()
  const etat = useEtat()
  const [compte, setCompte] = useState<Compte | null>(null)
  const [introuvable, setIntrouvable] = useState<string | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [message, setMessage] = useState('')
  const [email, setEmail] = useState<string | null>(null)
  const [enCours, setEnCours] = useState(false)
  const [ouverte, setOuverte] = useState<keyof typeof MODERATIONS | null>(null)

  useEffect(() => {
    api<Compte>('GET', `/comptes/${id}`)
      .then(setCompte)
      .catch((e: ErreurApi) => setIntrouvable(e.message))
  }, [id])

  if (introuvable)
    return (
      <>
        <h1>Compte indisponible</h1>
        <p role="alert">{introuvable}</p>
        <p>
          <Link href="/comptes">Revenir aux comptes</Link>
        </p>
      </>
    )
  if (!compte) return <p role="status">Chargement…</p>

  const autre = compte.formule === 'prime' ? 'gratuite' : 'prime'
  const moderation = ouverte && MODERATIONS[ouverte]

  async function changerFormule() {
    if (enCours) return
    setEnCours(true)
    setErreur(null)
    setMessage('')
    try {
      const c = await api<Compte>('POST', `/comptes/${id}/formule`, { formule: autre })
      setCompte(c)
      setMessage(`Formule ${FORMULES[c.formule]} enregistrée.`)
    } catch (e) {
      setErreur((e as ErreurApi).message)
    } finally {
      setEnCours(false)
    }
  }
  async function voirAdresse() {
    setErreur(null)
    try {
      setEmail((await api<{ email: string }>('POST', `/comptes/${id}/email`)).email)
    } catch (e) {
      setErreur((e as ErreurApi).message)
    }
  }

  return (
    <>
      <p className="fil">
        <Link href="/comptes">Comptes</Link>
      </p>
      <div className="tete">
        <div>
          <h1>{compte.pseudo}</h1>
          <p className="sous-titre">
            {compte.nom && compte.nom !== compte.pseudo && `${compte.nom} · `}Inscription le {jour(compte.inscrit_le)}
          </p>
        </div>
        <div className="actions">
          {compte.actif && compte.profil === 'public' && etat?.personae_url && (
            <a className="bouton trait" href={`${etat.personae_url}/profil/${compte.id}`} target="_blank" rel="noopener noreferrer">
              Voir sur Personae<span className="sr-only"> (nouvel onglet)</span>
            </a>
          )}
          <button className={compte.actif ? 'bouton danger-trait' : 'bouton plein'} onClick={() => setOuverte(compte.actif ? 'desactiver' : 'reactiver')}>
            {compte.actif ? 'Désactiver' : 'Réactiver'}
          </button>
        </div>
      </div>
      <p role="status" className={message ? 'alerte' : 'sr-only'}>
        {message}
      </p>
      <p role="alert" className="erreur">
        {erreur}
      </p>

      <div className="edition">
        <section className="panneau">
          <h2>Compte</h2>
          <dl className="fiche">
            <dt>État</dt>
            <dd className={compte.actif ? 'ok' : 'ko'}>{compte.actif ? 'Actif' : 'Désactivé'}</dd>
            <dt>Adresse e-mail</dt>
            <dd>
              {email ? (
                // Le bouton a disparu : le focus passe à l'adresse, qui est donc lue.
                <span tabIndex={-1} ref={focaliser}>
                  {email}
                </span>
              ) : (
                <>
                  Masquée{' '}
                  <button className="lien" onClick={voirAdresse}>
                    Afficher
                  </button>
                  <small>L’affichage est noté au journal.</small>
                </>
              )}
            </dd>
            <dt>Formule</dt>
            <dd>
              {FORMULES[compte.formule]}{' '}
              <button className="lien" onClick={changerFormule}>
                Passer en {FORMULES[autre]}
              </button>
              <small>Sans paiement. Prime ouvrira les propositions d’œuvres.</small>
            </dd>
            <dt>Profil</dt>
            <dd>{compte.profil === 'public' ? 'Public' : 'Privé : seuls les nombres sont visibles ici'}</dd>
            <dt>Avis</dt>
            <dd>
              {compte.actif ? pluriel(compte.avis, 'publié') : `${pluriel(compte.avis, 'masqué')} avec le compte`}
              {compte.avis_retires > 0 && `, ${pluriel(compte.avis_retires, 'retiré')}`}{' '}
              {compte.profil === 'public' && compte.avis + compte.avis_retires > 0 && <Link href={`/avis?compte=${compte.id}`}>Voir</Link>}
            </dd>
            <dt>Collection</dt>
            <dd>{pluriel(compte.collection, 'œuvre')}</dd>
            <dt>Photo</dt>
            <dd>
              {compte.photo ? (
                <>
                  Importée{' '}
                  <button className="lien" onClick={() => setOuverte('avatar/retirer')}>
                    Retirer la photo
                  </button>
                </>
              ) : (
                'Motif dessiné'
              )}
            </dd>
            <dt>Bannière</dt>
            <dd>
              {compte.banniere ? (
                <>
                  Importée{' '}
                  <button className="lien" onClick={() => setOuverte('banniere/retirer')}>
                    Retirer la bannière
                  </button>
                </>
              ) : (
                'Dessinée'
              )}
            </dd>
            {compte.lien_console && (
              <>
                <dt>Console</dt>
                <dd>Voit le lien vers cette console. Ce lien ne donne aucun droit.</dd>
              </>
            )}
          </dl>
        </section>
        <div className="edition-cote">
          <Historique lignes={compte.historique} actions={ACTIONS} />
          <section className="panneau">
            <h2>Effacement définitif</h2>
            <p>Pas encore disponible : il arrive avec le lot « Données personnelles », avant l’ouverture de la bêta.</p>
          </section>
        </div>
      </div>
      {moderation && (
        <AvecMotif
          {...moderation}
          lecteur={INTERNE}
          onFermer={() => setOuverte(null)}
          onEnvoyer={async (motif) => {
            setMessage('')
            setCompte(await api<Compte>('POST', `/comptes/${id}/${ouverte}`, {
                motif,
                ...(ouverte === 'avatar/retirer' && { version: compte.photo }),
                ...(ouverte === 'banniere/retirer' && { version: compte.banniere }),
              }))
            setMessage(moderation.fait)
            setOuverte(null)
          }}
        />
      )}
    </>
  )
}
