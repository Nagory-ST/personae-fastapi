/**
 * Accueil — écran 1 du scénario de démonstration.
 *
 * Lot Y (21/12/2026, planche « Accueil réagencé » validée par Kévin) :
 *   - une œuvre à la une, tirée parmi les suggestions (ou, pour un visiteur,
 *     parmi les sélections), qui CHANGE à chaque retour sur l'accueil, devant
 *     une mosaïque inclinée des jaquettes du catalogue ;
 *   - « Pour vous » en rangée défilante ;
 *   - les sélections en cartes de tailles différentes (paires d'adaptations,
 *     éventail, pile de pochettes) au lieu de rangées à moitié vides ;
 *   - le fil des amis groupé par mois, et à côté la collection en bref.
 *
 * Le fil reste **chronologique, sans algorithme d'engagement** : c'est un
 * parti pris du périmètre (RG-26). Le tirage de la une n'est pas un tri : il
 * ne choisit que parmi ce que l'utilisateur verrait de toute façon.
 */

'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { EnTeteSection } from '@/components/AppShell'
import { EtatChargement, EtatErreur } from '@/components/Etats'
import { IconeType } from '@/components/Icon'
import { Jaquette } from '@/components/Jaquette'
import { useTitrePage } from '@/components/Navigation'
import { useAnnonce } from '@/components/Toast'
import { RangeeOeuvres } from '@/components/WorkCard'
import { api, ErreurApi, formaterNote } from '@/lib/api'
import type { Accueil, Activite, EntreeCollection, Suggestion, Theme, Utilisateur, WorkBref } from '@/lib/types'

type Une = { oeuvre: WorkBref; raison: string; chapeau: string }

// Dernière œuvre mise à la une pendant cette visite : le retour sur l'accueil
// en tire une autre. En mémoire seulement (rien dans le navigateur) : un
// rechargement repart d'un tirage neuf. Écrite après l'affichage (effet), pas
// pendant le rendu : un rendu rejoué par React ne doit pas la fausser.
let derniereUne: string | null = null

function tirer(candidats: Une[]): Une | null {
  if (candidats.length === 0) return null
  const autres = candidats.filter((c) => c.oeuvre.slug !== derniereUne)
  const pool = autres.length > 0 ? autres : candidats
  return pool[Math.floor(Math.random() * pool.length)]
}

