/**
 * Chrome applicatif : barre latérale, en-tête, zone de contenu.
 *
 * **C'est ici que se joue le trou principal des maquettes** : chacune était une
 * île, sans aucun lien vers les autres (analyse §2.2). Neuf écrans qui ne
 * communiquaient pas. Toute la navigation du produit est construite ici, et
 * **chaque lien mène quelque part** — y compris les écrans hors périmètre, qui
 * affichent un état assumé plutôt qu'une 404.
 */

'use client'

import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { useEffect, useState } from 'react'
import { api } from '@/lib/api'
import type { Source, Utilisateur } from '@/lib/types'
import { Icon, type NomIcone } from './Icon'
import { LogoAvecNom } from './Logo'
import { FournisseurAnnonces } from './Toast'

type Entree = {
  href: string
  libelle: string
  icone: NomIcone
  /** Écran présent dans la navigation mais hors périmètre de la démonstration. */
  horsPerimetre?: boolean
}

const NAVIGATION: Entree[] = [
  { href: '/', libelle: 'Accueil', icone: 'home' },
  { href: '/explorer', libelle: 'Explorer', icone: 'explore' },
  { href: '/collection', libelle: 'Ma collection', icone: 'collection' },
  { href: '/debats', libelle: 'Débats', icone: 'debate', horsPerimetre: true },
  { href: '/quiz', libelle: 'Quiz', icone: 'quiz', horsPerimetre: true },
]

/** Onglets du téléphone : les écrans livrés seulement, plus le compte. Débats
 *  et Quiz (à venir) restent dans la barre latérale de l'ordinateur. */
const ONGLETS = NAVIGATION.filter((e) => !e.horsPerimetre)

function estActif(href: string, chemin: string): boolean {
  return href === '/' ? chemin === '/' : chemin.startsWith(href)
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const chemin = usePathname()
  const router = useRouter()
  const [utilisateur, setUtilisateur] = useState<Utilisateur | null>(null)
  const [chargement, setChargement] = useState(true)

  useEffect(() => {
    // `/auth/session` répond 200 avec `null` quand personne n'est connecté :
    // aucune erreur n'apparaît dans la console pour un visiteur anonyme.
    api
      .get<Utilisateur | null>('/auth/session')
      .then(setUtilisateur)
      .catch(() => setUtilisateur(null))
      .finally(() => setChargement(false))
  }, [chemin])

  async function deconnecter() {
    await api.post('/auth/deconnexion')
    setUtilisateur(null)
    router.push('/')
    router.refresh()
  }

  return (
    <FournisseurAnnonces>
    <div className="flex flex-col lg:flex-row" style={{ minHeight: '100vh' }}>
      {/* Halo et grain : couche fixe, derrière tout (globals.css). */}
      <div className="arriere-plan" aria-hidden="true" />
      {/* Lien d'évitement : première tabulation de la page, invisible tant
          qu'il n'a pas le focus. Sans lui, un utilisateur au clavier traverse
          toute la navigation à chaque changement d'écran. */}
      <a
        href="#contenu"
        className="sr-only focus:not-sr-only"
        style={{
          position: 'absolute',
          top: 'var(--space-3)',
          left: 'var(--space-3)',
          zIndex: 50,
          background: 'var(--color-surface)',
          color: 'var(--color-text)',
          padding: 'var(--space-3) var(--space-4)',
          borderRadius: 'var(--radius-md)',
          border: '1px solid var(--color-border)',
        }}
      >
        Aller au contenu
      </a>

      {/* En-tête du téléphone et de la tablette : marque et compte. */}
      <header
        className="flex lg:hidden items-center justify-between border-b border-border"
        style={{ padding: 'var(--space-3) var(--space-4)' }}
      >
        <Link href="/" aria-label="Personae — accueil">
          <LogoAvecNom />
        </Link>
        {!chargement &&
          (utilisateur ? (
            <Link
              href={`/profil/${utilisateur.id}`}
              className="flex items-center"
              style={{ gap: 'var(--space-2)', fontSize: 'var(--text-ui)' }}
            >
              <Icon nom="profile" />
              <span className="hidden sm:inline">{utilisateur.display_name ?? utilisateur.pseudo}</span>
              <span className="sr-only sm:hidden">Mon profil</span>
            </Link>
          ) : (
            <Link
              href="/connexion"
              className="rounded-md font-semibold"
              style={{
                padding: 'var(--space-2) var(--space-3)',
                fontSize: 'var(--text-ui)',
                background: 'var(--btn-bg-primary)',
                color: 'var(--btn-fg-primary)',
              }}
            >
              Se connecter
            </Link>
          ))}
      </header>

      <nav
        aria-label="Navigation principale"
        className="hidden lg:flex flex-col border-r border-border"
        style={{
          width: 'var(--sidebar-width)',
          padding: 'var(--space-6) var(--space-4)',
          gap: 'var(--space-6)',
          position: 'sticky',
          top: 0,
          height: '100vh',
          // Opaque : le halo vit derrière le contenu, la navigation encadre.
          background: 'var(--color-bg)',
        }}
      >
        <Link href="/" aria-label="Personae — accueil">
          <LogoAvecNom />
        </Link>

        <ul className="flex flex-col" style={{ gap: 'var(--space-1)' }}>
          {NAVIGATION.map((entree) => {
            const actif = estActif(entree.href, chemin)
            return (
              <li key={entree.href}>
                <Link
                  href={entree.href}
                  aria-current={actif ? 'page' : undefined}
                  className="flex items-center rounded-md transition-colors hover:bg-glass"
                  style={{
                    gap: 'var(--space-3)',
                    padding: 'var(--space-3) var(--space-3)',
                    fontSize: 'var(--text-ui)',
                    fontWeight: actif ? 600 : 400,
                    color: actif ? 'var(--color-accent)' : 'var(--color-text-secondary)',
                    borderLeft: actif
                      ? '2px solid var(--color-accent)'
                      : '2px solid transparent',
                  }}
                >
                  <Icon nom={entree.icone} />
                  {entree.libelle}
                  {entree.horsPerimetre && (
                    <span
                      className="ml-auto rounded-sm uppercase"
                      style={{
                        fontSize: 'var(--text-micro)',
                        letterSpacing: 'var(--tracking-micro)',
                        color: 'var(--color-text-secondary)',
                        border: '1px solid var(--color-border)',
                        padding: '1px var(--space-1)',
                      }}
                      title="Prévu — hors périmètre de cette démonstration"
                    >
                      à venir
                    </span>
                  )}
                </Link>
              </li>
            )
          })}
        </ul>

        <div style={{ marginTop: 'auto' }}>
          {chargement ? null : utilisateur ? (
            <div className="flex flex-col" style={{ gap: 'var(--space-2)' }}>
              <Link
                href={`/profil/${utilisateur.id}`}
                className="flex items-center rounded-md transition-colors hover:bg-glass"
                style={{
                  gap: 'var(--space-3)',
                  padding: 'var(--space-3)',
                  fontSize: 'var(--text-ui)',
                  color: 'var(--color-text)',
                }}
              >
                <Icon nom="profile" />
                {utilisateur.display_name ?? utilisateur.pseudo}
              </Link>
              <button
                type="button"
                onClick={deconnecter}
                className="flex items-center rounded-md transition-colors hover:bg-glass"
                style={{
                  gap: 'var(--space-3)',
                  padding: 'var(--space-3)',
                  fontSize: 'var(--text-meta)',
                  color: 'var(--color-text-secondary)',
                }}
              >
                <Icon nom="logout" taille={14} />
                Se déconnecter
              </button>
            </div>
          ) : (
            <Link
              href="/connexion"
              className="flex items-center justify-center rounded-md font-semibold"
              style={{
                padding: 'var(--btn-padding)',
                fontSize: 'var(--text-ui)',
                background: 'var(--btn-bg-primary)',
                color: 'var(--btn-fg-primary)',
              }}
            >
              Se connecter
            </Link>
          )}
        </div>
      </nav>

      <main id="contenu" className="contenu">
        {children}
        <PiedSources />
      </main>

      {/* Barre d'onglets : le pouce atteint la navigation sans remonter. */}
      <nav aria-label="Navigation principale" className="onglets lg:hidden">
        <ul className="flex h-full">
          {ONGLETS.map((entree) => {
            const actif = estActif(entree.href, chemin)
            return (
              <li key={entree.href} className="flex-1">
                <Link
                  href={entree.href}
                  aria-current={actif ? 'page' : undefined}
                  className="flex flex-col items-center justify-center h-full"
                  style={{
                    gap: 2,
                    fontSize: 'var(--text-micro)',
                    fontWeight: actif ? 600 : 400,
                    color: actif ? 'var(--color-accent)' : 'var(--color-text-secondary)',
                  }}
                >
                  <Icon nom={entree.icone} taille={20} />
                  {entree.libelle}
                </Link>
              </li>
            )
          })}
        </ul>
      </nav>
    </div>
    </FournisseurAnnonces>
  )
}

