"""D'où vient une fiche, et ce que la licence de son résumé oblige à dire."""

from __future__ import annotations

import hashlib
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ExternalRef, ExternalSource
from app.schemas.common import ResumeOut, SourceOut

LICENCE = "https://creativecommons.org/licenses/by-sa/4.0/deed.fr"


def empreinte_resume(texte: str) -> str:
    return hashlib.sha256(texte.encode()).hexdigest()


async def de_l_oeuvre(
    session: AsyncSession, oeuvre: uuid.UUID, synopsis: str | None
) -> tuple[list[SourceOut], ResumeOut | None]:
    lignes = (
        await session.execute(
            select(ExternalSource, ExternalRef)
            .join(ExternalRef, ExternalRef.source_code == ExternalSource.code)
            .where(ExternalRef.work_id == oeuvre)
            .order_by(ExternalSource.code, ExternalRef.external_id)
        )
    ).all()
    sources, resume = {}, None
    for s, ref in lignes:
        url = None
        if s.code == "wikidata":
            url = f"https://www.wikidata.org/wiki/{ref.external_id}"
        elif s.code == "wikipedia":
            if not synopsis:
                continue  # résumé retiré : plus rien à créditer
            resume = _resume(ref, synopsis)
            url = resume.url
        sources.setdefault(
            s.code,
            SourceOut(
                code=s.code,
                label=s.label,
                attribution_text=s.attribution_text,
                url=url,
            ),
        )
    return list(sources.values()), resume


def _resume(ref: ExternalRef, synopsis: str) -> ResumeOut:
    langue, _, page = ref.external_id.partition(":")
    langue = "en" if langue == "en" else "fr"
    infos = ref.raw_payload or {}
    return ResumeOut(
        langue=langue,
        article=str(infos.get("titre", "")),
        url=f"https://{langue}.wikipedia.org/?curid={int(page)}",
        licence_url=LICENCE,
        raccourci=bool(infos.get("coupe")),
        modifie=empreinte_resume(synopsis) != ref.payload_hash,
    )
