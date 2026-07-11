-- Schéma du Radar de l'alternance
-- À exécuter une fois : psql -d radar_alternance -f sql/schema.sql

CREATE TABLE IF NOT EXISTS collecte (
    id             SERIAL PRIMARY KEY,
    date_collecte  TIMESTAMP NOT NULL DEFAULT now(),
    source         TEXT NOT NULL,          -- 'france_travail' | 'api_alternance'
    nb_offres      INTEGER
);

CREATE TABLE IF NOT EXISTS entreprise (
    siret             CHAR(14) PRIMARY KEY,
    raison_sociale    TEXT,
    code_naf          VARCHAR(6),           -- lien nomenclature APE/NAF
    tranche_effectif  TEXT
);

CREATE TABLE IF NOT EXISTS rome (
    code_rome      CHAR(5) PRIMARY KEY,     -- ex 'D1202'
    libelle        TEXT,
    grand_domaine  TEXT
);

CREATE TABLE IF NOT EXISTS territoire (
    code_commune   CHAR(5) PRIMARY KEY,     -- code INSEE
    libelle        TEXT,
    departement    VARCHAR(3),
    region         TEXT,
    latitude       NUMERIC,
    longitude      NUMERIC
);

CREATE TABLE IF NOT EXISTS offre (
    id_offre            TEXT PRIMARY KEY,    -- id natif de la source
    source              TEXT NOT NULL,
    intitule            TEXT,
    type_contrat        TEXT,                -- apprentissage / professionnalisation
    code_rome           CHAR(5) REFERENCES rome(code_rome),
    siret               CHAR(14) REFERENCES entreprise(siret),
    code_commune        CHAR(5) REFERENCES territoire(code_commune),
    salaire_min         NUMERIC,
    salaire_max         NUMERIC,
    date_creation       DATE,
    date_premiere_vue   DATE,               -- 1re collecte où l'offre apparaît
    date_derniere_vue   DATE,               -- dernière collecte où présente
    active              BOOLEAN DEFAULT true
);

-- Table de liaison : présence d'une offre lors d'une collecte donnée.
-- C'est elle qui permet de mesurer les flux (entrées / sorties d'offres).
CREATE TABLE IF NOT EXISTS offre_collecte (
    id_offre     TEXT REFERENCES offre(id_offre),
    id_collecte  INTEGER REFERENCES collecte(id),
    PRIMARY KEY (id_offre, id_collecte)
);

CREATE INDEX IF NOT EXISTS idx_offre_rome ON offre(code_rome);
CREATE INDEX IF NOT EXISTS idx_offre_commune ON offre(code_commune);
CREATE INDEX IF NOT EXISTS idx_offre_active ON offre(active);
