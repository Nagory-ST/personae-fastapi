/**
 * Fiche Œuvre — écrans 3 et 5 du scénario, et **le pivot livre ↔ adaptation**.
 *
 * L'écran le plus abouti du dossier, et celui qui porte la promesse du produit :
 * depuis un film on rejoint le livre dont il est tiré, puis son auteur. Le bloc
 * « Liens » est le moment clé de la démonstration.
 *
 * Aucun chiffre n'est écrit en dur : moyenne, nombre d'avis et histogramme
 * viennent tous de l'API, qui les calcule au même endroit (CA-D3).
 */

'use client'

import Link from 'next/link'
import { useParams } from 'next/navigation'
import { useCallback, useEffect, useRef, useState } from 'react'
import { EnTeteSection } from '@/components/AppShell'
import { EtatChargement, EtatErreur, EtatVide } from '@/components/Etats'
import { Icon, IconeType } from '@/components/Icon'
import { couleursGenre, Jaquette, Motif } from '@/components/Jaquette'
import { useHalo } from '@/components/Halo'
import { BoutonRetour, useTitrePage } from '@/components/Navigation'
import { useAnnonce } from '@/components/Toast'
import { Distribution, Note, SaisieNote } from '@/components/Rating'
import { GrilleOeuvres, WorkCard } from '@/components/WorkCard'
import { api, ErreurApi, formaterDate, formaterNote } from '@/lib/api'
import { statutsPour } from '@/lib/statuts'
import type { Avis, PersonBref, Utilisateur, WorkDetail } from '@/lib/types'

type ReponseAnnulable = { jeton_annulation: string | null }


