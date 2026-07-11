# Radar de l'alternance

Pipeline d'observation qui collecte quotidiennement les offres d'**alternance**
(apprentissage et professionnalisation), les structure en base PostgreSQL et
en restitue une lecture **territoriale et sectorielle** via un dashboard R Shiny.

> Projet réalisé dans une logique d'observation emploi-formation : *où, dans
> quels métiers et quels secteurs recrute-t-on en alternance, et comment cela
> évolue-t-il dans le temps ?*

## Pourquoi ce projet

L'alternance est au cœur des dispositifs de développement des compétences des
TPE-PME. Suivre l'offre d'alternance dans le temps permet de repérer les
métiers en tension, les territoires sous-dotés et les dynamiques sectorielles —
autant d'informations utiles à un service d'observation et d'évaluation.

La valeur analytique vient de l'**historisation** : en enregistrant chaque
collecte, on mesure des *flux* (offres qui apparaissent / disparaissent) et pas
seulement un stock figé.

## Sources de données

| Source | Accès | Contenu |
|--------|-------|---------|
| API Offres d'emploi France Travail v2 | Gratuit, OAuth2 (compte francetravail.io) | Offres d'alternance filtrées par ROME / nature de contrat / territoire |
| API Alternance (La Bonne Alternance) | Gratuit, jeton (espace développeur) | Opportunités d'emploi en alternance collectées par le service et ses partenaires |

Choix assumé : **priorité aux API officielles** plutôt qu'au scraping du site.
Scraper une source qui expose une API propre est un mauvais réflexe (fragilité,
charge inutile, zone grise juridique).

## Architecture

```
Extraction (Python)      Transformation (Python)     Chargement (Python)      Restitution (R)
  France Travail  ─┐      normalisation ──► dédup ──►   PostgreSQL      ──►     Shiny
  API Alternance  ─┘                                   (+ suivi collectes)      (carte, KPI)
```

## Schéma de base

Voir `sql/schema.sql`. Table clé : `collecte` (horodate chaque exécution) et
`offre_collecte` (présence d'une offre à une collecte donnée) — c'est ce qui
permet de calculer les entrées / sorties d'offres.

## Installation

```bash
# 1. Dépendances Python
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Base PostgreSQL
createdb radar_alternance
psql -d radar_alternance -f sql/schema.sql
psql -d radar_alternance -f sql/views.sql

# 3. Secrets
cp .env.example .env   # puis renseigner les identifiants API et DB
```

## Utilisation

```bash
# Vérifier les codes de nature de contrat (repérer l'alternance)
python -m src.extract.referentiels

# Lancer une collecte complète
python -m src.run_collecte

# Dashboard (R)
R -e "shiny::runApp('dashboards', port = 8080)"
```

La collecte est aussi automatisée quotidiennement via GitHub Actions
(`.github/workflows/collecte.yml`) ; les identifiants sont stockés en
*GitHub Secrets*, jamais dans le code.

## RGPD & éthique

- Aucune donnée à caractère personnel n'est collectée : uniquement des offres
  et des données d'entreprise (SIRET, NAF).
- Respect des conditions de réutilisation des API et rate-limiting courtois.

## Limites & pistes

- La géolocalisation communale mériterait une vraie table INSEE
  (commune → lat/lon) plutôt que les chefs-lieux départementaux.
- Enrichissement possible via le catalogue Mon Compte Formation (offre de
  formation) pour croiser demande d'alternance et offre de formation.
- Rapprochement des secteurs (NAF) avec les branches d'Opco EP.

## Stack

Python (requests, psycopg2, pandas) · PostgreSQL · R Shiny (leaflet, ggplot2,
DT) · GitHub Actions.
