'use client'

import { useCallback, useEffect, useState } from 'react'
import { api, ErreurApi } from './api'
import { useFiltres } from './filtres'

const PAR_PAGE = 25

/** Une liste paginée dont les filtres vivent dans l'adresse. */
export function useListe<T extends { items: unknown[]; total: number }>(chemin: string, refusee?: (v: string) => boolean) {
  const filtres = useFiltres(refusee)
  const { requete, filtrer, params } = filtres
  const [page, setPage] = useState<T | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)

  const lire = useCallback(() => {
    let perime = false // une réponse lente ne remplace pas la suivante
    api<T>('GET', `${chemin}?${requete}`)
      .then((r) => {
        if (perime) return
        // Dernière ligne de la page partie : reculer à la dernière page.
        if (!r.items.length && r.total) filtrer('page', String(Math.ceil(r.total / PAR_PAGE)))
        else {
          setPage(r)
          setErreur(null)
        }
      })
      .catch((e: ErreurApi) => !perime && setErreur(e.message))
    return () => {
      perime = true
    }
  }, [chemin, requete, filtrer])
  useEffect(lire, [lire])

  return {
    ...filtres,
    page,
    erreur,
    lire,
    pagination: {
      numero: Number(params.get('page') ?? 1),
      pages: page ? Math.ceil(page.total / PAR_PAGE) : 1,
      onAller: (n: string) => filtrer('page', n),
    },
  }
}
