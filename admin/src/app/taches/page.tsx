'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { FicheTache } from '@/components/FicheTache'
import { useRetourSession, useSessionFermee } from '@/components/Garde'
import { useRendreFocus } from '@/components/Saisie'
import { api, ErreurApi, jourCourt, moisCourant, PRIORITES, STATUTS, type Organisation, type SaisieTache, type Statut, type Tache, type Taches } from '@/lib/api'
import { useFiltres } from '@/lib/filtres'

const MOIS = /^20\d\d-(0[1-9]|1[0-2])$/
const FILTRES = ['q', 'projet', 'lot', 'responsable', 'priorite', 'toutes']

export default function PageTaches() {
  const { params, requete, filtrer, recherche, setRecherche } = useFiltres()
  const calendrier = params.get('vue') === 'calendrier'
  const [taches, setTaches] = useState<Taches | null>(null)
  const [organisation, setOrganisation] = useState<Organisation | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [message, setMessage] = useState('')
  const [ouverte, setOuverte] = useState<{ tache?: Tache; defauts?: Partial<SaisieTache> } | null>(null)
  // Une adresse abîmée montre le mois en cours, pas une page en panne.
  const mois = MOIS.test(params.get('mois') ?? '') ? params.get('mois')! : moisCourant()
  const tour = useRef(0)

  const lire = useCallback(() => {
    const p = new URLSearchParams(requete)
    const demande = new URLSearchParams([...p].filter(([c]) => FILTRES.includes(c)))
    if (p.get('vue') === 'calendrier') {
      demande.set('du', `${mois}-01`)
      demande.set('au', finDeMois(mois))
    }
    const moi = ++tour.current // une réponse lente ne remplace pas la suivante
    return api<Taches>('GET', `/taches?${demande}`)
      .then((r) => {
        if (moi === tour.current) {
          setTaches(r)
          setErreur(null)
        }
      })
      .catch((e: ErreurApi) => moi === tour.current && setErreur(e.message))
  }, [requete, mois])
  useEffect(() => void lire(), [lire])
  const lireOrganisation = useCallback(
    () =>
      api<Organisation>('GET', '/organisation')
        .then(setOrganisation)
        .catch((e: ErreurApi) => e.statut !== 401 && setMessage(`Lots et responsables indisponibles. ${e.message}`)),
    [],
  )
  useEffect(() => void lireOrganisation(), [lireOrganisation])
  useRetourSession(
    useCallback(() => {
      void lire()
      void lireOrganisation()
    }, [lire, lireOrganisation]),
  )
  const rendreFocus = useRendreFocus(taches)

  // Un lien du journal, d'un projet ou d'une note ouvre la tâche.
  const demandee = params.get('tache')
  const fermee = useSessionFermee()
  useEffect(() => {
    if (!demandee || fermee) return
    let utile = true
    api<Tache>('GET', `/taches/${encodeURIComponent(demandee)}`)
      // Réponse lente : une fenêtre ouverte entre-temps garde sa saisie.
      .then((tache) => utile && setOuverte((o) => o ?? { tache }))
      .catch((e: ErreurApi) => {
        if (!utile || e.statut === 401) return
        setMessage(e.message)
        filtrer('tache', '')
      })
    return () => {
      utile = false
    }
  }, [demandee, fermee, filtrer])

  async function changer(t: Tache, chemin: string, corps: unknown, fait: string) {
    setMessage('')
    try {
      await api('POST', `/taches/${t.id}/${chemin}`, corps)
      setMessage(fait)
    } catch (e) {
      const { statut, message } = e as ErreurApi
      setMessage(statut === 401 ? `Session expirée : « ${t.titre} » n’a pas bougé. Recommencez.` : message)
    }
    await lire()
  }
  const deplacer = (t: Tache, statut: Statut) =>
    t.statut !== statut && void changer(t, 'statut', { statut, lu: t.statut }, `« ${t.titre} » est passée dans « ${STATUTS[statut]} ».`)
  const dater = (t: Tache, echeance: string) =>
    t.echeance !== echeance && void changer(t, 'echeance', { echeance, lue: t.echeance }, `« ${t.titre} » est au ${jourCourt(echeance, taches!.aujourdhui)}.`)

  const fermer = () => {
    setOuverte(null)
    if (demandee) filtrer('tache', '')
    void lire()
  }
  const lot = params.get('lot')
  const projet = params.get('projet')
  // Archivé ou fermé : absent du choix, sauf si c'est le filtre en place.
  const lots = organisation?.lots.filter((l) => !l.ferme || l.id === lot || l.projet_id === projet) ?? []
  const projets = [...new Map(lots.map((l) => [l.projet_id, l.projet]))]
  const responsable = params.get('responsable')
  const admins = organisation?.admins.filter((a) => !a.ferme || a.id === responsable) ?? []
  const nouvelle = (defauts: Partial<SaisieTache> = {}) => setOuverte({ defauts: { lot_id: lots.find((l) => l.id === lot && !l.ferme)?.id ?? null, ...defauts } })
  const filtree = FILTRES.some((c) => c !== 'toutes' && params.get(c))

  return (
    <>
      <div className="tete">
        <h1>Tâches</h1>
        <div className="actions">
          <div className="bascule" role="group" aria-label="Vue">
            <button aria-pressed={!calendrier} onClick={() => filtrer({ vue: '', mois: '' })}>
              Tableau
            </button>
            <button aria-pressed={calendrier} onClick={() => filtrer({ vue: 'calendrier', toutes: '' })}>
              Calendrier
            </button>
          </div>
          <button className="bouton plein" onClick={() => nouvelle()}>
            Nouvelle tâche
          </button>
        </div>
      </div>
      <div className="filtres">
        <label className="champ large">
          <span>Titre</span>
          <input type="search" value={recherche} onChange={(e) => setRecherche(e.target.value)} />
        </label>
        {projets.length > 1 && (
          <Choix libelle="Projet" tous="Tous" charge={!!organisation} valeur={projet} choix={projets} onChoisir={(v) => filtrer({ projet: v, lot: '' })} />
        )}
        <Choix libelle="Lot" tous="Tous" charge={!!organisation} valeur={lot} choix={lots.filter((l) => !projet || l.projet_id === projet).map((l) => [l.id, l.nom])} onChoisir={(v) => filtrer('lot', v)} />
        <Choix
          libelle="Responsable"
          tous="Tout le monde"
          charge={!!organisation}
          valeur={responsable}
          choix={[...admins.map((a): [string, string] => [a.id, a.nom]), ['personne', 'Personne']]}
          onChoisir={(v) => filtrer('responsable', v)}
        />
        <Choix libelle="Priorité" tous="Toutes" valeur={params.get('priorite')} choix={Object.entries(PRIORITES)} onChoisir={(v) => filtrer('priorite', v)} />
      </div>
      <p role="status" className={message ? 'alerte' : 'sr-only'}>
        {message}
      </p>
      <p role="alert" className="erreur">
        {erreur}
      </p>
      {!taches && !erreur && <p>Chargement…</p>}
      {taches && !calendrier && (
        <Tableau taches={taches} toutes={params.get('toutes') === 'true'} onToutes={() => filtrer('toutes', 'true')} onOuvrir={(tache) => setOuverte({ tache })} onAjouter={(statut) => nouvelle({ statut })} onDeplacer={deplacer} />
      )}
      {taches && calendrier && (
        <Calendrier filtree={filtree} taches={taches} mois={mois} onMois={(m) => filtrer('mois', m)} onOuvrir={(tache) => setOuverte({ tache })} onAjouter={(echeance) => nouvelle({ echeance })} onDater={dater} />
      )}
      {ouverte && (
        <FicheTache
          key={ouverte.tache?.id ?? 'nouvelle'}
          {...ouverte}
          organisation={organisation}
          onRelire={lireOrganisation}
          onFermer={fermer}
          onFait={(m) => {
            if (ouverte.tache) rendreFocus(`[data-tache="${ouverte.tache.id}"]`)
            fermer()
            setMessage(m)
          }}
        />
      )}
    </>
  )
}