/**
 * Sources du catalogue, en pied de chaque page.
 *
 * Lues dans l'API (`/sources`), qui ne renvoie que les sources RÉELLEMENT
 * rattachées à au moins une fiche : la mention suit le catalogue, elle ne peut
 * ni citer une source abandonnée ni en oublier une nouvelle.
 */
function PiedSources() {
  const [sources, setSources] = useState<Source[]>([])
  useEffect(() => {
    api
      .get<Source[]>('/sources')
      .then(setSources)
      .catch(() => setSources([]))
  }, [])
  if (sources.length === 0) return null
  return (
    <footer
      className="border-t border-border"
      style={{
        marginTop: 'var(--space-12)',
        paddingTop: 'var(--space-4)',
        fontSize: 'var(--text-micro)',
        color: 'var(--color-text-secondary)',
      }}
    >
      <p style={{ fontWeight: 600, marginBottom: 'var(--space-1)' }}>Sources du catalogue</p>
      <ul className="flex flex-col" style={{ gap: 'var(--space-1)' }}>
        {sources.map((source) => (
          <li key={source.code}>{source.attribution_text}</li>
        ))}
      </ul>
    </footer>
  )
}

/** En-tête de section, avec un lien facultatif « tout voir ». */
export function EnTeteSection({
  titre,
  description,
  lien,
}: {
  titre: string
  description?: string | null
  lien?: { href: string; libelle: string }
}) {
  return (
    <div
      className="flex items-baseline justify-between"
      style={{ marginBottom: 'var(--space-4)' }}
    >
      <div>
        <h2 style={{ fontSize: 'var(--text-title)', fontWeight: 700 }}>{titre}</h2>
        {description && (
          <p
            style={{
              fontSize: 'var(--text-meta)',
              color: 'var(--color-text-secondary)',
              marginTop: 'var(--space-1)',
            }}
          >
            {description}
          </p>
        )}
      </div>
      {lien && (
        <Link
          href={lien.href}
          style={{ fontSize: 'var(--text-ui)', color: 'var(--color-text-accent)' }}
        >
          {lien.libelle}
        </Link>
      )}
    </div>
  )
}
