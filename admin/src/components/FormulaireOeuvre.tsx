/** Ajout et modification d'une œuvre : un seul formulaire (lot AD2). */

'use client'

import { useEffect, useMemo, useRef, useState } from 'react'
import { api, ErreurApi, TYPES, type Credit, type Fiche, type Ligne, type References, type Relation } from '@/lib/api'
import { Chercheur } from './Chercheur'
import { Jaquette } from './Jaquette'

type Saisie = Omit<Fiche, 'id' | 'slug' | 'version' | 'supprimee_le' | 'effacee_le' | 'historique'>

const VIDE: Saisie = {
  type: 'film',
  titre: '',
  titre_original: null,
  date_sortie: null,
  precision: 'day',
  langue: null,
  synopsis: null,
  duree: null,
  attributs: {},
  genres: [],
  credits: [],
  relations: [],
  selections: [],
}

/** Champs propres au type, et rôle proposé à la première personne ajoutée. */
const DU_TYPE: Record<string, { champs: [string, string, 'number' | 'text'][]; role: string }> = {
  film: { champs: [], role: 'realisateur' },
  serie: { champs: [['seasons', 'Saisons', 'number'], ['episodes', 'Épisodes', 'number']], role: 'createur' },
  book: { champs: [['pages', 'Pages', 'number'], ['publisher', 'Éditeur', 'text']], role: 'auteur' },
  album: { champs: [['tracks', 'Titres', 'number']], role: 'artiste' },
}

const LANGUES = ['fr', 'en', 'es', 'it', 'de', 'pt', 'ja', 'ko', 'zh', 'ru', 'sv', 'da', 'no', 'fi', 'nl', 'pl', 'tr', 'ar', 'fa', 'hi']
const nomLangue = new Intl.DisplayNames(['fr'], { type: 'language' })
const sansAccent = (s: string) => s.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase().trim()

function depuis(f: Fiche): Saisie {
  const { id: _i, slug: _s, version: _v, supprimee_le: _d, effacee_le: _e, historique: _h, ...saisie } = f
  return saisie
}