function Choix({ libelle, tous, charge = true, valeur, choix, onChoisir }: { libelle: string; tous: string; charge?: boolean; valeur: string | null; choix: [string, string][]; onChoisir: (v: string) => void }) {
  return (
    <label className="champ">
      <span>{libelle}</span>
      <select value={valeur ?? ''} onChange={(e) => onChoisir(e.target.value)}>
        <option value="">{tous}</option>
        {/* Le filtre agit même s'il ne désigne plus rien : le dire, pas afficher « Tous ». */}
        {valeur && !choix.some(([c]) => c === valeur) && <option value={valeur}>{charge ? 'Introuvable' : '…'}</option>}
        {choix.map(([c, l]) => (
          <option key={c} value={c}>
            {l}
          </option>
        ))}
      </select>
    </label>
  )
}

/** Glisser d'une zone à l'autre, à la souris. Au clavier et au doigt, tout se fait
 *  aussi dans la fiche : le glissement n'est qu'un raccourci. */
function useGlisser() {
  const prise = useRef<Tache | null>(null)
  const [survol, setSurvol] = useState<string | null>(null)
  return {
    survol,
    carte: (t: Tache) => ({
      draggable: true,
      onDragStart: (e: React.DragEvent) => {
        prise.current = t
        e.dataTransfer.effectAllowed = 'move' as const
        e.dataTransfer.setData('text/plain', t.titre)
      },
      onDragEnd: () => {
        prise.current = null
        setSurvol(null)
      },
    }),
    zone: (cle: string, poser: (t: Tache) => void) => ({
      'data-survol': survol === cle || undefined,
      onDragOver: (e: React.DragEvent) => {
        if (!prise.current) return
        e.preventDefault()
        if (survol !== cle) setSurvol(cle)
      },
      onDrop: (e: React.DragEvent) => {
        if (!prise.current) return
        e.preventDefault()
        const t = prise.current
        prise.current = null
        setSurvol(null)
        poser(t)
      },
    }),
  }
}

