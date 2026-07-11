"""Extraction des offres d'alternance via l'API Offres d'emploi France Travail v2.

Flux d'authentification OAuth2 (client_credentials) :
  1. POST sur FT_TOKEN_URL avec ?realm=/partenaire -> access_token
  2. GET /partenaire/offresdemploi/v2/offres/search avec Bearer <token>

Pré-requis : compte + application créés sur https://francetravail.io,
identifiants renseignés dans le fichier .env.
"""
from __future__ import annotations

import os
import time
from typing import Iterator

import requests
import yaml
from dotenv import load_dotenv

load_dotenv()

TOKEN_URL = os.getenv("FT_TOKEN_URL", "https://entreprise.francetravail.fr/connexion/oauth2/access_token")
BASE_URL = os.getenv("FT_BASE_URL", "https://api.francetravail.io").rstrip("/")
SCOPE = os.getenv("FT_SCOPE", "api_offresdemploiv2 o2dsoffre")
CLIENT_ID = os.getenv("FT_CLIENT_ID")
CLIENT_SECRET = os.getenv("FT_CLIENT_SECRET")

SEARCH_ENDPOINT = f"{BASE_URL}/partenaire/offresdemploi/v2/offres/search"


def get_token() -> str:
    """Récupère un jeton d'accès OAuth2 (valable ~25 min)."""
    if not (CLIENT_ID and CLIENT_SECRET):
        raise RuntimeError("FT_CLIENT_ID / FT_CLIENT_SECRET absents du .env")
    resp = requests.post(
        TOKEN_URL,
        params={"realm": "/partenaire"},
        data={
            "grant_type": "client_credentials",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "scope": SCOPE,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def _load_config() -> dict:
    with open("config/settings.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def search_offres(token: str, params: dict) -> Iterator[dict]:
    """Itère sur toutes les offres correspondant aux critères (pagination via 'range').

    L'API renvoie au maximum 150 résultats par appel. La pagination se fait avec
    le paramètre range='deb-fin' ; l'en-tête Content-Range indique le total.
    """
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    page_size = 150
    start = 0

    while True:
        page_params = {**params, "range": f"{start}-{start + page_size - 1}"}
        resp = requests.get(SEARCH_ENDPOINT, headers=headers, params=page_params, timeout=30)

        # 204 = aucun résultat pour cette plage
        if resp.status_code == 204:
            break
        resp.raise_for_status()

        data = resp.json()
        offres = data.get("resultats", [])
        for offre in offres:
            yield offre

        # Content-Range: "offres deb-fin/total"
        content_range = resp.headers.get("Content-Range", "")
        total = _parse_total(content_range)
        start += page_size
        if total is None or start >= total:
            break

        time.sleep(0.5)  # rate-limiting courtois


def _parse_total(content_range: str) -> int | None:
    try:
        return int(content_range.split("/")[-1])
    except (ValueError, IndexError):
        return None


def collecter() -> list[dict]:
    """Collecte les offres d'alternance pour tous les ROME/natures de contrat ciblés."""
    cfg = _load_config()
    token = get_token()
    ft_cfg = cfg["france_travail"]

    resultats: list[dict] = []
    for code_rome in cfg["codes_rome"]:
        for nature in ft_cfg["natures_contrat"]:
            params = {
                "codeROME": code_rome,
                "natureContrat": nature,
            }
            if cfg.get("departements"):
                params["departement"] = ",".join(cfg["departements"])

            for offre in search_offres(token, params):
                offre["_code_rome_recherche"] = code_rome
                offre["_nature_contrat"] = nature
                resultats.append(offre)

    print(f"[france_travail] {len(resultats)} offres collectées")
    return resultats


if __name__ == "__main__":
    from src.load.db import charger_offres

    offres = collecter()
    charger_offres(offres, source="france_travail")
