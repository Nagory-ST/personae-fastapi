/**
 * Tous les badges d'un profil (lot K, 17/12/2026).
 *
 * Familles de paliers comme sur TMDB (« 2 sur 6 »), badges non obtenus en
 * pointillé avec leur progression, date d'obtention sous chaque badge obtenu.
 * Le titulaire épingle jusqu'à 5 badges ; quand les 5 places sont prises, il
 * le lit AVANT de cliquer : aucune requête vouée au refus n'est envoyée.
 */

'use client'

import Link from 'next/link'
import { useParams } from 'next/navigation'
import { useEffect, useState } from 'react'
import { CarteBadge, critere } from '@/components/Badge'
import { EnTeteSection } from '@/components/AppShell'
import { EtatChargement, EtatErreur, EtatVide } from '@/components/Etats'
import { useTitrePage } from '@/components/Navigation'
import { useAnnonce } from '@/components/Toast'
import { api, type ErreurApi } from '@/lib/api'
import type { Badge, Badges, Profil } from '@/lib/types'

export default function PageBadges() {
  const { id } = useParams<{ id: string }>()
  const [profil, setProfil] = useState<Profil | null>(null)
  const [badges, setBadges] = useState<Badges | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [occupe, setOccupe] = useState(false)
  const annoncer = useAnnonce()
  useTitrePage(profil ? `Badges — ${profil.display_name ?? profil.pseudo}` : null)

  useEffect(() => {
    api
      .get<Profil>(`/users/${id}/profil`)
      .then((p) => {
        setProfil(p)
        // Profil privé vu par un tiers : on ne demande pas ce que l'API refuserait.
        if (!p.prive) return api.get<Badges>(`/users/${id}/badges`).then(setBadges)
      })
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [id])

  if (erreur) return <EtatErreur message={erreur} />
  if (!profil) return <EtatChargement lignes={3} />

  const nom = profil.display_name ?? profil.pseudo
  const entete = (
    <header className="flex flex-col" style={{ gap: 'var(--space-2)' }}>
      <h1 className="titre-page">Badges</h1>
      <p className="reglage-note" style={{ marginTop: 0 }}>
        de <Link href={`/profil/${profil.id}`}>{nom}</Link> · une œuvre compte quand elle est
        marquée terminée <strong>et</strong> notée
      </p>
    </header>
  )

  if (profil.prive) {
    return (
      <div className="flex flex-col" style={{ gap: 'var(--space-8)' }}>
        {entete}
        <EtatVide
          titre="Ce profil est privé"
          message="Ses badges ne sont visibles que par son titulaire."
          action={{ libelle: 'Explorer le catalogue', href: '/explorer' }}
        />
      </div>
    )
  }
  if (!badges) return <EtatChargement lignes={3} />

  const codesEpingles = new Set(badges.epingles.map((b) => b.code))
  const plein = badges.epingles.length >= badges.epingles_max

  async function basculer(b: Badge) {
    setOccupe(true)
    const retirer = codesEpingles.has(b.code)
    try {
      const epingles = retirer
        ? await api.delete<Badge[]>(`/moi/badges/epingles/${b.code}`)
        : await api.put<Badge[]>(`/moi/badges/epingles/${b.code}`)
      setBadges((avant) => (avant ? { ...avant, epingles } : avant))
      annoncer(retirer ? `« ${b.nom} » retiré du profil.` : `« ${b.nom} » épinglé sur le profil.`)
    } catch (e) {
      annoncer((e as ErreurApi).message)
    } finally {
      setOccupe(false)
    }
  }

  return (
    <div className="flex flex-col" style={{ gap: 'var(--space-12)' }}>
      {entete}
      {profil.est_moi && (
        <p className="reglage-note" aria-live="polite">
          {badges.epingles.length} badge{badges.epingles.length > 1 ? 's' : ''} épinglé
          {badges.epingles.length > 1 ? 's' : ''} sur {badges.epingles_max}
          {plein && ' : retirez-en un pour en épingler un autre.'}
          {' · '}
          <Link href="/classement">Classement entre amis</Link>
        </p>
      )}
      {badges.familles.map((f) => {
        const nbObtenus = f.badges.filter((b) => b.obtenu_le).length
        return (
          <section key={f.domaine}>
            <EnTeteSection
              titre={f.famille}
              description={`${nbObtenus} sur ${f.badges.length} · ${critere(f.domaine, f.compte)}`}
            />
            <ul className="badges-grille">
              {f.badges.map((b) => {
                const epingle = codesEpingles.has(b.code)
                return (
                  <CarteBadge
                    key={b.code}
                    badge={b}
                    progression={f.compte}
                    action={
                      profil.est_moi && b.obtenu_le ? (
                        <button
                          type="button"
                          className="badge-epingler"
                          onClick={() => basculer(b)}
                          // Plein : le bouton le dit, aucune requête ne part.
                          disabled={occupe || (plein && !epingle)}
                        >
                          {epingle ? 'Retirer du profil' : plein ? 'Profil complet (5)' : 'Épingler sur le profil'}
                          {/* Le nom du badge distingue les boutons pour un lecteur d'écran. */}
                          <span className="sr-only"> : {b.nom}</span>
                        </button>
                      ) : null
                    }
                  />
                )
              })}
            </ul>
          </section>
        )
      })}
    </div>
  )
}
