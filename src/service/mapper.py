from typing import Any

from fastapi import HTTPException

from src.service.commands import (
    GetLeagueMatchesCmd,
    GetMatchCmd,
    GetTeamCmd,
    ListLeaguesCmd,
)

_REQUIRED_FIELDS: dict[str, list[str]] = {
    "ListLeagues": [],
    "GetLeagueMatches": ["leagueShortcut", "season"],
    "GetTeam": ["teamId"],
    "GetMatch": ["matchId"],
}


def map_request(
    operation_type: str, payload: dict[str, Any]
) -> ListLeaguesCmd | GetLeagueMatchesCmd | GetTeamCmd | GetMatchCmd:
    if operation_type not in _REQUIRED_FIELDS:
        raise HTTPException(
            status_code=400, detail=f"Unknown operation: {operation_type}"
        )

    for field in _REQUIRED_FIELDS[operation_type]:
        if field not in payload:
            raise HTTPException(
                status_code=400, detail=f"Missing required field: {field}"
            )

    if operation_type == "ListLeagues":
        return ListLeaguesCmd()
    if operation_type == "GetLeagueMatches":
        return GetLeagueMatchesCmd(
            league_shortcut=payload["leagueShortcut"],
            season=payload["season"],
        )
    if operation_type == "GetTeam":
        try:
            return GetTeamCmd(team_id=int(payload["teamId"]))
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="teamId must be an integer")
    if operation_type == "GetMatch":
        try:
            return GetMatchCmd(match_id=int(payload["matchId"]))
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="matchId must be an integer")
    raise AssertionError(f"Unhandled operation: {operation_type}")
