import httpx
from tenacity import (
    Retrying,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

from src.adapters.sports.abs_sports_provider import AbstractSportsProvider
from src.config import ProxyConfig
from src.shared.rate_limiter import RateLimiter


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in (429, 500, 502, 503, 504)
    return isinstance(exc, httpx.TransportError)


class OpenLigaAdapter(AbstractSportsProvider):
    def __init__(self, config: ProxyConfig, rate_limiter: RateLimiter) -> None:
        self._base_url = config.OPENLIGA_BASE_URL.rstrip("/")
        self._rate_limiter = rate_limiter
        self._config = config

    def _get(self, path: str) -> dict | list:
        with self._rate_limiter.acquire():
            for attempt in Retrying(
                retry=retry_if_exception(_is_retryable),
                stop=stop_after_attempt(self._config.RETRY_MAX_ATTEMPTS),
                wait=wait_exponential_jitter(
                    initial=self._config.RETRY_BASE_DELAY,
                    max=self._config.RETRY_MAX_DELAY,
                ),
                reraise=True,
            ):
                with attempt:
                    with httpx.Client() as client:
                        resp = client.get(f"{self._base_url}{path}")
                        resp.raise_for_status()
                        return resp.json()

    def list_leagues(self) -> list[dict]:
        return self._get("/getavailableleagues")

    def get_league_matches(self, league_shortcut: str, season: str) -> list[dict]:
        return self._get(f"/getmatchdata/{league_shortcut}/{season}")

    def get_team(self, team_id: int) -> dict:
        return self._get(f"/getteam/{team_id}")

    def get_match(self, match_id: int) -> dict:
        return self._get(f"/getmatch/{match_id}")
