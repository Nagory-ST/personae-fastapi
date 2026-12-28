/**
 * Tout passe par ici : tant que la session n'est pas ouverte, aucune page n'est
 * montée. La vraie protection est côté serveur (chaque route la vérifie) ; ceci
 * évite d'afficher un écran vide.
 */

'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { api, ErreurApi, SESSION_FINIE, type Etat } from '@/lib/api'
import { Connexion } from './Connexion'

const EtatConsole = createContext<Etat | null>(null)
export const useEtat = () => useContext(EtatConsole)
const SessionFermee = createContext(false)
/** Vrai pendant qu'une session expirée redemande la connexion par-dessus la page. */
export const useSessionFermee = () => useContext(SessionFermee)
/** Reconnecté : la page restée derrière relit ce qui a pu changer. */
export function useRetourSession(relire: () => void) {
  const fermee = useSessionFermee()
  const avant = useRef(fermee)
  useEffect(() => {
    if (avant.current && !fermee) relire()
    avant.current = fermee
  }, [fermee, relire])
}

const MODES: Record<string, string> = {
  demo: 'Bêta en développement · comptes fictifs',
  development: 'Bêta en développement · comptes fictifs',
  shared: 'Bêta partagée · comptes fictifs',
  production: 'Production · données réelles',
}

const NAVIGATION = [
  { groupe: 'Accueil', liens: [{ href: '/', nom: 'Tableau de bord' }] },
  {
    groupe: 'Catalogue',
    liens: [
      { href: '/oeuvres', nom: 'Œuvres' },
      { href: '/personnes', nom: 'Personnes' },
      { href: '/genres', nom: 'Genres' },
      { href: '/selections', nom: 'Sélections' },
      { href: '/corbeille', nom: 'Corbeille' },
    ],
  },
  {
    groupe: 'Communauté',
    liens: [
      { href: '/comptes', nom: 'Comptes' },
      { href: '/avis', nom: 'Avis' },
    ],
  },
  {
    groupe: 'Équipe',
    liens: [
      { href: '/taches', nom: 'Tâches' },
      { href: '/projets', nom: 'Projets' },
      { href: '/notes', nom: 'Notes et idées' },
    ],
  },
  { groupe: 'Sécurité', liens: [{ href: '/journal', nom: 'Journal' }] },
]

export function Garde({ children }: { children: React.ReactNode }) {
  const chemin = usePathname()
  const [etat, setEtat] = useState<Etat | null>(null)
  // Dernière session ouverte : si elle expire, la page reste montée derrière la
  // connexion et une saisie en cours n'est pas perdue.
  const [gardee, setGardee] = useState<Etat | null>(null)
  const [panne, setPanne] = useState<string | null>(null)

  const lire = useCallback(() => {
    api<Etat>('GET', '/session')
      .then((e) => {
        setPanne(null)
        setEtat(e)
        if (e.etape === 'ouverte') setGardee(e)
      })
      .catch((e: ErreurApi) => setPanne(e.message))
  }, [])

  useEffect(() => {
    lire()
    window.addEventListener(SESSION_FINIE, lire)
    return () => window.removeEventListener(SESSION_FINIE, lire)
  }, [lire])

  // Au téléphone, le menu défile : la page ouverte doit s'y voir.
  useEffect(() => {
    document.querySelector('nav [aria-current]')?.scrollIntoView({ block: 'nearest', inline: 'center' })
  }, [chemin, gardee])

  async function sortir() {
    try {
      await api('POST', '/deconnexion')
    } catch (e) {
      setPanne((e as ErreurApi).message)
      return
    }
    setGardee(null)
    lire()
  }

  if (panne && !gardee)
    return (
      <main className="attente">
        <h1>Console indisponible</h1>
        <p role="alert">{panne}</p>
        <button className="bouton trait" onClick={lire}>
          Réessayer
        </button>
      </main>
    )
  if (!etat) return <main className="attente" aria-busy="true"><p role="status">Chargement…</p></main>
  const fermee = etat.etape !== 'ouverte'
  if (!gardee) return fermee ? <Connexion depart={etat.etape} onOuverte={lire} /> : null

  return (
    <EtatConsole.Provider value={gardee}>
      {fermee && <Connexion depart={etat.etape} onOuverte={lire} />}
      {/* Une autre personne se connecte : page neuve, pas la saisie de la première. */}
      <SessionFermee.Provider value={fermee}>
        <div key={gardee.nom} hidden={fermee}>
          {panne && (
            <p role="alert" className="alerte">
              {panne}
            </p>
          )}
          <a href="#contenu" className="evitement">
            Aller au contenu
          </a>
          <div className="console">
            <header className="cote">
              <p className="marque-nom">Personae</p>
              <p className="marque-role">Administration</p>
              <nav aria-label="Console">
                {NAVIGATION.map((g) => (
                  <div key={g.groupe} role="group" aria-label={g.groupe}>
                    <p aria-hidden="true">{g.groupe}</p>
                    {g.liens.map((n) => {
                      const ici = n.href === '/' ? chemin === '/' : chemin.startsWith(n.href)
                      return (
                        <Link key={n.href} href={n.href} aria-current={ici ? 'page' : undefined}>
                          {n.nom}
                        </Link>
                      )
                    })}
                  </div>
                ))}
              </nav>
              <div className="moi">
                <span>{gardee.nom}</span>
                <button data-quitte onClick={sortir}>Se déconnecter</button>
              </div>
            </header>
            <div className="corps">
              <aside aria-label="Environnement" className={gardee.mode === 'production' ? 'mode reel' : 'mode'}>
                {MODES[gardee.mode ?? ''] ?? gardee.mode}
              </aside>
              <main id="contenu" tabIndex={-1}>
                {children}
              </main>
            </div>
          </div>
        </div>
      </SessionFermee.Provider>
    </EtatConsole.Provider>
  )
}
