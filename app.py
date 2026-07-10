"""Dashboard Streamlit - Radar de l'alternance.

Lance avec : streamlit run app.py

Lit le dernier fichier disponible dans data/processed/ (donnees reelles issues
de `python -m scripts.run_collect` si present, sinon le jeu de donnees demo
genere par `python -m scripts.build_sample_data`).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from radar_alternance.analyze import salaire_par_metier, synthese, top_metiers, top_secteurs, top_territoires

PROCESSED_DIR = Path("data/processed")

st.set_page_config(page_title="Radar de l'alternance", page_icon="🧭", layout="wide")


@st.cache_data
def load_data() -> tuple[pd.DataFrame, str]:
    candidates = sorted(PROCESSED_DIR.glob("offres_*.csv"), reverse=True)
    sample = PROCESSED_DIR / "sample_offres.csv"
    if candidates:
        path = candidates[0]
        return pd.read_csv(path), path.name
    if sample.exists():
        return pd.read_csv(sample), sample.name
    return pd.DataFrame(), "aucune donnee"


df, source_file = load_data()

st.title("Radar de l'alternance")
st.caption(
    "Offres d'apprentissage et de professionnalisation - La Bonne Alternance + France Travail"
)

if df.empty:
    st.warning(
        "Aucune donnee trouvee. Lance `python -m scripts.build_sample_data` pour generer "
        "un jeu de demo, ou `python -m scripts.run_collect` (avec des cles API dans .env) "
        "pour une vraie collecte."
    )
    st.stop()

if source_file == "sample_offres.csv":
    st.info(
        "Donnees d'exemple (generees, pas scrapees) - configure LBA_API_KEY / FT_CLIENT_ID / "
        "FT_CLIENT_SECRET dans .env puis lance `python -m scripts.run_collect` pour de vraies donnees.",
        icon="ℹ️",
    )
st.caption(f"Source : `{source_file}` — {len(df)} offres")

stats = synthese(df)
col1, col2, col3, col4 = st.columns(4)
col1.metric("Offres", stats["nb_offres_total"])
col2.metric("Metiers distincts", stats["nb_metiers"])
col3.metric("Territoires", stats["nb_territoires"])
col4.metric("% avec salaire renseigne", f"{stats['pct_avec_salaire']}%")

st.divider()

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Top metiers qui recrutent")
    metiers = top_metiers(df)
    st.plotly_chart(px.bar(metiers, x="nb_offres", y="rome_libelle", orientation="h"), use_container_width=True)

with col_right:
    st.subheader("Top secteurs qui recrutent")
    secteurs = top_secteurs(df)
    st.plotly_chart(px.bar(secteurs, x="nb_offres", y="secteur", orientation="h"), use_container_width=True)

st.subheader("Repartition par territoire")
territoire_choice = st.radio("Niveau", ["region", "departement", "ville"], horizontal=True)
territoires = top_territoires(df, by=territoire_choice)
st.plotly_chart(px.bar(territoires, x=territoire_choice, y="nb_offres"), use_container_width=True)

st.subheader("Remuneration par metier")
salaires = salaire_par_metier(df)
if salaires.empty:
    st.write("Pas assez de salaires renseignes dans ce jeu de donnees.")
else:
    st.dataframe(salaires, use_container_width=True, hide_index=True)

with st.expander("Voir les offres brutes normalisees"):
    st.dataframe(df, use_container_width=True, hide_index=True)
