/**
 * Client de l'API de la console (même origine, cookie `httpOnly`).
 *
 * Un 401 sur n'importe quel appel prévient la garde (`Garde.tsx`), qui revient
 * à la connexion : aucune page n'a à gérer la fin de session.
 */

export const SESSION_FINIE = 'console:session-finie'

export class ErreurApi extends Error {
  constructor(
    public readonly statut: number,
    message: string,
  ) {
    super(message)
    this.name = 'ErreurApi'
  }
}

export async function api<T>(methode: 'GET' | 'POST' | 'PUT', chemin: string, corps?: unknown): Promise<T> {
  let reponse: Response
  try {
    reponse = await fetch(`/api${chemin}`, {
      method: methode,
      headers: { 'Content-Type': 'application/json' },
      body: methode !== 'GET' ? JSON.stringify(corps ?? {}) : undefined,
      cache: 'no-store',
    })
  } catch {
    throw new ErreurApi(0, 'Le service ne répond pas. Vérifiez qu’il est démarré.')
  }
  if (!reponse.ok) {
    const detail = (await reponse.json().catch(() => null))?.detail
    // Refus de validation : le premier message écrit par nous, sinon un texte général.
    const ecrit = Array.isArray(detail) && detail.find((d) => d?.type === 'value_error')?.msg
    const message =
      typeof detail === 'string'
        ? detail
        : ecrit
          ? String(ecrit).replace(/^Value error, /, '')
          : 'Vérifiez les champs saisis.'
    // Un 401 pendant la connexion elle-même veut seulement dire « mauvais code ».
    const connexion = methode === 'POST' && /^\/(connexion|code|activation)$/.test(chemin)
    if (reponse.status === 401 && !connexion) window.dispatchEvent(new Event(SESSION_FINIE))
    throw new ErreurApi(reponse.status, reponse.status >= 500 ? 'Une erreur est survenue.' : message)
  }
  return reponse.status === 204 ? (undefined as T) : ((await reponse.json()) as T)
}

export type Etat = {
  etape: 'connexion' | 'activation' | 'code' | 'ouverte'
  nom: string | null
  codes_secours_restants: number | null
  mode: string | null
  personae_url: string | null
}

export type Action = {
  id: string
  moment: string
  acteur: string
  action: string
  cible: string | null
  motif: string | null
}

export type Reference = { code: string; label: string }
export type References = {
  types: Reference[]
  genres: Reference[]
  roles: (Reference & { pour: string | null })[]
  relations: Reference[]
  selections: Reference[]
}

export type Ligne = {
  id: string
  slug: string
  titre: string
  type: string
  annee: number | null
  genre: string | null
  genre_label: string | null
  manuelle: boolean
  credits: number
  avis: number
  collections: number
  manque: string[]
  supprimee_le: string | null
  effacee_le: string | null
}
export type PageOeuvres = { items: Ligne[]; total: number; par_type: Record<string, number> }

export type Credit = { personne_id: string | null; nom: string; role: string; personnage: string | null }
export type Relation = {
  oeuvre_id: string
  type: string
  titre: string
  oeuvre_type: string
  annee: number | null
  corbeille: boolean
}
export type Fiche = {
  id: string
  slug: string
  version: number
  supprimee_le: string | null
  effacee_le: string | null
  type: string
  titre: string
  titre_original: string | null
  date_sortie: string | null
  precision: 'day' | 'year'
  langue: string | null
  synopsis: string | null
  duree: number | null
  attributs: Record<string, string | number>
  genres: string[]
  credits: Credit[]
  relations: Relation[]
  selections: string[]
  historique: { moment: string; acteur: string; action: string; detail: string | null }[]
}

export type Impact = {
  oeuvres: number
  avis: number
  collections: number
  epingles: number
  personnes: string[]
  limite: string
}

export const TYPES: Record<string, string> = { film: 'Film', serie: 'Série', book: 'Livre', album: 'Album' }

export const jour = (d: string) => new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long' }).format(new Date(d))
export const pluriel = (n: number, un: string, plusieurs = `${un}s`) => `${n} ${n > 1 ? plusieurs : un}`