export default function PageFicheOeuvre() {
  const { slug } = useParams<{ slug: string }>()
  const annoncer = useAnnonce()
  const [oeuvre, setOeuvre] = useState<WorkDetail | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const [connecte, setConnecte] = useState(false)
  const [enregistrement, setEnregistrement] = useState(false)
  const [occupe, setOccupe] = useState(false)
  // Tranche de l'histogramme choisie : filtre la liste des avis (IMDb, Babelio
  // et Goodreads le font tous ; la démo affichait un histogramme inerte).
  const [tranche, setTranche] = useState<number | null>(null)
  // Avis au-delà des premiers, ou ceux de la tranche choisie.
  const [suite, setSuite] = useState<Avis[]>([])
  const demande = useRef(0)
  const lireAvis = useCallback(
    (t: number | null, decalage: number) => {
      setErreurAvis(null)
      const moi = ++demande.current // une réponse lente ne remplace pas la suivante
      return api
        .get<Avis[]>(`/works/${slug}/avis?decalage=${decalage}${t === null ? '' : `&tranche=${t}`}`)
        .then((lus) => {
          if (moi === demande.current) setSuite((x) => (decalage ? [...x, ...lus.filter((a) => !x.some((b) => b.id === a.id))] : lus))
        })
        .catch((e: ErreurApi) => moi === demande.current && setErreurAvis(e.message))
    },
    [slug],
  )
  const [erreurAvis, setErreurAvis] = useState<string | null>(null)
  useEffect(() => {
    demande.current += 1
    setSuite([])
    setErreurAvis(null)
    if (oeuvre && tranche !== null && oeuvre.avis.length < oeuvre.rating_count) void lireAvis(tranche, 0)
  }, [oeuvre, tranche, lireAvis])
  const [synopsisDeplie, setSynopsisDeplie] = useState(false)
  const [genresDeplies, setGenresDeplies] = useState(false)
  useTitrePage(oeuvre?.title)
  // La lumière de la page prend la couleur du genre de l'œuvre.
  useHalo(oeuvre?.genres[0]?.slug)

  const recharger = useCallback(() => {
    return api
      .get<WorkDetail>(`/works/${slug}`)
      .then(setOeuvre)
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [slug])

  useEffect(() => {
    recharger()
    api
      .get<Utilisateur | null>('/auth/session')
      .then((u) => setConnecte(u !== null))
      .catch(() => setConnecte(false))
  }, [recharger])

  async function enregistrerNote(note: number, avis: string) {
    setEnregistrement(true)
    try {
      const premiere = oeuvre?.ma_note == null
      await api.put(`/works/${slug}/avis`, {
        rating: note,
        body: avis || null,
      })
      annoncer(premiere ? 'Note enregistrée.' : 'Note modifiée.')
      // On RECHARGE la fiche au lieu de patcher l'état local : la moyenne
      // affichée reste ainsi celle que la base calcule, jamais une valeur
      // reconstituée côté navigateur qui pourrait diverger.
      recharger()
    } catch (e) {
      // Annoncé : `erreur` ne s'affiche qu'avant le chargement de la fiche
      // (audit du lot W : le refus 429 « trop d'avis par heure » restait muet).
      annoncer((e as ErreurApi).message)
    } finally {
      setEnregistrement(false)
    }
  }

  async function changerStatut(statut: string) {
    if (occupe) return
    setOccupe(true)
    // Cliquer sur le statut DÉJÀ actif le retire : l'œuvre sort de la
    // collection. Sans ça, une sélection faite par erreur était définitive —
    // on pouvait changer de statut, jamais revenir à « aucun ».
    const retrait = oeuvre?.mon_statut_collection === statut
    try {
      const reponse = retrait
        ? await api.delete<ReponseAnnulable>(`/works/${slug}/collection`)
        : await api.put<ReponseAnnulable>(`/works/${slug}/collection`, {
            statut,
          })
      // Attendu : le clic suivant doit partir de l'état RÉEL.
      await recharger()
      const nom = oeuvre?.title ?? ''
      const libelle = statutsPour(oeuvre?.type ?? '').find((s) => s.code === statut)?.libelle
      // « Annuler » remet la ligne À L'IDENTIQUE (date de visionnage, coups de
      // cœur) grâce à l'instantané signé renvoyé par l'API ; sans instantané,
      // il n'y avait rien avant : on retire.
      const jeton = reponse.jeton_annulation
      annoncer(
        retrait
          ? `« ${nom} » retiré de ma collection.`
          : `« ${nom} » ajouté à ma collection : ${libelle}.`,
        async () => {
          try {
            if (jeton) await api.post('/annulations', { jeton })
            else await api.delete(`/works/${slug}/collection`)
            await recharger()
          } catch (e) {
            annoncer((e as ErreurApi).message)
          }
        },
      )
    } catch (e) {
      annoncer((e as ErreurApi).message)
    } finally {
      setOccupe(false)
    }
  }

  async function basculerVitrine() {
    if (!oeuvre || occupe) return
    setOccupe(true)
    const retirer = oeuvre.dans_ma_vitrine
    try {
      if (retirer) await api.delete(`/moi/vitrine/${slug}`)
      else await api.put(`/moi/vitrine/${slug}`)
      await recharger()
      annoncer(
        retirer ? `« ${oeuvre.title} » retiré de votre vitrine.` : `« ${oeuvre.title} » épinglé à votre vitrine.`,
        async () => {
          try {
            if (retirer) await api.put(`/moi/vitrine/${slug}`)
            else await api.delete(`/moi/vitrine/${slug}`)
            await recharger()
          } catch (e) {
            annoncer((e as ErreurApi).message)
          }
        },
      )
    } catch (e) {
      // Vitrine pleine (409) : le message de l'API dit quoi faire.
      annoncer((e as ErreurApi).message)
    } finally {
      setOccupe(false)
    }
  }

  async function retirerNote() {
    setEnregistrement(true)
    try {
      const { jeton_annulation: jeton } = await api.delete<ReponseAnnulable>(`/works/${slug}/avis`)
      if (jeton) {
        // L'avis revient avec sa date et son identifiant d'origine : il ne
        // remonte pas en tête du fil des abonnés comme un avis neuf.
        annoncer(`Note retirée de « ${oeuvre?.title ?? ''} ».`, async () => {
          try {
            await api.post('/annulations', { jeton })
            await recharger()
          } catch (e) {
            annoncer((e as ErreurApi).message)
          }
        })
      }
      // Même logique que pour l'enregistrement : on recharge, la moyenne
      // affichée est celle que la base recalcule sans cet avis.
      recharger()
    } catch (e) {
      annoncer((e as ErreurApi).message)
    } finally {
      setEnregistrement(false)
    }
  }

  if (erreur && !oeuvre) {
    return erreur.includes('introuvable') ? (
      <EtatVide
        titre="Cette œuvre n'existe pas"
        message="Le lien est peut-être erroné, ou l'œuvre a été retirée du catalogue."
        action={{ libelle: 'Explorer le catalogue', href: '/explorer' }}
      />
    ) : (
      <EtatErreur message={erreur} />
    )
  }
  if (!oeuvre) return <EtatChargement lignes={4} />

  const genrePrincipal = oeuvre.genres[0]?.slug ?? null
  const groupes = groupesCredits(oeuvre.credits)
  const seul = groupes.length === 1 && groupes[0].personnes.length === 1
  const titreCredits =
    oeuvre.type === 'book'
      ? seul
        ? 'Auteur'
        : 'Auteurs'
      : oeuvre.type === 'album'
        ? seul
          ? 'Artiste'
          : 'Artistes'
        : 'Équipe et distribution'
  // La fiche n'apporte que les premiers avis ; le reste se demande, par pages.
  const tousLa = oeuvre.avis.length >= oeuvre.rating_count
  const avisAffiches =
    tranche === null
      ? [...oeuvre.avis, ...suite]
      : tousLa
        ? oeuvre.avis.filter((a) => Math.floor(Number(a.rating)) === tranche)
        : suite
  const avisTotal = tranche === null ? oeuvre.rating_count : (oeuvre.distribution.find((d) => d.tranche === tranche)?.nombre ?? 0)
  const GENRES_VISIBLES = 4
  const genresVisibles = genresDeplies ? oeuvre.genres : oeuvre.genres.slice(0, GENRES_VISIBLES)
  const synopsisLong = (oeuvre.synopsis?.length ?? 0) > 320
  const acces = [
    oeuvre.relations.length > 0 && { id: 'liens', libelle: 'Liens' },
    oeuvre.credits.length > 0 && { id: 'credits', libelle: titreCredits },
    { id: 'avis', libelle: `Avis (${oeuvre.rating_count})` },
    oeuvre.similaires.length > 0 && {
      id: 'similaires',
      libelle: 'Dans le même esprit',
    },
  ].filter(Boolean) as { id: string; libelle: string }[]

  return (
    <article className="flex flex-col" style={{ gap: 'var(--space-12)' }}>
      <BoutonRetour repli={{ href: '/explorer', libelle: 'Explorer le catalogue' }} />

      <div className="flex flex-col" style={{ gap: 'var(--space-4)' }}>
        {/* Bandeau à la couleur du genre, motif agrandi (Letterboxd met une
          image de fond ; ici, aucune image tierce). Purement décoratif :
          aucun texte dessus, donc aucun contraste à tenir. */}
        <div
          className="fiche-bandeau"
          aria-hidden="true"
          style={
            {
              '--fond': couleursGenre(genrePrincipal).fond,
            } as React.CSSProperties
          }
        >
          <svg viewBox="0 100 150 120">
            <Motif genre={genrePrincipal} couleur={couleursGenre(genrePrincipal).encre} />
          </svg>
        </div>

        <header className="fiche-entete">
          <div className="fiche-jaquette">
            <Jaquette
              titre={oeuvre.title}
              type={oeuvre.type}
              genre={genrePrincipal}
              largeur={200}
              hauteur={294}
            />
          </div>

          <div className="flex flex-col" style={{ gap: 'var(--space-4)', flex: 1, minWidth: 0 }}>
            <div>
              <h1 className="titre-page">{oeuvre.title}</h1>
              {oeuvre.original_title && oeuvre.original_title !== oeuvre.title && (
                <p
                  style={{
                    fontSize: 'var(--text-body)',
                    color: 'var(--color-text-secondary)',
                    fontStyle: 'italic',
                  }}
                >
                  {oeuvre.original_title}
                </p>
              )}
            </div>

            <div
              className="flex items-center flex-wrap"
              style={{
                gap: 'var(--space-3)',
                fontSize: 'var(--text-meta)',
                color: 'var(--color-text-secondary)',
              }}
            >
              <span className="flex items-center" style={{ gap: 'var(--space-2)' }}>
                <IconeType type={oeuvre.type} />
                {oeuvre.type_label}
              </span>
              <span>{oeuvre.date_libelle ?? formaterDate(oeuvre.release_date, oeuvre.date_precision)}</span>
              {oeuvre.runtime_minutes && <span>{oeuvre.runtime_minutes} min</span>}
              {typeof oeuvre.attributes.tracks === 'number' && (
                <span>{oeuvre.attributes.tracks} titres</span>
              )}
              {typeof oeuvre.attributes.pages === 'number' && (
                <span>{oeuvre.attributes.pages} pages</span>
              )}
              {typeof oeuvre.attributes.seasons === 'number' && (
                <span>
                  {oeuvre.attributes.seasons} saison{oeuvre.attributes.seasons > 1 ? 's' : ''}
                  {typeof oeuvre.attributes.episodes === 'number' && ` · ${oeuvre.attributes.episodes} épisodes`}
                </span>
              )}
            </div>

            <div className="flex flex-wrap" style={{ gap: 'var(--space-2)' }}>
              {genresVisibles.map((genre) => (
                <Link
                  key={genre.slug}
                  href={`/explorer?genre=${genre.slug}`}
                  className="rounded-sm border border-border transition-colors hover:bg-glass"
                  style={{
                    padding: 'var(--tag-padding)',
                    fontSize: 'var(--text-micro)',
                    color: 'var(--color-text-secondary)',
                  }}
                >
                  {genre.label}
                </Link>
              ))}
              {oeuvre.genres.length > GENRES_VISIBLES && (
                <button
                  type="button"
                  onClick={() => setGenresDeplies(!genresDeplies)}
                  aria-expanded={genresDeplies}
                  className="rounded-sm border border-border"
                  style={{
                    padding: 'var(--tag-padding)',
                    fontSize: 'var(--text-micro)',
                    color: 'var(--color-text-secondary)',
                  }}
                >
                  {genresDeplies ? 'Moins' : `+${oeuvre.genres.length - GENRES_VISIBLES}`}
                </button>
              )}
            </div>

            <div
              className="flex flex-wrap items-end"
              style={{ gap: 'var(--space-4) var(--space-8)' }}
            >
              <Note valeur={oeuvre.rating_average} nombre={oeuvre.rating_count} taille="grande" />
              {oeuvre.rating_count > 0 && (
                <div style={{ width: 300, maxWidth: '100%' }}>
                  <Distribution
                    donnees={oeuvre.distribution}
                    choisie={tranche}
                    onChoisir={(t) => {
                      setTranche(t)
                      document.getElementById('avis')?.scrollIntoView({ behavior: 'smooth' })
                    }}
                  />
                </div>
              )}
            </div>

            {oeuvre.synopsis && (
              <div style={{ maxWidth: 620 }}>
                <p
                  lang={oeuvre.resume?.langue}
                  className={synopsisLong && !synopsisDeplie ? 'coupe-3' : undefined}
                  style={{ fontSize: 'var(--text-body)', whiteSpace: 'pre-line' }}
                >
                  {oeuvre.synopsis}
                </p>
                {synopsisLong && (
                  <button
                    type="button"
                    onClick={() => setSynopsisDeplie(!synopsisDeplie)}
                    aria-expanded={synopsisDeplie}
                    style={{
                      fontSize: 'var(--text-meta)',
                      color: 'var(--color-text-accent)',
                    }}
                  >
                    {synopsisDeplie ? 'Réduire' : 'Lire la suite'}
                  </button>
                )}
                {oeuvre.resume && (
                  <p style={{ marginTop: 'var(--space-2)', fontSize: 'var(--text-micro)', color: 'var(--color-text-secondary)' }}>
                    {oeuvre.resume.modifie ? 'D’après' : 'Extrait de'} l’article{' '}
                    <a href={oeuvre.resume.url} rel="noopener noreferrer" className="underline">
                      « {oeuvre.resume.article} » de Wikipédia
                    </a>
                    {oeuvre.resume.langue === 'en' && ' (en anglais)'}, licence{' '}
                    <a href={oeuvre.resume.licence_url} rel="noopener noreferrer license" className="underline">
                      CC BY-SA 4.0
                    </a>
                    {oeuvre.resume.modifie ? ', texte modifié par Personae.' : oeuvre.resume.raccourci ? ', raccourci.' : '.'}
                  </p>
                )}
              </div>
            )}

            {connecte && (
              <div className="flex flex-col" style={{ gap: 'var(--space-2)' }}>
                <div className="flex flex-wrap" style={{ gap: 'var(--space-2)' }}>
                  {statutsPour(oeuvre.type).map((statut) => {
                    const actif = oeuvre.mon_statut_collection === statut.code
                    return (
                      <button
                        key={statut.code}
                        type="button"
                        onClick={() => changerStatut(statut.code)}
                        disabled={occupe}
                        aria-pressed={actif}
                        // Le libellé accessible dit ce que le clic va FAIRE, pas
                        // seulement l'état : un lecteur d'écran annonce « retirer ».
                        aria-label={
                          actif
                            ? `${statut.libelle} — sélectionné, cliquer pour retirer de ma collection`
                            : statut.libelle
                        }
                        title={actif ? 'Cliquer à nouveau pour retirer' : undefined}
                        className="bouton-presse rounded-md border"
                        style={{
                          padding: 'var(--space-2) var(--space-3)',
                          fontSize: 'var(--text-meta)',
                          borderColor: actif ? 'var(--color-accent)' : 'var(--color-border)',
                          color: actif ? 'var(--color-accent)' : 'var(--color-text-secondary)',
                          background: actif ? 'var(--color-surface-glass)' : 'transparent',
                        }}
                      >
                        {statut.libelle}
                      </button>
                    )
                  })}
                </div>
                {/* Indication visible, pas seulement au survol : l'utilisateur
                  doit savoir qu'un choix se défait, sans avoir à le deviner. */}
                <span
                  style={{
                    fontSize: 'var(--text-micro)',
                    color: 'var(--color-text-secondary)',
                  }}
                >
                  {oeuvre.mon_statut_collection
                    ? 'Dans ma collection — cliquer à nouveau sur le statut pour la retirer.'
                    : 'Choisir un statut pour ajouter à ma collection.'}
                </span>
                {/* Vitrine « mes 4 » (lot P) : épingler en tête de son profil. */}
                {oeuvre.vitrine_pleine && !oeuvre.dans_ma_vitrine ? (
                  // Dit AVANT le clic, sans requête vouée au refus.
                  <span className="reglage-note" style={{ marginTop: 'var(--space-2)' }}>
                    <Icon nom="pin" taille={12} /> Votre vitrine est pleine (4 œuvres) : retirez-en
                    une depuis sa fiche pour épingler celle-ci.
                  </span>
                ) : (
                  <button
                    type="button"
                    onClick={basculerVitrine}
                    disabled={occupe}
                    aria-pressed={oeuvre.dans_ma_vitrine}
                    className="bouton-presse pastille self-start"
                    data-choisi={oeuvre.dans_ma_vitrine}
                    style={{ marginTop: 'var(--space-2)' }}
                  >
                    <Icon nom="pin" taille={14} />
                    {oeuvre.dans_ma_vitrine ? 'Dans ma vitrine' : 'Épingler à ma vitrine'}
                  </button>
                )}
              </div>
            )}

            {oeuvre.sources.length > 0 && (
              <p
                style={{
                  fontSize: 'var(--text-micro)',
                  color: 'var(--color-text-secondary)',
                }}
              >
                Fiche issue de :{' '}
                {oeuvre.sources.map((s, i) => (
                  <span key={s.code}>
                    {i > 0 && ', '}
                    {s.url ? (
                      <a href={s.url} rel="noopener noreferrer" className="underline">
                        {s.label}
                      </a>
                    ) : (
                      s.label
                    )}
                  </span>
                ))}
              </p>
            )}
          </div>
        </header>
      </div>

      {/* Accès rapide (SensCritique, Goodreads) : sur une fiche longue, surtout
          au téléphone, on saute aux avis sans faire défiler tout le reste. */}
      <nav
        aria-label="Sur cette fiche"
        className="sans-barre bord-fondu flex overflow-x-auto"
        style={{ gap: 'var(--space-2)' }}
      >
        {acces.map((entree) => (
          <a
            key={entree.id}
            href={`#${entree.id}`}
            className="rounded-sm border border-border hover:bg-glass"
            style={{
              flex: '0 0 auto',
              padding: 'var(--space-1) var(--space-3)',
              fontSize: 'var(--text-meta)',
              color: 'var(--color-text-secondary)',
            }}
          >
            {entree.libelle}
          </a>
        ))}
      </nav>

      {/* ------------------------------------------------------------------
          LE PIVOT — le moment clé de la démonstration.
          Ce que ni Letterboxd ni Goodreads ne font : passer de l'écran au
          livre et inversement, dans les deux sens.
      ------------------------------------------------------------------ */}
      {oeuvre.relations.length > 0 && (
        <section id="liens" style={{ scrollMarginTop: 'calc(var(--entete-totale, var(--entete-hauteur)) + var(--space-8))' }}>
          <EnTeteSection
            titre="Liens"
            description="Ce que cette œuvre doit à d'autres, et ce qu'elle a inspiré."
          />
          <ul className="flex flex-wrap" style={{ gap: 'var(--space-6)' }}>
            {oeuvre.relations.map((relation) => (
              <li key={`${relation.label}-${relation.work.id}`}>
                <WorkCard
                  oeuvre={relation.work}
                  complement={
                    <span
                      className="rounded-sm uppercase"
                      style={{
                        fontSize: 'var(--text-micro)',
                        letterSpacing: 'var(--tracking-micro)',
                        color: 'var(--color-accent)',
                        border: '1px solid var(--color-border)',
                        padding: '1px var(--space-1)',
                        alignSelf: 'flex-start',
                      }}
                    >
                      {relation.label}
                    </span>
                  }
                />
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* Retour du 17/12 : « Distribution » au-dessus de Frank Herbert n'a pas
          de sens pour un livre. Le titre suit le type, et les personnes sont
          rangées par rôle (Réalisation, Interprétation…). */}
      {oeuvre.credits.length > 0 && (
        <section id="credits" style={{ scrollMarginTop: 'calc(var(--entete-totale, var(--entete-hauteur)) + var(--space-8))' }}>
          <EnTeteSection titre={titreCredits} />
          <div className="flex flex-col" style={{ gap: 'var(--space-5)' }}>
            {groupes.map((groupe) => (
              <div key={groupe.role}>
                {groupes.length > 1 && (
                  <h3
                    style={{
                      fontFamily: 'var(--font-ui)',
                      fontSize: 'var(--text-meta)',
                      fontWeight: 600,
                      color: 'var(--color-text-secondary)',
                      marginBottom: 'var(--space-2)',
                    }}
                  >
                    {groupe.libelle}
                  </h3>
                )}
                <ul className="flex flex-wrap" style={{ gap: 'var(--space-3)' }}>
                  {groupe.personnes.map((personne) => (
                    <li key={`${personne.id}-${personne.role}-${personne.character_name}`}>
                      <Link
                        href={`/personnes/${personne.id}`}
                        className="flex flex-col rounded-md border border-border transition-colors hover:bg-glass"
                        style={{
                          padding: 'var(--space-3) var(--space-4)',
                          gap: 2,
                          minWidth: 160,
                        }}
                      >
                        <span
                          style={{
                            fontSize: 'var(--text-ui)',
                            fontWeight: 600,
                          }}
                        >
                          {personne.full_name}
                        </span>
                        {personne.character_name && (
                          <span
                            style={{
                              fontSize: 'var(--text-meta)',
                              color: 'var(--color-text-secondary)',
                            }}
                          >
                            {personne.character_name}
                          </span>
                        )}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      )}

      <section id="avis" style={{ scrollMarginTop: 'calc(var(--entete-totale, var(--entete-hauteur)) + var(--space-8))' }}>
        <EnTeteSection titre="Avis" />
        {oeuvre.mon_avis_retire ? (
          <div className="rounded-lg border border-border bg-glass" style={{ padding: 'var(--card-padding)', marginBottom: 'var(--space-6)' }}>
            <p style={{ fontSize: 'var(--text-ui)', fontWeight: 600 }}>Votre avis a été retiré par l&apos;équipe de Personae</p>
            <p style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-secondary)', marginTop: 'var(--space-2)', whiteSpace: 'pre-line' }}>
              Motif : {oeuvre.mon_avis_retire}
            </p>
            <p style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-secondary)', marginTop: 'var(--space-2)' }}>
              Votre note était de {formaterNote(oeuvre.ma_note)}.{oeuvre.mon_avis && ` Votre texte : « ${oeuvre.mon_avis} »`}
            </p>
            <p style={{ fontSize: 'var(--text-meta)', color: 'var(--color-text-secondary)', marginTop: 'var(--space-2)' }}>
              Ce message n&apos;est visible que de vous. Votre note ne compte plus dans la moyenne.
            </p>
          </div>
        ) : connecte ? (
          <div style={{ marginBottom: 'var(--space-6)' }}>
            <SaisieNote
              valeurInitiale={oeuvre.ma_note}
              avisInitial={oeuvre.mon_avis}
              onEnregistrer={enregistrerNote}
              onRetirer={retirerNote}
              enCours={enregistrement}
            />
          </div>
        ) : (
          <p
            style={{
              fontSize: 'var(--text-meta)',
              color: 'var(--color-text-secondary)',
              marginBottom: 'var(--space-4)',
            }}
          >
            <Link href="/connexion" style={{ color: 'var(--color-text-accent)', textDecoration: 'underline' }}>
              Connectez-vous
            </Link>{' '}
            pour noter cette œuvre.
          </p>
        )}

        {tranche !== null && (
          <p
            className="flex flex-wrap items-center"
            style={{
              gap: 'var(--space-3)',
              fontSize: 'var(--text-meta)',
              color: 'var(--color-text-secondary)',
              marginBottom: 'var(--space-4)',
            }}
          >
            {avisTotal} avis entre {tranche} et {tranche === 10 ? 10 : tranche + 1}
            {avisTotal < oeuvre.rating_count &&
              ` (sur ${oeuvre.rating_count} rédigés ou notés)`}
            <button
              type="button"
              onClick={() => setTranche(null)}
              style={{ color: 'var(--color-text-accent)' }}
            >
              Voir tous les avis
            </button>
          </p>
        )}

        {oeuvre.avis.length === 0 ? (
          <EtatVide
            titre="Aucun avis pour le moment"
            message="Soyez le premier à donner votre avis sur cette œuvre."
          />
        ) : (
          <ul className="flex flex-col" style={{ gap: 'var(--space-4)' }}>
            {avisAffiches.map((avis) => (
              <li
                key={avis.id}
                className="rounded-lg border border-border bg-glass"
                style={{ padding: 'var(--card-padding)' }}
              >
                <div
                  className="flex items-baseline"
                  style={{
                    gap: 'var(--space-3)',
                    marginBottom: 'var(--space-2)',
                  }}
                >
                  <Link
                    href={`/profil/${avis.auteur_id}`}
                    style={{
                      fontSize: 'var(--text-ui)',
                      fontWeight: 600,
                      color: 'var(--color-text-accent)',
                    }}
                  >
                    {avis.auteur_pseudo}
                  </Link>
                  <span
                    className="font-display font-bold"
                    style={{
                      fontSize: 'var(--text-heading)',
                      color: 'var(--color-accent)',
                    }}
                  >
                    {formaterNote(avis.rating)}
                  </span>
                  <span
                    style={{
                      fontSize: 'var(--text-meta)',
                      color: 'var(--color-text-secondary)',
                    }}
                  >
                    {avis.created_at.split('-').reverse().join('/')}
                  </span>
                </div>
                {/* Rendu comme du TEXTE : React échappe, aucune balise n'est
                    interprétée. C'est la contrepartie du stockage brut. */}
                {avis.body && <p style={{ fontSize: 'var(--text-body)' }}>{avis.body}</p>}
              </li>
            ))}
          </ul>
        )}
        {erreurAvis && <p role="alert" style={{ color: 'var(--color-danger)' }}>{erreurAvis}</p>}
        {avisAffiches.length < avisTotal && (
          <button
            type="button"
            className="bouton-trait"
            onClick={() => void lireAvis(tranche, avisAffiches.length)}
            style={{ marginTop: 'var(--space-4)' }}
          >
            Voir d’autres avis ({avisAffiches.length} sur {avisTotal})
          </button>
        )}
      </section>

      {oeuvre.similaires.length > 0 && (
        <section id="similaires" style={{ scrollMarginTop: 'calc(var(--entete-totale, var(--entete-hauteur)) + var(--space-8))' }}>
          <EnTeteSection
            titre="Dans le même esprit"
            description="Proximité par genres partagés — aucune recommandation opaque."
          />
          <GrilleOeuvres oeuvres={oeuvre.similaires} variante="compact" />
        </section>
      )}
    </article>
  )
}

const ROLES: { code: string; libelle: string }[] = [
  { code: 'realisateur', libelle: 'Réalisation' },
  { code: 'createur', libelle: 'Création' },
  { code: 'auteur', libelle: 'Écriture' },
  { code: 'compositeur', libelle: 'Composition' },
  { code: 'artiste', libelle: 'Interprétation musicale' },
  { code: 'acteur', libelle: 'Interprétation' },
]

/** Crédits rangés par rôle, dans l'ordre du métier (réalisation d'abord). */
function groupesCredits(credits: PersonBref[]) {
  const connus = ROLES.map((r) => ({
    role: r.code,
    libelle: r.libelle,
    personnes: credits.filter((c) => c.role === r.code),
  }))
  const autres = credits.filter((c) => !ROLES.some((r) => r.code === c.role))
  return [...connus, { role: 'autre', libelle: 'Autres participations', personnes: autres }].filter(
    (g) => g.personnes.length > 0,
  )
}
