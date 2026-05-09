from dataclasses import dataclass


@dataclass(frozen=True)
class ListLeaguesCmd:
    pass


@dataclass(frozen=True)
class GetLeagueMatchesCmd:
    league_shortcut: str
    season: str


@dataclass(frozen=True)
class GetTeamCmd:
    team_id: int


@dataclass(frozen=True)
class GetMatchCmd:
    match_id: int
