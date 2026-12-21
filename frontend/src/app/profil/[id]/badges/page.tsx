/**
 * Tous les badges d'un profil (lot K, 17/12/2026 ; mise en page du lot Z,
 * 21/12 : tête réduite et onglets, colonne collante avec la progression en
 * anneau, un filtre Tous / Obtenus / En cours et les groupes à atteindre ;
 * chaque famille a sa jauge — référence : les succès de Steam).
 *
 * Familles de paliers comme sur TMDB (« 2 sur 6 »), badges non obtenus en
 * pointillé avec leur progression, date d'obtention sous chaque badge obtenu.
 * Le titulaire épingle jusqu'à 5 badges ; quand les 5 places sont prises, il
 * le lit AVANT de cliquer : aucune requête vouée au refus n'est envoyée.
 */

'use client'

import { useParams } from 'next/navigation'
import { useEffect, useState } from 'react'
import { CarteBadge, resumeFamille } from '@/components/Badge'
import { EtatChargement, EtatErreur, EtatVide } from '@/components/Etats'
import { useTitrePage } from '@/components/Navigation'
import { TeteProfil } from '@/components/TeteProfil'
import { useAnnonce } from '@/components/Toast'
import { api, type ErreurApi } from '@/lib/api'
import type { Badge, Badges, FamilleBadges, Profil } from '@/lib/types'

function ancre(groupe: string): string {
  const sansAccents = groupe.normalize('NFD').replace(/[\u0300-\u036f]/g, '')
  return 'groupe-' + sansAccents.replace(/[^a-zA-Z]+/g, '-').replace(/-$/, '').toLowerCase()
}

type Filtre = 'tous' | 'obtenus' | 'en_cours'
const FILTRES: { code: Filtre; libelle: string }[] = [
  { code: 'tous', libelle: 'Tous' },
  { code: 'obtenus', libelle: 'Obtenus' },
  { code: 'en_cours', libelle: 'En cours' },
]

function Jauge({ part, total }: { part: number; total: number }) {
  return (
    <span className="jauge" aria-hidden="true">
      <span style={{ width: `${total ? (part / total) * 100 : 0}%` }} />
    </span>
  )
}

