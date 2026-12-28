'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useState } from 'react'
import { Onglets } from '@/components/Onglets'
import { Pages } from '@/components/Pages'
import { api, ErreurApi, FORMULES, jour, pluriel, type PageComptes } from '@/lib/api'
import { useListe } from '@/lib/liste'

// Une adresse e-mail ne doit pas entrer dans l'URL, ni donc dans les journaux.
const estAdresse = (v: string) => v.includes('@')

export default function Comptes() {
  const { params, filtrer, recherche, setRecherche, page, erreur, pagination } = useListe<PageComptes>('/comptes', estAdresse)
  return (
    <>
      <h1>Comptes</h1>
      <p className="sous-titre">Les membres de Personae. Vos comptes d’administration n’en font pas partie.</p>
      <div className="filtres">
        <label className="champ large">
          <span>Pseudo ou nom affiché</span>
          <input type="search" value={recherche} onChange={(e) => setRecherche(e.target.value)} />
          {estAdresse(recherche) && <small role="alert">Pour une adresse, utilisez le champ « Adresse e-mail exacte ».</small>}
        </label>
        <label className="champ">
          <span>Formule</span>
          <select value={params.get('formule') ?? ''} onChange={(e) => filtrer('formule', e.target.value)}>
            <option value="">Toutes</option>
            {Object.entries(FORMULES).map(([c, l]) => (
              <option key={c} value={c}>
                {l}
              </option>
            ))}
          </select>
        </label>
        <ParAdresse />
      </div>
      <Onglets
        libelle="État"
        choix={[
          ['', 'Tous', (page?.actifs ?? 0) + (page?.desactives ?? 0)],
          ['actif', 'Actifs', page?.actifs ?? 0],
          ['desactive', 'Désactivés', page?.desactives ?? 0],
        ]}
        actif={params.get('etat') ?? ''}
        onChoisir={(c) => filtrer('etat', c)}
      />
      <p role="status" className="sr-only">
        {page ? pluriel(page.total, 'compte') : ''}
      </p>
      <p role="alert" className="erreur">
        {erreur}
      </p>
      {page?.items.length === 0 && <p className="vide">Aucun compte ne correspond à ces filtres.</p>}
      {page && page.items.length > 0 && (
        <div className="tableau" role="region" aria-label="Comptes" tabIndex={0}>
          <table>
            <thead>
              <tr>
                <th scope="col">Membre</th>
                <th scope="col">Formule</th>
                <th scope="col">Profil</th>
                <th scope="col" className="n">Avis</th>
                <th scope="col" className="n">Collection</th>
                <th scope="col">Inscription</th>
                <th scope="col">État</th>
              </tr>
            </thead>
            <tbody>
              {page.items.map((c) => (
                <tr key={c.id}>
                  <td>
                    <Link href={`/comptes/${c.id}`} className="titre-ligne">
                      <span>
                        {c.pseudo}
                        {c.nom && c.nom !== c.pseudo && <small>{c.nom}</small>}
                      </span>
                    </Link>
                  </td>
                  <td>{FORMULES[c.formule]}</td>
                  <td>{c.profil === 'public' ? 'Public' : 'Privé'}</td>
                  <td className="n">{c.avis}</td>
                  <td className="n">{c.collection}</td>
                  <td>{jour(c.inscrit_le)}</td>
                  <td className={c.actif ? 'ok' : 'ko'}>{c.actif ? 'Actif' : 'Désactivé'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Pages {...pagination} />
    </>
  )
}

/** À part : une adresse ne doit ni finir dans la barre du navigateur, ni dans les journaux. */
function ParAdresse() {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [erreur, setErreur] = useState<string | null>(null)
  return (
    <form
      className="par-adresse"
      onSubmit={(e) => {
        e.preventDefault()
        setErreur(null)
        api<{ id: string }>('POST', '/comptes/par-email', { email })
          .then((r) => router.push(`/comptes/${r.id}`))
          .catch((x: ErreurApi) => setErreur(x.message))
      }}
    >
      <label className="champ">
        <span>Adresse e-mail exacte</span>
        <input type="email" required autoComplete="off" value={email} onChange={(e) => setEmail(e.target.value)} />
      </label>
      <button className="bouton trait">Trouver</button>
      <p role="alert" className="erreur">
        {erreur}
      </p>
    </form>
  )
}
