/**
 * Profil — écran 8 du scénario, enrichi au lot P (17/12/2026).
 *
 * Bannière à la couleur d'un genre choisi, vitrine « mes 4 », statistiques de
 * goûts. Tous les chiffres viennent de l'API, qui les recalcule : aucun n'est
 * stocké, aucun n'est écrit en dur.
 *
 * Un profil PRIVÉ vu par un tiers n'affiche que le pseudo : l'API ne renvoie
 * rien d'autre, il n'y a donc rien à masquer côté navigateur.
 */

'use client'

import Link from 'next/link'
import { useParams } from 'next/navigation'
import { useEffect, useState } from 'react'
import { EnTeteSection } from '@/components/AppShell'
import { EtatChargement, EtatErreur, EtatVide } from '@/components/Etats'
import { useHalo } from '@/components/Halo'
import { Icon } from '@/components/Icon'
import { couleursGenre, Motif } from '@/components/Jaquette'
import { useTitrePage } from '@/components/Navigation'
import { Distribution } from '@/components/Rating'
import { GrilleOeuvres, WorkCard } from '@/components/WorkCard'
import { api, formaterNote, type ErreurApi } from '@/lib/api'
import type { Profil } from '@/lib/types'

const MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.']

export default function PageProfil() {
  const { id } = useParams<{ id: string }>()
  const [profil, setProfil] = useState<Profil | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  useTitrePage(profil ? (profil.display_name ?? profil.pseudo) : null)
  useHalo(profil?.banniere_genre)

  useEffect(() => {
    api
      .get<Profil>(`/users/${id}/profil`)
      .then(setProfil)
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [id])

  if (erreur) return <EtatErreur message={erreur} />
  if (!profil) return <EtatChargement lignes={3} />

  const nom = profil.display_name ?? profil.pseudo
  const couleurs = couleursGenre(profil.banniere_genre)

  const bandeau = (
    <div
      className="fiche-bandeau"
      aria-hidden="true"
      style={{ '--fond': couleurs.fond } as React.CSSProperties}
    >
      <svg viewBox="0 100 150 120">
        <Motif genre={profil.banniere_genre} couleur={couleurs.encre} />
      </svg>
    </div>
  )

  if (profil.prive) {
    return (
      <div className="flex flex-col" style={{ gap: 'var(--space-8)' }}>
        {bandeau}
        <header>
          <h1 className="titre-page">{nom}</h1>
          <p className="reglage-note">@{profil.pseudo}</p>
        </header>
        <EtatVide
          titre="Ce profil est privé"
          message="Ses statistiques, sa vitrine et sa collection ne sont visibles que par son titulaire. Ses avis restent lisibles sur les fiches des œuvres."
          action={{ libelle: 'Explorer le catalogue', href: '/explorer' }}
        />
      </div>
    )
  }

  const total = Object.values(profil.repartition).reduce((a, b) => a + b, 0)
  const gouts = profil.gouts
  const maxGenre = Math.max(1, ...(gouts?.genres.map((g) => g.nombre) ?? [1]))
  const maxMois = Math.max(1, ...(gouts?.activite.map((m) => m.nombre) ?? [1]))

  return (
    <div className="flex flex-col" style={{ gap: 'var(--space-12)' }}>
      <div className="flex flex-col" style={{ gap: 'var(--space-5)' }}>
        {bandeau}
        <header className="flex flex-wrap items-end justify-between" style={{ gap: 'var(--space-4)' }}>
          <div className="flex flex-col" style={{ gap: 'var(--space-2)' }}>
            <h1 className="titre-page">{nom}</h1>
            {/* Le pseudo est unique, le nom affiché ne l'est pas : on montre
                toujours le pseudo, pour qu'aucun nom ne puisse en imiter un autre. */}
            <p className="reglage-note" style={{ marginTop: 0 }}>@{profil.pseudo}</p>
            {profil.bio && <p style={{ maxWidth: 620 }}>{profil.bio}</p>}
            <p style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-secondary)' }}>
              {profil.nb_abonnements} abonnement{profil.nb_abonnements > 1 ? 's' : ''} ·{' '}
              {profil.nb_abonnes} abonné{profil.nb_abonnes > 1 ? 's' : ''}
            </p>
          </div>
          {profil.est_moi && (
            <div className="flex flex-col items-end" style={{ gap: 'var(--space-2)' }}>
              <span className="pastille pastille-info">
                {profil.visibilite === 'public'
                  ? 'Profil public'
                  : 'Profil privé — visible par vous seul'}
              </span>
              <Link href="/reglages" className="entete-connexion flex items-center" style={{ gap: 'var(--space-2)' }}>
                <Icon nom="reglages" taille={16} />
                Modifier mon profil
              </Link>
            </div>
          )}
        </header>
      </div>

      {/* --- Vitrine ------------------------------------------------------- */}
      <section>
        <EnTeteSection
          titre="Vitrine"
          description={profil.est_moi ? 'Vos quatre œuvres, dans l\'ordre où vous les avez épinglées.' : null}
        />
        {profil.vitrine.length === 0 && !profil.est_moi ? (
          <p className="reglage-note">Aucune œuvre épinglée pour l'instant.</p>
        ) : (
          <div className="flex flex-wrap" style={{ gap: 'var(--space-6)' }}>
            {profil.vitrine.map((oeuvre, i) => (
              <WorkCard key={oeuvre.id} oeuvre={oeuvre} rang={i} />
            ))}
            {profil.est_moi &&
              Array.from({ length: 4 - profil.vitrine.length }, (_, i) => (
                <div key={`vide-${i}`} className="vitrine-vide">
                  <Icon nom="pin" taille={20} />
                  <span>Épinglez une œuvre depuis sa fiche</span>
                </div>
              ))}
          </div>
        )}
      </section>

      <section className="flex flex-wrap" style={{ gap: 'var(--space-4)' }}>
        <Statistique valeur={String(profil.nb_avis)} libelle="avis écrits" />
        <Statistique valeur={formaterNote(profil.note_moyenne)} libelle="note moyenne" accent />
        <Statistique valeur={String(profil.nb_collection)} libelle="en collection" />
        <Statistique valeur={String(profil.nb_vus)} libelle="terminés" />
      </section>

      {/* --- Goûts ---------------------------------------------------------- */}
      {gouts && profil.nb_avis > 0 && (
        <section>
          <EnTeteSection
            titre="Goûts"
            description="Calculés à partir des notes et de la collection — rien n'est déclaré à la main."
          />
          <div className="profil-gouts">
            <div className="profil-carte">
              <h3 className="profil-carte-titre">Genres les plus notés</h3>
              <ul className="flex flex-col" style={{ gap: 'var(--space-2)' }}>
                {gouts.genres.map((g) => (
                  <li key={g.slug} className="profil-barre">
                    <span className="profil-barre-libelle">{g.label}</span>
                    <span className="profil-barre-piste" aria-hidden="true">
                      <span
                        className="profil-barre-plein"
                        style={{
                          width: `${(g.nombre / maxGenre) * 100}%`,
                          background: couleursGenre(g.slug).encre,
                        }}
                      />
                    </span>
                    <span className="profil-barre-valeur">
                      {g.nombre} · {formaterNote(g.moyenne)}
                    </span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="profil-carte">
              <h3 className="profil-carte-titre">Notes données</h3>
              <Distribution donnees={gouts.notes} />
            </div>

            <div className="profil-carte">
              <h3 className="profil-carte-titre">Époques préférées</h3>
              <ul className="flex flex-wrap" style={{ gap: 'var(--space-2)' }}>
                {gouts.decennies.map((d) => (
                  <li key={d.decennie} className="pastille" style={{ cursor: 'default' }}>
                    Années {d.decennie} · {d.nombre}
                  </li>
                ))}
              </ul>
            </div>

            <div className="profil-carte">
              <h3 className="profil-carte-titre">Avis sur 12 mois</h3>
              <div className="profil-activite" role="img" aria-label={gouts.activite.map((m) => `${libelleMois(m.mois)} : ${m.nombre}`).join(', ')}>
                {gouts.activite.map((m) => (
                  <span key={m.mois} className="profil-activite-mois">
                    <span
                      className="profil-activite-barre barre-note"
                      style={{ height: `${Math.max((m.nombre / maxMois) * 100, 3)}%`, opacity: m.nombre ? 0.85 : 0.25 }}
                    />
                    <span className="profil-activite-libelle">{libelleMois(m.mois).slice(0, 1)}</span>
                  </span>
                ))}
              </div>
            </div>
          </div>
        </section>
      )}

      {total > 0 && (
        <section>
          <EnTeteSection
            titre="Répartition"
            description="La somme des domaines égale le total de la collection."
          />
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
        </section>
      )}

      <section>
        <EnTeteSection titre="Coups de cœur" />
        {profil.coups_de_coeur.length === 0 ? (
          <EtatVide
            titre="Aucun coup de cœur"
            message="Les œuvres marquées comme coup de cœur apparaîtront ici."
          />
        ) : (
          <GrilleOeuvres oeuvres={profil.coups_de_coeur} />
        )}
      </section>
    </div>
  )
}

function libelleMois(cle: string): string {
  const [annee, mois] = cle.split('-')
  return `${MOIS[Number(mois) - 1]} ${annee}`
}

function Statistique({
  valeur,
  libelle,
  accent,
}: {
  valeur: string
  libelle: string
  accent?: boolean
}) {
  return (
    <div
      className="flex flex-col rounded-lg border border-border bg-glass"
      style={{ padding: 'var(--card-padding)', minWidth: 148, gap: 'var(--space-1)' }}
    >
      <span
        className="font-display font-bold"
        style={{
          fontSize: 'var(--text-title)',
          color: accent ? 'var(--color-accent)' : 'var(--color-text)',
        }}
      >
        {valeur}
      </span>
      <span style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-secondary)' }}>
        {libelle}
      </span>
    </div>
  )
}
