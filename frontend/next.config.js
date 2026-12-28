/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Sortie autonome : l'image de production embarque le minimum nécessaire.
  output: 'standalone',
  // Aucune image tierce (D-19 révisée) : les couvertures sont des images calculées par nous (medias/).
  images: { remotePatterns: [] },
  poweredByHeader: false,
  async headers() {
    // La CSP est posée par src/proxy.ts (nonce par requête). Ici, le reste.
    return [
      {
        source: '/:path*',
        headers: [
          { key: 'X-Content-Type-Options', value: 'nosniff' },
          { key: 'Referrer-Policy', value: 'no-referrer' },
          { key: 'X-Frame-Options', value: 'DENY' },
          { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=()' },
        ],
      },
      // Images d'ambiance : leur adresse porte un numéro de version (Jaquette.tsx).
      { source: '/ambiances/:fichier', headers: [{ key: 'Cache-Control', value: 'public, max-age=604800' }] },
    ]
  },
}

module.exports = nextConfig
