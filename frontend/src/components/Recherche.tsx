/**
 * Recherche de l'en-tête (lot X, 21/12/2026). Le moteur existait (`/search`,
 * plein texte + trigramme, jamais de réseau en mode figé) mais n'était
 * proposé nulle part.
 *
 * Motif « combobox » de l'ARIA 1.2 : le champ garde le focus, les flèches
 * parcourent les résultats (aria-activedescendant), Entrée ouvre, Échap
 * referme. La touche « / » amène au champ depuis n'importe où, sauf quand on
 * écrit déjà dans un champ ; elle se coupe dans les réglages (WCAG 2.1.4).
 */

'use client'

import { useRouter } from 'next/navigation'
import { useEffect, useId, useRef, useState } from 'react'
import { api } from '@/lib/api'
import type { PersonBref, WorkBref } from '@/lib/types'
import { Icon } from './Icon'

type Resultat = { oeuvres: WorkBref[]; personnes: PersonBref[]; total: number }
type Option = { id: string; href: string; titre: string; detail: string }

export function Recherche({ raccourci = true }: { raccourci?: boolean }) {
  const router = useRouter()
  const id = useId()
  const champ = useRef<HTMLInputElement>(null)
  const [terme, setTerme] = useState('')
  const [options, setOptions] = useState<Option[] | null>(null)
  const [actif, setActif] = useState(-1)
  const [ouvert, setOuvert] = useState(false)

  // « / » : aller à la recherche.
  useEffect(() => {
    if (!raccourci) return
    const touche = (e: KeyboardEvent) => {
      const cible = e.target as HTMLElement
      if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey) return
      if (cible.closest('input, textarea, select, [contenteditable="true"]')) return
      e.preventDefault()
      champ.current?.focus()
    }
    window.addEventListener('keydown', touche)
    return () => window.removeEventListener('keydown', touche)
  }, [raccourci])

  // Requête après une courte pause de frappe ; une réponse dépassée par une
  // frappe plus récente est ignorée.
  useEffect(() => {
    const t = terme.trim()
    if (t.length < 2) {
      setOptions(null)
      return
    }
    let perime = false
    const minuterie = window.setTimeout(() => {
      api
        .get<Resultat>(`/search?q=${encodeURIComponent(t)}&limite=6`)
        .then((r) => {
          if (perime) return
          setOptions([
            ...r.oeuvres.map((o) => ({
              id: `o-${o.id}`,
              href: `/oeuvres/${o.slug}`,
              titre: o.title,
              detail: [o.type_label, o.release_year ?? o.date_libelle].filter(Boolean).join(' · '),
            })),
            ...r.personnes.map((p) => ({
              id: `p-${p.id}`,
              href: `/personnes/${p.id}`,
              titre: p.full_name,
              detail: 'Personne',
            })),
          ])
          setActif(-1)
        })
        .catch(() => !perime && setOptions([]))
    }, 180)
    return () => {
      perime = true
      window.clearTimeout(minuterie)
    }
  }, [terme])

  function ouvrir(o: Option) {
    setOuvert(false)
    setTerme('')
    champ.current?.blur()
    router.push(o.href)
  }

  function clavier(e: React.KeyboardEvent<HTMLInputElement>) {
    const n = options?.length ?? 0
    if (e.key === 'ArrowDown' && n) {
      e.preventDefault()
      setOuvert(true)
      setActif((a) => (a + 1) % n)
    } else if (e.key === 'ArrowUp' && n) {
      e.preventDefault()
      setActif((a) => (a <= 0 ? n - 1 : a - 1))
    } else if (e.key === 'Enter' && options && actif >= 0) {
      e.preventDefault()
      ouvrir(options[actif])
    } else if (e.key === 'Escape') {
      if (ouvert && terme) setOuvert(false)
      else {
        setTerme('')
        champ.current?.blur()
      }
    }
  }

  const visible = ouvert && options !== null
  const liste = `${id}-resultats`
  return (
    <div className="recherche">
      <Icon nom="explore" taille={16} />
      <input
        ref={champ}
        type="search"
        role="combobox"
        aria-label="Rechercher une œuvre ou une personne"
        aria-expanded={visible}
        aria-controls={liste}
        aria-autocomplete="list"
        aria-activedescendant={visible && actif >= 0 && options ? `${id}-${options[actif].id}` : undefined}
        placeholder="Rechercher"
        value={terme}
        onChange={(e) => {
          setTerme(e.target.value)
          setOuvert(true)
        }}
        onFocus={() => setOuvert(true)}
        onBlur={() => setOuvert(false)}
        onKeyDown={clavier}
        autoComplete="off"
        spellCheck={false}
      />
      {raccourci && (
        <kbd className="recherche-touche" aria-hidden="true">
          /
        </kbd>
      )}
      <ul id={liste} role="listbox" aria-label="Résultats" className="recherche-liste" hidden={!visible}>
        {options?.length === 0 && (
          <li role="presentation" className="recherche-vide" aria-hidden="true">
            Rien dans le catalogue pour « {terme.trim()} ».
          </li>
        )}
        {options?.map((o, k) => (
          <li
            key={o.id}
            id={`${id}-${o.id}`}
            role="option"
            aria-selected={k === actif}
            className="recherche-option"
            // mousedown plutôt que click : il passe avant la perte de focus du champ.
            onMouseDown={(e) => {
              e.preventDefault()
              ouvrir(o)
            }}
            onMouseEnter={() => setActif(k)}
          >
            <span className="recherche-titre">{o.titre}</span>
            <span className="recherche-detail">{o.detail}</span>
          </li>
        ))}
      </ul>
      {/* Annonce du nombre de résultats pour les lecteurs d'écran (WCAG 4.1.3). */}
      <span role="status" className="sr-only">
        {visible && options
          ? options.length === 0
            ? `Rien dans le catalogue pour « ${terme.trim()} ».`
            : `${options.length} résultat${options.length > 1 ? 's' : ''}.`
          : ''}
      </span>
    </div>
  )
}
