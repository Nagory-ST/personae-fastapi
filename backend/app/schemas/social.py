"""Schémas des comptes, avis, collections et fil d'accueil."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import EmailStr, Field, field_validator

from app.schemas.common import Base, WorkBrefOut


class InscriptionIn(Base):
    email: EmailStr
    pseudo: str = Field(min_length=2, max_length=50)
    # 12 caractères minimum : la longueur protège davantage qu'une exigence de
    # complexité, qui pousse surtout à choisir « Motdepasse1! ».
    mot_de_passe: str = Field(min_length=12, max_length=200)

    @field_validator("pseudo")
    @classmethod
    def _pseudo_propre(cls, v: str) -> str:
        v = v.strip()
        if not v.replace("_", "").replace("-", "").replace(" ", "").isalnum():
            raise ValueError(
                "Le pseudo n'accepte que des lettres, des chiffres, "
                "des tirets et des espaces."
            )
        return v


class ConnexionIn(Base):
    email: EmailStr
    mot_de_passe: str


class Reglages(Base):
    """Réglages d'affichage. Toute clé absente prend sa valeur par défaut :
    un compte créé avant le lot P (``{}`` en base) se lit sans migration."""

    echelle: Literal["dix", "cinq"] = "dix"
    mouvement: Literal["systeme", "reduit"] = "systeme"
    densite: Literal["confortable", "compacte"] = "confortable"
    # Lot K : apparaître dans le classement de ses amis mutuels. « auto » suit
    # la visibilité du profil (public → oui, privé → non).
    classement_amis: Literal["auto", "oui", "non"] = "auto"
    # Lot T : les accents du profil prennent l'encre du genre de la bannière
    # (« banniere ») ou restent ceux de l'application (« personae »).
    theme_profil: Literal["personae", "banniere"] = "personae"
    # Lot X : ambiance de la bande de navigation (pellicule, spectre, rayonnage,
    # mur d'écrans) et sa place à l'écran (ordinateur seulement ; sur
    # téléphone, la navigation reste la barre d'onglets du bas).
    ambiance: Literal["cinema", "musique", "lecture", "series"] = "cinema"
    position_barre: Literal["haut", "bas", "gauche", "droite"] = "haut"
    # Touche « / » vers la recherche : un raccourci d'une seule touche doit
    # pouvoir se couper (WCAG 2.1.4).
    raccourci_recherche: bool = True


class Gouts(Base):
    """Goûts déclarés : alimentent les suggestions quand on a encore peu noté."""

    types: list[Annotated[str, Field(max_length=30)]] = Field(
        default_factory=list, max_length=4
    )
    genres: list[Annotated[str, Field(max_length=50)]] = Field(
        default_factory=list, max_length=10
    )


MotifAvatar = Literal[
    "masque",
    "bobine",
    "plume",
    "vinyle",
    "clap",
    "loupe",
    "lune",
    "coeur",
    "casque",
    "camera",
]


class AvatarOut(Base):
    """Lot U. `motif` est toujours rempli (repli quand il n'y a pas de photo) ;
    `image_version` n'est rempli que si une photo est visible par qui regarde."""

    motif: MotifAvatar
    image_version: str | None = None


class AvatarChoixIn(Base):
    motif: MotifAvatar


class ImageImportIn(Base):
    # Data URL d'une image déjà réduite par le navigateur (photo 512 px,
    # bannière 1500 × 500) ; le
    # serveur la réencode quoi qu'il arrive. 3 Mo de texte ≈ 2 Mo d'image.
    donnees: str = Field(max_length=3_000_000)


class UtilisateurOut(Base):
    """Le compte connecté, pour LUI-MÊME (session) : jamais servi à un tiers."""

    id: uuid.UUID
    pseudo: str
    display_name: str | None
    bio: str | None
    # AD1 : adresse de la console admin, ou None (cas de presque tout le monde).
    console_url: str | None = None
    visibilite: Literal["prive", "public"] = "prive"
    banniere_genre: str | None = None
    reglages: Reglages = Field(default_factory=Reglages)
    gouts: Gouts = Field(default_factory=Gouts)
    avatar: AvatarOut = Field(validation_alias="avatar_vue")
    # Lot U2 : version de la bannière importée (None = bannière dessinée).
    banniere_version: str | None = None


class ProfilModifIn(Base):
    # Texte brut, échappé au rendu (comme les avis). Bornes courtes : un
    # profil se lit d'un coup d'œil, et une bio n'est pas un article.
    display_name: str | None = Field(default=None, max_length=60)
    bio: str | None = Field(default=None, max_length=280)
    banniere_genre: str | None = Field(default=None, max_length=50)
    visibilite: Literal["prive", "public"]
    # Lot T : None = inchangé (un client plus ancien ne l'envoie pas).
    theme_profil: Literal["personae", "banniere"] | None = None

    @field_validator("display_name", "bio")
    @classmethod
    def _vide_devient_nul(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        return v or None


class GenreGout(Base):
    slug: str
    label: str
    nombre: int
    moyenne: Decimal | None


class StatsGouts(Base):
    """Ce que révèlent les notes et la collection — calculé, jamais stocké."""

    genres: list[GenreGout]
    notes: list[dict]  # [{"tranche": 8, "nombre": 3}, …] — 11 tranches toujours
    decennies: list[dict]  # [{"decennie": 1980, "nombre": 4}, …]
    activite: list[dict]  # [{"mois": "2026-04", "nombre": 2}, …] — 12 mois


class BadgeOut(Base):
    code: str
    domaine: str
    famille: str
    palier: int
    nom: str
    obtenu_le: date | None = None
    # Lot W : dessin (forme), niveau visuel 0 à 7 (rang), texte du critère,
    # et chiffre affiché ou non (badges ponctuels).
    forme: str
    rang: int
    critere: str
    chiffre: bool


class FamilleBadgesOut(Base):
    domaine: str  # clé de la famille
    famille: str
    groupe: str
    etat: bool  # badge d'état : se perd si la situation change
    compte: int  # valeur actuelle du compteur de la famille
    badges: list[BadgeOut]


class BadgesOut(Base):
    familles: list[FamilleBadgesOut]
    epingles: list[BadgeOut]
    epingles_max: int


class LigneClassementOut(Base):
    rang: int
    user_id: uuid.UUID
    pseudo: str
    display_name: str | None
    score: int
    par_domaine: dict[str, int]
    moi: bool


class ClassementOut(Base):
    periode: Literal["mois", "total"]
    depuis: datetime | None
    lignes: list[LigneClassementOut]
    # Amis mutuels qui n'ont pas accepté d'y figurer : on le dit, sans les nommer.
    amis_absents: int


class ProfilOut(Base):
    """Profil. Chaque chiffre est calculé, aucun n'est stocké.

    Un profil PRIVÉ vu par quelqu'un d'autre que son titulaire ne renvoie que
    son identité (``prive=True``) : aucune statistique, aucune œuvre.
    """

    id: uuid.UUID
    pseudo: str
    display_name: str | None
    prive: bool = False
    est_moi: bool = False
    visibilite: Literal["prive", "public"] = "prive"
    banniere_genre: str | None = None
    theme_profil: Literal["personae", "banniere"] = "personae"
    avatar: AvatarOut
    banniere_version: str | None = None
    bio: str | None = None
    nb_avis: int = 0
    nb_collection: int = 0
    nb_vus: int = 0
    note_moyenne: Decimal | None = None
    # Répartition par domaine : {"Film": 19, "Livre": 15}
    repartition: dict[str, int] = Field(default_factory=dict)
    coups_de_coeur: list[WorkBrefOut] = Field(default_factory=list)
    vitrine: list[WorkBrefOut] = Field(default_factory=list)
    gouts: StatsGouts | None = None
    badges_epingles: list[BadgeOut] = Field(default_factory=list)
    nb_badges: int = 0
    nb_badges_total: int = 0
    nb_abonnements: int = 0
    nb_abonnes: int = 0
    # Renseigné seulement si quelqu'un est connecté et regarde un autre profil.
    je_le_suis: bool | None = None
    # Adresse de sa page de créateur. Toujours vide pour un profil privé.
    createur: str | None = None


class SuggestionOut(Base):
    work: WorkBrefOut
    # La raison est TOUJOURS affichée : pas de recommandation qu'on ne sait
    # pas justifier (même principe que « Dans le même esprit »).
    raison: str


class AvisIn(Base):
    # Bornes alignées sur la contrainte de la base : la validation applicative
    # donne un message clair, la contrainte SQL garantit qu'on ne passe pas
    # à côté par un autre chemin.
    rating: Decimal = Field(ge=0, le=10)
    body: str | None = Field(default=None, max_length=5000)

    @field_validator("rating")
    @classmethod
    def _pas_de_note_ultra_precise(cls, v: Decimal) -> Decimal:
        """L'échelle est au pas de 0,1 (Q-06).

        Sans ce contrôle, une note à 8,47 serait arrondie silencieusement par
        PostgreSQL — l'utilisateur verrait s'afficher autre chose que ce qu'il
        a saisi, ce qui est le genre de détail qui décrédibilise une démo.
        """
        if v != v.quantize(Decimal("0.1")):
            raise ValueError("La note s'exprime au dixième de point (par exemple 8,4).")
        return v


class AvisDetailOut(Base):
    id: uuid.UUID
    rating: Decimal
    body: str | None
    created_at: date
    work: WorkBrefOut


class CollectionIn(Base):
    statut: str = Field(pattern="^(to_consume|consumed|dropped)$")
    # Absent = inchangé. Avant le 17/12, changer de statut depuis la fiche
    # (qui n'envoie que le statut) effaçait en silence les coups de cœur.
    is_favorite: bool | None = None
    is_highlight: bool | None = None


class ActionAnnulableOut(Base):
    """Réponse d'une action que « Annuler » peut défaire.

    ``jeton_annulation`` est nul quand il n'y avait rien avant (un ajout se
    défait par un retrait) ; sinon il se rend tel quel à ``POST /annulations``.
    """

    message: str
    jeton_annulation: str | None = None


class AnnulationIn(Base):
    jeton: str = Field(min_length=1, max_length=8000)


class CollectionOut(Base):
    id: uuid.UUID
    statut: str
    is_favorite: bool
    is_highlight: bool
    consumed_at: date | None
    work: WorkBrefOut


class ActiviteOut(Base):
    """Une entrée du fil d'accueil : l'avis d'un compte suivi."""

    auteur_pseudo: str
    auteur_id: uuid.UUID
    auteur_createur: str | None = None
    rating: Decimal
    body: str | None
    created_at: date
    work: WorkBrefOut


class ThemeOut(Base):
    slug: str
    label: str
    description: str | None
    oeuvres: list[WorkBrefOut]
    # Lot Y : paires [œuvre d'origine, adaptation] entre œuvres de la sélection,
    # lues dans WORK_RELATION (l'accueil les montre côte à côte).
    paires: list[tuple[str, str]] = []


class AccueilOut(Base):
    selections: list[ThemeOut]
    activite: list[ActiviteOut]
    # Renseigné seulement pour un visiteur non connecté, pour qui le fil
    # chronologique serait vide et donnerait un écran mort.
    decouverte: list[WorkBrefOut] = []
