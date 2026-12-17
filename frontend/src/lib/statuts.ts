/**
 * Libellés de statut selon le type d'œuvre (lot M) : on ne « voit » pas un
 * album et on ne « lit » pas un film. Un seul endroit, utilisé par la fiche
 * et par la collection.
 */

const VERBES: Record<string, { avant: string; apres: string }> = {
  film: { avant: 'À voir', apres: 'Vu' },
  serie: { avant: 'À voir', apres: 'Vue' },
  book: { avant: 'À lire', apres: 'Lu' },
  album: { avant: 'À écouter', apres: 'Écouté' },
}

export function libelleStatut(code: string, type: string): string {
  const v = VERBES[type] ?? { avant: 'À découvrir', apres: 'Découvert' }
  if (code === 'consumed') return v.apres
  if (code === 'dropped') return 'Abandonné'
  return v.avant
}

/** Statuts d'une fiche, dans l'ordre d'affichage. */
export function statutsPour(type: string) {
  return (['to_consume', 'consumed', 'dropped'] as const).map((code) => ({
    code,
    libelle: libelleStatut(code, type),
  }))
}
