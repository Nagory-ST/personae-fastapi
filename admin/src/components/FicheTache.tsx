/** Une tâche, dans une fenêtre : la même pour créer et pour modifier. */

'use client'

import { api, jourCourt, PRIORITES, STATUTS, type Organisation, type SaisieTache, type Tache } from '@/lib/api'
import { Fiche } from './Dialogue'
import { useFiche } from './Saisie'

const VIDE: SaisieTache = {
  titre: '',
  description: null,
  lot_id: null,
  statut: 'a_faire',
  priorite: 'normale',
  bloquant: false,
  responsable_id: null,
  echeance: null,
}

const lire = (t: Tache) => ({
  saisie: Object.fromEntries(Object.keys(VIDE).map((k) => [k, t[k as keyof SaisieTache]])) as SaisieTache,
  empreinte: t.empreinte,
  noms: { lot: t.lot, responsable: t.responsable },
})
const jourLong = (d: string) => jourCourt(d, '')

export function FicheTache({
  tache,
  defauts,
  organisation,
  onRelire,
  onFermer,
  onFait,
}: {
  tache?: Tache
  defauts?: Partial<SaisieTache>
  /** `null` : pas encore lue. */
  organisation: Organisation | null
  onRelire: () => Promise<unknown>
  onFermer: () => void
  onFait: (message: string) => void
}) {
  const lots = organisation?.lots ?? []
  const admins = organisation?.admins ?? []
  // Choisi mais absent de la liste : elle n'est pas encore lue, ou le lot a disparu.
  const absent = (nom?: string | null) => (organisation ? 'Lot supprimé' : (nom ?? '…'))
  const { s, lue, empreinte, modifie, maj, reprendre } = useFiche<SaisieTache>(
    tache ? lire(tache) : { saisie: { ...VIDE, ...defauts } },
    (c, a, noms) =>
      ({
        titre: `titre « ${a.titre} »`,
        description: `détail « ${a.description ?? ''} »`,
        lot_id: a.lot_id ? `lot ${noms.lot}` : 'aucun lot',
        statut: `état ${STATUTS[a.statut]}`,
        priorite: `priorité ${PRIORITES[a.priorite]}`,
        bloquant: a.bloquant ? 'bloque l’ouverture' : 'ne bloque pas l’ouverture',
        responsable_id: a.responsable_id ? `responsable ${noms.responsable}` : 'aucun responsable',
        echeance: a.echeance ? `échéance ${jourLong(a.echeance)}` : 'sans échéance',
      })[c],
    tache && (async () => lire((await Promise.all([api<Tache>('GET', `/taches/${tache.id}`), onRelire()]))[0])),
  )
  // Un lot archivé ou un compte fermé n'est plus proposé, sauf s'il est déjà sur la tâche.
  const garder = (x: { id: string; ferme: boolean }, choisi: string | null, lu: string | null) => !x.ferme || x.id === choisi || x.id === lu
  const lotsOfferts = lots.filter((l) => garder(l, s.lot_id, lue.lot_id))
  const adminsOfferts = admins.filter((a) => garder(a, s.responsable_id, lue.responsable_id))
  const projets = [...new Map(lotsOfferts.map((l) => [l.projet_id, l.projet]))]

  return (
    <Fiche
      titre={tache ? 'Tâche' : 'Nouvelle tâche'}
      modifie={modifie}
      bouton={tache ? 'Enregistrer' : 'Créer la tâche'}
      suppression="La tâche disparaît pour vous deux. La note dont elle vient éventuellement est gardée."
      onFermer={onFermer}
      onReprendre={reprendre}
      onEnvoyer={async () => {
        if (tache) await api('PUT', `/taches/${tache.id}`, { ...s, empreinte })
        else await api('POST', '/taches', s)
        onFait(tache ? 'Tâche enregistrée.' : 'Tâche créée.')
      }}
      onSupprimer={
        tache &&
        (async () => {
          await api('POST', `/taches/${tache.id}/supprimer`, { empreinte })
          onFait('Tâche supprimée.')
        })
      }
    >
      <label className="champ">
        <span>Titre</span>
        <input required autoFocus maxLength={200} value={s.titre} onChange={(e) => maj({ titre: e.target.value })} />
      </label>
      <div className="grille">
        <label className="champ deux">
          <span>État</span>
          <select value={s.statut} onChange={(e) => maj({ statut: e.target.value as SaisieTache['statut'] })}>
            {Object.entries(STATUTS).map(([c, l]) => (
              <option key={c} value={c}>
                {l}
              </option>
            ))}
          </select>
        </label>
        <label className="champ deux">
          <span>Priorité</span>
          <select value={s.priorite} onChange={(e) => maj({ priorite: e.target.value as SaisieTache['priorite'] })}>
            {Object.entries(PRIORITES).map(([c, l]) => (
              <option key={c} value={c}>
                {l}
              </option>
            ))}
          </select>
        </label>
        <label className="champ deux">
          <span>Responsable</span>
          <select value={s.responsable_id ?? ''} onChange={(e) => maj({ responsable_id: e.target.value || null })}>
            <option value="">Personne</option>
            {s.responsable_id && !admins.some((a) => a.id === s.responsable_id) && <option value={s.responsable_id}>{tache?.responsable ?? '…'}</option>}
            {adminsOfferts.map((a) => (
              <option key={a.id} value={a.id}>
                {a.nom}
              </option>
            ))}
          </select>
        </label>
        <label className="champ deux">
          <span>Échéance</span>
          <input type="date" value={s.echeance ?? ''} onChange={(e) => maj({ echeance: e.target.value || null })} />
        </label>
      </div>
      <label className="champ">
        <span>Lot</span>
        <select value={s.lot_id ?? ''} onChange={(e) => maj({ lot_id: e.target.value || null })}>
          <option value="">Aucun</option>
          {s.lot_id && !lots.some((l) => l.id === s.lot_id) && <option value={s.lot_id}>{absent(tache?.lot)}</option>}
          {projets.map(([p, nom]) => (
            <optgroup key={p} label={nom}>
              {lotsOfferts
                .filter((l) => l.projet_id === p)
                .map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.nom}
                  </option>
                ))}
            </optgroup>
          ))}
        </select>
      </label>
      <label className="case">
        <input type="checkbox" checked={s.bloquant} onChange={(e) => maj({ bloquant: e.target.checked })} />
        Bloque l’ouverture
      </label>
      <label className="champ">
        <span>Détail</span>
        <textarea rows={5} maxLength={4000} value={s.description ?? ''} onChange={(e) => maj({ description: e.target.value || null })} />
      </label>
    </Fiche>
  )
}
