"""Genere un jeu de donnees d'exemple (data/processed/sample_offres.csv).

Ces donnees sont SYNTHETIQUES (generees aleatoirement avec une graine fixe),
pas issues d'un scraping reel. Elles servent uniquement a demontrer le
notebook et le dashboard immediatement, sans necessiter de cles API. Une fois
LBA_API_KEY / FT_CLIENT_ID / FT_CLIENT_SECRET configures dans .env, lance
`python -m scripts.run_collect` pour obtenir de vraies donnees.
"""
from __future__ import annotations

import random
from datetime import timedelta
from pathlib import Path

import pandas as pd

OUTPUT_PATH = Path("data/processed/sample_offres.csv")

METIERS = [
    ("M1805", "Etudes et developpement informatique", "Numerique / IT", 22000, 32000),
    ("M1607", "Secretariat", "Services administratifs", 17500, 20500),
    ("D1214", "Vente en habillement et accessoires", "Commerce / Distribution", 17500, 21000),
    ("K1103", "Aide a domicile", "Sante / Action sociale", 17500, 19500),
    ("M1602", "Operations administratives", "Services administratifs", 18000, 22000),
    ("I1401", "Maintenance mecanique industrielle", "Industrie", 19000, 25000),
    ("D1101", "Boulangerie - viennoiserie", "Agroalimentaire", 17500, 20000),
    ("F1613", "Travaux de finition du batiment", "BTP / Construction", 18000, 22500),
    ("M1101", "Achats", "Services administratifs", 21000, 29000),
    ("K2111", "Formation professionnelle", "Education / Formation", 19000, 24000),
]

REGIONS = [
    ("Ile-de-France", ["Paris", "Nanterre", "Créteil", "Versailles"]),
    ("Auvergne-Rhone-Alpes", ["Lyon", "Grenoble", "Clermont-Ferrand", "Annecy"]),
    ("Nouvelle-Aquitaine", ["Bordeaux", "Poitiers", "Limoges", "Pau"]),
    ("Occitanie", ["Toulouse", "Montpellier", "Nimes", "Perpignan"]),
    ("Hauts-de-France", ["Lille", "Amiens", "Roubaix", "Douai"]),
]

CONTRATS = ["apprentissage", "professionnalisation"]
SOURCES = ["la_bonne_alternance", "france_travail"]


def build_sample(n: int = 450, seed: int = 42) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        rome_code, rome_libelle, secteur, sal_min_base, sal_max_base = rng.choice(METIERS)
        region, villes = rng.choice(REGIONS)
        ville = rng.choice(villes)
        jitter = rng.uniform(0.9, 1.15)
        salaire_min = round(sal_min_base * jitter, -1)
        salaire_max = round(sal_max_base * jitter, -1)
        rows.append(
            {
                "source": rng.choice(SOURCES),
                "offer_id": f"demo-{i:04d}",
                "titre": f"Alternant(e) {rome_libelle.lower()}",
                "rome_code": rome_code,
                "rome_libelle": rome_libelle,
                "secteur": secteur,
                "entreprise": f"Entreprise demo {rng.randint(1, 200)}",
                "type_contrat": rng.choice(CONTRATS),
                "region": region,
                "departement": None,
                "ville": ville,
                "salaire_min": salaire_min,
                "salaire_max": salaire_max,
                "salaire_texte": f"Annuel de {salaire_min:.0f} a {salaire_max:.0f} Euros",
                "date_publication": pd.Timestamp("2026-06-01", tz="UTC")
                + timedelta(days=rng.randint(0, 39)),
                "url": None,
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    df = build_sample()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"{len(df)} offres d'exemple generees -> {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
