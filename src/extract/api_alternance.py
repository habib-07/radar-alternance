"""Extraction des opportunités d'emploi via l'API Alternance (La Bonne Alternance).

Doc : https://api.apprentissage.beta.gouv.fr/fr/explorer/recherche-offre
Le jeton est à récupérer sur l'espace développeur puis placé dans .env (ALT_API_TOKEN).

La route de recherche accepte notamment : codes ROME, codes RNCP, géolocalisation
(latitude/longitude), rayon, niveau de diplôme. Elle renvoie deux familles
d'opportunités : offres réellement déposées et entreprises "à fort potentiel".
Ici on ne garde que les offres réelles (pas les entreprises prédictives).
"""
from __future__ import annotations

import os

import requests
import yaml
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("ALT_BASE_URL", "https://api.apprentissage.beta.gouv.fr").rstrip("/")
TOKEN = os.getenv("ALT_API_TOKEN")

# NB : vérifier le chemin exact de la route dans la doc de l'espace développeur.
SEARCH_ENDPOINT = f"{BASE_URL}/api/job/v1/search"

# Coordonnées indicatives des chefs-lieux, pour la recherche géolocalisée.
# À remplacer par une vraie table commune -> lat/lon (ex : base officielle INSEE).
COORDS_DEPT = {
    "75": (48.8566, 2.3522),
    "92": (48.8924, 2.2154),
    "93": (48.9099, 2.4536),
    "94": (48.7904, 2.4556),
}


def _load_config() -> dict:
    with open("config/settings.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def search_offres(code_rome: str, lat: float, lon: float, rayon: int) -> list[dict]:
    if not TOKEN:
        raise RuntimeError("ALT_API_TOKEN absent du .env")
    headers = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/json"}
    params = {
        "romes": code_rome,
        "latitude": lat,
        "longitude": lon,
        "radius": rayon,
    }
    resp = requests.get(SEARCH_ENDPOINT, headers=headers, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    # Selon la version, les offres réelles sont dans une clé du type "jobs"/"offres".
    # On isole les opportunités disposant d'une vraie offre (pas les "recruteurs" prédictifs).
    return data.get("jobs", data.get("offres", []))


def collecter() -> list[dict]:
    cfg = _load_config()
    rayon = cfg.get("rayon_km", 30)
    resultats: list[dict] = []

    for code_rome in cfg["codes_rome"]:
        for dept in cfg.get("departements") or COORDS_DEPT.keys():
            if dept not in COORDS_DEPT:
                continue
            lat, lon = COORDS_DEPT[dept]
            for offre in search_offres(code_rome, lat, lon, rayon):
                offre["_code_rome_recherche"] = code_rome
                offre["_departement_recherche"] = dept
                resultats.append(offre)

    print(f"[api_alternance] {len(resultats)} offres collectées")
    return resultats


if __name__ == "__main__":
    from src.load.db import charger_offres

    offres = collecter()
    charger_offres(offres, source="api_alternance")