export default function PageAccueil() {
  const [donnees, setDonnees] = useState<Accueil | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [suggestions, setSuggestions] = useState<Suggestion[] | null>(null)
  const [collection, setCollection] = useState<EntreeCollection[] | null>(null)
  const [une, setUne] = useState<Une | null>(null)
  useTitrePage('Accueil')

  useEffect(() => {
    api
      .get<Accueil>('/accueil')
      .then(setDonnees)
      .catch((e) => setErreur(e.message))
    // Suggestions et collection : seulement pour un compte connecté ; un
    // visiteur ne provoque aucune erreur dans la console.
    api
      .get<Utilisateur | null>('/auth/session')
      .then(async (u) => {
        if (!u) {
          setSuggestions([])
          return
        }
        const [s, c] = await Promise.all([
          api.get<Suggestion[]>('/moi/suggestions'),
          api.get<{ items: EntreeCollection[] }>('/collection'),
        ])
        setSuggestions(s)
        setCollection(c.items)
      })
      .catch(() => setSuggestions([]))
  }, [])

  // Tirée une seule fois par arrivée sur la page, quand tout est là.
  useEffect(() => {
    if (!donnees || suggestions === null) return
    const candidats: Une[] =
      suggestions.length > 0
        ? suggestions.map((s) => ({ oeuvre: s.work, raison: s.raison, chapeau: 'À la une pour vous' }))
        : donnees.selections.flatMap((t) =>
            t.oeuvres.map((o) => ({
              oeuvre: o,
              raison: t.description ?? '',
              chapeau: `Dans la sélection « ${t.label} »`,
            })),
          )
    const choisie = tirer(candidats)
    if (choisie) derniereUne = choisie.oeuvre.slug
    setUne(choisie)
  }, [donnees, suggestions])

  if (erreur) return <EtatErreur message={erreur} />
  if (!donnees || suggestions === null) return <EtatChargement lignes={4} />

  const autresSuggestions = suggestions.filter((s) => s.work.slug !== une?.oeuvre.slug)

  return (
    <div className="flex flex-col" style={{ gap: 'calc(var(--space-12) + var(--space-4))' }}>
      {une ? (
        <ALaUne
          une={une}
          mosaique={mosaique(donnees, suggestions, une.oeuvre)}
          connecte={collection !== null}
          dejaEnCollection={collection?.some((e) => e.work.slug === une.oeuvre.slug) ?? false}
          onAjout={(entree) => setCollection((c) => (c ? (entree ? [...c, entree] : c.filter((e) => e.work.slug !== une.oeuvre.slug)) : c))}
        />
      ) : (
        <h1 className="titre-page">Votre bibliothèque</h1>
      )}

      {autresSuggestions.length > 0 && (
        <section>
          <EnTeteSection
            titre="Pour vous"
            description="À partir de vos notes et de vos goûts. Chaque suggestion dit pourquoi elle est là."
          />
          <RangeeOeuvres
            oeuvres={autresSuggestions.map((s) => s.work)}
            complements={Object.fromEntries(
              autresSuggestions.map((s) => [
                s.work.id,
                <span key={s.work.id} className="suggestion-raison">
                  {s.raison}
                </span>,
              ]),
            )}
          />
        </section>
      )}

      {donnees.selections.length > 0 && (
        <section>
          <EnTeteSection titre="Sélections" description="Des parcours dans le catalogue, écrits par Personae." />
          <div className="selections">
            {donnees.selections.map((t) => (
              <CarteSelection key={t.slug} theme={t} />
            ))}
          </div>
        </section>
      )}

      <div className={collection ? 'accueil-bas' : undefined}>
        <section>
          <EnTeteSection
            titre={donnees.activite.length > 0 ? 'Le fil de vos amis' : 'À découvrir'}
            description={
              donnees.activite.length > 0
                ? 'Les avis des comptes que vous suivez, du plus récent au plus ancien, sans tri par algorithme.'
                : 'Les œuvres les mieux notées du catalogue.'
            }
          />
          {donnees.activite.length > 0 ? (
            <Fil activite={donnees.activite} />
          ) : (
            <RangeeOeuvres oeuvres={donnees.decouverte} />
          )}
        </section>
        {collection && <EnBref collection={collection} />}
      </div>
    </div>
  )
}

/** Jaquettes de la mosaïque : sélections et suggestions, sans doublon, la une au milieu. */
function mosaique(donnees: Accueil, suggestions: Suggestion[], une: WorkBref): WorkBref[] {
  const vues = new Map<string, WorkBref>()
  for (const o of [...suggestions.map((s) => s.work), ...donnees.selections.flatMap((t) => t.oeuvres)]) {
    if (o.slug !== une.slug && !vues.has(o.slug)) vues.set(o.slug, o)
  }
  const liste = [...vues.values()].slice(0, 19)
  liste.splice(Math.min(7, liste.length), 0, une)
  return liste
}

