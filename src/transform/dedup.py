"""Déduplication des offres.

Une même offre peut remonter via France Travail ET via l'API Alternance
(partenaires communs). On construit une clé métier pour ne garder qu'un
exemplaire. Heuristique simple et transparente (à documenter en entretien).
"""
from __future__ import annotations

import re
import unicodedata


def _slug(texte: str | None) -> str:
    if not texte:
        return ""
    texte = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "", texte.lower())


def cle_dedup(offre: dict) -> str:
    """Clé = siret + rome + intitulé normalisé (fallback commune si pas de siret)."""
    ancre = offre.get("siret") or offre.get("code_commune") or ""
    return f"{ancre}|{offre.get('code_rome') or ''}|{_slug(offre.get('intitule'))}"


def dedupliquer(offres: list[dict]) -> list[dict]:
    vus: dict[str, dict] = {}
    for offre in offres:
        cle = cle_dedup(offre)
        # On privilégie France Travail comme source de référence si doublon.
        if cle not in vus or offre["source"] == "france_travail":
            vus[cle] = offre
    return list(vus.values())
