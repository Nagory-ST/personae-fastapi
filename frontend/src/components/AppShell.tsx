/**
 * Chrome applicatif : ligne du haut, bande de navigation, zone de contenu.
 *
 * **C'est ici que se joue le trou principal des maquettes** : chacune était une
 * île, sans aucun lien vers les autres (analyse §2.2). Toute la navigation du
 * produit est construite ici, et **chaque lien mène quelque part**.
 *
 * Lot X (21/12/2026) : la ligne du haut porte le logo, la recherche et le menu
 * du compte ; la navigation passe dans la bande d'ambiance (Bande.tsx), que
 * chacun place en haut, en bas, à gauche ou à droite. Sur téléphone et
 * tablette, la navigation reste la barre d'onglets du bas.
 */

'use client'

import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { useEffect, useRef, useState } from 'react'
import { api } from '@/lib/api'
import { appliquerReglages, EVENEMENT_COMPTE, signature } from '@/lib/reglages'
import type { PositionBarre, Source, Utilisateur } from '@/lib/types'
import { Bande, type EntreeBande } from './Bande'
import { Icon, type NomIcone } from './Icon'
import { LogoAvecNom } from './Logo'
import { MenuCompte } from './MenuCompte'
import { Recherche } from './Recherche'
import { FournisseurAnnonces } from './Toast'

type Entree = {
  href: string
  libelle: string
  icone: NomIcone
  sous?: EntreeBande['sous']
}

/**
 * Écrans livrés seulement. Débats et Quiz (hors périmètre) sortent de la
 * navigation le 17/12 ; leurs adresses répondent toujours (état assumé).
 * Lot X : raccourcis d'Explorer et de Ma collection, ouverts au survol de la
 * bande. Ils mènent à des pages DÉJÀ filtrées (le filtre vit dans l'adresse).
 */
const NAVIGATION: Entree[] = [
  { href: '/', libelle: 'Accueil', icone: 'home' },
  {
    href: '/explorer',
    libelle: 'Explorer',
    icone: 'explore',
    sous: [
      { href: '/explorer?type=film', libelle: 'Films', vignette: 'films' },
      { href: '/explorer?type=serie', libelle: 'Séries', vignette: 'series' },
      { href: '/explorer?type=book', libelle: 'Livres', vignette: 'livres' },
      { href: '/explorer?type=album', libelle: 'Musique', vignette: 'musique' },
      { href: '/explorer', libelle: 'Tout le catalogue', vignette: 'catalogue' },
    ],
  },
  {
    href: '/collection',
    libelle: 'Ma collection',
    icone: 'collection',
    sous: [
      { href: '/collection?statut=to_consume', libelle: 'À découvrir', vignette: 'a-decouvrir' },
      { href: '/collection?statut=consumed', libelle: 'Terminées', vignette: 'terminees' },
      { href: '/collection?statut=dropped', libelle: 'Abandonnées', vignette: 'abandonnees' },
      { href: '/collection?coup_de_coeur=1', libelle: 'Coups de cœur', vignette: 'coups-de-coeur' },
    ],
  },
]