function Tableau({
  taches,
  toutes,
  onToutes,
  onOuvrir,
  onAjouter,
  onDeplacer,
}: {
  taches: Taches
  toutes: boolean
  onToutes: () => void
  onOuvrir: (t: Tache) => void
  onAjouter: (s: Statut) => void
  onDeplacer: (t: Tache, s: Statut) => void
}) {
  const { carte, zone } = useGlisser()
  return (
    <div className="colonnes">
      {(Object.keys(STATUTS) as Statut[]).map((s) => {
        const siennes = taches.items.filter((t) => t.statut === s)
        return (
          <section key={s} aria-label={STATUTS[s]} data-statut={s} {...zone(s, (t) => onDeplacer(t, s))}>
            <h2>
              {STATUTS[s]} <small>{s === 'fait' ? taches.faites : siennes.length}</small>
            </h2>
            <ul>
              {siennes.map((t) => (
                <li key={t.id} {...carte(t)}>
                  <button data-tache={t.id} onClick={() => onOuvrir(t)}>
                    {t.lot && <small>{t.lot}</small>}
                    <strong>{t.titre}</strong>
                    <span className="details">
                      {t.bloquant && s !== 'fait' && <em>Bloque l’ouverture</em>}
                      {t.priorite === 'haute' && s !== 'fait' && <em>Priorité haute</em>}
                      <span>{t.responsable ?? 'Personne'}</span>
                      {t.echeance && (
                        <time dateTime={t.echeance} className={t.en_retard ? 'ko' : undefined}>
                          {t.en_retard && 'En retard, '}
                          {jourCourt(t.echeance, taches.aujourdhui)}
                        </time>
                      )}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
            {s === 'fait' ? (
              !toutes &&
              taches.faites > siennes.length && (
                <button className="lien" onClick={onToutes}>
                  Voir les {taches.faites}
                </button>
              )
            ) : (
              <button className="lien" aria-label={`Ajouter une tâche dans « ${STATUTS[s]} »`} onClick={() => onAjouter(s)}>
                Ajouter
              </button>
            )}
          </section>
        )
      })}
    </div>
  )
}

const JOURS = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
const iso = (d: Date) => d.toISOString().slice(0, 10)
const jourDe = (mois: string, n: number) => {
  const [a, m] = mois.split('-').map(Number)
  return new Date(Date.UTC(a, m - 1, n))
}
const finDeMois = (mois: string) => {
  const [a, m] = mois.split('-').map(Number)
  return iso(new Date(Date.UTC(a, m, 0)))
}
const decaler = (mois: string, pas: number) => {
  const [a, m] = mois.split('-').map(Number)
  return iso(new Date(Date.UTC(a, m - 1 + pas, 1))).slice(0, 7)
}
const nomMois = new Intl.DateTimeFormat('fr-FR', { month: 'long', year: 'numeric', timeZone: 'UTC' })
const nomJour = new Intl.DateTimeFormat('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' })

function Calendrier({
  filtree,
  taches,
  mois,
  onMois,
  onOuvrir,
  onAjouter,
  onDater,
}: {
  filtree: boolean
  taches: Taches
  mois: string
  onMois: (m: string) => void
  onOuvrir: (t: Tache) => void
  onAjouter: (jour: string) => void
  onDater: (t: Tache, jour: string) => void
}) {
  const { carte, zone } = useGlisser()
  const nb = Number(finDeMois(mois).slice(8))
  const avant = (jourDe(mois, 1).getUTCDay() + 6) % 7 // lundi en premier
  const cases = Array.from({ length: Math.ceil((avant + nb) / 7) * 7 }, (_, i) => {
    const n = i - avant + 1
    return n >= 1 && n <= nb ? iso(jourDe(mois, n)) : null
  })
  const vide = !taches.items.length
  return (
    <>
      <div className="tete">
        <h2 className="mois">{nomMois.format(jourDe(mois, 1))}</h2>
        <div className="actions">
          <button className="bouton trait" onClick={() => onMois(decaler(mois, -1))}>
            Mois précédent
          </button>
          <button className="bouton trait" onClick={() => onMois('')}>
            Aujourd’hui
          </button>
          <button className="bouton trait" onClick={() => onMois(decaler(mois, 1))}>
            Mois suivant
          </button>
        </div>
      </div>
      {vide && <p className="aide">{filtree ? 'Aucune tâche datée ce mois-ci avec ces filtres.' : 'Aucune tâche datée ce mois-ci. Une tâche sans date reste visible sur le tableau.'}</p>}
      <table className="calendrier">
        <thead>
          <tr>
            {JOURS.map((j) => (
              <th key={j} scope="col">
                <abbr title={j}>{j.slice(0, 3)}.</abbr>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: cases.length / 7 }, (_, s) => (
            <tr key={s}>
              {cases.slice(s * 7, s * 7 + 7).map((d, i) => {
                if (!d) return <td key={i} className="hors" />
                const siennes = taches.items.filter((t) => t.echeance === d)
                return (
                  <td key={d} data-vide={!siennes.length || undefined} aria-current={d === taches.aujourdhui ? 'date' : undefined} {...zone(d, (t) => onDater(t, d))}>
                    <button className="numero" aria-label={`Ajouter une tâche le ${nomJour.format(new Date(d))}`} onClick={() => onAjouter(d)}>
                      <span>{Number(d.slice(8))}</span>
                      <span className="au-long">{nomJour.format(new Date(d))}</span>
                    </button>
                    <ul>
                      {siennes.map((t) => (
                        <li key={t.id} {...carte(t)}>
                          <button data-tache={t.id} data-fait={t.statut === 'fait' || undefined} data-haute={t.priorite === 'haute' || undefined} onClick={() => onOuvrir(t)}>
                            {t.titre}
                            <span className="sr-only">
                              {t.statut === 'fait' ? ' (fait)' : t.en_retard ? ' (en retard)' : ''}
                              {t.priorite === 'haute' && ' (priorité haute)'}
                            </span>
                          </button>
                        </li>
                      ))}
                    </ul>
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}
