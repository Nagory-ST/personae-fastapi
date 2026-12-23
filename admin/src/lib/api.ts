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

export async function api<T>(methode: 'GET' | 'POST', chemin: string, corps?: unknown): Promise<T> {
  let reponse: Response
  try {
    reponse = await fetch(`/api${chemin}`, {
      method: methode,
      headers: { 'Content-Type': 'application/json' },
      body: methode === 'POST' ? JSON.stringify(corps ?? {}) : undefined,
      cache: 'no-store',
    })
  } catch {
    throw new ErreurApi(0, 'Le service ne répond pas. Vérifiez qu’il est démarré.')
  }
  if (!reponse.ok) {
    const detail = (await reponse.json().catch(() => null))?.detail
    const message = typeof detail === 'string' ? detail : 'Vérifiez les champs saisis.'
    if (reponse.status === 401 && methode === 'GET') window.dispatchEvent(new Event(SESSION_FINIE))
    throw new ErreurApi(reponse.status, reponse.status >= 500 ? 'Une erreur est survenue.' : message)
  }
  return reponse.status === 204 ? (undefined as T) : ((await reponse.json()) as T)
}

export type Etat = {
  etape: 'connexion' | 'activation' | 'code' | 'ouverte'
  nom: string | null
  codes_secours_restants: number | null
  mode: string | null
}

export type Action = {
  id: string
  moment: string
  acteur: string
  action: string
  motif: string | null
}
