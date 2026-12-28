'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { Pages } from '@/components/Pages'
import { api, dateEcrite, pluriel, type PagePersonnes, type References } from '@/lib/api'
import { useListe } from '@/lib/liste'

export default function Personnes() {
  const { params, filtrer, recherche, setRecherche, page, erreur, pagination } = useListe<PagePersonnes>('/personnes')
  const [roles, setRoles] = useState<References['roles']>([])
  const doubles = params.get('doubles') === 'true'

  useEffect(() => {
    api<References>('GET', '/references')
      .then((r) => setRoles(r.roles))
      .catch(() => {})
  }, [])

  return (
    <>
      <h1>Personnes</h1>
      <p className="sous-titre">Une personne s’ajoute depuis l’équipe d’une œuvre. Ici, on complète sa fiche et on réunit les doubles.</p>
      <div className="filtres">
        <label className="champ large">
          <span>Nom</span>
          <input type="search" value={recherche} onChange={(e) => setRecherche(e.target.value)} />
        </label>
        <label className="champ">
          <span>Rôle</span>
          <select value={params.get('role') ?? ''} onChange={(e) => filtrer('role', e.target.value)}>
            <option value="">Tous</option>
            {roles.map((r) => (
              <option key={r.code} value={r.code}>
                {r.label}
              </option>
            ))}
          </select>
        </label>
        <label className="case">
          <input type="checkbox" checked={params.get('a_completer') === 'true'} onChange={(e) => filtrer('a_completer', e.target.checked ? 'true' : '')} />
          À compléter
        </label>
        <label className="case">
          <input type="checkbox" checked={doubles} onChange={(e) => filtrer('doubles', e.target.checked ? 'true' : '')} />
          Doubles possibles
        </label>
      </div>
      <p role="status" className="compte">
        {page ? pluriel(page.total, 'personne') : ''}
      </p>
      <p role="alert" className="erreur">
        {erreur}
      </p>
      {page?.items.length === 0 && (
        <p className="vide">{doubles ? 'Aucun nom ne se ressemble assez pour être un double.' : 'Personne ne correspond à ces filtres.'}</p>
      )}
      {page && page.items.length > 0 && (
        <div className="tableau" role="region" aria-label="Personnes" tabIndex={0}>
          <table>
            <thead>
              <tr>
                <th scope="col">Nom</th>
                <th scope="col">Rôles</th>
                <th scope="col">Naissance</th>
                <th scope="col">Décès</th>
                <th scope="col" className="n">Œuvres</th>
                <th scope="col">À compléter</th>
              </tr>
            </thead>
            <tbody>
              {page.items.map((p) => (
                <tr key={p.id}>
                  <td>
                    <Link href={`/personnes/${p.id}`} className="titre-ligne">
                      {p.nom}
                    </Link>
                  </td>
                  <td>{p.roles.join(', ')}</td>
                  <td>{dateEcrite(p.naissance)}</td>
                  <td>{dateEcrite(p.deces)}</td>
                  <td className="n">{p.oeuvres}</td>
                  <td>{p.manque.join(', ')}</td>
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
