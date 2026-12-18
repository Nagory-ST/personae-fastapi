/**
 * Profil — écran 8 du scénario, enrichi au lot P puis allégé au lot K
 * (17/12/2026) : chiffres, badges épinglés, vitrine, genres, coups de cœur.
 * Le détail (notes, époques, année, répartition) est sur la page
 * « Statistiques ». Tous les chiffres viennent de l'API, qui les recalcule.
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
import { critere, MedailleBadge } from '@/components/Badge'
import { Etagere, Generique } from '@/components/Gouts'
import { useHalo } from '@/components/Halo'
import { Icon } from '@/components/Icon'
import { Avatar } from '@/components/Avatar'
import { Banniere } from '@/components/Banniere'
import { couleursGenre } from '@/components/Jaquette'
import { useTitrePage } from '@/components/Navigation'
import { GrilleOeuvres, WorkCard } from '@/components/WorkCard'
import { api, formaterNote, type ErreurApi } from '@/lib/api'
import type { Profil } from '@/lib/types'

export default function PageProfil() {
  const { id } = useParams<{ id: string }>()
  const [profil, setProfil] = useState<Profil | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  useTitrePage(profil ? (profil.display_name ?? profil.pseudo) : null)
  useHalo(profil?.banniere_genre)
  useFonduTheme(profil?.prive === false && profil.theme_profil === 'banniere' ? profil.banniere_genre : undefined)

  useEffect(() => {
    api
      .get<Profil>(`/users/${id}/profil`)
      .then(setProfil)
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [id])

  if (erreur) return <EtatErreur message={erreur} />
  if (!profil) return <EtatChargement lignes={3} />

  const nom = profil.display_name ?? profil.pseudo
  // Lot U : l'avatar chevauche le coin bas gauche de la bannière, laissé vide
  // par les motifs pour lui.
  const bandeau = (
    <div className="profil-tete">
      <Banniere genre={profil.banniere_genre} utilisateurId={profil.id} version={profil.banniere_version} />
      <Avatar utilisateurId={profil.id} avatar={profil.avatar} taille={96} className="profil-avatar" />
    </div>
  )
  // Lot T : thème assorti à la bannière, choisi par le titulaire. Les accents
  // (chiffres, titres de section, liens, filets) prennent l'encre du genre ;
  // le fond, le texte et le métal des badges ne changent pas.
  // L'encre (--encre-theme) est posée sur <html> par useFonduTheme.
  const theme = profil.theme_profil === 'banniere'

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

  return (
    <div
      className="flex flex-col profil-theme"
      data-theme-profil={theme ? 'banniere' : undefined}
      style={{ gap: 'var(--space-12)' }}
    >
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
              <Link href="/classement" className="badge-epingler" style={{ marginTop: 0 }}>
                Classement entre amis
              </Link>
            </div>
          )}
        </header>
      </div>

      <Generique
        chiffres={[
          { valeur: String(profil.nb_avis), libelle: 'avis écrits' },
          { valeur: formaterNote(profil.note_moyenne), libelle: 'note moyenne' },
          { valeur: String(profil.nb_collection), libelle: 'en collection' },
          { valeur: String(profil.nb_vus), libelle: 'terminés' },
        ]}
      />

      {/* --- Badges épinglés ----------------------------------------------- */}
      <section>
        <EnTeteSection
          titre="Badges"
          description={`${profil.nb_badges} obtenu${profil.nb_badges > 1 ? 's' : ''} sur ${profil.nb_badges_total}`}
          lien={{ libelle: 'Tous les badges', href: `/profil/${profil.id}/badges` }}
        />
        {profil.badges_epingles.length === 0 ? (
          <p className="reglage-note">
            {profil.est_moi
              ? 'Épinglez jusqu’à 5 badges depuis la page des badges.'
              : 'Aucun badge épinglé pour l’instant.'}
          </p>
        ) : (
          <ul className="badges-epingles">
            {profil.badges_epingles.map((b) => (
              <li key={b.code}>
                <MedailleBadge badge={b} taille={88} />
                <span>{b.nom}</span>
                <span className="sr-only">{critere(b.domaine, b.palier)}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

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

      {/* --- Genres : le seul graphique gardé sur le profil (lot K) -------- */}
      {profil.gouts && profil.nb_avis > 0 && (
        <section>
          <EnTeteSection
            titre="Genres les plus notés"
            description="Calculés à partir des notes : rien n'est déclaré à la main."
            lien={{ libelle: 'Statistiques détaillées', href: `/profil/${profil.id}/statistiques` }}
          />
          <Etagere genres={profil.gouts.genres} />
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

/**
 * Lot T : fond du thème assorti. Pose l'attribut et l'encre sur <html>, où
 * vivent l'arrière-plan et la pellicule du haut ; les retire en quittant la page.
 * `undefined` = pas de thème ; `null` = thème sans couleur de bannière (défaut).
 */
function useFonduTheme(genre: string | null | undefined): void {
  useEffect(() => {
    if (genre === undefined) return
    const racine = document.documentElement
    racine.dataset.themeProfil = 'banniere'
    racine.style.setProperty('--encre-theme', couleursGenre(genre).encre)
    return () => {
      delete racine.dataset.themeProfil
      racine.style.removeProperty('--encre-theme')
    }
  }, [genre])
}
