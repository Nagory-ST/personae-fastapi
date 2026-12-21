/**
 * Ma collection — écran 7 du scénario.
 *
 * L'entrée créée à l'étape 6 doit y apparaître immédiatement. Filtres par
 * domaine et par statut, plus les coups de cœur.
 *
 * Le compteur affiché porte sur **ce qui est visible**, pas sur un total
 * global : afficher « 58 » au-dessus de trois cartes est le défaut relevé dans
 * les maquettes.
 */

'use client'

import { useSearchParams } from 'next/navigation'
import { useEffect, useState } from 'react'
import { EtatChargement, EtatErreur, EtatVide } from '@/components/Etats'
import { useTitrePage } from '@/components/Navigation'
import { WorkCard } from '@/components/WorkCard'
import { api, ErreurApi } from '@/lib/api'
import { libelleStatut } from '@/lib/statuts'
import type { EntreeCollection } from '@/lib/types'
import Link from 'next/link'

// Libellés communs à tous les domaines : la liste mélange films, livres et
// albums. Chaque carte, elle, porte le verbe de son type (lib/statuts.ts).
const STATUTS = [
  { code: '', libelle: 'Tout' },
  { code: 'to_consume', libelle: 'À découvrir' },
  { code: 'consumed', libelle: 'Terminé' },
  { code: 'dropped', libelle: 'Abandonné' },
] as const

const TRIS = [
  { code: 'ajout', libelle: 'Ajout récent' },
  { code: 'titre', libelle: 'A → Z' },
  { code: 'titre_desc', libelle: 'Z → A' },
  { code: 'sortie_recente', libelle: 'Sortie récente' },
  { code: 'sortie_ancienne', libelle: 'Sortie ancienne' },
] as const

const DOMAINES = [
  { code: '', libelle: 'Tout' },
  { code: 'film', libelle: 'Films' },
  { code: 'serie', libelle: 'Séries' },
  { code: 'book', libelle: 'Livres' },
  { code: 'album', libelle: 'Musique' },
] as const

