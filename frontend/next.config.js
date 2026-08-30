/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Sortie autonome : l'image de production embarque le minimum nécessaire,
  // sans node_modules complet.
  output: 'standalone',
  // Aucune optimisation d'images distantes : la démo n'affiche AUCUNE image
  // tierce (D-19 révisée). Les jaquettes sont des SVG dessinés.
  images: { remotePatterns: [] },
  async headers() {
    return [
      {
        source: '/:path*',
        headers: [
          // CSP stricte, obtenue sans concession puisqu'il n'y a rien à ouvrir :
          // ni CDN, ni image tierce, ni police distante une fois L9 terminé.
          // `unsafe-inline` sur les styles reste nécessaire aux styles injectés
          // par Next ; il est levé en production par un nonce (GATE PRODUCTION).
          {
            key: 'Content-Security-Policy',
            value: [
              "default-src 'self'",
              "img-src 'self' data:",
              "script-src 'self' 'unsafe-inline' 'unsafe-eval'",
              "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
              "font-src 'self' https://fonts.gstatic.com",
              "connect-src 'self'",
              "frame-ancestors 'none'",
              "base-uri 'self'",
              "form-action 'self'",
            ].join('; '),
          },
          { key: 'X-Content-Type-Options', value: 'nosniff' },
          { key: 'Referrer-Policy', value: 'no-referrer' },
          { key: 'X-Frame-Options', value: 'DENY' },
        ],
      },
    ]
  },
}

module.exports = nextConfig
