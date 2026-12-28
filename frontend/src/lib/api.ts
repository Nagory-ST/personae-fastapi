/**
 * Client de l'API Personae.
 *
 * Le front parle à l'API par la même origine (ADR D-13) : pas de CORS à
 * configurer, et le cookie de session part naturellement avec chaque requête.
 * En développement, Next réécrit `/api/*` vers le conteneur de l'API.
 *
 * Toutes les erreurs remontent sous la forme d'un `ErreurApi` porteur d'un code
 * HTTP et d'un message **en français, destiné à être affiché**. Aucune trace
 * technique ne doit atteindre l'écran : ni pour l'utilisateur, ni pour un
 * attaquant qui y lirait la structure interne.
 */

import { reglagesCourants } from './reglages'

export class ErreurApi extends Error {
  constructor(
    public readonly statut: number,
    message: string,
  ) {
    super(message)
    this.name = 'ErreurApi'
  }

  /** Vrai quand l'erreur signifie « il faut se connecter ». */
  get estNonAutorise(): boolean {
    return this.statut === 401
  }

  get estIntrouvable(): boolean {
    return this.statut === 404
  }
}

const BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? '/api'

/** Adresse complète d'une ressource de l'API servie telle quelle (image). */
export function urlApi(chemin: string): string {
  return `${BASE}${chemin}`
}

async function requete<T>(
  chemin: string,
  options: RequestInit = {},
): Promise<T> {
  let reponse: Response
  try {
    reponse = await fetch(`${BASE}${chemin}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...options.headers },
      // Le cookie de session doit accompagner chaque appel.
      credentials: 'include',
      // Jamais de cache sur des données qui changent : une note affichée
      // depuis un cache contredirait la base, ce qu'on s'interdit (CA-D3).
      cache: 'no-store',
    })
  } catch {
    // Panne réseau ou API arrêtée. Message compréhensible, sans détail technique.
    throw new ErreurApi(0, "Le service ne répond pas. Vérifiez qu'il est démarré.")
  }

  if (!reponse.ok) {
    let message = 'Une erreur est survenue.'
    try {
      const corps = await reponse.json()
      if (typeof corps?.detail === 'string') message = corps.detail
      else if (Array.isArray(corps?.detail)) message = 'Les données saisies sont invalides.'
    } catch {
      /* corps illisible : on garde le message générique */
    }
    throw new ErreurApi(reponse.status, message)
  }

  if (reponse.status === 204) return undefined as T
  return (await reponse.json()) as T
}

export const api = {
  get: <T>(chemin: string) => requete<T>(chemin),
  post: <T>(chemin: string, corps?: unknown) =>
    requete<T>(chemin, { method: 'POST', body: JSON.stringify(corps ?? {}) }),
  put: <T>(chemin: string, corps?: unknown) =>
    requete<T>(chemin, { method: 'PUT', body: JSON.stringify(corps ?? {}) }),
  delete: <T>(chemin: string) => requete<T>(chemin, { method: 'DELETE' }),
}

/**
 * Formate une note pour l'affichage : 8.4 -> « 8,4 », null -> « — ».
 *
 * La note est TOUJOURS stockée sur 10 (pas de 0,1). Avec l'échelle « cinq »
 * choisie dans les réglages, elle s'affiche divisée par deux : « 4,2/5 ».
 * L'absence reste « — » dans les deux cas : jamais un 0 qui se lirait comme
 * une très mauvaise note.
 */
export function formaterNote(note: string | number | null | undefined): string {
  if (note === null || note === undefined) return '—'
  if (reglagesCourants().echelle === 'cinq') {
    return `${(Number(note) / 2).toFixed(1).replace('.', ',')}/5`
  }
  return String(note).replace('.', ',')
}

/**
 * Formate une date de sortie selon la précision RÉELLEMENT connue.
 *
 * Un livre dont on ne connaît que l'année ne doit pas afficher un 1er janvier
 * inventé : on montre l'année seule. Ne pas fabriquer une précision qu'on n'a pas.
 */
export function formaterDate(
  date: string | null,
  precision: string = 'day',
): string {
  if (!date) return '—'
  const annee = String(Number(date.slice(0, 4))) // « 0008 » s'écrit 8
  if (precision === 'year') return annee
  const [, mois, jour] = date.split('-')
  return `${jour}/${mois}/${annee}`
}
