/**
 * Tête réduite des sous-pages du profil (lot Z, 21/12/2026, planches
 * « Badges / Statistiques / Classement réagencés » validées par Kévin).
 *
 * Avatar, nom et filet à la couleur de la bannière, puis les onglets qui
 * relient le profil à ses sous-pages (références : Bluesky, Backloggd).
 * La page Profil elle-même garde sa tête actuelle (choix de Kévin).
 */

'use client'

import Link from 'next/link'
import type { Profil } from '@/lib/types'
import { Avatar } from './Avatar'
import { couleursGenre } from './Jaquette'

export type OngletProfil = 'profil' | 'badges' | 'statistiques' | 'classement'

export function TeteProfil({ profil, actif, titre }: { profil: Profil; actif: OngletProfil; titre: string }) {
  const nom = profil.display_name ?? profil.pseudo
  const { fond, encre } = couleursGenre(profil.banniere_genre)
  const onglets: { cle: OngletProfil; libelle: string; href: string; compte?: string }[] = [
    { cle: 'profil', libelle: 'Profil', href: `/profil/${profil.id}` },
    {
      cle: 'badges',
      libelle: 'Badges',
      href: `/profil/${profil.id}/badges`,
      compte: profil.prive ? undefined : `${profil.nb_badges} / ${profil.nb_badges_total}`,
    },
    { cle: 'statistiques', libelle: 'Statistiques', href: `/profil/${profil.id}/statistiques` },
  ]
  // Le classement compare SES amis : il n'a de sens que sur son propre profil.
  if (profil.est_moi) onglets.push({ cle: 'classement', libelle: 'Classement entre amis', href: '/classement' })

  return (
    <header className="tete-profil">
      <div className="tete-profil-ligne">
        <Avatar utilisateurId={profil.id} avatar={profil.avatar} taille={48} />
        <h1 className="tete-profil-titre">
          {/* Le titre de page dit l'onglet ; le nom, visible, dit de qui. */}
          <span className="sr-only">{titre} — </span>
          <Link href={`/profil/${profil.id}`}>{nom}</Link>
        </h1>
        <span className="tete-profil-pseudo">@{profil.pseudo}</span>
        <span className="tete-profil-filet" style={{ background: fond, borderColor: encre }} aria-hidden="true" />
      </div>
      <nav className="onglets-profil" aria-label={`Pages du profil de ${nom}`}>
        {onglets.map((o) => (
          <Link key={o.cle} href={o.href} aria-current={o.cle === actif ? 'page' : undefined}>
            {o.libelle}
            {o.compte && (
              <small>
                <span className="sr-only">, obtenus : </span>
                {o.compte}
              </small>
            )}
          </Link>
        ))}
      </nav>
    </header>
  )
}
