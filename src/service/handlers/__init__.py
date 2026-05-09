from src.service.handlers.sports_handlers import (
    handle_get_league_matches,
    handle_get_match,
    handle_get_team,
    handle_list_leagues,
)

OPERATION_HANDLERS: dict = {
    "ListLeagues": handle_list_leagues,
    "GetLeagueMatches": handle_get_league_matches,
    "GetTeam": handle_get_team,
    "GetMatch": handle_get_match,
}