export default function PageBadges() {
  const { id } = useParams<{ id: string }>()
  const [profil, setProfil] = useState<Profil | null>(null)
  const [badges, setBadges] = useState<Badges | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [occupe, setOccupe] = useState(false)
  const [filtre, setFiltre] = useState<Filtre>('tous')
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

  const entete = <TeteProfil profil={profil} actif="badges" titre="Badges" />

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
  // Lot W : familles rangées par groupe, dans l'ordre du catalogue.
  const groupes: [string, FamilleBadges[]][] = []
  for (const f of badges.familles) {
    const dernier = groupes[groupes.length - 1]
    if (dernier && dernier[0] === f.groupe) dernier[1].push(f)
    else groupes.push([f.groupe, [f]])
  }
  const plein = badges.epingles.length >= badges.epingles_max
  const obtenus = (f: FamilleBadges) => f.badges.filter((b) => b.obtenu_le).length
  const total = badges.familles.reduce((n, f) => n + f.badges.length, 0)
  const nbObtenus = badges.familles.reduce((n, f) => n + obtenus(f), 0)
  const garde = (b: Badge) => filtre === 'tous' || (filtre === 'obtenus') === Boolean(b.obtenu_le)
  // Groupes qui gardent au moins un badge avec le filtre : le sommaire ne
  // pointe jamais vers une section masquée.
  const groupesVisibles = groupes
    .map(([g, fams]) => [g, fams.filter((f) => f.badges.some(garde))] as [string, FamilleBadges[]])
    .filter(([, fams]) => fams.length > 0)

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
    <div className="flex flex-col" style={{ gap: 'var(--space-8)' }}>
      {entete}
      <div className="badges-corps">
        <aside className="badges-cote" aria-label="Progression">
          <div className="bloc badges-anneau">
            <svg width="72" height="72" viewBox="0 0 36 36" aria-hidden="true">
              <circle cx="18" cy="18" r="15.5" className="anneau-piste" />
              <circle
                cx="18"
                cy="18"
                r="15.5"
                className="anneau-plein"
                strokeDasharray={`${(nbObtenus / Math.max(1, total)) * 97.4} 97.4`}
                transform="rotate(-90 18 18)"
              />
            </svg>
            <p>
              <b>{nbObtenus}</b> / {total}
              <span>badges obtenus</span>
            </p>
          </div>
          {profil.est_moi && (
            <p className="reglage-note" aria-live="polite" style={{ marginTop: 0 }}>
              {badges.epingles.length} badge{badges.epingles.length > 1 ? 's' : ''} épinglé
              {badges.epingles.length > 1 ? 's' : ''} sur {badges.epingles_max}
              {plein && ' : retirez-en un pour en épingler un autre.'}
            </p>
          )}
          <div className="segments" role="group" aria-label="Afficher">
            {FILTRES.map((f) => (
              <button key={f.code} type="button" aria-pressed={filtre === f.code} onClick={() => setFiltre(f.code)}>
                {f.libelle}
              </button>
            ))}
          </div>
          {groupesVisibles.length > 1 && (
            <nav aria-label="Groupes de badges" className="badges-sommaire">
              {groupesVisibles.map(([groupe]) => {
                // Les comptes portent sur tout le groupe, quel que soit le filtre.
                const fams = groupes.find(([g]) => g === groupe)?.[1] ?? []
                const n = fams.reduce((a, f) => a + obtenus(f), 0)
                const t = fams.reduce((a, f) => a + f.badges.length, 0)
                return (
                  <a key={groupe} href={`#${ancre(groupe)}`}>
                    <span>{groupe}</span>
                    <span className="badges-sommaire-compte">
                      {n} sur {t}
                    </span>
                    <Jauge part={n} total={t} />
                  </a>
                )
              })}
            </nav>
          )}
          <p className="reglage-note" style={{ marginTop: 0 }}>
            Une œuvre compte quand elle est marquée terminée <strong>et</strong> notée.
          </p>
        </aside>

        <div className="flex flex-col" style={{ gap: 'var(--space-12)', minWidth: 0 }}>
          {groupesVisibles.length === 0 && (
            <EtatVide
              titre={filtre === 'obtenus' ? 'Aucun badge obtenu pour l’instant' : 'Tous les badges sont obtenus'}
              message={
                filtre === 'obtenus'
                  ? 'Une œuvre compte quand elle est marquée terminée et notée.'
                  : 'Il ne reste aucun badge à obtenir.'
              }
            />
          )}
          {groupesVisibles.map(([groupe, visibles]) => {
            return (
              <section key={groupe} aria-labelledby={ancre(groupe)} className="flex flex-col" style={{ gap: 'var(--space-10)' }}>
                <h2 id={ancre(groupe)} className="badges-groupe">
                  {groupe}
                </h2>
                {visibles.map((f) => {
                  const n = obtenus(f)
                  return (
                    <section key={f.domaine} className="badges-famille">
                      <div className="badges-famille-tete">
                        <h3>{f.famille}</h3>
                        <span className="reglage-note" style={{ marginTop: 0 }}>
                          {n} sur {f.badges.length} · {resumeFamille(f.domaine, f.compte)}
                          {f.etat ? ' · suit la situation actuelle : se perd si elle change' : ''}
                        </span>
                        <Jauge part={n} total={f.badges.length} />
                      </div>
                      <ul className="badges-grille">
                        {f.badges.filter(garde).map((b) => {
                          const epingle = codesEpingles.has(b.code)
                          return (
                            <CarteBadge
                              key={b.code}
                              badge={b}
                              progression={b.palier > 1 || b.chiffre ? f.compte : undefined}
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
              </section>
            )
          })}
        </div>
      </div>
    </div>
  )
}
