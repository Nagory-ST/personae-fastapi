'use client'

import { usePathname, useRouter, useSearchParams } from 'next/navigation'
import { useCallback, useEffect, useRef, useState } from 'react'

const JAMAIS = () => false

/** Filtres d'une liste. Ils vivent dans l'adresse : revenir d'une fiche retrouve
 *  la liste telle quelle. `refusee` : une saisie qui ne doit jamais y entrer. Le champ de recherche attend la fin de la frappe. */
export function useFiltres(refusee: (v: string) => boolean = JAMAIS) {
  const router = useRouter()
  const chemin = usePathname()
  const params = useSearchParams()
  const requete = params.toString()
  const [recherche, setRecherche] = useState(params.get('q') ?? '')

  const filtrer = useCallback(
    (cle: string | Record<string, string>, valeur = '') => {
      const p = new URLSearchParams(requete)
      const voulus = typeof cle === 'string' ? { [cle]: valeur } : cle
      for (const [c, v] of Object.entries(voulus)) {
        if (v) p.set(c, v)
        else p.delete(c)
      }
      if (!('page' in voulus)) p.delete('page')
      router.replace(`${chemin}?${p}`, { scroll: 'page' in voulus })
    },
    [requete, router, chemin],
  )

  // L'adresse a changé sans nous (menu, bouton Précédent) : le champ suit.
  const q = params.get('q') ?? ''
  const envoyee = useRef(q)
  useEffect(() => {
    if (q === envoyee.current) return
    envoyee.current = q
    setRecherche(q)
  }, [q])
  useEffect(() => {
    if (recherche.trim() === envoyee.current || refusee(recherche)) return
    const t = setTimeout(() => {
      envoyee.current = recherche.trim()
      filtrer('q', recherche.trim())
    }, 250)
    return () => clearTimeout(t)
  }, [recherche, filtrer, refusee])

  return { params, requete, filtrer, recherche, setRecherche }
}
