"""Client pour l'API La Bonne Alternance (api.apprentissage.beta.gouv.fr).

Documentation officielle : https://api.apprentissage.beta.gouv.fr/fr/documentation-technique
Un compte + une cle d'API (Bearer token) sont necessaires pour la plupart des
routes recentes de la plateforme "La bonne alternance". Le nom exact des routes
et des parametres de recherche evolue au fil des versions de l'API : verifie le
swagger officiel avant une collecte en production et ajuste `JOBS_SEARCH_PATH`
/ les parametres de `search_jobs` si necessaire.

Ce client reste volontairement mince : il gere l'authentification, la pagination
et les erreurs HTTP, et laisse `transform.py` normaliser les donnees brutes.
"""
from __future__ import annotations

import logging
from typing import Any, Iterator

import requests

from radar_alternance.config import SETTINGS

logger = logging.getLogger(__name__)

JOBS_SEARCH_PATH = "/v3/jobs/search"


class LbaApiError(RuntimeError):
    """Erreur lors d'un appel a l'API La Bonne Alternance."""


class LbaClient:
    """Client HTTP simple pour rechercher des offres sur La Bonne Alternance."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: int | None = None,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = (base_url or SETTINGS.lba_base_url).rstrip("/")
        self.api_key = api_key or SETTINGS.lba_api_key
        self.timeout = timeout or SETTINGS.request_timeout
        self.session = session or requests.Session()

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def search_jobs(
        self,
        rome: str,
        latitude: float,
        longitude: float,
        radius_km: int = 60,
        target_diploma_level: str | None = None,
    ) -> list[dict[str, Any]]:
        """Recherche des offres d'apprentissage/professionnalisation pour un code ROME
        autour d'un point geographique.

        Retourne la liste brute (dict) des offres telles que renvoyees par l'API,
        sans transformation.
        """
        params: dict[str, Any] = {
            "romes": rome,
            "latitude": latitude,
            "longitude": longitude,
            "radius": radius_km,
        }
        if target_diploma_level:
            params["target_diploma_level"] = target_diploma_level

        url = f"{self.base_url}{JOBS_SEARCH_PATH}"
        try:
            response = self.session.get(url, params=params, headers=self._headers(), timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise LbaApiError(f"Echec de la requete La Bonne Alternance ({url}): {exc}") from exc

        payload = response.json()
        # La forme de la reponse (liste directe vs objet avec cle "jobs"/"matchas")
        # peut varier selon la version de l'API : on gere les deux cas connus.
        if isinstance(payload, list):
            return payload
        for key in ("jobs", "matchas", "results", "data"):
            if isinstance(payload.get(key), list):
                return payload[key]
        logger.warning("Reponse LBA inattendue, cle de liste non trouvee: %s", list(payload.keys()))
        return []

    def search_jobs_bulk(
        self,
        romes: list[str],
        locations: list[dict[str, float]],
        radius_km: int = 60,
    ) -> Iterator[dict[str, Any]]:
        """Itere sur toutes les combinaisons (rome x localisation) et yield chaque offre."""
        for rome in romes:
            for loc in locations:
                try:
                    jobs = self.search_jobs(
                        rome=rome,
                        latitude=loc["latitude"],
                        longitude=loc["longitude"],
                        radius_km=radius_km,
                    )
                except LbaApiError as exc:
                    logger.error("Recherche LBA echouee pour rome=%s loc=%s: %s", rome, loc, exc)
                    continue
                for job in jobs:
                    job["_source"] = "la_bonne_alternance"
                    job["_query_rome"] = rome
                    yield job
