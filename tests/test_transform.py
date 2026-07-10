from radar_alternance.transform import (
    build_dataframe,
    normalize_france_travail_offer,
    normalize_lba_job,
    _parse_salary_text,
)


def test_parse_salary_text_range():
    assert _parse_salary_text("Annuel de 18000.00 Euros a 21000.00 Euros") == (18000.0, 21000.0)


def test_parse_salary_text_single_value():
    assert _parse_salary_text("Mensuel de 1 200,50 Euros") == (1200.5, 1200.5)


def test_parse_salary_text_none():
    assert _parse_salary_text(None) == (None, None)
    assert _parse_salary_text("Selon profil") == (None, None)


def test_normalize_lba_job_minimal():
    raw = {
        "id": "lba-1",
        "title": "Alternant developpeur",
        "romes": ["M1805"],
        "place": {"city": "Paris", "region": "Ile-de-France", "department": "75"},
        "company": {"name": "ACME", "naf_label": "Numerique"},
        "salary": "Annuel de 20000 Euros a 24000 Euros",
        "_source": "la_bonne_alternance",
    }
    result = normalize_lba_job(raw)
    assert result["source"] == "la_bonne_alternance"
    assert result["titre"] == "Alternant developpeur"
    assert result["region"] == "Ile-de-France"
    assert result["salaire_min"] == 20000.0
    assert result["salaire_max"] == 24000.0


def test_normalize_france_travail_offer_minimal():
    raw = {
        "id": "ft-1",
        "intitule": "Alternant vente",
        "romeCode": "D1214",
        "romeLibelle": "Vente en habillement",
        "secteurActiviteLibelle": "Commerce",
        "entreprise": {"nom": "Boutique X"},
        "natureContrat": "E2",
        "lieuTravail": {"libelle": "Lyon", "codePostal": "69000"},
        "salaire": {"libelle": "Annuel de 17500.00 Euros a 19500.00 Euros"},
        "dateCreation": "2026-06-01T00:00:00.000Z",
        "_query_region": "84",
        "_source": "france_travail",
    }
    result = normalize_france_travail_offer(raw)
    assert result["type_contrat"] == "apprentissage"
    assert result["departement"] == "69"
    assert result["salaire_min"] == 17500.0
    assert result["region"] == "84"


def test_build_dataframe_dedup_and_dropna():
    lba = {
        "id": "dup-1",
        "title": "Alternant test",
        "romes": ["M1805"],
        "place": {"city": "Paris", "region": "Ile-de-France"},
        "company": {"name": "ACME"},
        "_source": "la_bonne_alternance",
    }
    missing_title = {"id": "no-title", "_source": "la_bonne_alternance"}
    df = build_dataframe([lba, lba, missing_title])
    assert len(df) == 1
    assert df.iloc[0]["offer_id"] == "dup-1"
