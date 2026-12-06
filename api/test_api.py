from fastapi.testclient import TestClient
from api.main_acc import app

client = TestClient(app)


def test_teams():
    response = client.get("/teams")
    assert response.status_code == 200
    assert len(response.json()) == 18


def test_team_detail():
    response = client.get("/teams/Virginia")
    assert response.status_code == 200
    assert response.json()["team"] == "Virginia"


def test_games():
    response = client.get(
        "/games",
        params={"date": "2026-12-01"}
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_matchup():
    response = client.get(
        "/matchup",
        params={"a": "Virginia", "b": "Duke"}
    )
    assert response.status_code == 200
    assert "favorite" in response.json()


def test_leaders():
    response = client.get(
        "/leaders",
        params={"stat": "points"}
    )
    assert response.status_code == 200
    assert len(response.json()) > 0


def test_invalid_stat():
    response = client.get(
        "/leaders",
        params={"stat": "invalid"}
    )
    assert response.status_code == 400


def test_unknown_team():
    response = client.get("/teams/UnknownTeam")
    assert response.status_code == 404