"""Garde HTTP commune à l'API publique et à l'API d'administration."""

import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError


async def erreur_base(request: Request, erreur: DBAPIError) -> JSONResponse:
    """Journalise une erreur de base SANS son message.

    `hide_parameters` ne suffit pas : asyncpg recopie la valeur fautive dans
    son propre message (« invalid input for query argument $1: '…' ») et
    PostgreSQL fait de même sur une violation d'unicité (« Key (email)=(…) »).
    Seuls le type et le code SQLSTATE sortent dans les logs — de quoi
    diagnostiquer, rien de personnel. Prouvé par tests/test_securite.py.
    """
    origine = erreur.orig
    logging.getLogger("personae.db").error(
        "Erreur base %s sqlstate=%s sur %s %s",
        type(origine).__name__,
        getattr(origine, "sqlstate", None),
        request.method,
        request.url.path,
    )
    if getattr(origine, "sqlstate", None) == "40P01":
        # Deux enregistrements se sont croisés : PostgreSQL en a annulé un en entier.
        return JSONResponse(
            status_code=409,
            content={"detail": "Conflit d’enregistrement. Réessayez."},
        )
    await request.app.state.exploitation.noter(request, type(origine).__name__)
    return JSONResponse(status_code=500, content={"detail": "Une erreur est survenue."})
