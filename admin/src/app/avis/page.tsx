'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { AvecMotif } from '@/components/Dialogue'
import { Onglets } from '@/components/Onglets'
import { Pages } from '@/components/Pages'
import { api, jour, pluriel, type AvisModere, type PageAvis } from '@/lib/api'
import { useListe } from '@/lib/liste'

const note = new Intl.NumberFormat('fr-FR', { minimumFractionDigits: 1 })

export default function Avis() {
  const { params, requete, filtrer, recherche, setRecherche, page, erreur, lire, pagination } = useListe<PageAvis>('/avis')
  const [cible, setCible] = useState<AvisModere | null>(null)
  const [message, setMessage] = useState('')
  const compte = params.get('compte')
  // Le message vaut pour la liste où l'action a eu lieu.
  useEffect(() => setMessage(''), [requete])

  return (
    <>
      <h1>Avis</h1>
      <p className="sous-titre">
        {compte ? (
          <>
            D’un seul membre.{' '}
            <button className="lien" onClick={() => filtrer('compte', '')}>
              Voir tous les avis
            </button>
          </>
        ) : (
          'Du plus récent au plus ancien. Un avis retiré ne compte plus dans la note de l’œuvre.'
        )}
      </p>
      <div className="filtres">
        <label className="champ large">
          <span>Mot du texte ou titre de l’œuvre</span>
          <input type="search" value={recherche} onChange={(e) => setRecherche(e.target.value)} />
        </label>
        <label className="case">
          <input type="checkbox" checked={params.get('avec_texte') === 'true'} onChange={(e) => filtrer('avec_texte', e.target.checked ? 'true' : '')} />
          Avec un texte
        </label>
      </div>
      <Onglets
        libelle="État"
        choix={[
          ['', 'Tous', (page?.publies ?? 0) + (page?.retires ?? 0)],
          ['publie', 'Non retirés', page?.publies ?? 0],
          ['retire', 'Retirés', page?.retires ?? 0],
        ]}
        actif={params.get('etat') ?? ''}
        onChoisir={(c) => filtrer('etat', c)}
      />
      <p role="status" className={message ? 'alerte' : 'sr-only'}>
        {message || (page ? `${page.total} avis` : '')}
      </p>
      <p role="alert" className="erreur">
        {erreur}
      </p>
      {page && !erreur && page.items.length === 0 && <p className="vide">Aucun avis ne correspond à ces filtres.</p>}
      {page && !erreur && page.items.length > 0 && (
        <ul className="panneau avis">
          {page.items.map((a) => (
            <li key={a.id}>
              <div>
                <p>
                  <strong>{note.format(a.note)}</strong> <Link href={`/oeuvres/${a.oeuvre_id}`}>{a.oeuvre}</Link>
                  <small>
                    <Link href={`/comptes/${a.compte_id}`}>{a.pseudo}</Link>, le {jour(a.publie_le)}
                    {!a.compte_actif && ' · masqué, compte désactivé'}
                    {a.corbeille && ' · masqué, œuvre à la corbeille'}
                  </small>
                </p>
                {a.texte ? <p className="texte">{a.texte}</p> : <p className="aide">Note sans texte.</p>}
                {a.retire && <p className="ko">Retiré : {a.motif}</p>}
              </div>
              <button className={a.retire ? 'bouton trait' : 'bouton danger-trait'} aria-label={`${a.retire ? 'Republier' : 'Retirer'} l’avis de ${a.pseudo} sur ${a.oeuvre}`} onClick={() => setCible(a)}>
                {a.retire ? 'Republier' : 'Retirer'}
              </button>
            </li>
          ))}
        </ul>
      )}
      {!erreur && <Pages {...pagination} />}
      {cible && (
        <AvecMotif
          titre={cible.retire ? 'Republier cet avis ?' : 'Retirer cet avis ?'}
          explication={
            cible.retire
              ? 'Il redevient visible et compte de nouveau dans la note de l’œuvre.'
              : `L’avis de ${cible.pseudo} sur « ${cible.oeuvre} » disparaît de Personae et ne compte plus dans la note. Son auteur ne peut pas le publier à nouveau.`
          }
          lecteur={cible.retire ? 'Lu par vous deux seulement, dans le journal.' : 'Montré à l’auteur de l’avis : écrivez-le pour lui.'}
          bouton={cible.retire ? 'Republier' : 'Retirer l’avis'}
          danger={!cible.retire}
          onFermer={() => setCible(null)}
          onEnvoyer={async (motif) => {
            await api('POST', `/avis/${cible.id}/${cible.retire ? 'republier' : 'retirer'}`, { motif, empreinte: cible.empreinte })
            setMessage(cible.retire ? 'Avis republié.' : 'Avis retiré. Son auteur voit le motif sur la fiche de l’œuvre.')
            setCible(null)
            lire()
          }}
        />
      )}
    </>
  )
}
