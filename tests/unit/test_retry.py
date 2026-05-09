from unittest.mock import MagicMock, patch

import httpx
import pytest
from fastapi import HTTPException

from src.adapters.sports.openliga_adapter import OpenLigaAdapter, _is_retryable
from src.config import ProxyConfig
from src.shared.rate_limiter import RateLimiter


def test_rate_limiter_allows_calls_within_limit():
    limiter = RateLimiter(max_calls=2)
    with limiter.acquire():
        pass  # no exception raised


def test_rate_limiter_raises_429_when_exhausted():
    limiter = RateLimiter(max_calls=0)
    with pytest.raises(HTTPException) as exc_info:
        with limiter.acquire():
            pass
    assert exc_info.value.status_code == 429
    assert exc_info.value.detail == "Rate limit exceeded"


def _make_adapter(max_attempts: int = 3) -> OpenLigaAdapter:
    config = ProxyConfig(
        OPENLIGA_BASE_URL="http://test",
        RATE_LIMIT_CALLS=10,
        RETRY_MAX_ATTEMPTS=max_attempts,
        RETRY_BASE_DELAY=0.0,
        RETRY_MAX_DELAY=0.0,
        LOG_BODY_MAX_BYTES=2048,
    )
    return OpenLigaAdapter(config=config, rate_limiter=RateLimiter(max_calls=10))


def _status_error(status_code: int) -> httpx.HTTPStatusError:
    response = MagicMock(spec=httpx.Response)
    response.status_code = status_code
    return httpx.HTTPStatusError("err", request=MagicMock(), response=response)


def _mock_client(responses):
    """responses: list of (status_code, json_data | None) tuples."""
    call_count = {"n": 0}

    def fake_get(url, **kwargs):
        idx = call_count["n"]
        call_count["n"] += 1
        status, data = responses[idx]
        mock_resp = MagicMock(spec=httpx.Response)
        mock_resp.status_code = status
        if status >= 400:
            mock_resp.raise_for_status.side_effect = _status_error(status)
        else:
            mock_resp.raise_for_status.return_value = None
            mock_resp.json.return_value = data
        return mock_resp

    mock_client_instance = MagicMock()
    mock_client_instance.__enter__ = MagicMock(return_value=mock_client_instance)
    mock_client_instance.__exit__ = MagicMock(return_value=False)
    mock_client_instance.get = MagicMock(side_effect=fake_get)
    return mock_client_instance


def test_is_retryable_on_429():
    assert _is_retryable(_status_error(429)) is True


def test_is_retryable_on_500():
    assert _is_retryable(_status_error(500)) is True


def test_is_retryable_on_404():
    assert _is_retryable(_status_error(404)) is False


def test_retries_on_429_then_succeeds():
    adapter = _make_adapter()
    mock_client_instance = _mock_client([(429, None), (200, [])])

    with patch(
        "src.adapters.sports.openliga_adapter.httpx.Client",
        return_value=mock_client_instance,
    ):
        result = adapter.list_leagues()

    assert result == []
    assert mock_client_instance.get.call_count == 2


def test_exhausts_retries_on_repeated_5xx():
    adapter = _make_adapter(max_attempts=3)
    mock_client_instance = _mock_client([(500, None), (500, None), (500, None)])

    with patch(
        "src.adapters.sports.openliga_adapter.httpx.Client",
        return_value=mock_client_instance,
    ):
        with pytest.raises(httpx.HTTPStatusError):
            adapter.list_leagues()

    assert mock_client_instance.get.call_count == 3
