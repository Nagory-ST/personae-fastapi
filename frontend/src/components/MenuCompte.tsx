/**
 * Menu du compte (lot X) : profil, réglages et déconnexion regroupés derrière
 * l'avatar, au lieu de deux icônes isolées dans l'en-tête.
 *
 * Motif « bouton de menu » de l'ARIA : le bouton ouvre la liste, le focus va à
 * la première entrée, les flèches parcourent, Échap referme et rend le focus
 * au bouton, un clic ailleurs referme.
 */

'use client'

import Link from 'next/link'
import { useEffect, useId, useRef, useState } from 'react'
import type { Utilisateur } from '@/lib/types'
import { Avatar } from './Avatar'
import { Icon } from './Icon'

export function MenuCompte({
  utilisateur,
  onDeconnecter,
}: {
  utilisateur: Utilisateur
  onDeconnecter: () => void
}) {
  const id = useId()
  const [ouvert, setOuvert] = useState(false)
  const bouton = useRef<HTMLButtonElement>(null)
  const menu = useRef<HTMLDivElement>(null)
  const nom = utilisateur.display_name ?? utilisateur.pseudo

  useEffect(() => {
    if (!ouvert) return
    menu.current?.querySelector<HTMLElement>('[role="menuitem"]')?.focus()
    const ailleurs = (e: PointerEvent) => {
      const cible = e.target as Node
      if (!menu.current?.contains(cible) && !bouton.current?.contains(cible)) setOuvert(false)
    }
    document.addEventListener('pointerdown', ailleurs)
    return () => document.removeEventListener('pointerdown', ailleurs)
  }, [ouvert])

  function clavier(e: React.KeyboardEvent) {
    const items = Array.from(menu.current?.querySelectorAll<HTMLElement>('[role="menuitem"]') ?? [])
    const i = items.indexOf(document.activeElement as HTMLElement)
    if (e.key === 'Escape') {
      setOuvert(false)
      bouton.current?.focus()
    } else if (e.key === 'ArrowDown') {
      e.preventDefault()
      items[(i + 1) % items.length]?.focus()
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      items[(i - 1 + items.length) % items.length]?.focus()
    } else if (e.key === 'Tab') {
      setOuvert(false)
    }
  }

  return (
    <div className="compte">
      <button
        ref={bouton}
        type="button"
        className="compte-bouton"
        aria-haspopup="menu"
        aria-expanded={ouvert}
        aria-controls={`${id}-menu`}
        onClick={() => setOuvert((o) => !o)}
      >
        <Avatar utilisateurId={utilisateur.id} avatar={utilisateur.avatar} taille={28} />
        <span className="hidden sm:inline">{nom}</span>
        <span className="sr-only sm:hidden">Mon compte</span>
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" aria-hidden="true">
          <path d="m6 9 6 6 6-6" />
        </svg>
      </button>
      <div
        ref={menu}
        id={`${id}-menu`}
        role="menu"
        aria-label="Mon compte"
        className="compte-menu"
        hidden={!ouvert}
        onKeyDown={clavier}
      >
        <Link role="menuitem" tabIndex={-1} href={`/profil/${utilisateur.id}`} onClick={() => setOuvert(false)}>
          <Icon nom="profile" taille={16} />
          Mon profil
        </Link>
        <Link role="menuitem" tabIndex={-1} href="/reglages" onClick={() => setOuvert(false)}>
          <Icon nom="reglages" taille={16} />
          Réglages
        </Link>
        <button
          role="menuitem"
          tabIndex={-1}
          type="button"
          onClick={() => {
            setOuvert(false)
            onDeconnecter()
          }}
        >
          <Icon nom="logout" taille={16} />
          Se déconnecter
        </button>
      </div>
    </div>
  )
}
