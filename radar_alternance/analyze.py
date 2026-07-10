"""Agregations pandas : metiers, secteurs, territoires et remuneration."""
from __future__ import annotations

import pandas as pd


def top_metiers(df: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """Nombre d'offres par metier (rome_libelle), trie decroissant."""
    return (
        df.groupby("rome_libelle", dropna=True)
        .size()
        .sort_values(ascending=False)
        .head(n)
        .rename("nb_offres")
        .reset_index()
    )


def top_secteurs(df: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """Nombre d'offres par secteur d'activite, trie decroissant."""
    return (
        df.groupby("secteur", dropna=True)
        .size()
        .sort_values(ascending=False)
        .head(n)
        .rename("nb_offres")
        .reset_index()
    )


def top_territoires(df: pd.DataFrame, n: int = 15, by: str = "region") -> pd.DataFrame:
    """Nombre d'offres par territoire (region ou departement), trie decroissant."""
    if by not in ("region", "departement", "ville"):
        raise ValueError("by doit etre 'region', 'departement' ou 'ville'")
    return (
        df.groupby(by, dropna=True)
        .size()
        .sort_values(ascending=False)
        .head(n)
        .rename("nb_offres")
        .reset_index()
    )


def salaire_par_metier(df: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """Statistiques de remuneration (min/mediane/max) par metier, pour les
    offres ou un salaire a pu etre extrait."""
    subset = df.dropna(subset=["salaire_min", "salaire_max"])
    if subset.empty:
        return pd.DataFrame(columns=["rome_libelle", "nb_offres", "salaire_min", "salaire_median", "salaire_max"])

    grouped = (
        subset.groupby("rome_libelle")
        .agg(
            nb_offres=("offer_id", "count"),
            salaire_min=("salaire_min", "min"),
            salaire_median=("salaire_max", "median"),
            salaire_max=("salaire_max", "max"),
        )
        .sort_values("nb_offres", ascending=False)
        .head(n)
        .reset_index()
    )
    return grouped


def synthese(df: pd.DataFrame) -> dict[str, object]:
    """Chiffres cles pour le README / dashboard."""
    return {
        "nb_offres_total": int(len(df)),
        "nb_sources": df["source"].nunique() if not df.empty else 0,
        "nb_metiers": df["rome_libelle"].nunique() if not df.empty else 0,
        "nb_territoires": df["region"].nunique() if not df.empty else 0,
        "pct_avec_salaire": (
            round(100 * df["salaire_min"].notna().mean(), 1) if not df.empty else 0.0
        ),
    }
