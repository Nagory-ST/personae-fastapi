import type { Metadata } from 'next'
import '@fontsource/inter/400.css'
import '@fontsource/inter/600.css'
import '@fontsource/barlow-condensed/500.css'
import '@fontsource/barlow-condensed/700.css'
import '@fontsource/playfair-display/600.css'
import '@fontsource/playfair-display/700.css'
import { Garde } from '@/components/Garde'
import '@/styles/tokens.css'
import './globals.css'

// CSP à nonce neuf par requête (src/proxy.ts) : jamais de page en cache.
export const dynamic = 'force-dynamic'

export const metadata: Metadata = {
  title: 'Personae · Administration',
  robots: { index: false, follow: false },
}

export default function Racine({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>
        <Garde>{children}</Garde>
      </body>
    </html>
  )
}
