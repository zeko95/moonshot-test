from src.adapters.sports.abs_sports_provider import AbstractSportsProvider
from src.service.commands import (
    GetLeagueMatchesCmd,
    GetMatchCmd,
    GetTeamCmd,
    ListLeaguesCmd,
)


def handle_list_leagues(
    cmd: ListLeaguesCmd, adapter: AbstractSportsProvider
) -> list[dict]:
    return adapter.list_leagues()


def handle_get_league_matches(
    cmd: GetLeagueMatchesCmd, adapter: AbstractSportsProvider
) -> list[dict]:
    return adapter.get_league_matches(cmd.league_shortcut, cmd.season)


def handle_get_team(cmd: GetTeamCmd, adapter: AbstractSportsProvider) -> list[dict]:
    return [adapter.get_team(cmd.team_id)]


def handle_get_match(cmd: GetMatchCmd, adapter: AbstractSportsProvider) -> list[dict]:
    return [adapter.get_match(cmd.match_id)]