export function FormulaireOeuvre({
  fiche,
  references,
  onEnregistre,
  children,
}: {
  fiche: Fiche | null
  references: References
  onEnregistre: (f: Fiche) => void
  children?: React.ReactNode
}) {
  const depart = useMemo(() => (fiche ? depuis(fiche) : VIDE), [fiche])
  const [s, setS] = useState<Saisie>(depart)
  const [erreur, setErreur] = useState<{ texte: string; doublon: boolean } | null>(null)
  const [enCours, setEnCours] = useState(false)
  const modifie = JSON.stringify(s) !== JSON.stringify(depart)
  const maj = (p: Partial<Saisie>) => setS((x) => ({ ...x, ...p }))
  const propre = DU_TYPE[s.type]

  // Changer de précision ne détruit ni n'invente une date : chacune garde la sienne.
  const dates = useRef<{ day?: string | null; year?: string | null }>({})
  function changerPrecision(precision: 'day' | 'year') {
    dates.current[s.precision] = s.date_sortie
    const connue = dates.current[precision]
    maj({ precision, date_sortie: connue !== undefined ? connue : precision === 'year' ? s.date_sortie : null })
  }

  useEffect(() => setS(depart), [depart])

  // Quitter l'onglet avec une saisie en cours : le navigateur demande confirmation.
  useEffect(() => {
    if (!modifie) return
    const garder = (e: BeforeUnloadEvent) => e.preventDefault()
    // Les liens internes ne rechargent pas la page : `beforeunload` ne les voit pas.
    const lien = (e: MouseEvent) => {
      const cible = (e.target as Element).closest('a[href]:not([target]):not([href^="#"]), [data-quitte]')
      if (cible && !window.confirm('Quitter sans enregistrer vos modifications ?')) {
        e.preventDefault()
        e.stopPropagation()
      }
    }
    window.addEventListener('beforeunload', garder)
    window.addEventListener('click', lien, true)
    return () => {
      window.removeEventListener('beforeunload', garder)
      window.removeEventListener('click', lien, true)
    }
  }, [modifie])

  async function envoyer(doublon_accepte = false) {
    if (enCours) return
    if (!s.genres.length) {
      setErreur({ texte: 'Choisissez au moins un genre : sans lui, l’œuvre est introuvable dans Explorer.', doublon: false })
      return
    }
    setErreur(null)
    setEnCours(true)
    const attributs = Object.fromEntries(
      propre.champs.map(([c]) => [c, s.attributs[c]]).filter(([, v]) => v !== undefined && v !== ''),
    )
    const corps = {
      ...s,
      attributs,
      credits: s.credits.map(({ personne_id, nom, role, personnage }) =>
        personne_id ? { personne_id, role, personnage } : { nom, role, personnage },
      ),
      relations: s.relations.map(({ oeuvre_id, type }) => ({ oeuvre_id, type })),
    }
    try {
      onEnregistre(
        fiche
          ? await api<Fiche>('PUT', `/oeuvres/${fiche.id}`, { ...corps, version: fiche.version })
          : await api<Fiche>('POST', '/oeuvres', { ...corps, doublon_accepte }),
      )
    } catch (e) {
      const x = e as ErreurApi
      setErreur({ texte: x.message, doublon: !fiche && x.statut === 409 && x.message.startsWith('Une œuvre') })
    } finally {
      setEnCours(false)
    }
  }

  const roles = references.roles.filter((r) => !r.pour || r.pour === s.type || s.credits.some((c) => c.role === r.code))
  const majCredit = (i: number, p: Partial<Credit>) =>
    maj({ credits: s.credits.map((c, j) => (j === i ? { ...c, ...p } : c)) })
  function deplacer(i: number, pas: number) {
    const l = [...s.credits]
    ;[l[i], l[i + pas]] = [l[i + pas], l[i]]
    maj({ credits: l })
  }
  const premierGenre = references.genres.find((g) => s.genres.includes(g.code))?.code ?? null

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        void envoyer()
      }}
    >
      {/* Figé pendant l'envoi : une frappe à cet instant serait écrasée par la réponse. */}
      <fieldset className="edition" disabled={enCours}>
        <div className="edition-corps">
          <section className="panneau">
            <h2>Informations</h2>
            {!fiche && (
              <fieldset className="segments">
                <legend>Type</legend>
                {references.types.map((t) => (
                  <label key={t.code}>
                    <input type="radio" name="type" checked={s.type === t.code} onChange={() => maj({ type: t.code, attributs: {} })} />
                    <span>{TYPES[t.code] ?? t.label}</span>
                  </label>
                ))}
              </fieldset>
            )}
            <div className="grille">
              <label className="champ deux">
                <span>Titre</span>
                <input required maxLength={500} value={s.titre} onChange={(e) => maj({ titre: e.target.value })} />
              </label>
              <label className="champ deux">
                <span>Titre original, s’il est différent</span>
                <input maxLength={500} value={s.titre_original ?? ''} onChange={(e) => maj({ titre_original: e.target.value || null })} />
              </label>
              <label className="champ">
                <span>Date connue</span>
                <select
                  value={s.precision}
                  onChange={(e) => changerPrecision(e.target.value as 'day' | 'year')}
                >
                  <option value="day">Au jour près</option>
                  <option value="year">Année seule</option>
                </select>
              </label>
              {s.precision === 'day' ? (
                <label className="champ">
                  <span>Date de sortie</span>
                  <input type="date" min="1000-01-01" max="2100-12-31" value={s.date_sortie ?? ''} onChange={(e) => maj({ date_sortie: e.target.value || null })} />
                </label>
              ) : (
                <ChampAnnee date={s.date_sortie} onChange={(date_sortie) => maj({ date_sortie })} />
              )}
              <label className="champ">
                <span>Durée (minutes)</span>
                <input type="number" min={1} max={100000} value={s.duree ?? ''} onChange={(e) => maj({ duree: e.target.value ? Number(e.target.value) : null })} />
              </label>
              <label className="champ">
                <span>Langue d’origine</span>
                <select value={s.langue ?? ''} onChange={(e) => maj({ langue: e.target.value || null })}>
                  <option value="">Non précisée</option>
                  {[...new Set([...LANGUES, ...(s.langue ? [s.langue] : [])])].map((l) => (
                    <option key={l} value={l}>
                      {nomLangue.of(l)}
                    </option>
                  ))}
                </select>
              </label>
              {propre.champs.map(([cle, nom, type]) => (
                <label key={cle} className="champ">
                  <span>{nom}</span>
                  <input
                    type={type}
                    min={type === 'number' ? 1 : undefined}
                    maxLength={200}
                    value={s.attributs[cle] ?? ''}
                    onChange={(e) => {
                      const { [cle]: _, ...reste } = s.attributs
                      const v = e.target.value
                      maj({ attributs: v === '' ? reste : { ...s.attributs, [cle]: type === 'number' ? Number(v) : v } })
                    }}
                  />
                </label>
              ))}
            </div>
            <label className="champ">
              <span>Synopsis</span>
              <textarea rows={5} maxLength={4000} value={s.synopsis ?? ''} onChange={(e) => maj({ synopsis: e.target.value || null })} />
              <small>À écrire nous-mêmes, jamais copié d’un autre site. {(s.synopsis ?? '').length} caractères sur 4 000.</small>
            </label>
          </section>

          <section className="panneau">
            <h2>Équipe et distribution</h2>
            {s.credits.length > 0 && (
              <ul className="credits">
                {s.credits.map((c, i) => (
                  <li key={`${c.personne_id ?? c.nom}-${s.credits.slice(0, i).filter((x) => (x.personne_id ?? x.nom) === (c.personne_id ?? c.nom)).length}`}>
                    <strong>
                      {c.nom}
                      {!c.personne_id && <small> nouvelle fiche</small>}
                    </strong>
                    <select aria-label={`Rôle de ${c.nom}`} value={c.role} onChange={(e) => majCredit(i, { role: e.target.value })}>
                      {roles.map((r) => (
                        <option key={r.code} value={r.code}>
                          {r.label}
                        </option>
                      ))}
                    </select>
                    {c.role === 'acteur' || c.personnage ? (
                      <input aria-label={`Personnage joué par ${c.nom}`} placeholder="Personnage" maxLength={200} value={c.personnage ?? ''} onChange={(e) => majCredit(i, { personnage: e.target.value || null })} />
                    ) : (
                      <span />
                    )}
                    <span className="outils">
                      <button type="button" aria-label={`Monter ${c.nom}`} aria-disabled={i === 0} onClick={() => i > 0 && deplacer(i, -1)}>
                        ↑
                      </button>
                      <button type="button" aria-label={`Descendre ${c.nom}`} aria-disabled={i === s.credits.length - 1} onClick={() => i < s.credits.length - 1 && deplacer(i, 1)}>
                        ↓
                      </button>
                      <button type="button" aria-label={`Retirer ${c.nom}`} onClick={() => maj({ credits: s.credits.filter((_, j) => j !== i) })}>
                        Retirer
                      </button>
                    </span>
                  </li>
                ))}
              </ul>
            )}
            <Chercheur
              libelle="Ajouter une personne"
              chercher={async (q) => {
                const r = await api<{ id: string; nom: string; oeuvres: string[] }[]>('GET', `/personnes?q=${encodeURIComponent(q)}`)
                const choix = r.map((p) => ({ cle: p.id, nom: p.nom, detail: p.oeuvres.join(', ') }))
                // Proposer de créer SEULEMENT si le nom exact n'existe pas : c'est ce qui évite les doubles.
                return r.some((p) => sansAccent(p.nom) === sansAccent(q))
                  ? choix
                  : [...choix, { cle: '', nom: q, detail: 'Créer cette personne' }]
              }}
              onChoisir={(c) => {
                const premier = !s.credits.some((x) => x.role === propre.role)
                const role = premier || !['film', 'serie'].includes(s.type) ? propre.role : 'acteur'
                maj({ credits: [...s.credits, { personne_id: c.cle || null, nom: c.nom, role, personnage: null }] })
              }}
            />
          </section>

          <section className="panneau">
            <h2>Liens avec d’autres œuvres</h2>
            {s.relations.length > 0 && (
              <ul className="credits liens-oeuvres">
                {s.relations.map((r, i) => (
                  <li key={`${r.oeuvre_id}-${r.type}-${i}`}>
                    <select
                      aria-label={`Lien avec ${r.titre}`}
                      value={r.type}
                      onChange={(e) => maj({ relations: s.relations.map((x, j) => (j === i ? { ...x, type: e.target.value } : x)) })}
                    >
                      {references.relations.map((t) => (
                        <option key={t.code} value={t.code}>
                          {t.label}
                        </option>
                      ))}
                    </select>
                    <strong>
                      {r.titre}{' '}
                      <small>
                        {TYPES[r.oeuvre_type]}
                        {r.annee && ` · ${r.annee}`}
                        {r.corbeille && ' · à la corbeille'}
                      </small>
                    </strong>
                    <span className="outils">
                      <button type="button" aria-label={`Retirer le lien avec ${r.titre}`} onClick={() => maj({ relations: s.relations.filter((_, j) => j !== i) })}>
                        Retirer
                      </button>
                    </span>
                  </li>
                ))}
              </ul>
            )}
            <Chercheur
              libelle="Lier une œuvre"
              chercher={async (q) => {
                const r = await api<{ items: Ligne[] }>('GET', `/oeuvres?q=${encodeURIComponent(q)}`)
                return r.items
                  .filter((o) => o.id !== fiche?.id)
                  .slice(0, 8)
                  .map((o) => ({ cle: JSON.stringify([o.id, o.type, o.annee]), nom: o.titre, detail: [TYPES[o.type], o.annee].filter(Boolean).join(' · ') }))
              }}
              onChoisir={(c) => {
                const [oeuvre_id, oeuvre_type, annee] = JSON.parse(c.cle)
                const lien: Relation = { oeuvre_id, oeuvre_type, annee, titre: c.nom, type: 'adapte_de', corbeille: false }
                maj({ relations: [...s.relations, lien] })
              }}
            />
          </section>
        </div>

        <div className="edition-cote">
          <section className="panneau apercu">
            <h2>Aperçu</h2>
            <Jaquette titre={s.titre || 'Titre'} type={s.type} genre={premierGenre} />
            <p>Dessinée d’après le titre, le type et le genre.</p>
          </section>
          <Cases titre="Genres" options={references.genres} choisis={s.genres} onChange={(genres) => maj({ genres })} />
          <Cases titre="Sélections de l’accueil" options={references.selections} choisis={s.selections} onChange={(selections) => maj({ selections })} />
          {children}
        </div>
      </fieldset>

      <div className="pied" data-modifie={modifie || undefined}>
        <div>
          <p role="alert" className="erreur">
            {erreur?.texte}
          </p>
          {!erreur && <p>{modifie ? 'Modifications non enregistrées' : fiche ? 'Tout est enregistré' : 'Rien n’est encore enregistré'}</p>}
        </div>
        {erreur?.doublon && (
          <button type="button" className="bouton trait" onClick={() => envoyer(true)}>
            Ajouter quand même
          </button>
        )}
        {modifie && fiche && (
          <button
            type="button"
            className="bouton trait"
            onClick={() => {
              setS(depart)
              setErreur(null)
            }}
          >
            Annuler les modifications
          </button>
        )}
        <button className="bouton plein" disabled={enCours || !modifie}>
          {enCours ? 'Enregistrement…' : fiche ? 'Enregistrer' : 'Ajouter au catalogue'}
        </button>
      </div>
    </form>
  )
}

