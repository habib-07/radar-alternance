import responses

from radar_alternance.clients.france_travail_client import FranceTravailClient
from radar_alternance.clients.lba_client import LbaClient


@responses.activate
def test_lba_search_jobs_list_response():
    responses.add(
        responses.GET,
        "https://api.apprentissage.beta.gouv.fr/v3/jobs/search",
        json=[{"id": "1", "title": "Alternant dev"}],
        status=200,
    )
    client = LbaClient(api_key="fake-key")
    jobs = client.search_jobs(rome="M1805", latitude=48.85, longitude=2.35)
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Alternant dev"


@responses.activate
def test_lba_search_jobs_wrapped_response():
    responses.add(
        responses.GET,
        "https://api.apprentissage.beta.gouv.fr/v3/jobs/search",
        json={"jobs": [{"id": "1"}, {"id": "2"}]},
        status=200,
    )
    client = LbaClient()
    jobs = client.search_jobs(rome="M1805", latitude=48.85, longitude=2.35)
    assert len(jobs) == 2


@responses.activate
def test_france_travail_search_offers_fetches_token_then_offers():
    responses.add(
        responses.POST,
        "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=%2Fpartenaire",
        json={"access_token": "fake-token", "expires_in": 1200},
        status=200,
    )
    responses.add(
        responses.GET,
        "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search",
        json={"resultats": [{"id": "ft-1", "intitule": "Alternant vente"}]},
        status=200,
    )
    client = FranceTravailClient(client_id="id", client_secret="secret")
    offers = client.search_offers(rome="D1214", max_offers=50)
    assert len(offers) == 1
    assert offers[0]["_source"] == "france_travail"


def test_france_travail_missing_credentials_raises():
    client = FranceTravailClient(client_id=None, client_secret=None)
    try:
        client.search_offers(rome="D1214")
    except Exception as exc:  # noqa: BLE001
        assert "FT_CLIENT_ID" in str(exc)
    else:
        raise AssertionError("Une erreur etait attendue sans credentials")
