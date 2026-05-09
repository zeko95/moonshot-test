import pytest
from fastapi.testclient import TestClient

from src.adapters.sports.abs_sports_provider import AbstractSportsProvider


class FakeSportsProvider(AbstractSportsProvider):
    def list_leagues(self) -> list[dict]:
        return [
            {
                "leagueId": 1,
                "leagueName": "Bundesliga",
                "leagueShortcut": "bl1",
            }
        ]

    def get_league_matches(self, league_shortcut: str, season: str) -> list[dict]:
        return [
            {
                "matchId": 42,
                "leagueShortcut": league_shortcut,
                "season": season,
            }
        ]

    def get_team(self, team_id: int) -> dict:
        return {"teamId": team_id, "teamName": "FC Test"}

    def get_match(self, match_id: int) -> dict:
        return {"matchId": match_id, "matchResults": []}


class FailingSportsProvider(AbstractSportsProvider):
    def list_leagues(self) -> list[dict]:
        raise RuntimeError("Upstream exploded")

    def get_league_matches(self, league_shortcut: str, season: str) -> list[dict]:
        raise RuntimeError("Upstream exploded")

    def get_team(self, team_id: int) -> dict:
        raise RuntimeError("Upstream exploded")

    def get_match(self, match_id: int) -> dict:
        raise RuntimeError("Upstream exploded")


@pytest.fixture
def fake_adapter():
    return FakeSportsProvider()


@pytest.fixture
def failing_adapter():
    return FailingSportsProvider()


@pytest.fixture
def client(fake_adapter):
    from src.main import create_app

    app = create_app(adapter=fake_adapter)
    return TestClient(app)


@pytest.fixture
def failing_client(failing_adapter):
    from src.main import create_app

    app = create_app(adapter=failing_adapter)
    return TestClient(app)