function ALaUne({
  une,
  mosaique,
  connecte,
  dejaEnCollection,
  onAjout,
}: {
  une: Une
  mosaique: WorkBref[]
  connecte: boolean
  /** Déjà en collection (même terminée) : jamais de bouton qui la remettrait « À découvrir ». */
  dejaEnCollection: boolean
  /** Prévient la colonne « en bref » : l'entrée ajoutée, ou null après Annuler. */
  onAjout: (entree: EntreeCollection | null) => void
}) {
  const annoncer = useAnnonce()
  const { oeuvre } = une
  const colonnes = [0, 1, 2, 3, 4].map((c) => mosaique.filter((_, i) => i % 5 === c))

  async function ajouter() {
    try {
      const r = await api.put<{ jeton_annulation?: string | null }>(`/works/${oeuvre.slug}/collection`, {
        statut: 'to_consume',
      })
      onAjout({ id: oeuvre.id, statut: 'to_consume', is_favorite: false, is_highlight: false, consumed_at: null, work: oeuvre })
      annoncer(`« ${oeuvre.title} » ajouté à ma collection : À découvrir.`, async () => {
        try {
          if (r.jeton_annulation) await api.post('/annulations', { jeton: r.jeton_annulation })
          else await api.delete(`/works/${oeuvre.slug}/collection`)
          onAjout(null)
        } catch (e) {
          annoncer((e as ErreurApi).message)
        }
      })
    } catch (e) {
      annoncer((e as ErreurApi).message)
    }
  }

  return (
    <section className="une" aria-labelledby="titre-une">
      <div className="une-texte">
        <span className="une-chapeau">{une.chapeau}</span>
        <h1 id="titre-une" className="une-titre">
          <Link href={`/oeuvres/${oeuvre.slug}`}>{oeuvre.title}</Link>
        </h1>
        <span className="une-meta">
          <IconeType type={oeuvre.type} />
          {oeuvre.type_label} · {oeuvre.release_year ?? oeuvre.date_libelle ?? '—'}
          {oeuvre.rating_count > 0 && (
            <>
              {' · '}
              <b className="note-cuivre">{formaterNote(oeuvre.rating_average)}</b> sur Personae
            </>
          )}
        </span>
        {une.raison && <p className="une-raison">{une.raison.replace(/\.?$/, '.')}</p>}
        <div className="une-actions">
          {connecte &&
            (dejaEnCollection ? (
              <Link href={`/collection`} className="une-ajoutee">
                Dans ma collection
              </Link>
            ) : (
              <button type="button" className="bouton-presse bouton-plein" onClick={ajouter}>
                Ajouter à « À découvrir »
              </button>
            ))}
          <Link href={`/oeuvres/${oeuvre.slug}`} className="bouton-trait">
            Voir la fiche
          </Link>
        </div>
      </div>
      <div className="une-mosaique" aria-hidden="true">
        <div className="une-mosaique-int">
          {colonnes.map((col, c) => (
            <div key={c} className="une-colonne">
              {col.map((o) => (
                <span key={o.slug} className={o.slug === oeuvre.slug ? 'une-vedette' : undefined}>
                  <Jaquette titre={o.title} type={o.type} genre={o.genre} largeur={132} hauteur={194} />
                </span>
              ))}
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

/** Une sélection en carte : paires d'adaptations, pile de pochettes ou éventail. */
function CarteSelection({ theme }: { theme: Theme }) {
  const parSlug = new Map(theme.oeuvres.map((o) => [o.slug, o]))
  const paires = theme.paires
    .map(([a, b]) => [parSlug.get(a), parSlug.get(b)] as const)
    .filter((p): p is readonly [WorkBref, WorkBref] => Boolean(p[0] && p[1]))
  // Mode « paires » seulement si elles couvrent TOUTE la sélection : sinon des
  // œuvres disparaîtraient de la carte.
  const couvertes = new Set(paires.flatMap(([a, b]) => [a.slug, b.slug]))
  if (paires.length && theme.oeuvres.some((o) => !couvertes.has(o.slug))) paires.length = 0
  const albums = theme.oeuvres.length > 0 && theme.oeuvres.every((o) => o.type === 'album')
  const compte = paires.length
    ? `${paires.length} adaptation${paires.length > 1 ? 's' : ''}`
    : `${theme.oeuvres.length} ${albums ? 'album' : 'œuvre'}${theme.oeuvres.length > 1 ? 's' : ''}`

  return (
    <article className={`selection${paires.length ? ' selection-large' : ''}`}>
      <span className="selection-compte">{compte}</span>
      <h3 className="selection-titre">{theme.label}</h3>
      {theme.description && <p className="selection-texte">{theme.description}</p>}
      {paires.length > 0 ? (
        <ul className="paires">
          {paires.map(([a, b]) => (
            <li key={`${a.slug}>${b.slug}`}>
              <div className="paire">
                <Vignette oeuvre={a} largeur={80} />
                <span className="paire-vers" aria-hidden="true">
                  <svg width="22" height="12" viewBox="0 0 22 12" fill="none" stroke="currentColor" strokeWidth="1.4">
                    <path d="M0 6h20M15 1l5 5-5 5" />
                  </svg>
                  adapté
                </span>
                <Vignette oeuvre={b} largeur={80} />
              </div>
              <span className="paire-legende">
                {b.title}
                <br />
                {[a, b].map((o) => `${o.type_label.toLowerCase()}${o.release_year || o.date_libelle ? ` ${o.release_year ?? o.date_libelle}` : ''}`).join(' → ')}
              </span>
            </li>
          ))}
        </ul>
      ) : (
        <ul className={albums ? 'pile' : 'eventail'} style={{ '--n': Math.min(theme.oeuvres.length, 5) } as React.CSSProperties}>
          {theme.oeuvres.slice(0, 5).map((o, i) => (
            <li key={o.slug} style={{ '--i': i } as React.CSSProperties}>
              <Vignette oeuvre={o} largeur={albums ? 108 : 104} />
            </li>
          ))}
        </ul>
      )}
    </article>
  )
}

function Vignette({ oeuvre, largeur }: { oeuvre: WorkBref; largeur: number }) {
  return (
    <Link href={`/oeuvres/${oeuvre.slug}`} className="vignette" aria-label={`${oeuvre.title} (${oeuvre.type_label.toLowerCase()}, ${oeuvre.release_year ?? oeuvre.date_libelle ?? 'date inconnue'})`}>
      <Jaquette
        titre={oeuvre.title}
        type={oeuvre.type}
        genre={oeuvre.genre}
        largeur={largeur}
        hauteur={Math.round((largeur * 220) / 150)}
      />
    </Link>
  )
}

const MOIS = new Intl.DateTimeFormat('fr-FR', { month: 'long', year: 'numeric', timeZone: 'UTC' })

/** Le fil, groupé par mois (le premier mot s'écrit avec une capitale). */
function Fil({ activite }: { activite: Activite[] }) {
  const groupes: { mois: string; entrees: Activite[] }[] = []
  for (const a of activite) {
    const m = MOIS.format(new Date(`${a.created_at}T00:00:00Z`))
    const mois = m.charAt(0).toUpperCase() + m.slice(1)
    if (groupes.at(-1)?.mois !== mois) groupes.push({ mois, entrees: [] })
    groupes.at(-1)?.entrees.push(a)
  }
  return (
    <div className="fil">
      {groupes.map((g) => (
        <div key={g.mois}>
          <h3 className="fil-mois">{g.mois}</h3>
          <ul className="flex flex-col" style={{ gap: 'var(--space-3)' }}>
            {g.entrees.map((entree, index) => (
              <EntreeFil key={`${entree.auteur_id}-${entree.work.id}-${index}`} entree={entree} />
            ))}
          </ul>
        </div>
      ))}
    </div>
  )
}

/** Colonne de droite : la collection en chiffres et ce qui attend ensuite. */
function EnBref({ collection }: { collection: EntreeCollection[] }) {
  const n = (statut: string) => collection.filter((e) => e.statut === statut).length
  const chiffres = [
    { nombre: n('consumed'), un: 'terminée', plusieurs: 'terminées', statut: 'consumed' },
    { nombre: n('to_consume'), un: 'à découvrir', plusieurs: 'à découvrir', statut: 'to_consume' },
    { nombre: n('dropped'), un: 'abandonnée', plusieurs: 'abandonnées', statut: 'dropped' },
  ]
  const ensuite = collection.filter((e) => e.statut === 'to_consume').slice(0, 3)
  return (
    <aside className="en-bref" aria-label="Ma collection en bref">
      <div className="bloc">
        <h2 className="bloc-titre">
          <Link href="/collection">Ma collection</Link>
        </h2>
        <div className="chiffres">
          {chiffres.map((c) => (
            <Link key={c.statut} href={`/collection?statut=${c.statut}`}>
              <b>{c.nombre}</b>
              <span>{c.nombre > 1 ? c.plusieurs : c.un}</span>
            </Link>
          ))}
        </div>
      </div>
      {ensuite.length > 0 && (
        <div className="bloc">
          <h2 className="bloc-titre">À découvrir ensuite</h2>
          <ul className="ensuite">
            {ensuite.map((e) => (
              <li key={e.id}>
                <Link href={`/oeuvres/${e.work.slug}`}>
                  <Jaquette titre={e.work.title} type={e.work.type} genre={e.work.genre} largeur={44} hauteur={65} />
                  <span>
                    <span className="ensuite-titre">{e.work.title}</span>
                    <span className="ensuite-meta">
                      {e.work.type_label} · {e.work.release_year ?? e.work.date_libelle ?? '—'}
                    </span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
    </aside>
  )
}

/**
 * Une entrée du fil.
 *
 * Retour du 17/12 : une note sans texte occupait une carte entière, presque
 * vide. Elle tient désormais sur une ligne ; seul un avis rédigé ouvre une
 * carte, et son texte est coupé à trois lignes avec « Lire la suite ».
 */
function EntreeFil({ entree }: { entree: Activite }) {
  const [deplie, setDeplie] = useState(false)
  const date = entree.created_at.split('-').reverse().join('/')
  const long = (entree.body?.length ?? 0) > 220

  const phrase = (
    <span style={{ fontSize: 'var(--text-ui)' }}>
      <Link
        href={`/profil/${entree.auteur_id}`}
        style={{ color: 'var(--color-text-accent)', fontWeight: 600 }}
      >
        {entree.auteur_pseudo}
      </Link>{' '}
      <span style={{ color: 'var(--color-text-secondary)' }}>a noté</span>{' '}
      <Link href={`/oeuvres/${entree.work.slug}`} className="font-display" style={{ fontWeight: 600 }}>
        {entree.work.title}
      </Link>{' '}
      <span style={{ color: 'var(--color-text-secondary)' }}>
        ({entree.work.type_label.toLowerCase()}, {entree.work.release_year ?? entree.work.date_libelle ?? '—'})
      </span>
    </span>
  )

  const note = (
    <span
      className="font-display font-bold"
      style={{ fontSize: 'var(--text-heading)', color: 'var(--color-accent)', lineHeight: 1 }}
    >
      {formaterNote(entree.rating)}
    </span>
  )

  const vignette = (taille: number) => (
    <Link href={`/oeuvres/${entree.work.slug}`} tabIndex={-1} aria-hidden="true">
      <Jaquette
        titre={entree.work.title}
        type={entree.work.type}
        genre={entree.work.genre}
        largeur={taille}
        hauteur={Math.round((taille * 220) / 150)}
      />
    </Link>
  )

  if (!entree.body) {
    return (
      <li
        className="flex items-center border-b border-border"
        style={{ gap: 'var(--space-3)', paddingBottom: 'var(--space-3)' }}
      >
        {vignette(36)}
        <span style={{ flex: 1, minWidth: 0 }}>{phrase}</span>
        {note}
        <span style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-secondary)' }}>
          {date}
        </span>
      </li>
    )
  }

  return (
    <li
      className="flex rounded-lg border border-border bg-glass"
      style={{ gap: 'var(--space-4)', padding: 'var(--card-padding)' }}
    >
      {vignette(64)}
      <div className="flex flex-col" style={{ gap: 'var(--space-2)', flex: 1, minWidth: 0 }}>
        <div className="flex items-baseline" style={{ gap: 'var(--space-3)' }}>
          <span style={{ flex: 1, minWidth: 0 }}>{phrase}</span>
          {note}
        </div>
        <p className={deplie ? undefined : 'coupe-3'} style={{ fontSize: 'var(--text-body)' }}>
          {entree.body}
        </p>
        <div className="flex items-center" style={{ gap: 'var(--space-4)' }}>
          {long && (
            <button
              type="button"
              onClick={() => setDeplie(!deplie)}
              aria-expanded={deplie}
              style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-accent)' }}
            >
              {deplie ? 'Réduire' : 'Lire la suite'}
            </button>
          )}
          <span style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-secondary)' }}>
            {date}
          </span>
        </div>
      </div>
    </li>
  )
}
