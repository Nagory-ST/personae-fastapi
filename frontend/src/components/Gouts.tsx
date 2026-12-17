/**
 * Relevé des goûts du profil — refonte du 17/12/2026.
 *
 * Remplace la grille de quatre cartes vitrées (jugée « trop IA » par Kévin).
 * Références capturées avant d'écrire (§7 bis) : Letterboxd (bilan annuel,
 * histogramme de notes d'une fiche), MyAnimeList (répartition des notes),
 * Goodreads (Year in Books), TMDB (profil). Ce qu'on en garde :
 *   - aucun cadre : des titres suivis d'un filet, comme Letterboxd ;
 *   - des chiffres en grand, en serif, comme Goodreads ;
 *   - des barres fines et sans axe, les extrémités seules étiquetées.
 * Ce qu'on y met de Personae : les genres en dos de livres sur une étagère,
 * les époques en photogrammes empilés sur une frise, l'année en pellicule.
 *
 * Chaque graphique porte un texte équivalent pour les lecteurs d'écran : la
 * forme est décorative, l'information est dans le DOM.
 */

import { couleursGenre } from '@/components/Jaquette'
import { formaterNote } from '@/lib/api'
import { reglagesCourants } from '@/lib/reglages'
import type { StatsGouts } from '@/lib/types'

const MOIS = [
  'janv.',
  'févr.',
  'mars',
  'avr.',
  'mai',
  'juin',
  'juil.',
  'août',
  'sept.',
  'oct.',
  'nov.',
  'déc.',
]
const INITIALES = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D']

/** Au-delà, un photogramme vaut plusieurs œuvres (dit en clair sous la frise). */
const PHOTOGRAMMES_MAX = 8

function TitreReleve({ children }: { children: React.ReactNode }) {
  return <h3 className="releve-titre">{children}</h3>
}

/* --- Générique : les quatre chiffres du profil ----------------------------- */

export function Generique({ chiffres }: { chiffres: { valeur: string; libelle: string }[] }) {
  return (
    <dl className="generique">
      {chiffres.map((c) => (
        <div key={c.libelle} className="generique-ligne">
          <dt className="generique-libelle">{c.libelle}</dt>
          <dd className="generique-valeur">{c.valeur}</dd>
        </div>
      ))}
    </dl>
  )
}

/* --- Étagère : les genres en dos de livres --------------------------------- */

function Etagere({ genres }: { genres: StatsGouts['genres'] }) {
  if (genres.length === 0) return <p className="reglage-note">Aucun genre renseigné sur les œuvres notées.</p>
  const max = Math.max(1, ...genres.map((g) => g.nombre))
  return (
    <ul className="etagere">
      {genres.map((g) => {
        const c = couleursGenre(g.slug)
        return (
          <li key={g.slug} className="etagere-place">
            <span className="etagere-rayon" aria-hidden="true">
              <span className="etagere-compte">{g.nombre}</span>
              {/* Hauteur strictement proportionnelle au nombre d'œuvres. */}
              <span
                className="dos-livre"
                style={
                  {
                    '--fond': c.fond,
                    '--encre': c.encre,
                    height: `${(g.nombre / max) * 100}%`,
                  } as React.CSSProperties
                }
              />
            </span>
            <span className="etagere-libelle">{g.label}</span>
            <span className="sr-only">
              {g.nombre} œuvre{g.nombre > 1 ? 's' : ''} notée{g.nombre > 1 ? 's' : ''}, moyenne{' '}
              {formaterNote(g.moyenne)}
            </span>
          </li>
        )
      })}
    </ul>
  )
}

/* --- Notes données : histogramme fin, extrémités seules -------------------- */

function NotesDonnees({ notes, moyenne }: { notes: StatsGouts['notes']; moyenne: string | null }) {
  const max = Math.max(1, ...notes.map((n) => n.nombre))
  const total = notes.reduce((s, n) => s + n.nombre, 0)
  const sur5 = reglagesCourants().echelle === 'cinq'
  const resume = notes
    .filter((n) => n.nombre > 0)
    .map((n) => {
      const bas = sur5 ? n.tranche / 2 : n.tranche
      const haut = sur5 ? bas + 0.5 : bas + 1
      const f = (x: number) => String(x).replace('.', ',')
      return `${n.nombre} entre ${f(bas)} et ${f(Math.min(haut, sur5 ? 5 : 10))}`
    })
    .join(', ')
  return (
    <div className="notes-releve">
      <div className="notes-histo" role="img" aria-label={`${total} note${total > 1 ? 's' : ''}${resume ? ` : ${resume}` : ''}`}>
        <div className="notes-barres">
          {notes.map((n) => (
            <span
              key={n.tranche}
              className="notes-barre"
              data-vide={n.nombre === 0 || undefined}
              style={{
                height: `${n.nombre ? Math.max((n.nombre / max) * 100, 6) : 2}%`,
              }}
            />
          ))}
        </div>
        <div className="notes-bornes" aria-hidden="true">
          <span>0</span>
          <span>{sur5 ? '5' : '10'}</span>
        </div>
      </div>
      <p className="notes-moyenne">
        <span className="notes-moyenne-valeur">{formaterNote(moyenne).replace('/5', '')}</span>
        <span className="notes-moyenne-libelle">
          de moyenne sur {total} note{total > 1 ? 's' : ''}
        </span>
      </p>
    </div>
  )
}

