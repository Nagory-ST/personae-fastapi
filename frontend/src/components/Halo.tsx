/**
 * Halo d'arrière-plan (lot V2) : la lumière de la page prend la couleur de
 * ce qu'on regarde — le genre d'une fiche, le genre filtré dans Explorer.
 *
 * La couleur vit dans une propriété CSS enregistrée (`@property --halo`,
 * globals.css) : elle se TRANSITE en douceur d'une page à l'autre au lieu de
 * sauter. La force du halo est bornée par un token que check_contrast.py
 * vérifie pour chaque genre.
 */

'use client'

import { useEffect } from 'react'
import { cleGenre } from './Jaquette'

export function useHalo(genre: string | null | undefined): void {
  useEffect(() => {
    const racine = document.documentElement
    racine.style.setProperty('--halo', `var(--genre-${cleGenre(genre)}-fond)`)
    return () => {
      racine.style.removeProperty('--halo')
    }
  }, [genre])
}
