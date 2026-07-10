"""Configuration centrale du projet : credentials API, constantes de collecte."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Parametres de collecte lus depuis l'environnement (.env)."""

    lba_api_key: str | None = field(default_factory=lambda: os.getenv("LBA_API_KEY"))
    lba_base_url: str = field(
        default_factory=lambda: os.getenv("LBA_BASE_URL", "https://api.apprentissage.beta.gouv.fr")
    )

    ft_client_id: str | None = field(default_factory=lambda: os.getenv("FT_CLIENT_ID"))
    ft_client_secret: str | None = field(default_factory=lambda: os.getenv("FT_CLIENT_SECRET"))
    ft_token_url: str = field(
        default_factory=lambda: os.getenv(
            "FT_TOKEN_URL",
            "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=%2Fpartenaire",
        )
    )
    ft_base_url: str = field(
        default_factory=lambda: os.getenv("FT_BASE_URL", "https://api.francetravail.io/partenaire/offresdemploi/v2")
    )

    request_timeout: int = field(default_factory=lambda: int(os.getenv("REQUEST_TIMEOUT", "15")))
    max_pages_per_query: int = field(default_factory=lambda: int(os.getenv("MAX_PAGES_PER_QUERY", "10")))


# Codes ROME cibles par defaut (echantillon de metiers courants en alternance).
# A ajuster librement selon le perimetre d'analyse souhaite.
DEFAULT_ROME_CODES: list[str] = [
    "M1805",  # Etudes et developpement informatique
    "M1607",  # Secretariat
    "D1214",  # Vente en habillement et accessoires
    "K1103",  # Aide a domicile
    "M1602",  # Operations administratives
    "I1401",  # Maintenance mecanique industrielle
    "D1101",  # Boulangerie - viennoiserie
    "F1613",  # Travaux de finition du batiment
    "M1101",  # Achats
    "K2111",  # Formation professionnelle
]

# Regions cibles par defaut (code INSEE region, nom, coordonnees approximatives
# du centroide utilisees pour interroger l'API La Bonne Alternance qui filtre
# par point geographique + rayon plutot que par code region).
DEFAULT_REGIONS: list[dict[str, object]] = [
    {"code": "11", "nom": "Ile-de-France", "latitude": 48.8499, "longitude": 2.6370},
    {"code": "84", "nom": "Auvergne-Rhone-Alpes", "latitude": 45.6983, "longitude": 4.8993},
    {"code": "75", "nom": "Nouvelle-Aquitaine", "latitude": 44.8378, "longitude": 0.5792},
    {"code": "76", "nom": "Occitanie", "latitude": 43.8927, "longitude": 2.1972},
    {"code": "32", "nom": "Hauts-de-France", "latitude": 49.8940, "longitude": 2.2957},
]

SETTINGS = Settings()
