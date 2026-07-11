"""Normalisation des offres brutes (2 sources) vers un schéma commun.

Chaque source a sa structure JSON propre : on ramène tout à un dictionnaire
plat correspondant aux colonnes de la table `offre`.
"""
from __future__ import annotations

from typing import Any


def _to_float(valeur: Any) -> float | None:
    try:
        return float(valeur)
    except (TypeError, ValueError):
        return None


def normalize_france_travail(o: dict) -> dict:
    lieu = o.get("lieuTravail", {}) or {}
    entreprise = o.get("entreprise", {}) or {}
    salaire = o.get("salaire", {}) or {}
    return {
        "id_offre": f"ft_{o.get('id')}",
        "source": "france_travail",
        "intitule": o.get("intitule"),
        "type_contrat": o.get("natureContrat") or o.get("typeContratLibelle"),
        "code_rome": o.get("romeCode") or o.get("_code_rome_recherche"),
        "rome_libelle": o.get("romeLibelle"),
        "siret": (entreprise.get("siret") or "")[:14] or None,
        "raison_sociale": entreprise.get("nom"),
        "code_naf": o.get("codeNAF"),
        "code_commune": lieu.get("commune"),
        "commune_libelle": lieu.get("libelle"),
        "latitude": _to_float(lieu.get("latitude")),
        "longitude": _to_float(lieu.get("longitude")),
        "salaire_min": None,   # à parser depuis salaire.libelle si besoin
        "salaire_max": None,
        "date_creation": (o.get("dateCreation") or "")[:10] or None,
    }


def normalize_api_alternance(o: dict) -> dict:
    # Structure indicative ; à ajuster au JSON réel de l'API.
    lieu = o.get("place", {}) or o.get("lieu", {}) or {}
    societe = o.get("company", {}) or o.get("entreprise", {}) or {}
    return {
        "id_offre": f"alt_{o.get('id') or o.get('job_id')}",
        "source": "api_alternance",
        "intitule": o.get("title") or o.get("intitule"),
        "type_contrat": "alternance",
        "code_rome": o.get("_code_rome_recherche"),
        "rome_libelle": None,
        "siret": (societe.get("siret") or "")[:14] or None,
        "raison_sociale": societe.get("name") or societe.get("nom"),
        "code_naf": societe.get("naf"),
        "code_commune": lieu.get("insee") or lieu.get("code_commune"),
        "commune_libelle": lieu.get("city") or lieu.get("ville"),
        "latitude": _to_float(lieu.get("latitude")),
        "longitude": _to_float(lieu.get("longitude")),
        "salaire_min": None,
        "salaire_max": None,
        "date_creation": (o.get("created_at") or "")[:10] or None,
    }


def normalize(offres: list[dict], source: str) -> list[dict]:
    fn = normalize_france_travail if source == "france_travail" else normalize_api_alternance
    return [fn(o) for o in offres]
