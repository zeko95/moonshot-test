from src.service.commands import (
    GetLeagueMatchesCmd,
    GetMatchCmd,
    GetTeamCmd,
    ListLeaguesCmd,
)
from src.service.handlers.sports_handlers import (
    handle_get_league_matches,
    handle_get_match,
    handle_get_team,
    handle_list_leagues,
)


def test_handle_list_leagues_returns_list(fake_adapter):
    result = handle_list_leagues(ListLeaguesCmd(), fake_adapter)
    assert isinstance(result, list)
    assert result[0]["leagueShortcut"] == "bl1"


def test_handle_get_league_matches_returns_list(fake_adapter):
    cmd = GetLeagueMatchesCmd(league_shortcut="bl1", season="2023")
    result = handle_get_league_matches(cmd, fake_adapter)
    assert isinstance(result, list)
    assert result[0]["leagueShortcut"] == "bl1"
    assert result[0]["season"] == "2023"


def test_handle_get_team_wraps_single_result_in_list(fake_adapter):
    cmd = GetTeamCmd(team_id=7)
    result = handle_get_team(cmd, fake_adapter)
    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0]["teamId"] == 7


def test_handle_get_match_wraps_single_result_in_list(fake_adapter):
    cmd = GetMatchCmd(match_id=42)
    result = handle_get_match(cmd, fake_adapter)
    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0]["matchId"] == 42
