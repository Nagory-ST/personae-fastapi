/**
 * Champ de recherche avec suggestions (motif ARIA « combobox ») : ajoute une
 * personne ou une œuvre liée. Flèches pour parcourir, Entrée pour choisir.
 */

'use client'

import { useEffect, useId, useRef, useState } from 'react'

export type Choix = { cle: string; nom: string; detail?: string }

export function Chercheur({
  libelle,
  chercher,
  onChoisir,
}: {
  libelle: string
  chercher: (terme: string) => Promise<Choix[]>
  onChoisir: (c: Choix) => void
}) {
  const id = useId()
  const [terme, setTerme] = useState('')
  const [choix, setChoix] = useState<Choix[] | null>(null)
  const [actif, setActif] = useState(0)
  const chercherRef = useRef(chercher)
  chercherRef.current = chercher

  useEffect(() => {
    if (terme.trim().length < 2) {
      setChoix(null)
      return
    }
    let perime = false // une réponse lente ne remplace pas la suivante
    const t = setTimeout(() => {
      chercherRef
        .current(terme.trim())
        .then((c) => {
          if (perime) return
          setChoix(c)
          setActif(0)
        })
        .catch(() => !perime && setChoix(null))
    }, 200)
    return () => {
      perime = true
      clearTimeout(t)
    }
  }, [terme])

  function choisir(c: Choix) {
    onChoisir(c)
    setTerme('')
    setChoix(null)
  }

  function clavier(e: React.KeyboardEvent) {
    // Entrée ne doit jamais enregistrer la fiche depuis ce champ.
    if (e.key === 'Enter') e.preventDefault()
    if (!choix?.length) return
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setActif((actif + 1) % choix.length)
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setActif((actif - 1 + choix.length) % choix.length)
    } else if (e.key === 'Enter') choisir(choix[actif])
    else if (e.key === 'Escape') setChoix(null)
  }

  const ouvert = choix !== null
  return (
    <div className="chercheur">
      <label className="champ">
        <span>{libelle}</span>
        <input
          role="combobox"
          aria-expanded={ouvert}
          aria-controls={`${id}-liste`}
          aria-autocomplete="list"
          aria-activedescendant={choix?.length ? `${id}-${actif}` : undefined}
          autoComplete="off"
          value={terme}
          onChange={(e) => {
            setTerme(e.target.value)
            // Les suggestions de l'ancien texte ne doivent plus pouvoir être choisies.
            setChoix(null)
          }}
          onKeyDown={clavier}
          onBlur={() => setChoix(null)}
        />
      </label>
      <ul id={`${id}-liste`} role="listbox" aria-label={libelle} hidden={!choix?.length}>
        {choix?.map((c, i) => (
          <li
            key={c.cle}
            id={`${id}-${i}`}
            role="option"
            aria-selected={i === actif}
            // `mousedown` : avant que le champ ne perde le focus et ne ferme la liste.
            onMouseDown={(e) => {
              e.preventDefault()
              choisir(c)
            }}
            onMouseMove={() => setActif(i)}
          >
            <span>{c.nom}</span>
            {c.detail && <small>{c.detail}</small>}
          </li>
        ))}
      </ul>
      <p role="status" className={choix?.length === 0 ? 'aide' : 'sr-only'}>
        {choix?.length === 0 ? 'Aucun résultat.' : choix ? `${choix.length} suggestions` : ''}
      </p>
    </div>
  )
}
