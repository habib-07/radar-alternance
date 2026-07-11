"""Chargement en PostgreSQL avec gestion des collectes (flux d'offres).

Logique à chaque exécution :
  - on crée une ligne `collecte`
  - pour chaque offre : upsert dans `offre` (première/dernière vue), upsert
    entreprise + territoire, et on trace la présence dans `offre_collecte`
  - on marque inactives les offres non revues depuis N jours
"""
from __future__ import annotations

import os
from datetime import date

import psycopg2
from psycopg2.extras import execute_values

from src.transform.dedup import dedupliquer
from src.transform.normalize import normalize


def _conn():
    return psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "radar_alternance"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", ""),
    )


def charger_offres(offres_brutes: list[dict], source: str) -> None:
    offres = dedupliquer(normalize(offres_brutes, source))
    aujourd_hui = date.today()

    with _conn() as conn, conn.cursor() as cur:
        # 1. Enregistrer la collecte
        cur.execute(
            "INSERT INTO collecte (source, nb_offres) VALUES (%s, %s) RETURNING id",
            (source, len(offres)),
        )
        id_collecte = cur.fetchone()[0]

        for o in offres:
            # 2. Entreprise
            if o.get("siret"):
                cur.execute(
                    """INSERT INTO entreprise (siret, raison_sociale, code_naf)
                       VALUES (%s, %s, %s)
                       ON CONFLICT (siret) DO UPDATE
                       SET raison_sociale = COALESCE(EXCLUDED.raison_sociale, entreprise.raison_sociale)""",
                    (o["siret"], o.get("raison_sociale"), o.get("code_naf")),
                )
            # 3. Territoire
            if o.get("code_commune"):
                cur.execute(
                    """INSERT INTO territoire (code_commune, libelle, departement, latitude, longitude)
                       VALUES (%s, %s, %s, %s, %s)
                       ON CONFLICT (code_commune) DO UPDATE
                       SET latitude = COALESCE(EXCLUDED.latitude, territoire.latitude),
                           longitude = COALESCE(EXCLUDED.longitude, territoire.longitude)""",
                    (
                        o["code_commune"],
                        o.get("commune_libelle"),
                        (o["code_commune"][:2] if o["code_commune"] else None),
                        o.get("latitude"),
                        o.get("longitude"),
                    ),
                )
            # 4. ROME (libellé si dispo)
            if o.get("code_rome"):
                cur.execute(
                    """INSERT INTO rome (code_rome, libelle) VALUES (%s, %s)
                       ON CONFLICT (code_rome) DO UPDATE
                       SET libelle = COALESCE(EXCLUDED.libelle, rome.libelle)""",
                    (o["code_rome"], o.get("rome_libelle")),
                )
            # 5. Offre (première/dernière vue)
            cur.execute(
                """INSERT INTO offre (id_offre, source, intitule, type_contrat, code_rome,
                                      siret, code_commune, salaire_min, salaire_max,
                                      date_creation, date_premiere_vue, date_derniere_vue, active)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,true)
                   ON CONFLICT (id_offre) DO UPDATE
                   SET date_derniere_vue = EXCLUDED.date_derniere_vue, active = true""",
                (
                    o["id_offre"], o["source"], o.get("intitule"), o.get("type_contrat"),
                    o.get("code_rome"), o.get("siret"), o.get("code_commune"),
                    o.get("salaire_min"), o.get("salaire_max"), o.get("date_creation"),
                    aujourd_hui, aujourd_hui,
                ),
            )
            # 6. Présence dans la collecte
            cur.execute(
                """INSERT INTO offre_collecte (id_offre, id_collecte) VALUES (%s, %s)
                   ON CONFLICT DO NOTHING""",
                (o["id_offre"], id_collecte),
            )

        # 7. Désactiver les offres non revues depuis N jours
        jours = int(os.getenv("JOURS_AVANT_INACTIF", "3"))
        cur.execute(
            """UPDATE offre SET active = false
               WHERE source = %s AND active = true
                 AND date_derniere_vue < %s::date - %s""",
            (source, aujourd_hui, jours),
        )

    print(f"[db] collecte #{id_collecte} : {len(offres)} offres chargées ({source})")
