/**
 * Accueil — écran 1 du scénario de démonstration.
 *
 * Sélections éditoriales, puis fil **chronologique** des avis des comptes
 * suivis. Aucun algorithme d'engagement : c'est un parti pris explicite,
 * présenté comme tel au commanditaire.
 */

'use client'

import { useEffect, useState } from 'react'
import { EnTeteSection } from '@/components/AppShell'
import { EtatChargement, EtatErreur } from '@/components/Etats'
import { Jaquette } from '@/components/Jaquette'
import { useTitrePage } from '@/components/Navigation'
import { RangeeOeuvres } from '@/components/WorkCard'
import { api, formaterNote } from '@/lib/api'
import type { Accueil, Activite, Suggestion, Utilisateur } from '@/lib/types'
import Link from 'next/link'

export default function PageAccueil() {
  const [donnees, setDonnees] = useState<Accueil | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  useTitrePage('Accueil')
  const [suggestions, setSuggestions] = useState<Suggestion[]>([])

  useEffect(() => {
    api
      .get<Accueil>('/accueil')
      .then(setDonnees)
      .catch((e) => setErreur(e.message))
    // « Pour vous » : seulement pour un compte connecté ; un visiteur ne voit
    // rien (et ne provoque aucune erreur dans la console).
    api
      .get<Utilisateur | null>('/auth/session')
      .then((u) => (u ? api.get<Suggestion[]>('/moi/suggestions') : []))
      .then(setSuggestions)
      .catch(() => setSuggestions([]))
  }, [])

  if (erreur) return <EtatErreur message={erreur} />
  if (!donnees) return <EtatChargement lignes={4} />

  return (
    <div className="flex flex-col" style={{ gap: 'var(--space-12)' }}>
      <header>
        <h1 className="titre-page">Votre bibliothèque</h1>
        <p
          style={{
            fontSize: 'var(--text-body)',
            color: 'var(--color-text-secondary)',
            marginTop: 'var(--space-2)',
          }}
        >
          Films, séries et livres au même endroit — et les liens entre eux.
        </p>
      </header>

      {suggestions.length > 0 && (
        <section>
          <EnTeteSection
            titre="Pour vous"
            description="À partir de vos notes et de vos goûts. Chaque suggestion dit pourquoi elle est là."
          />
          <RangeeOeuvres
            oeuvres={suggestions.map((s) => s.work)}
            complements={Object.fromEntries(
              suggestions.map((s) => [
                s.work.id,
                <span key={s.work.id} className="suggestion-raison">
                  {s.raison}
                </span>,
              ]),
            )}
          />
        </section>
      )}

      {donnees.selections.map((theme) => (
        <section key={theme.slug}>
          <EnTeteSection titre={theme.label} description={theme.description} />
          <RangeeOeuvres oeuvres={theme.oeuvres} />
        </section>
      ))}

      <section>
        <EnTeteSection
          titre={donnees.activite.length > 0 ? 'Les avis des comptes que vous suivez' : 'À découvrir'}
          description={
            donnees.activite.length > 0
              ? 'Par ordre chronologique, sans tri algorithmique.'
              : 'Les œuvres les mieux notées du catalogue.'
          }
        />

        {donnees.activite.length > 0 ? (
          <ul className="flex flex-col" style={{ gap: 'var(--space-3)' }}>
            {donnees.activite.map((entree, index) => (
              <EntreeFil key={`${entree.auteur_id}-${entree.work.id}-${index}`} entree={entree} />
            ))}
          </ul>
        ) : (
          <RangeeOeuvres oeuvres={donnees.decouverte} />
        )}
      </section>
    </div>
  )
}

/**
 * Une entrée du fil.
 *
 * Retour du 17/12 : une note sans texte occupait une carte entière, presque
 * vide. Elle tient désormais sur une ligne ; seul un avis rédigé ouvre une
 * carte, et son texte est coupé à trois lignes avec « Lire la suite ».
 */
function EntreeFil({ entree }: { entree: Activite }) {
  const [deplie, setDeplie] = useState(false)
  const date = entree.created_at.split('-').reverse().join('/')
  const long = (entree.body?.length ?? 0) > 220

  const phrase = (
    <span style={{ fontSize: 'var(--text-ui)' }}>
      <Link
        href={`/profil/${entree.auteur_id}`}
        style={{ color: 'var(--color-text-accent)', fontWeight: 600 }}
      >
        {entree.auteur_pseudo}
      </Link>{' '}
      <span style={{ color: 'var(--color-text-secondary)' }}>a noté</span>{' '}
      <Link href={`/oeuvres/${entree.work.slug}`} className="font-display" style={{ fontWeight: 600 }}>
        {entree.work.title}
      </Link>{' '}
      <span style={{ color: 'var(--color-text-secondary)' }}>
        ({entree.work.type_label.toLowerCase()}, {entree.work.release_year ?? '—'})
      </span>
    </span>
  )

  const note = (
    <span
      className="font-display font-bold"
      style={{ fontSize: 'var(--text-heading)', color: 'var(--color-accent)', lineHeight: 1 }}
    >
      {formaterNote(entree.rating)}
    </span>
  )

  const vignette = (taille: number) => (
    <Link href={`/oeuvres/${entree.work.slug}`} tabIndex={-1} aria-hidden="true">
      <Jaquette
        titre={entree.work.title}
        type={entree.work.type}
        genre={entree.work.genre}
        largeur={taille}
        hauteur={Math.round((taille * 220) / 150)}
      />
    </Link>
  )

  if (!entree.body) {
    return (
      <li
        className="flex items-center border-b border-border"
        style={{ gap: 'var(--space-3)', paddingBottom: 'var(--space-3)' }}
      >
        {vignette(36)}
        <span style={{ flex: 1, minWidth: 0 }}>{phrase}</span>
        {note}
        <span style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-secondary)' }}>
          {date}
        </span>
      </li>
    )
  }

  return (
    <li
      className="flex rounded-lg border border-border bg-glass"
      style={{ gap: 'var(--space-4)', padding: 'var(--card-padding)' }}
    >
      {vignette(64)}
      <div className="flex flex-col" style={{ gap: 'var(--space-2)', flex: 1, minWidth: 0 }}>
        <div className="flex items-baseline" style={{ gap: 'var(--space-3)' }}>
          <span style={{ flex: 1, minWidth: 0 }}>{phrase}</span>
          {note}
        </div>
        <p className={deplie ? undefined : 'coupe-3'} style={{ fontSize: 'var(--text-body)' }}>
          {entree.body}
        </p>
        <div className="flex items-center" style={{ gap: 'var(--space-4)' }}>
          {long && (
            <button
              type="button"
              onClick={() => setDeplie(!deplie)}
              aria-expanded={deplie}
              style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-accent)' }}
            >
              {deplie ? 'Réduire' : 'Lire la suite'}
            </button>
          )}
          <span style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-secondary)' }}>
            {date}
          </span>
        </div>
      </div>
    </li>
  )
}
