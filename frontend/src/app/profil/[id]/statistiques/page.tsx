/**
 * Statistiques détaillées d'un profil (lot K, 17/12/2026).
 *
 * Kévin trouvait le profil chargé de graphiques : on y garde l'étagère des
 * genres, et le reste vit ici (notes données, époques, année en pellicule,
 * répartition par domaine). Mêmes règles d'accès que le profil : un profil
 * privé vu par un tiers ne livre aucun chiffre, l'API ne les renvoie pas.
 */

'use client'

import Link from 'next/link'
import { useParams } from 'next/navigation'
import { useEffect, useState } from 'react'
import { EtatChargement, EtatErreur, EtatVide } from '@/components/Etats'
import { Frise, NotesDonnees, Pellicule12, TitreReleve } from '@/components/Gouts'
import { useTitrePage } from '@/components/Navigation'
import { api, type ErreurApi } from '@/lib/api'
import type { Profil } from '@/lib/types'

export default function PageStatistiques() {
  const { id } = useParams<{ id: string }>()
  const [profil, setProfil] = useState<Profil | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  useTitrePage(profil ? `Statistiques — ${profil.display_name ?? profil.pseudo}` : null)

  useEffect(() => {
    api
      .get<Profil>(`/users/${id}/profil`)
      .then(setProfil)
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [id])

  if (erreur) return <EtatErreur message={erreur} />
  if (!profil) return <EtatChargement lignes={3} />

  const nom = profil.display_name ?? profil.pseudo
  const entete = (
    <header className="flex flex-col" style={{ gap: 'var(--space-2)' }}>
      <h1 className="titre-page">Statistiques</h1>
      <p className="reglage-note" style={{ marginTop: 0 }}>
        de <Link href={`/profil/${profil.id}`}>{nom}</Link> · calculées à partir des notes et de la collection
      </p>
    </header>
  )

  if (profil.prive) {
    return (
      <div className="flex flex-col" style={{ gap: 'var(--space-8)' }}>
        {entete}
        <EtatVide
          titre="Ce profil est privé"
          message="Ses statistiques ne sont visibles que par son titulaire."
          action={{ libelle: 'Explorer le catalogue', href: '/explorer' }}
        />
      </div>
    )
  }

  const gouts = profil.gouts
  const total = Object.values(profil.repartition).reduce((a, b) => a + b, 0)

  return (
    <div className="flex flex-col" style={{ gap: 'var(--space-12)' }}>
      {entete}
      {!gouts || profil.nb_avis === 0 ? (
        <EtatVide
          titre="Pas encore de statistiques"
          message="Elles apparaissent avec les premières notes."
          action={{ libelle: 'Explorer le catalogue', href: '/explorer' }}
        />
      ) : (
        <div className="releve">
          <section className="releve-bloc" style={{ gridArea: 'notes' }}>
            <TitreReleve niveau={2}>Notes données</TitreReleve>
            <NotesDonnees notes={gouts.notes} moyenne={profil.note_moyenne} />
          </section>
          <section className="releve-bloc" style={{ gridArea: 'epoques' }}>
            <TitreReleve niveau={2}>Époques préférées</TitreReleve>
            <Frise decennies={gouts.decennies} />
          </section>
          <section className="releve-bloc" style={{ gridArea: 'bobine' }}>
            <TitreReleve niveau={2}>Avis sur 12 mois</TitreReleve>
            <Pellicule12 activite={gouts.activite} />
          </section>
          {total > 0 && (
            <section className="releve-bloc" style={{ gridArea: 'repartition' }}>
              <TitreReleve niveau={2}>Répartition de la collection</TitreReleve>
              <ul className="flex flex-col" style={{ gap: 'var(--space-2)', maxWidth: 520 }}>
                {Object.entries(profil.repartition).map(([domaine, nombre]) => (
                  <li key={domaine} className="profil-barre">
                    <span className="profil-barre-libelle">{domaine}</span>
                    <span className="profil-barre-piste" aria-hidden="true">
                      <span
                        className="profil-barre-plein"
                        style={{ width: `${(nombre / total) * 100}%`, background: 'var(--color-accent)' }}
                      />
                    </span>
                    <span className="profil-barre-valeur">{nombre}</span>
                  </li>
                ))}
              </ul>
              <p className="reglage-note">La somme des domaines égale le total de la collection ({total}).</p>
            </section>
          )}
        </div>
      )}
    </div>
  )
}
