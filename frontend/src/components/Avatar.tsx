/**
 * Avatar (lot U, 18/12/2026) — photo importée ou motif dessiné.
 *
 * Références capturées avant d'écrire (§7 bis, non republiées) : membres de
 * Letterboxd (rond, aplat de couleur par défaut), identicon GitHub (motif tiré
 * de l'identifiant), profils Mastodon, Bluesky, Steam et Behance (avatar rond
 * ou cadré qui chevauche la bannière). Ce qu'on en garde : un rond, un liseré
 * qui le détache du fond, et par défaut un motif tiré du compte — jamais des
 * initiales (charte). Les motifs sont des objets de la culture, aux couleurs
 * des genres (jetons vérifiés par check_contrast.py).
 *
 * L'avatar est décoratif : le nom est toujours écrit à côté.
 */

import { urlApi } from '@/lib/api'
import type { Avatar as TypeAvatar, MotifAvatar } from '@/lib/types'

type Dessin = { genre: string; nom: string; traits: string; ronds?: [number, number, number][] }

/** Motif → couleurs d'un genre, nom lisible (réglages) et tracé (repère 64). */
export const MOTIFS: Record<MotifAvatar, Dessin> = {
  masque: {
    genre: 'drame',
    nom: 'Masque de théâtre',
    traits: 'M18 18c8-4 20-4 28 0v14c0 10-6 18-14 18s-14-8-14-18ZM23 29q3.5-3 7 0M34 29q3.5-3 7 0M26 40q6 5 12 0',
  },
  bobine: {
    genre: 'science-fiction',
    nom: 'Bobine de film',
    traits: 'M32 32v0',
    ronds: [
      [32, 32, 17],
      [32, 22, 4],
      [41.5, 29, 4],
      [38, 40.5, 4],
      [26, 40.5, 4],
      [22.5, 29, 4],
    ],
  },
  plume: {
    genre: 'fantasy',
    nom: 'Plume',
    traits: 'M46 14C31 18 22 30 20 48l5-2c4-12 12-22 21-32ZM41 19L24 44M20 48l-3 5',
  },
  vinyle: {
    genre: 'jazz',
    nom: 'Disque vinyle',
    traits: 'M32 32v0',
    ronds: [
      [32, 32, 18],
      [32, 32, 12],
      [32, 32, 5],
    ],
  },
  clap: {
    genre: 'thriller',
    nom: 'Clap de tournage',
    traits: 'M14 29h36v19H14ZM14 29l-1-8 35-6 2 8M22 20l4 7M31 18l4 7M40 17l4 7',
  },
  loupe: {
    genre: 'policier',
    nom: 'Loupe',
    traits: 'M36 36l12 12',
    ronds: [[28, 28, 11]],
  },
  lune: {
    genre: 'horreur',
    nom: 'Lune',
    traits: 'M38 15a17 17 0 1 0 11 27a14 14 0 1 1-11-27ZM46 20v0M50 28v0',
  },
  coeur: {
    genre: 'romance',
    nom: 'Cœur',
    traits: 'M32 46S16 36 16 26a8 8 0 0 1 16-2a8 8 0 0 1 16 2c0 10-16 20-16 20Z',
  },
  casque: {
    genre: 'bande-originale',
    nom: 'Casque audio',
    traits: 'M17 37v-5a15 15 0 0 1 30 0v5M13 36h7v12h-7ZM44 36h7v12h-7Z',
  },
  camera: {
    genre: 'documentaire',
    nom: 'Caméra',
    traits: 'M12 26h28v18H12ZM40 31l12-6v20l-12-6',
    ronds: [
      [19, 19, 5],
      [31, 19, 5],
    ],
  },
}

export const ORDRE_MOTIFS = Object.keys(MOTIFS) as MotifAvatar[]

/** Le motif seul, en SVG ; sert aussi aux choix des réglages. */
export function MotifAvatarSvg({ motif, taille }: { motif: MotifAvatar; taille: number }) {
  const d = MOTIFS[motif] ?? MOTIFS.masque
  return (
    <svg
      viewBox="0 0 64 64"
      width={taille}
      height={taille}
      aria-hidden="true"
      className="avatar-motif"
      style={{ '--fond': `var(--genre-${d.genre}-fond)`, '--encre': `var(--genre-${d.genre}-encre)` } as React.CSSProperties}
    >
      <circle cx="32" cy="32" r="32" className="avatar-fond" />
      <path d={d.traits} className="avatar-trait" />
      {d.ronds?.map(([cx, cy, r]) => (
        <circle key={`${cx}-${cy}-${r}`} cx={cx} cy={cy} r={r} className="avatar-trait" />
      ))}
    </svg>
  )
}

export function Avatar({
  utilisateurId,
  avatar,
  taille,
  className,
}: {
  utilisateurId: string
  avatar: TypeAvatar
  taille: number
  className?: string
}) {
  return (
    <span className={`avatar ${className ?? ''}`} style={{ width: taille, height: taille }} aria-hidden="true">
      {avatar.image_version ? (
        <img
          src={urlApi(`/users/${utilisateurId}/avatar?v=${avatar.image_version}`)}
          alt=""
          width={taille}
          height={taille}
        />
      ) : (
        <MotifAvatarSvg motif={avatar.motif} taille={taille} />
      )}
    </span>
  )
}
