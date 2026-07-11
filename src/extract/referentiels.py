"""Récupération des référentiels France Travail (ROME, natures de contrat, communes).

Bonne pratique : ne jamais coder en dur les codes de nomenclature. On les lit
depuis l'API pour que le pipeline résiste aux évolutions de nomenclature.
"""
from __future__ import annotations

import requests

from src.extract.france_travail import BASE_URL, get_token

REFERENTIEL_BASE = f"{BASE_URL}/partenaire/offresdemploi/v2/referentiel"


def _get(token: str, chemin: str) -> list[dict]:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    resp = requests.get(f"{REFERENTIEL_BASE}/{chemin}", headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()


def get_metiers(token: str) -> list[dict]:
    """Référentiel ROME (code + libellé)."""
    return _get(token, "metiers")


def get_natures_contrat(token: str) -> list[dict]:
    """Référentiel des natures de contrat (pour identifier les codes alternance)."""
    return _get(token, "naturesContrats")


if __name__ == "__main__":
    tok = get_token()
    print("--- Natures de contrat (repérer l'alternance) ---")
    for n in get_natures_contrat(tok):
        print(n)