/** Une année en cours de frappe (« 19 ») n'est pas encore une date. */
function ChampAnnee({ date, onChange }: { date: string | null; onChange: (d: string | null) => void }) {
  const [v, setV] = useState(date ? String(Number(date.slice(0, 4))) : '')
  useEffect(() => {
    if (date) setV(String(Number(date.slice(0, 4))))
    // Date effacée de l'extérieur (« Annuler ») : l'année affichée part aussi.
    else setV((x) => (Number(x) >= 1 && Number(x) <= 2100 ? '' : x))
  }, [date])
  return (
    <label className="champ">
      <span>Année</span>
      <input
        type="number"
        min={1}
        max={2100}
        value={v}
        onChange={(e) => {
          setV(e.target.value)
          const n = Number(e.target.value)
          onChange(n >= 1 && n <= 2100 ? `${String(n).padStart(4, '0')}-01-01` : null)
        }}
      />
    </label>
  )
}

function Cases({
  titre,
  options,
  choisis,
  onChange,
}: {
  titre: string
  options: { code: string; label: string }[]
  choisis: string[]
  onChange: (c: string[]) => void
}) {
  return (
    <fieldset className="panneau pastilles">
      <legend>{titre}</legend>
      {options.map((o) => (
        <label key={o.code}>
          <input
            type="checkbox"
            checked={choisis.includes(o.code)}
            // Toujours dans l'ordre du catalogue : cocher puis décocher revient au point de départ.
            onChange={(e) => onChange(options.map((x) => x.code).filter((c) => (c === o.code ? e.target.checked : choisis.includes(c))))}
          />
          <span>{o.label}</span>
        </label>
      ))}
    </fieldset>
  )
}
