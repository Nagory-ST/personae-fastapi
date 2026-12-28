'use client'

import { usePathname, useRouter, useSearchParams } from 'next/navigation'
import { useCallback, useEffect, useRef, useState } from 'react'

/** Filtres d'une liste. Ils vivent dans l'adresse : revenir d'une fiche retrouve
 *  la liste telle quelle. Le champ de recherche attend la fin de la frappe. */
export function useFiltres() {
  const router = useRouter()
  const chemin = usePathname()
  const params = useSearchParams()
  const requete = params.toString()
  const [recherche, setRecherche] = useState(params.get('q') ?? '')

  const filtrer = useCallback(
    (cle: string, valeur: string) => {
      const p = new URLSearchParams(requete)
      if (valeur) p.set(cle, valeur)
      else p.delete(cle)
      if (cle !== 'page') p.delete('page')
      router.replace(`${chemin}?${p}`, { scroll: cle === 'page' })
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
    if (recherche.trim() === envoyee.current) return
    const t = setTimeout(() => {
      envoyee.current = recherche.trim()
      filtrer('q', recherche.trim())
    }, 250)
    return () => clearTimeout(t)
  }, [recherche, filtrer])

  return { params, requete, filtrer, recherche, setRecherche }
}