/* --- Frise : les époques en photogrammes empilés --------------------------- */

function Frise({ decennies }: { decennies: StatsGouts['decennies'] }) {
  if (decennies.length === 0) return <p className="reglage-note">Aucune date de sortie connue.</p>
  const par = new Map(decennies.map((d) => [d.decennie, d.nombre]))
  const debut = Math.min(...par.keys())
  const fin = Math.max(...par.keys())
  // Toutes les décennies entre la plus ancienne et la plus récente, même
  // vides : une frise qui sauterait les trous mentirait sur les écarts.
  const colonnes: number[] = []
  for (let d = debut; d <= fin; d += 10) colonnes.push(d)
  const max = Math.max(...par.values())
  const unite = Math.ceil(max / PHOTOGRAMMES_MAX)
  return (
    <div className="frise-bloc">
      <ol
        className="frise"
        style={
          {
            '--colonnes': colonnes.length,
            // Place pour la plus haute pile (13 px par photogramme) et son compte.
            marginTop: `${Math.ceil(max / unite) * 13 + 30}px`,
          } as React.CSSProperties
        }
      >
        {colonnes.map((d) => {
          const n = par.get(d) ?? 0
          return (
            <li key={d} className="frise-colonne">
              <span className="frise-pile" aria-hidden="true">
                {/* Pile en column-reverse : le dernier enfant est en haut. */}
                {Array.from({ length: Math.ceil(n / unite) }, (_, i) => (
                  <span key={i} className="photogramme" />
                ))}
                {n > 0 && <span className="frise-compte">{n}</span>}
              </span>
              <span className="frise-annee">
                <span aria-hidden="true">{d}</span>
                <span className="sr-only">
                  Années {d} : {n} œuvre{n > 1 ? 's' : ''}
                </span>
              </span>
            </li>
          )
        })}
      </ol>
      {unite > 1 && <p className="reglage-note">Un photogramme = jusqu’à {unite} œuvres ; le nombre exact est au-dessus de chaque pile.</p>}
    </div>
  )
}

/* --- Pellicule : les avis des douze derniers mois -------------------------- */

function Pellicule12({ activite }: { activite: StatsGouts['activite'] }) {
  const max = Math.max(1, ...activite.map((m) => m.nombre))
  const libelle = (cle: string) => `${MOIS[Number(cle.slice(5)) - 1]} ${cle.slice(0, 4)}`
  return (
    <>
      <ol className="bobine">
        {activite.map((m) => {
          const i = Number(m.mois.slice(5)) - 1
          return (
            <li key={m.mois} className="bobine-image">
              <span className="bobine-cadre" aria-hidden="true">
                {m.nombre > 0 && <span className="bobine-nombre">{m.nombre}</span>}
                <span className="bobine-lumiere" style={{ height: `${(m.nombre / max) * 100}%` }} />
              </span>
              <span className="bobine-mois" aria-hidden="true">
                {INITIALES[i]}
              </span>
              <span className="sr-only">
                {libelle(m.mois)} : {m.nombre} avis
              </span>
            </li>
          )
        })}
      </ol>
      {activite.length > 0 && (
        <p className="releve-plage" aria-hidden="true">
          De {libelle(activite[0].mois)} à {libelle(activite[activite.length - 1].mois)}
        </p>
      )}
    </>
  )
}

/* --- Assemblage ------------------------------------------------------------ */

export function ReleveGouts({ gouts, moyenne }: { gouts: StatsGouts; moyenne: string | null }) {
  return (
    <div className="releve">
      <div className="releve-bloc" style={{ gridArea: 'etagere' }}>
        <TitreReleve>Genres les plus notés</TitreReleve>
        <Etagere genres={gouts.genres} />
      </div>
      <div className="releve-bloc" style={{ gridArea: 'notes' }}>
        <TitreReleve>Notes données</TitreReleve>
        <NotesDonnees notes={gouts.notes} moyenne={moyenne} />
      </div>
      <div className="releve-bloc" style={{ gridArea: 'epoques' }}>
        <TitreReleve>Époques préférées</TitreReleve>
        <Frise decennies={gouts.decennies} />
      </div>
      <div className="releve-bloc" style={{ gridArea: 'bobine' }}>
        <TitreReleve>Avis sur 12 mois</TitreReleve>
        <Pellicule12 activite={gouts.activite} />
      </div>
    </div>
  )
}
