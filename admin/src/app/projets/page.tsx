'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useEffect, useState } from 'react'
import { FicheProjet } from '@/components/FicheProjet'
import { api, ErreurApi, pluriel, type LigneProjet, type Projet } from '@/lib/api'

export default function Projets() {
  const router = useRouter()
  const [projets, setProjets] = useState<LigneProjet[] | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [creer, setCreer] = useState(false)
  useEffect(() => {
    api<LigneProjet[]>('GET', '/projets')
      .then(setProjets)
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [])
  return (
    <>
      <div className="tete">
        <div>
          <h1>Projets</h1>
          <p className="sous-titre">Un projet se découpe en lots, un lot en tâches.</p>
        </div>
        <button className="bouton plein" onClick={() => setCreer(true)}>
          Nouveau projet
        </button>
      </div>
      <p role="alert" className="erreur">
        {erreur}
      </p>
      {!projets && !erreur && <p role="status">Chargement…</p>}
      {projets?.length === 0 && <p className="vide">Aucun projet pour l’instant.</p>}
      {projets && projets.length > 0 && (
        <ul className="panneau rangees">
          {projets.map((p) => (
            <li key={p.id} className="projet">
              <span>
                <Link href={`/projets/${p.id}`} className="fort">
                  {p.nom}
                </Link>
                <small>{p.description}</small>
              </span>
              <span>
                {p.lots ? `${p.lots_faits} lot${p.lots_faits > 1 ? 's' : ''} sur ${p.lots}` : 'Aucun lot'}
                <small>{p.archive ? 'Archivé' : p.echeance}</small>
              </span>
              <span className={p.bloquants ? 'ko' : undefined}>{p.bloquants ? pluriel(p.bloquants, 'point bloquant', 'points bloquants') : ''}</span>
            </li>
          ))}
        </ul>
      )}
      {creer && (
        <FicheProjet
          titre="Nouveau projet"
          depart={{ saisie: { nom: '', description: null, echeance: null } }}
          bouton="Créer le projet"
          onFermer={() => setCreer(false)}
          onEnvoyer={async (s) => router.push(`/projets/${(await api<Projet>('POST', '/projets', s)).id}`)}
        />
      )}
    </>
  )
}
