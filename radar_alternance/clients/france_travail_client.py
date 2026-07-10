"""Client pour l'API France Travail - Offres d'emploi v2 (offres d'alternance).

Documentation officielle : https://francetravail.io/produits-partages/catalogue/offres-emploi
Necessite un compte partenaire sur francetravail.io + une application avec les
scopes "api_offresdemploiv2 o2dsoffre" pour obtenir un jeton OAuth2 (client
credentials). Les codes de nature de contrat (ex. E2 = contrat d'apprentissage,
FS = contrat de professionnalisation) et les noms exacts de parametres de
recherche doivent etre reverifies sur le swagger officiel avant une collecte
en production : ils sont fournis ici a titre de valeurs par defaut raisonnables,
pas comme un contrat fige.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Iterator

import requests

from radar_alternance.config import SETTINGS

logger = logging.getLogger(__name__)

OAUTH_SCOPE = "api_offresdemploiv2 o2dsoffre"
SEARCH_PATH = "/offres/search"
PAGE_SIZE = 50

# Codes "natureContrat" correspondant a l'alternance (a reverifier sur le
# referentiel officiel /referentiel/natures-contrats).
ALTERNANCE_CONTRACT_CODES = ["E2", "FS"]


class FranceTravailApiError(RuntimeError):
    """Erreur lors d'un appel a l'API France Travail."""


class FranceTravailClient:
    """Client HTTP avec gestion du token OAuth2 client_credentials."""

    def __init__(
        self,
        client_id: str | None = None,
        client_secret: str | None = None,
        base_url: str | None = None,
        token_url: str | None = None,
        timeout: int | None = None,
        session: requests.Session | None = None,
    ) -> None:
        self.client_id = client_id or SETTINGS.ft_client_id
        self.client_secret = client_secret or SETTINGS.ft_client_secret
        self.base_url = (base_url or SETTINGS.ft_base_url).rstrip("/")
        self.token_url = token_url or SETTINGS.ft_token_url
        self.timeout = timeout or SETTINGS.request_timeout
        self.session = session or requests.Session()

        self._access_token: str | None = None
        self._token_expires_at: float = 0.0

    def _fetch_token(self) -> str:
        if not self.client_id or not self.client_secret:
            raise FranceTravailApiError(
                "FT_CLIENT_ID / FT_CLIENT_SECRET manquants (voir .env.example)."
            )
        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": OAUTH_SCOPE,
        }
        try:
            response = self.session.post(
                self.token_url,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise FranceTravailApiError(f"Echec de l'authentification OAuth2: {exc}") from exc

        payload = response.json()
        token = payload.get("access_token")
        if not token:
            raise FranceTravailApiError(f"Reponse OAuth2 sans access_token: {payload}")
        self._access_token = token
        self._token_expires_at = time.monotonic() + float(payload.get("expires_in", 1200)) - 30
        return token

    def _get_token(self) -> str:
        if self._access_token is None or time.monotonic() >= self._token_expires_at:
            return self._fetch_token()
        return self._access_token

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._get_token()}", "Accept": "application/json"}

    def search_offers(
        self,
        rome: str | None = None,
        region_code: str | None = None,
        department_code: str | None = None,
        nature_contrat_codes: list[str] | None = None,
        max_offers: int = 150,
    ) -> list[dict[str, Any]]:
        """Recherche paginee des offres d'alternance et retourne la liste brute."""
        nature_contrat_codes = nature_contrat_codes or ALTERNANCE_CONTRACT_CODES
        params: dict[str, Any] = {
            "natureContrat": ",".join(nature_contrat_codes),
        }
        if rome:
            params["codeROME"] = rome
        if region_code:
            params["region"] = region_code
        if department_code:
            params["departement"] = department_code

        offers: list[dict[str, Any]] = []
        start = 0
        url = f"{self.base_url}{SEARCH_PATH}"

        while len(offers) < max_offers:
            end = start + PAGE_SIZE - 1
            headers = self._headers()
            headers["Range"] = f"offres={start}-{end}"
            try:
                response = self.session.get(url, params=params, headers=headers, timeout=self.timeout)
                if response.status_code == 401:
                    # Token expire cote serveur avant l'heure prevue : on force un refresh.
                    self._access_token = None
                    headers = self._headers()
                    response = self.session.get(url, params=params, headers=headers, timeout=self.timeout)
                if response.status_code not in (200, 206):
                    response.raise_for_status()
            except requests.RequestException as exc:
                raise FranceTravailApiError(f"Echec de la requete France Travail ({url}): {exc}") from exc

            payload = response.json()
            batch = payload.get("resultats", [])
            if not batch:
                break
            offers.extend(batch)
            if len(batch) < PAGE_SIZE:
                break
            start += PAGE_SIZE

        for offer in offers:
            offer["_source"] = "france_travail"
        return offers[:max_offers]

    def search_offers_bulk(
        self,
        romes: list[str],
        region_codes: list[str],
        max_offers_per_query: int = 150,
    ) -> Iterator[dict[str, Any]]:
        """Itere sur toutes les combinaisons (rome x region) et yield chaque offre."""
        for rome in romes:
            for region_code in region_codes:
                try:
                    offers = self.search_offers(
                        rome=rome, region_code=region_code, max_offers=max_offers_per_query
                    )
                except FranceTravailApiError as exc:
                    logger.error(
                        "Recherche France Travail echouee pour rome=%s region=%s: %s", rome, region_code, exc
                    )
                    continue
                for offer in offers:
                    offer["_query_rome"] = rome
                    offer["_query_region"] = region_code
                    yield offer
