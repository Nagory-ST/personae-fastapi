/**
 * Classement entre amis (lot K, 17/12/2026).
 *
 * Soi + les amis MUTUELS (on se suit des deux côtés), qui l'acceptent dans
 * leurs réglages (« auto » : oui si le profil est public). Deux périodes :
 * le mois en cours, qui repart à zéro et laisse sa chance à un nouveau
 * venu, et le total depuis le début. Le score : œuvres terminées ET notées.
 *
 * Références : TMDB Leaderboard (filet or / argent / bronze à gauche,
 * onglets de période), Goodreads Reading Challenge.
 *
 * Lot Z (21/12) : tête réduite et onglets du profil ; chaque ligne montre
 * d'où vient le score, en chiffres et en barre par domaine ; la règle du jeu
 * et le lien vers le réglage de participation dans la colonne de droite.
 */

'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { unite } from '@/components/Badge'
import { EtatChargement, EtatErreur, EtatVide } from '@/components/Etats'
import { useTitrePage } from '@/components/Navigation'
import { TeteProfil } from '@/components/TeteProfil'
import { api, type ErreurApi } from '@/lib/api'
import type { Classement, Domaine, Profil, Utilisateur } from '@/lib/types'

const MOIS = [
  'janvier', 'février', 'mars', 'avril', 'mai', 'juin',
  'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre',
]
const ORDRE: Domaine[] = ['film', 'serie', 'book', 'album']

export default function PageClassement() {
  const [periode, setPeriode] = useState<'mois' | 'total'>('mois')
  const [donnees, setDonnees] = useState<Classement | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [connecte, setConnecte] = useState<boolean | null>(null)
  const [profil, setProfil] = useState<Profil | null>(null)
  useTitrePage('Classement entre amis')

  // La session d'abord : sans compte, on ne demande pas ce que l'API refuserait.
  useEffect(() => {
    api
      .get<Utilisateur | null>('/auth/session')
      .then((u) => {
        setConnecte(u !== null)
        // Pour la tête et les onglets du profil ; sans elle, la page reste lisible.
        if (u) api.get<Profil>(`/users/${u.id}/profil`).then(setProfil).catch(() => setProfil(null))
      })
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [])

  useEffect(() => {
    if (!connecte) return
    setDonnees(null)
    // Une réponse arrivée après un changement de période est ignorée : sans ce
    // garde, le mois pouvait s'afficher sous le bouton « Depuis le début »
    // (course trouvée par le banc au lot U).
    let perimee = false
    api
      .get<Classement>(`/moi/classement?periode=${periode}`)
      .then((d) => {
        if (!perimee) setDonnees(d)
      })
      .catch((e: ErreurApi) => {
        if (!perimee) setErreur(e.message)
      })
    return () => {
      perimee = true
    }
  }, [periode, connecte])

  if (erreur) return <EtatErreur message={erreur} />
  if (connecte === null) return <EtatChargement lignes={3} />
  if (!connecte) {
    return (
      <EtatVide
        titre="Connectez-vous pour voir le classement"
        message="Il compare vos œuvres terminées et notées à celles de vos amis."
        action={{ libelle: 'Se connecter', href: '/connexion' }}
      />
    )
  }

  const mois = donnees?.depuis ? MOIS[Number(donnees.depuis.slice(5, 7)) - 1] : null
  const seulMoi = donnees !== null && donnees.lignes.length === 1

  return (
    <div className="flex flex-col" style={{ gap: 'var(--space-8)' }}>
      {profil ? (
        <TeteProfil profil={profil} actif="classement" titre="Classement entre amis" />
      ) : (
        <h1 className="titre-page">Classement entre amis</h1>
      )}
      <div className="classement-corps">
        <div className="flex flex-col" style={{ gap: 'var(--space-6)', minWidth: 0 }}>
          <div className="bascule" role="group" aria-label="Période du classement">
            <button type="button" aria-pressed={periode === 'mois'} onClick={() => setPeriode('mois')}>
              Ce mois-ci
            </button>
            <button type="button" aria-pressed={periode === 'total'} onClick={() => setPeriode('total')}>
              Depuis le début
            </button>
          </div>

          {!donnees ? (
            <EtatChargement lignes={3} />
          ) : (
            <>
              {seulMoi && (
                <EtatVide
                  titre="Personne à défier pour l'instant"
                  message="Abonnez-vous à vos amis : ceux qui vous suivent en retour apparaîtront ici."
                  action={{ libelle: 'Explorer le catalogue', href: '/explorer' }}
                />
              )}
              <ol className="classement" aria-label={periode === 'mois' ? `Classement de ${mois}` : 'Classement depuis le début'}>
                {donnees.lignes.map((l) => {
                  const detail = ORDRE.filter((d) => l.par_domaine[d] > 0)
                    .map((d) => `${l.par_domaine[d]} ${unite(d, l.par_domaine[d])}`)
                    .join(' · ')
                  return (
                    <li
                      key={l.user_id}
                      className="classement-ligne"
                      data-rang={l.rang}
                      data-moi={l.moi || undefined}
                    >
                      <span className="classement-rang">
                        <span className="sr-only">Rang </span>
                        {l.rang}
                      </span>
                      <span className="classement-nom">
                        <Link href={`/profil/${l.user_id}`}>
                          {l.display_name ?? l.pseudo}
                          {l.moi && ' (vous)'}
                        </Link>
                        <span className="classement-detail">{detail || 'Rien de terminé et noté'}</span>
                        {l.score > 0 && (
                          <span className="classement-barres" aria-hidden="true">
                            {ORDRE.filter((d) => l.par_domaine[d] > 0).map((d) => (
                              <span key={d} data-domaine={d} style={{ width: `${(l.par_domaine[d] / l.score) * 100}%` }} />
                            ))}
                          </span>
                        )}
                      </span>
                      <span className="classement-score">
                        {l.score}{' '}
                        <small>œuvre{l.score > 1 ? 's' : ''}</small>
                      </span>
                    </li>
                  )
                })}
              </ol>
              {periode === 'mois' && (
                <p className="reglage-note">Depuis le 1er {mois} · le classement du mois repart à zéro chaque mois.</p>
              )}
              {donnees.amis_absents > 0 && (
                // Sans nombre : on ne désigne pas qui a refusé (audit du lot K).
                <p className="reglage-note">Certains de vos amis mutuels ont choisi de ne pas apparaître ici.</p>
              )}
            </>
          )}
        </div>
        <aside className="bloc classement-regle" aria-labelledby="titre-regle">
          <h2 id="titre-regle" className="bloc-titre">
            Comment ça compte
          </h2>
          <p>
            Une œuvre compte quand elle est marquée terminée <strong>et</strong> notée. Seuls vos amis mutuels (vous
            vous suivez des deux côtés) y figurent, s&apos;ils l&apos;acceptent.
          </p>
          <p>« Depuis le début » cumule tout ; le mois en cours repart à zéro le 1er.</p>
          <Link href="/reglages#classement" className="bouton-trait">
            Régler ma participation
          </Link>
        </aside>
      </div>
    </div>
  )
}
