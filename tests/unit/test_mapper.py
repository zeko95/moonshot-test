import pytest
from fastapi import HTTPException

from src.service.commands import (
    GetLeagueMatchesCmd,
    GetMatchCmd,
    GetTeamCmd,
    ListLeaguesCmd,
)
from src.service.mapper import map_request


def test_list_leagues_produces_correct_command():
    cmd = map_request("ListLeagues", {})
    assert isinstance(cmd, ListLeaguesCmd)


def test_get_league_matches_produces_correct_command():
    cmd = map_request("GetLeagueMatches", {"leagueShortcut": "bl1", "season": "2023"})
    assert isinstance(cmd, GetLeagueMatchesCmd)
    assert cmd.league_shortcut == "bl1"
    assert cmd.season == "2023"


def test_get_team_produces_correct_command():
    cmd = map_request("GetTeam", {"teamId": 7})
    assert isinstance(cmd, GetTeamCmd)
    assert cmd.team_id == 7


def test_get_match_produces_correct_command():
    cmd = map_request("GetMatch", {"matchId": 42})
    assert isinstance(cmd, GetMatchCmd)
    assert cmd.match_id == 42


def test_unknown_operation_raises_400():
    with pytest.raises(HTTPException) as exc_info:
        map_request("NonExistentOp", {})
    assert exc_info.value.status_code == 400
    assert "NonExistentOp" in exc_info.value.detail


def test_missing_league_shortcut_raises_400():
    with pytest.raises(HTTPException) as exc_info:
        map_request("GetLeagueMatches", {"season": "2023"})
    assert exc_info.value.status_code == 400
    assert "leagueShortcut" in exc_info.value.detail


def test_missing_season_raises_400():
    with pytest.raises(HTTPException) as exc_info:
        map_request("GetLeagueMatches", {"leagueShortcut": "bl1"})
    assert exc_info.value.status_code == 400
    assert "season" in exc_info.value.detail


def test_missing_team_id_raises_400():
    with pytest.raises(HTTPException) as exc_info:
        map_request("GetTeam", {})
    assert exc_info.value.status_code == 400
    assert "teamId" in exc_info.value.detail


def test_missing_match_id_raises_400():
    with pytest.raises(HTTPException) as exc_info:
        map_request("GetMatch", {})
    assert exc_info.value.status_code == 400
    assert "matchId" in exc_info.value.detail


def test_invalid_team_id_type_raises_400():
    with pytest.raises(HTTPException) as exc_info:
        map_request("GetTeam", {"teamId": "not-a-number"})
    assert exc_info.value.status_code == 400
    assert "teamId" in exc_info.value.detail


def test_invalid_match_id_type_raises_400():
    with pytest.raises(HTTPException) as exc_info:
        map_request("GetMatch", {"matchId": "not-a-number"})
    assert exc_info.value.status_code == 400
    assert "matchId" in exc_info.value.detail
