/**
 * Politique de sécurité du contenu (CSP) à nonce par requête.
 *
 * Seuls les scripts portant le nonce de la requête s'exécutent : un script
 * injecté par une faille XSS n'a pas ce nonce, il est bloqué. Next applique
 * lui-même le nonce à ses scripts quand il le trouve dans l'en-tête de requête.
 *
 * `unsafe-eval` n'est autorisé qu'en développement (rechargement à chaud).
 * `style-src 'unsafe-inline'` reste nécessaire aux attributs `style` des
 * composants ; il n'ouvre aucune exécution de code.
 */
import { NextResponse, type NextRequest } from 'next/server'

export function proxy(request: NextRequest) {
  const nonce = Buffer.from(crypto.randomUUID()).toString('base64')
  const dev = process.env.NODE_ENV === 'development'
  const csp = [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${dev ? " 'unsafe-eval'" : ''}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self'",
    "object-src 'none'",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "form-action 'self'",
  ].join('; ')

  const entetes = new Headers(request.headers)
  entetes.set('x-nonce', nonce)
  entetes.set('Content-Security-Policy', csp)

  const reponse = NextResponse.next({ request: { headers: entetes } })
  reponse.headers.set('Content-Security-Policy', csp)
  return reponse
}

export const config = {
  // Pas sur l'API (servie par FastAPI derrière le même proxy) ni sur les
  // fichiers statiques de Next, qui ne portent pas de HTML.
  matcher: ['/((?!api/|ambiances/[a-z]+-[a-z0-9]+\\.webp$|_next/static|_next/image|favicon.ico|robots.txt).*)'],
}
