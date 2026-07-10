"""CLI de collecte : python -m scripts.run_collect [--rome M1805 ...] [--region 11 ...]

Necessite les credentials API dans .env (voir .env.example). Sans cles, les
clients levent une erreur explicite plutot que d'echouer silencieusement.
"""
from __future__ import annotations

import argparse
import logging

from radar_alternance.collect import run_full_collect
from radar_alternance.config import DEFAULT_REGIONS, DEFAULT_ROME_CODES


def main() -> None:
    parser = argparse.ArgumentParser(description="Collecte les offres d'alternance (LBA + France Travail).")
    parser.add_argument("--rome", action="append", dest="romes", help="Code(s) ROME a cibler (repetable).")
    parser.add_argument(
        "--region", action="append", dest="region_codes", help="Code(s) region INSEE a cibler (repetable)."
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Active les logs de niveau DEBUG.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    romes = args.romes or DEFAULT_ROME_CODES
    if args.region_codes:
        regions = [r for r in DEFAULT_REGIONS if r["code"] in args.region_codes]
    else:
        regions = DEFAULT_REGIONS

    df = run_full_collect(romes=romes, regions=regions)
    print(f"{len(df)} offres normalisees collectees.")


if __name__ == "__main__":
    main()
