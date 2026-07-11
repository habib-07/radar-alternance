-- Vues d'analyse pour le dashboard R Shiny
-- psql -d radar_alternance -f sql/views.sql

-- 1. Densité des offres actives par département
CREATE OR REPLACE VIEW v_offres_par_departement AS
SELECT t.departement,
       COUNT(*) AS nb_offres,
       COUNT(DISTINCT o.siret) AS nb_entreprises
FROM offre o
JOIN territoire t ON o.code_commune = t.code_commune
WHERE o.active
GROUP BY t.departement
ORDER BY nb_offres DESC;

-- 2. Top métiers (ROME) qui recrutent en alternance
CREATE OR REPLACE VIEW v_offres_par_rome AS
SELECT o.code_rome,
       r.libelle,
       COUNT(*) AS nb_offres,
       ROUND(AVG((o.salaire_min + o.salaire_max) / 2.0), 0) AS salaire_moyen
FROM offre o
LEFT JOIN rome r ON o.code_rome = r.code_rome
WHERE o.active
GROUP BY o.code_rome, r.libelle
ORDER BY nb_offres DESC;

-- 3. Croisement métier x secteur (NAF/APE de l'entreprise)
CREATE OR REPLACE VIEW v_rome_x_secteur AS
SELECT o.code_rome,
       e.code_naf,
       COUNT(*) AS nb_offres
FROM offre o
JOIN entreprise e ON o.siret = e.siret
WHERE o.active
GROUP BY o.code_rome, e.code_naf
ORDER BY nb_offres DESC;

-- 4. Flux hebdomadaire : nouvelles offres par semaine
CREATE OR REPLACE VIEW v_flux_hebdo AS
SELECT date_trunc('week', date_premiere_vue) AS semaine,
       COUNT(*) AS nouvelles_offres
FROM offre
GROUP BY 1
ORDER BY 1;

-- 5. Points géolocalisés pour la carte (offres actives)
CREATE OR REPLACE VIEW v_carte_offres AS
SELECT o.id_offre,
       o.intitule,
       o.code_rome,
       t.libelle AS commune,
       t.departement,
       t.latitude,
       t.longitude
FROM offre o
JOIN territoire t ON o.code_commune = t.code_commune
WHERE o.active
  AND t.latitude IS NOT NULL;
