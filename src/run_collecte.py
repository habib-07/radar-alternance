"""Point d'entrée : lance la collecte des deux sources.

Usage : python -m src.run_collecte
"""
from src.extract import api_alternance, france_travail
from src.load.db import charger_offres


def main() -> None:
    # France Travail
    try:
        charger_offres(france_travail.collecter(), source="france_travail")
    except Exception as exc:  # noqa: BLE001
        print(f"[!] France Travail : {exc}")

    # API Alternance
    try:
        charger_offres(api_alternance.collecter(), source="api_alternance")
    except Exception as exc:  # noqa: BLE001
        print(f"[!] API Alternance : {exc}")


if __name__ == "__main__":
    main()