export default function PageCollection() {
  const [statut, setStatut] = useState('')
  const [domaine, setDomaine] = useState('')
  const [coupsDeCoeur, setCoupsDeCoeur] = useState(false)
  const [tri, setTri] = useState('ajout')
  const [donnees, setDonnees] = useState<{ items: EntreeCollection[]; total: number } | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [nonConnecte, setNonConnecte] = useState(false)
  useTitrePage('Ma collection')

  // Lot X : les filtres vivent dans l'adresse, comme dans Explorer. Les
  // raccourcis de la bande (À découvrir, Terminées…) y mènent, et un retour
  // arrière retrouve la sélection.
  const adresse = useSearchParams().toString()
  const [pret, setPret] = useState(false)
  useEffect(() => {
    const q = new URLSearchParams(adresse)
    const s = q.get('statut') ?? ''
    setStatut(STATUTS.some((x) => x.code === s) ? s : '')
    const d = q.get('type') ?? ''
    setDomaine(DOMAINES.some((x) => x.code === d) ? d : '')
    setCoupsDeCoeur(q.get('coup_de_coeur') === '1')
    const t = q.get('tri') ?? ''
    setTri(TRIS.some((x) => x.code === t) ? t : 'ajout')
    setPret(true)
  }, [adresse])

  useEffect(() => {
    if (!pret) return
    const q = new URLSearchParams()
    if (statut) q.set('statut', statut)
    if (domaine) q.set('type', domaine)
    if (coupsDeCoeur) q.set('coup_de_coeur', '1')
    if (tri !== 'ajout') q.set('tri', tri)
    const voulue = q.toString() ? `?${q}` : ''
    if (voulue !== window.location.search) {
      window.history.replaceState(null, '', voulue || window.location.pathname)
    }
  }, [pret, statut, domaine, coupsDeCoeur, tri])

  useEffect(() => {
    if (!pret) return
    const parametres = new URLSearchParams()
    if (statut) parametres.set('statut', statut)
    if (domaine) parametres.set('type', domaine)
    if (coupsDeCoeur) parametres.set('coup_de_coeur', 'true')
    if (tri !== 'ajout') parametres.set('tri', tri)

    setDonnees(null)
    api
      .get<{ items: EntreeCollection[]; total: number }>(`/collection?${parametres}`)
      .then(setDonnees)
      .catch((e: ErreurApi) => {
        if (e.estNonAutorise) setNonConnecte(true)
        else setErreur(e.message)
      })
  }, [pret, statut, domaine, coupsDeCoeur, tri])

  if (nonConnecte) {
    return (
      <EtatVide
        titre="Votre collection vous attend"
        message="Connectez-vous pour retrouver ce que vous avez vu, lu et aimé."
        action={{ libelle: 'Se connecter', href: '/connexion' }}
      />
    )
  }
  if (erreur) return <EtatErreur message={erreur} />

  return (
    <div className="flex flex-col" style={{ gap: 'var(--space-6)' }}>
      <h1 className="titre-page">
        Ma collection
      </h1>

      <div className="flex flex-wrap items-center" style={{ gap: 'var(--space-2)' }}>
        {DOMAINES.map((d) => (
          <Bouton key={d.code} actif={domaine === d.code} onClick={() => setDomaine(d.code)}>
            {d.libelle}
          </Bouton>
        ))}
        <span style={{ width: 'var(--space-4)' }} />
        {STATUTS.map((s) => (
          <Bouton key={s.code} actif={statut === s.code} onClick={() => setStatut(s.code)}>
            {s.libelle}
          </Bouton>
        ))}
        <span style={{ width: 'var(--space-4)' }} />
        <Bouton actif={coupsDeCoeur} onClick={() => setCoupsDeCoeur((v) => !v)}>
          Coups de cœur
        </Bouton>
      </div>

      <div
        className="flex flex-wrap items-center"
        style={{ gap: 'var(--space-2)' }}
        role="group"
        aria-label="Trier ma collection"
      >
        <span
          className="uppercase"
          style={{
            fontSize: 'var(--text-micro)',
            letterSpacing: 'var(--tracking-micro)',
            color: 'var(--color-text-secondary)',
            marginRight: 'var(--space-2)',
          }}
        >
          Trier par
        </span>
        {TRIS.map((t) => (
          <Bouton key={t.code} actif={tri === t.code} onClick={() => setTri(t.code)}>
            {t.libelle}
          </Bouton>
        ))}
      </div>

      {donnees && (
        <p style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-secondary)' }}>
          {donnees.total} entrée{donnees.total > 1 ? 's' : ''}
        </p>
      )}

      {!donnees ? (
        <EtatChargement lignes={2} />
      ) : donnees.items.length === 0 ? (
        <EtatVide
          titre="Rien ici pour l'instant"
          message={
            statut || domaine || coupsDeCoeur
              ? 'Aucune entrée ne correspond à ces filtres.'
              : "Votre collection est vide. Explorez le catalogue pour y ajouter une première œuvre."
          }
          action={{ libelle: 'Explorer', href: '/explorer' }}
        />
      ) : (
        <div className="flex flex-wrap" style={{ gap: 'var(--space-6)' }}>
          {donnees.items.map((entree) => (
            <WorkCard
              key={entree.id}
              oeuvre={entree.work}
              complement={
                <span
                  style={{
                    fontSize: 'var(--text-micro)',
                    color: entree.is_highlight
                      ? 'var(--color-accent)'
                      : 'var(--color-text-secondary)',
                  }}
                >
                  {libelleStatut(entree.statut, entree.work.type)}
                  {entree.is_highlight && ' · coup de cœur'}
                </span>
              }
            />
          ))}
        </div>
      )}
    </div>
  )
}

function Bouton({
  actif,
  onClick,
  children,
}: {
  actif: boolean
  onClick: () => void
  children: React.ReactNode
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={actif}
      className="rounded-sm border transition-colors"
      style={{
        padding: 'var(--tag-padding)',
        fontSize: 'var(--text-meta)',
        borderColor: actif ? 'var(--color-accent)' : 'var(--color-border)',
        color: actif ? 'var(--color-accent)' : 'var(--color-text-secondary)',
        background: actif ? 'var(--color-surface-glass)' : 'transparent',
      }}
    >
      {children}
    </button>
  )
}
