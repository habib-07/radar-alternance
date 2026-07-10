# radar-alternance

Radar de l'alternance — agregation et analyse des offres d'apprentissage et de
professionnalisation en France (metiers, secteurs, territoires, remuneration).

## Description
Projet 4 du portfolio : demonstration de scraping/agregation "pur" via deux
API publiques francaises, sans dashboard lourd ni infrastructure de deploiement.

- Collecte : API [La Bonne Alternance](https://api.apprentissage.beta.gouv.fr)
  + API [France Travail](https://francetravail.io) (offres d'apprentissage et
  de professionnalisation)
- Normalisation des deux sources vers un schema commun (metier/ROME, secteur,
  region/departement/ville, type de contrat, remuneration min/max)
- Analyse : top metiers et secteurs qui recrutent, repartition territoriale,
  niveaux de remuneration par metier

**Statut des donnees** : ce repo est livre avec un jeu de donnees d'exemple
(`data/processed/sample_offres.csv`, genere aleatoirement, PAS du scraping
reel) pour que le notebook et le dashboard soient utilisables immediatement.
Pour obtenir de vraies donnees : cree un compte sur
[api.apprentissage.beta.gouv.fr](https://api.apprentissage.beta.gouv.fr) et
sur [francetravail.io](https://francetravail.io) (application avec les scopes
`api_offresdemploiv2 o2dsoffre`), renseigne `.env` (voir `.env.example`), puis
lance `python -m scripts.run_collect`.

## Fonctionnalites
- Clients API dedies avec gestion d'erreurs et pagination
  (`radar_alternance/clients/`)
- Normalisation/deduplication en un schema commun (`radar_alternance/transform.py`)
- Agregations pandas : top metiers, top secteurs, repartition territoriale,
  statistiques de remuneration (`radar_alternance/analyze.py`)
- Notebook d'exploration (`notebooks/analyse_radar_alternance.ipynb`)
- Mini dashboard Streamlit (`app.py`)
- Tests unitaires avec appels HTTP mockes (`tests/`, aucun reseau requis)
- Workflow GitHub Actions pour une collecte automatisee hebdomadaire
  (`.github/workflows/collect.yml`, active une fois les secrets configures)

## Installation

```bash
pip install -r requirements.txt
cp .env.example .env  # puis renseigner les cles API si disponibles
```

## Utilisation

```bash
# Generer le jeu de donnees d'exemple (aucune cle requise)
python -m scripts.build_sample_data

# Lancer les tests
pytest -q

# Lancer une vraie collecte (necessite les cles dans .env)
python -m scripts.run_collect

# Lancer le dashboard
streamlit run app.py
```

## Stack
Python — requests — pandas — Streamlit — Plotly — pytest — GitHub Actions

## Auteur
Habib Laskin KPENGOU — Data Analyst DRIEAT Ile-de-France
https://github.com/habib-07
