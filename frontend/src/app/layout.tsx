import type { Metadata } from 'next'
import { AppShell } from '@/components/AppShell'
import '@fontsource/inter/400.css'
import '@fontsource/inter/500.css'
import '@fontsource/inter/600.css'
import '@fontsource/barlow-condensed/500.css'
import '@fontsource/barlow-condensed/700.css'
import '@fontsource/playfair-display/400.css'
import '@fontsource/playfair-display/600.css'
import '@fontsource/playfair-display/700.css'
import './globals.css'

// Polices servies par l'application elle-même (licence SIL OFL, paquets
// @fontsource) : plus aucune requête vers Google — ni dépendance réseau, ni IP
// des visiteurs transmise à un tiers (lot L9 clos le 17/12/2026).

// Rendu à chaque requête : la CSP porte un nonce neuf par requête (src/proxy.ts),
// qu'une page mise en cache figerait — l'hydratation serait alors bloquée.
export const dynamic = 'force-dynamic'

export const metadata: Metadata = {
  title: 'Personae',
  description:
    'Films, séries et livres au même endroit : noter, tenir sa collection, tirer le fil d’une œuvre à l’autre.',
  // Aucune indexation : c'est une démonstration locale, pas un site.
  robots: { index: false, follow: false },
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="fr">
      <body>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  )
}
