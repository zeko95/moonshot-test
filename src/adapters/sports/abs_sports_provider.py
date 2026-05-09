from abc import ABC, abstractmethod


class AbstractSportsProvider(ABC):
    @abstractmethod
    def list_leagues(self) -> list[dict]: ...

    @abstractmethod
    def get_league_matches(self, league_shortcut: str, season: str) -> list[dict]: ...

    @abstractmethod
    def get_team(self, team_id: int) -> dict: ...

    @abstractmethod
    def get_match(self, match_id: int) -> dict: ...
