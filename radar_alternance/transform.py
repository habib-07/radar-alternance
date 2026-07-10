"""Normalisation des offres brutes (LBA + France Travail) vers un schema commun.

Schema commun (une ligne = une offre) :
    source, offer_id, titre, rome_code, rome_libelle, secteur, entreprise,
    type_contrat, region, departement, ville, salaire_min, salaire_max,
    salaire_texte, date_publication, url

Les champs bruts de La Bonne Alternance ne sont pas garantis stables (l'API
evolue) : les extractions sont donc defensives (`.get()` en cascade) et
loggent un avertissement plutot que de lever une exception quand un champ
attendu est absent.
"""
from __future__ import annotations

import logging
import re
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)

COMMON_COLUMNS = [
    "source",
    "offer_id",
    "titre",
    "rome_code",
    "rome_libelle",
    "secteur",
    "entreprise",
    "type_contrat",
    "region",
    "departement",
    "ville",
    "salaire_min",
    "salaire_max",
    "salaire_texte",
    "date_publication",
    "url",
]

_SALARY_NUMBER_RE = re.compile(r"(\d[\d\s]*(?:[.,]\d+)?)")


def _parse_salary_text(text: str | None) -> tuple[float | None, float | None]:
    """Extrait un min/max numerique (en euros) depuis un texte libre de salaire."""
    if not text:
        return None, None
    numbers = []
    for match in _SALARY_NUMBER_RE.findall(text):
        cleaned = match.replace(" ", "").replace(",", ".")
        try:
            numbers.append(float(cleaned))
        except ValueError:
            continue
    if not numbers:
        return None, None
    if len(numbers) == 1:
        return numbers[0], numbers[0]
    return min(numbers), max(numbers)


def normalize_lba_job(job: dict[str, Any]) -> dict[str, Any]:
    """Normalise une offre brute La Bonne Alternance vers le schema commun."""
    place = job.get("place") or {}
    company = job.get("company") or {}
    contract = job.get("contract") or {}

    salaire_texte = job.get("salary") or contract.get("salary")
    salaire_min, salaire_max = _parse_salary_text(salaire_texte)

    return {
        "source": "la_bonne_alternance",
        "offer_id": job.get("id") or job.get("_id"),
        "titre": job.get("title") or job.get("label"),
        "rome_code": job.get("_query_rome") or (job.get("romes") or [None])[0],
        "rome_libelle": job.get("romeLabel") or job.get("title"),
        "secteur": job.get("nafLabel") or company.get("naf_label"),
        "entreprise": company.get("name"),
        "type_contrat": job.get("contractType") or "apprentissage_ou_professionnalisation",
        "region": place.get("region"),
        "departement": place.get("department") or place.get("departmentCode"),
        "ville": place.get("city"),
        "salaire_min": salaire_min,
        "salaire_max": salaire_max,
        "salaire_texte": salaire_texte,
        "date_publication": job.get("createdAt") or job.get("date"),
        "url": job.get("url"),
    }


_FT_NATURE_LABELS = {
    "E2": "apprentissage",
    "FS": "professionnalisation",
}


def normalize_france_travail_offer(offer: dict[str, Any]) -> dict[str, Any]:
    """Normalise une offre brute France Travail vers le schema commun."""
    lieu = offer.get("lieuTravail") or {}
    entreprise = offer.get("entreprise") or {}
    salaire = offer.get("salaire") or {}

    salaire_texte = salaire.get("libelle")
    salaire_min, salaire_max = _parse_salary_text(salaire_texte)

    code_postal = lieu.get("codePostal") or ""
    departement = code_postal[:2] if len(code_postal) >= 2 else None

    nature_contrat = offer.get("natureContrat")
    type_contrat = _FT_NATURE_LABELS.get(nature_contrat, nature_contrat or "inconnu")

    return {
        "source": "france_travail",
        "offer_id": offer.get("id"),
        "titre": offer.get("intitule"),
        "rome_code": offer.get("romeCode") or offer.get("_query_rome"),
        "rome_libelle": offer.get("romeLibelle") or offer.get("appellationlibelle"),
        "secteur": offer.get("secteurActiviteLibelle"),
        "entreprise": entreprise.get("nom"),
        "type_contrat": type_contrat,
        "region": offer.get("_query_region"),
        "departement": departement,
        "ville": lieu.get("libelle"),
        "salaire_min": salaire_min,
        "salaire_max": salaire_max,
        "salaire_texte": salaire_texte,
        "date_publication": offer.get("dateCreation"),
        "url": offer.get("origineOffre", {}).get("urlOrigine") if isinstance(offer.get("origineOffre"), dict) else None,
    }


def normalize_records(raw_records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Route chaque enregistrement brut vers le normaliseur adapte a sa source."""
    normalized = []
    for record in raw_records:
        source = record.get("_source") or record.get("source")
        if source == "la_bonne_alternance":
            normalized.append(normalize_lba_job(record))
        elif source == "france_travail":
            normalized.append(normalize_france_travail_offer(record))
        else:
            logger.warning("Source inconnue pour l'enregistrement, ignore: %s", source)
    return normalized


def build_dataframe(raw_records: list[dict[str, Any]]) -> pd.DataFrame:
    """Construit un DataFrame nettoye et deduplique a partir d'enregistrements bruts."""
    normalized = normalize_records(raw_records)
    df = pd.DataFrame(normalized, columns=COMMON_COLUMNS)
    if df.empty:
        return df
    df = df.dropna(subset=["titre"]).drop_duplicates(subset=["source", "offer_id"])
    df["date_publication"] = pd.to_datetime(df["date_publication"], errors="coerce", utc=True)
    return df.reset_index(drop=True)
