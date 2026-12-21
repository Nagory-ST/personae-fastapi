/**
 * Statistiques détaillées d'un profil (lot K, 17/12/2026).
 *
 * Kévin trouvait le profil chargé de graphiques : on y garde l'étagère des
 * genres, et le reste vit ici (notes données, époques, année en pellicule,
 * répartition par domaine). Mêmes règles d'accès que le profil : un profil
 * privé vu par un tiers ne livre aucun chiffre, l'API ne les renvoie pas.
 *
 * Lot Z (21/12) : tête réduite et onglets, et les mêmes graphiques rangés en
 * cartes qui occupent la largeur ; l'étagère des genres est aussi ici.
 */

'use client'

import { useParams } from 'next/navigation'
import { useEffect, useState } from 'react'
import { EtatChargement, EtatErreur, EtatVide } from '@/components/Etats'
import { Etagere, Frise, NotesDonnees, Pellicule12 } from '@/components/Gouts'
import { useTitrePage } from '@/components/Navigation'
import { TeteProfil } from '@/components/TeteProfil'
import { api, type ErreurApi, formaterNote } from '@/lib/api'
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

  const entete = <TeteProfil profil={profil} actif="statistiques" titre="Statistiques" />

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

  // La tranche de notes la plus fréquente (8 = de 8 à 8,9), pour la phrase
  // sous la moyenne.
  const frequente = gouts?.notes.reduce((a, b) => (b.nombre > a.nombre ? b : a), gouts.notes[0])

  return (
    <div className="flex flex-col" style={{ gap: 'var(--space-8)' }}>
      {entete}
      <p className="reglage-note" style={{ marginTop: 0 }}>
        Calculées à partir des notes et de la collection.
      </p>
      {!gouts || profil.nb_avis === 0 ? (
        <EtatVide
          titre="Pas encore de statistiques"
          message="Elles apparaissent avec les premières notes."
          action={{ libelle: 'Explorer le catalogue', href: '/explorer' }}
        />
      ) : (
        <div className="stats-grille">
          <section className="bloc stats-8" aria-labelledby="st-notes">
            <h2 id="st-notes" className="bloc-titre">Notes données</h2>
            <NotesDonnees notes={gouts.notes} moyenne={profil.note_moyenne} />
          </section>
          <section className="bloc stats-4" aria-labelledby="st-moyenne">
            <h2 id="st-moyenne" className="bloc-titre">Note moyenne</h2>
            <p className="stats-grand">{formaterNote(profil.note_moyenne)}</p>
            <p className="reglage-note">
              sur {profil.nb_avis} avis.
              {/* Dite autour du milieu de la tranche, dans l'échelle choisie (sur 10
                  ou sur 5) : jamais deux échelles dans la même carte (audit Z). */}
              {frequente && frequente.nombre > 0 &&
                ` ${frequente.nombre} notes sur ${profil.nb_avis} tournent autour de ${formaterNote(Math.min(10, frequente.tranche + 0.5))}.`}
            </p>
          </section>
          <section className="bloc stats-12" aria-labelledby="st-mois">
            <h2 id="st-mois" className="bloc-titre">Avis sur 12 mois</h2>
            <Pellicule12 activite={gouts.activite} />
          </section>
          <section className="bloc stats-6" aria-labelledby="st-epoques">
            <h2 id="st-epoques" className="bloc-titre">Époques préférées</h2>
            <Frise decennies={gouts.decennies} />
          </section>
          {gouts.genres.length > 0 && (
            <section className="bloc stats-6" aria-labelledby="st-genres">
              <h2 id="st-genres" className="bloc-titre">Genres les plus notés</h2>
              <Etagere genres={gouts.genres} />
            </section>
          )}
          {total > 0 && (
            <section className="bloc stats-12" aria-labelledby="st-repartition">
              <h2 id="st-repartition" className="bloc-titre">Répartition de la collection</h2>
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
