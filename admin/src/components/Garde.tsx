/**
 * Tout passe par ici : tant que la session n'est pas ouverte, aucune page n'est
 * montée. La vraie protection est côté serveur (chaque route la vérifie) ; ceci
 * évite d'afficher un écran vide.
 */

'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api, ErreurApi, SESSION_FINIE, type Etat } from '@/lib/api'
import { Connexion } from './Connexion'

const EtatConsole = createContext<Etat | null>(null)
export const useEtat = () => useContext(EtatConsole)

const MODES: Record<string, string> = {
  demo: 'Développement · données fictives',
  development: 'Développement · données fictives',
  shared: 'Démo partagée',
  production: 'Production · données réelles',
}

const NAVIGATION = [{ href: '/', nom: 'Journal' }]

export function Garde({ children }: { children: React.ReactNode }) {
  const chemin = usePathname()
  const [etat, setEtat] = useState<Etat | null>(null)
  const [panne, setPanne] = useState<string | null>(null)

  const lire = useCallback(() => {
    api<Etat>('GET', '/session')
      .then((e) => {
        setPanne(null)
        setEtat(e)
      })
      .catch((e: ErreurApi) => setPanne(e.message))
  }, [])

  useEffect(() => {
    lire()
    window.addEventListener(SESSION_FINIE, lire)
    return () => window.removeEventListener(SESSION_FINIE, lire)
  }, [lire])

  async function sortir() {
    try {
      await api('POST', '/deconnexion')
    } catch (e) {
      setPanne((e as ErreurApi).message)
      return
    }
    lire()
  }

  if (panne)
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
  if (etat.etape !== 'ouverte') return <Connexion depart={etat.etape} onOuverte={lire} />

  return (
    <EtatConsole.Provider value={etat}>
      <a href="#contenu" className="evitement">
        Aller au contenu
      </a>
      <div className="console">
        <header className="cote">
          <p className="marque-nom">Personae</p>
          <p className="marque-role">Administration</p>
          <nav aria-label="Console">
            {NAVIGATION.map((n) => (
              <Link key={n.href} href={n.href} aria-current={chemin === n.href ? 'page' : undefined}>
                {n.nom}
              </Link>
            ))}
          </nav>
          <div className="moi">
            <span>{etat.nom}</span>
            <button onClick={sortir}>Se déconnecter</button>
          </div>
        </header>
        <div className="corps">
          <aside aria-label="Environnement" className={etat.mode === 'production' ? 'mode reel' : 'mode'}>
            {MODES[etat.mode ?? ''] ?? etat.mode}
          </aside>
          <main id="contenu" tabIndex={-1}>
            {children}
          </main>
        </div>
      </div>
    </EtatConsole.Provider>
  )
}
