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
import { useEffect, useRef, useState } from 'react'
import { api } from '@/lib/api'
import { appliquerReglages, EVENEMENT_COMPTE, signature } from '@/lib/reglages'
import type { Source, Utilisateur } from '@/lib/types'
import { Avatar } from './Avatar'
import { Icon, type NomIcone } from './Icon'
import { LogoAvecNom } from './Logo'
import { FournisseurAnnonces } from './Toast'

type Entree = {
  href: string
  libelle: string
  icone: NomIcone
}

/**
 * Écrans livrés seulement. Débats et Quiz (hors périmètre) sortent de la
 * navigation le 17/12 : une entrée « À venir » occupe de la place pour
 * annoncer qu'il n'y a rien. Leurs adresses répondent toujours (état assumé).
 */
const NAVIGATION: Entree[] = [
  { href: '/', libelle: 'Accueil', icone: 'home' },
  { href: '/explorer', libelle: 'Explorer', icone: 'explore' },
  { href: '/collection', libelle: 'Ma collection', icone: 'collection' },
]

function estActif(href: string, chemin: string): boolean {
  return href === '/' ? chemin === '/' : chemin.startsWith(href)
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const chemin = usePathname()
  const router = useRouter()
  const [utilisateur, setUtilisateur] = useState<Utilisateur | null>(null)
  const [chargement, setChargement] = useState(true)
  const [defile, setDefile] = useState(false)
  // Signature des réglages d'affichage : la changer remonte le contenu, qui se
  // redessine avec la nouvelle échelle de notes ou la nouvelle densité.
  const [cleReglages, setCleReglages] = useState(signature())
  const [version, setVersion] = useState(0)
  const pellicule = useRef<HTMLDivElement>(null)

  useEffect(() => {
    // `/auth/session` répond 200 avec `null` quand personne n'est connecté :
    // aucune erreur n'apparaît dans la console pour un visiteur anonyme.
    api
      .get<Utilisateur | null>('/auth/session')
      .then((u) => {
        setUtilisateur(u)
        setCleReglages(appliquerReglages(u?.reglages))
      })
      .catch(() => setUtilisateur(null))
      .finally(() => setChargement(false))
  }, [chemin, version])

  useEffect(() => {
    // La page Réglages prévient après un enregistrement : on relit la session.
    const relire = () => setVersion((v) => v + 1)
    window.addEventListener(EVENEMENT_COMPTE, relire)
    return () => window.removeEventListener(EVENEMENT_COMPTE, relire)
  }, [])

  useEffect(() => {
    // La pellicule avance avec la lecture de la page : décalage lié au
    // défilement, appliqué en transform (composité, aucun recalcul de mise en
    // page), une fois par image au plus. Rien ne bouge tout seul, et rien du
    // tout si le système demande moins d'animations.
    const calme = window.matchMedia('(prefers-reduced-motion: reduce)')
    let attente = 0
    const suivre = () => {
      if (attente) return
      attente = window.requestAnimationFrame(() => {
        attente = 0
        const y = window.scrollY
        setDefile(y > 8)
        const reduit = calme.matches || document.documentElement.dataset.mouvement === 'reduit'
        if (pellicule.current && !reduit) {
          pellicule.current.style.transform = `translateX(${-((y * 0.6) % PAS_PELLICULE)}px)`
        }
      })
    }
    suivre()
    window.addEventListener('scroll', suivre, { passive: true })
    return () => {
      window.removeEventListener('scroll', suivre)
      if (attente) window.cancelAnimationFrame(attente)
    }
  }, [])

  async function deconnecter() {
    await api.post('/auth/deconnexion')
    setUtilisateur(null)
    setCleReglages(appliquerReglages(null))
    router.push('/')
    router.refresh()
  }

  return (
    <FournisseurAnnonces>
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

      {/* Barre du haut (17/12) : remplace la barre latérale, qui prenait 17 %
          de l'écran pour trois destinations. Transparente sur le halo, elle
          devient opaque dès qu'on fait défiler. */}
      <header className="entete" data-defile={defile ? 'oui' : 'non'}>
        <div className="entete-ligne">
          <Link href="/" aria-label="Personae — accueil" className="flex-shrink-0">
            <LogoAvecNom />
          </Link>

          <nav aria-label="Navigation principale" className="hidden lg:flex entete-nav">
            {NAVIGATION.map((entree) => {
              const actif = estActif(entree.href, chemin)
              return (
                <Link
                  key={entree.href}
                  href={entree.href}
                  aria-current={actif ? 'page' : undefined}
                  className="entete-lien"
                >
                  {entree.libelle}
                </Link>
              )
            })}
          </nav>

          <div className="flex items-center" style={{ gap: 'var(--space-3)', marginLeft: 'auto' }}>
            {!chargement &&
              (utilisateur ? (
                <>
                  <Link
                    href={`/profil/${utilisateur.id}`}
                    className="entete-compte"
                    aria-current={chemin.startsWith(`/profil/${utilisateur.id}`) ? 'page' : undefined}
                  >
                    <Avatar utilisateurId={utilisateur.id} avatar={utilisateur.avatar} taille={28} />
                    <span className="hidden sm:inline">
                      {utilisateur.display_name ?? utilisateur.pseudo}
                    </span>
                    <span className="sr-only sm:hidden">Mon profil</span>
                  </Link>
                  <Link
                    href="/reglages"
                    className="entete-icone"
                    aria-label="Réglages"
                    title="Réglages"
                    aria-current={chemin === '/reglages' ? 'page' : undefined}
                  >
                    <Icon nom="reglages" taille={18} />
                  </Link>
                  <button
                    type="button"
                    onClick={deconnecter}
                    className="entete-icone"
                    aria-label="Se déconnecter"
                    title="Se déconnecter"
                  >
                    <Icon nom="logout" taille={18} />
                  </button>
                </>
              ) : (
                // Lien sobre, plus un aplat cuivre : l'œil doit aller aux
                // œuvres, pas au bouton de connexion.
                <Link href="/connexion" className="entete-connexion">
                  Se connecter
                </Link>
              ))}
          </div>
        </div>

        {/* La pellicule : perforations qui défilent avec la page. Décor pur. */}
        <div className="pellicule" aria-hidden="true">
          <div ref={pellicule} className="pellicule-bande" />
        </div>
      </header>

      {/* Changer l'échelle ou la densité redessine le contenu (remontage). Sauf
          sur la page Réglages : elle n'affiche ni note ni carte, et la remonter
          ferait perdre le focus et les brouillons des autres sections (audit P). */}
      <main
        id="contenu"
        className="contenu"
        key={chemin === '/reglages' ? 'reglages' : cleReglages}
      >
        {children}
        <PiedSources />
      </main>

      {/* Barre d'onglets : le pouce atteint la navigation sans remonter. */}
      <nav aria-label="Navigation principale" className="onglets lg:hidden">
        <ul className="flex h-full">
          {NAVIGATION.map((entree) => {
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
    </FournisseurAnnonces>
  )
}

/** Pas d'une perforation (trou + intervalle), en px — repris par globals.css. */
const PAS_PELLICULE = 22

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
  niveau = 2,
}: {
  titre: string
  description?: string | null
  lien?: { href: string; libelle: string }
  /** 3 : section placée sous un titre de groupe (page des badges, lot W). */
  niveau?: 2 | 3
}) {
  const Titre = niveau === 3 ? 'h3' : 'h2'
  return (
    <div
      className="flex items-baseline justify-between"
      style={{ marginBottom: 'var(--space-4)' }}
    >
      <div>
        <Titre style={{ fontSize: 'var(--text-title)', fontWeight: 700 }}>{titre}</Titre>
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
