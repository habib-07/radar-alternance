"""Orchestration de la collecte : appelle les deux clients API, sauvegarde le
brut horodate dans data/raw/, puis normalise et sauvegarde le resultat propre
dans data/processed/.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from radar_alternance.clients.france_travail_client import FranceTravailApiError, FranceTravailClient
from radar_alternance.clients.lba_client import LbaApiError, LbaClient
from radar_alternance.config import DEFAULT_REGIONS, DEFAULT_ROME_CODES
from radar_alternance.transform import build_dataframe

logger = logging.getLogger(__name__)

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")


def collect_lba(romes: list[str] | None = None, regions: list[dict] | None = None) -> list[dict[str, Any]]:
    """Collecte les offres La Bonne Alternance pour les romes/regions donnes."""
    romes = romes or DEFAULT_ROME_CODES
    regions = regions or DEFAULT_REGIONS
    locations = [{"latitude": r["latitude"], "longitude": r["longitude"]} for r in regions]

    client = LbaClient()
    records: list[dict[str, Any]] = []
    try:
        records = list(client.search_jobs_bulk(romes=romes, locations=locations))
    except LbaApiError as exc:
        logger.error("Collecte La Bonne Alternance interrompue: %s", exc)
    logger.info("La Bonne Alternance: %d offres collectees", len(records))
    return records


def collect_france_travail(romes: list[str] | None = None, regions: list[dict] | None = None) -> list[dict[str, Any]]:
    """Collecte les offres France Travail (alternance) pour les romes/regions donnes."""
    romes = romes or DEFAULT_ROME_CODES
    regions = regions or DEFAULT_REGIONS
    region_codes = [r["code"] for r in regions]

    client = FranceTravailClient()
    records: list[dict[str, Any]] = []
    try:
        records = list(client.search_offers_bulk(romes=romes, region_codes=region_codes))
    except FranceTravailApiError as exc:
        logger.error("Collecte France Travail interrompue: %s", exc)
    logger.info("France Travail: %d offres collectees", len(records))
    return records


def save_raw(records: list[dict[str, Any]], label: str, timestamp: str | None = None) -> Path:
    """Sauvegarde une liste d'enregistrements bruts en JSON horodate."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = timestamp or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = RAW_DIR / f"{timestamp}_{label}.json"
    path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def run_full_collect(
    romes: list[str] | None = None,
    regions: list[dict] | None = None,
) -> pd.DataFrame:
    """Lance la collecte complete (les deux sources), sauvegarde le brut et le
    propre, et retourne le DataFrame normalise."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    lba_records = collect_lba(romes=romes, regions=regions)
    save_raw(lba_records, "lba", timestamp)

    ft_records = collect_france_travail(romes=romes, regions=regions)
    save_raw(ft_records, "france_travail", timestamp)

    df = build_dataframe(lba_records + ft_records)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_path = PROCESSED_DIR / f"offres_{timestamp[:8]}.csv"
    df.to_csv(out_path, index=False)
    logger.info("Collecte terminee: %d offres normalisees -> %s", len(df), out_path)
    return df