function estActif(href: string, chemin: string): boolean {
  return href === '/' ? chemin === '/' : chemin.startsWith(href)
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const chemin = usePathname()
  const router = useRouter()
  const [utilisateur, setUtilisateur] = useState<Utilisateur | null>(null)
  const [chargement, setChargement] = useState(true)
  // Signature des réglages d'affichage : la changer remonte le contenu, qui se
  // redessine avec la nouvelle échelle de notes ou la nouvelle densité.
  const [cleReglages, setCleReglages] = useState(signature())
  const [version, setVersion] = useState(0)
  // Écran d'ordinateur (≥ 1024 px) : seule taille où la bande se déplace.
  const [large, setLarge] = useState(true)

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
    const ordinateur = window.matchMedia('(min-width: 1024px)')
    const suivre = () => setLarge(ordinateur.matches)
    suivre()
    ordinateur.addEventListener('change', suivre)
    return () => ordinateur.removeEventListener('change', suivre)
  }, [])

  const ambiance = utilisateur?.reglages?.ambiance ?? 'cinema'
  const position: PositionBarre = large ? (utilisateur?.reglages?.position_barre ?? 'haut') : 'haut'

  useEffect(() => {
    // Lue par la feuille de style (marge du contenu quand la bande est en bas).
    document.documentElement.dataset.positionEffective = position
  }, [position])

  // Hauteur réelle de l'en-tête collant (avec ou sans la bande) : les sauts
  // d'ancre s'arrêtent juste dessous (`--entete-totale`).
  const entete = useRef<HTMLElement>(null)
  useEffect(() => {
    const el = entete.current
    if (!el) return
    const noter = () => document.documentElement.style.setProperty('--entete-totale', `${el.offsetHeight}px`)
    noter()
    const obs = new ResizeObserver(noter)
    obs.observe(el)
    return () => obs.disconnect()
  }, [])

  async function deconnecter() {
    await api.post('/auth/deconnexion')
    setUtilisateur(null)
    setCleReglages(appliquerReglages(null))
    router.push('/')
    router.refresh()
  }

  const entrees: EntreeBande[] = NAVIGATION.map((e) => ({
    href: e.href,
    libelle: e.libelle,
    actif: estActif(e.href, chemin),
    sous: e.sous,
  }))
  // Pendant la lecture de la session, le motif attend : pas d'éclair de
  // l'ambiance par défaut chez qui en a choisi une autre.
  const bande = <Bande ambiance={ambiance} position={position} entrees={entrees} attente={chargement} />

  return (
    <FournisseurAnnonces>
      {/* Halo et grain : couche fixe, derrière tout (globals.css). */}
      <div className="arriere-plan" aria-hidden="true" />
      {/* Lot Y : motif de l'ambiance, à peine visible, dans les marges. */}
      <div className="fond-ambiance" data-ambiance={ambiance} hidden={chargement} aria-hidden="true">
        <span className="fond-a" />
        <span className="fond-b" />
      </div>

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

      <header ref={entete} className="entete">
        <div className="entete-ligne">
          <Link href="/" aria-label="Personae — accueil" className="flex-shrink-0">
            <LogoAvecNom />
          </Link>
          <Recherche raccourci={utilisateur?.reglages?.raccourci_recherche ?? true} />
          <div className="flex items-center flex-shrink-0" style={{ marginLeft: 'auto' }}>
            {!chargement &&
              (utilisateur ? (
                <>
                  {utilisateur.console_url && (
                    // Un simple lien vers un AUTRE site : la console redemande un
                    // compte admin et un code OTP.
                    <a href={utilisateur.console_url} target="_blank" rel="noopener noreferrer" className="entete-console">
                      <Icon nom="console" taille={16} />
                      <span className="sr-only sm:not-sr-only">Console</span>
                      <span className="sr-only">d’administration (nouvel onglet)</span>
                    </a>
                  )}
                  <MenuCompte utilisateur={utilisateur} onDeconnecter={deconnecter} />
                </>
              ) : (
                // Lien sobre, pas un aplat cuivre : l'œil doit aller aux
                // œuvres, pas au bouton de connexion.
                <Link href="/connexion" className="entete-connexion">
                  Se connecter
                </Link>
              ))}
          </div>
        </div>
        {position === 'haut' && (large ? bande : <div className="bande-cadre">{bande}</div>)}
      </header>

      <div className="corps">
        {position === 'gauche' && <div className="rail">{bande}</div>}
        {/* Changer l'échelle ou la densité redessine le contenu (remontage). Sauf
            sur la page Réglages : elle n'affiche ni note ni carte, et la remonter
            ferait perdre le focus et les brouillons des autres sections (audit P). */}
        <main
          id="contenu"
          className="contenu"
          // Colonne plus large : Accueil et Explorer (lot Y), réglages et sous-pages
          // du profil (lot Z). La page Profil elle-même garde sa largeur.
          data-large={
            chemin === '/' ||
            chemin.startsWith('/explorer') ||
            chemin === '/reglages' ||
            chemin === '/classement' ||
            /^\/profil\/[^/]+\/./.test(chemin) ||
            undefined
          }
          key={chemin === '/reglages' ? 'reglages' : cleReglages}
        >
          {children}
          <PiedSources />
        </main>
        {position === 'droite' && <div className="rail">{bande}</div>}
      </div>
      {position === 'bas' && <div className="pied-bande">{bande}</div>}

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
