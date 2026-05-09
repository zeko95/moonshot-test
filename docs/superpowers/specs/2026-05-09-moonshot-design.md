# Moonshot — Design Spec

**Date:** 2026-05-09  
**Status:** Approved

---

## Overview

A tiny Python reverse proxy service using FastAPI (Python 3.10+) that routes requests to the OpenLiga football data API based on an `operationType`. The system is structured to mirror nriz-back: same layering (entrypoints → service → adapters → shared), same naming conventions, same DI style.

---

## File Structure

```
moonshot_test/
├── src/
│   ├── main.py                         # FastAPI app factory, registers middleware
│   ├── config.py                       # Frozen dataclass, fail-fast env var loading
│   ├── bootstrap.py                    # Wires adapter + rate limiter into handler dict
│   │
│   ├── entrypoints/
│   │   └── proxy_api/
│   │       ├── proxy_api.py            # POST /proxy/execute — single route
│   │       └── DTOs/
│   │           └── proxy_dto.py        # ProxyRequest, ProxyResponse (Pydantic)
│   │
│   ├── service/
│   │   ├── commands.py                 # ListLeaguesCmd, GetLeagueMatchesCmd, GetTeamCmd, GetMatchCmd
│   │   ├── mapper.py                   # Decision Mapper: validates payload → constructs command
│   │   └── handlers/
│   │       ├── __init__.py             # OPERATION_HANDLERS dict
│   │       └── sports_handlers.py      # One handler function per operation
│   │
│   ├── adapters/
│   │   └── sports/
│   │       ├── abs_sports_provider.py  # AbstractSportsProvider interface
│   │       └── openliga_adapter.py     # httpx calls + tenacity retry logic
│   │
│   ├── middleware/
│   │   ├── logging_middleware.py       # Correlation ID, truncation, secret scrubbing
│   │   └── audit_middleware.py         # requestId, latency, validation outcome logging
│   │
│   └── shared/
│       ├── logging.py                  # Structured JSON logger factory
│       └── rate_limiter.py             # Per-process token bucket
│
├── tests/
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_mapper.py
│   │   ├── test_handlers.py
│   │   └── test_retry.py
│   └── e2e/
│       └── test_proxy_api.py
│
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── pyproject.toml
├── .envrc
└── README.md
```

---

## Architecture

### Layers

| Layer | Responsibility |
|-------|---------------|
| `entrypoints/` | HTTP: deserialize request, call mapper, serialize response |
| `service/` | Business logic: mapper routes by `operationType`, handlers normalize responses |
| `adapters/` | External: `AbstractSportsProvider` interface + `OpenLigaAdapter` implementation |
| `middleware/` | Cross-cutting: logging, audit, correlation IDs |
| `shared/` | Utilities: JSON logger, rate limiter |

### Request Flow

```
POST /proxy/execute
  → LoggingMiddleware   (injects X-Correlation-ID, logs inbound metadata, scrubs secrets)
  → AuditMiddleware     (starts timer, captures requestId)
  → proxy_api.py        (deserializes ProxyRequest, calls mapper)
  → mapper.py           (validates payload, constructs typed Command)
  → OPERATION_HANDLERS  (dispatches to the right handler function)
  → handler function    (calls adapter, normalizes response)
  → OpenLigaAdapter     (httpx call with rate limiting + exponential backoff)
  ← normalized data dict
  ← ProxyResponse { data, meta }
  → AuditMiddleware     (logs latency, upstreamStatus, validationOutcome)
  → LoggingMiddleware   (logs outbound, truncates large bodies)
```

---

## API Contract

### Endpoint

```
POST /proxy/execute
Content-Type: application/json
```

### ProxyRequest

```json
{
  "operationType": "GetLeagueMatches",
  "payload": {
    "leagueShortcut": "bl1",
    "season": "2023"
  }
}
```

### Payload Schemas Per Operation

| operationType      | Required fields              |
|--------------------|------------------------------|
| `ListLeagues`      | _(none)_                     |
| `GetLeagueMatches` | `leagueShortcut` (str), `season` (str) |
| `GetTeam`          | `teamId` (int)               |
| `GetMatch`         | `matchId` (int)              |

### ProxyResponse

```json
{
  "data": [ ... ],
  "meta": {
    "requestId": "550e8400-e29b-41d4-a716-446655440000",
    "operation": "GetLeagueMatches",
    "upstreamStatus": 200,
    "latencyMs": 142
  }
}
```

`data` is always `list[Any]`. Operations returning a single object (`GetTeam`, `GetMatch`) wrap it in a one-element list for a consistent response shape.

### Error Responses

| Scenario | HTTP Status | Detail |
|----------|-------------|--------|
| Unknown `operationType` | 400 | `"Unknown operation: Foo"` |
| Missing required field | 400 | `"Missing required field: matchId"` |
| Upstream 5xx (exhausted retries) | 502 | `"Upstream error"` |
| Rate limit exceeded | 429 | `"Rate limit exceeded"` |

---

## Decision Mapper

`service/mapper.py` is the single routing brain:

1. Receives `operationType: str` and `payload: dict`
2. Looks up `operationType` in a registry dict mapping strings to command factories
3. Validates required fields are present in `payload` (raises `400` immediately if not)
4. Constructs and returns the typed command dataclass
5. Returns `(command_type, command)` to the endpoint, which dispatches via `OPERATION_HANDLERS`

Unknown `operationType` raises `HTTPException(400)` before any adapter call.

---

## Adapter Pattern

### AbstractSportsProvider (`adapters/sports/abs_sports_provider.py`)

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass

class AbstractSportsProvider(ABC):
    @abstractmethod
    def list_leagues(self) -> list[dict]: ...

    @abstractmethod
    def get_league_matches(self, league_shortcut: str, season: str) -> list[dict]: ...

    @abstractmethod
    def get_team(self, team_id: int) -> dict: ...

    @abstractmethod
    def get_match(self, match_id: int) -> dict: ...
```

### OpenLigaAdapter (`adapters/sports/openliga_adapter.py`)

- Wraps `httpx.Client` (sync, consistent with nriz's `requests` style)
- Base URL: `https://api.openligadb.de`
- Endpoints called:
  - `GET /getavailableleagues`
  - `GET /getmatchdata/{leagueShortcut}/{season}`
  - `GET /getteam/{teamId}`
  - `GET /getmatch/{matchId}`
- Every call acquires a rate limiter token before executing
- Retry logic via `tenacity`: `wait_exponential_jitter`, retries on `429` and `5xx`

Swapping to a different provider means implementing `AbstractSportsProvider` and passing the new class to `bootstrap.py`. Zero changes to handlers, mapper, or endpoint.

---

## Resiliency

### Rate Limiting

Per-process concurrency limiter in `shared/rate_limiter.py` using `threading.Semaphore`. This is a concurrency limiter (max N upstream calls in-flight at any time), not a time-window rate limiter — appropriate for a single-process service.

```
RATE_LIMIT_CALLS=10      # max concurrent upstream calls allowed simultaneously
```

Semaphore exhausted → immediate `429 TooManyRequests`. No queuing. `RATE_LIMIT_PERIOD` is not used with the Semaphore approach and is omitted to avoid confusion.

### Exponential Backoff with Jitter

Via `tenacity` in `OpenLigaAdapter`. Fires on HTTP `429` and `5xx` responses.

```
RETRY_MAX_ATTEMPTS=3
RETRY_BASE_DELAY=0.5     # seconds
RETRY_MAX_DELAY=10.0     # seconds cap
```

Strategy: `wait_exponential_jitter(initial=BASE_DELAY, max=MAX_DELAY)`. Full jitter prevents thundering herd on concurrent retries.

---

## Middleware

### LoggingMiddleware

- Injects `X-Correlation-ID` header (generates UUID4 if absent, passes through if present)
- Logs inbound: method, path, correlation ID, content-length
- Logs outbound: status code, latency, correlation ID
- Truncates logged bodies > `LOG_BODY_MAX_BYTES` (default 2048)
- Scrubs `Authorization`, `X-Api-Key`, `Cookie` headers → `[REDACTED]`

### AuditMiddleware

One structured JSON audit log line per request:

```json
{
  "timestamp": "2026-05-09T12:00:00Z",
  "level": "INFO",
  "logger": "audit",
  "requestId": "uuid4",
  "correlationId": "uuid4",
  "operation": "GetLeagueMatches",
  "latencyMs": 142,
  "upstreamStatus": 200,
  "validationOutcome": "ok"
}
```

`validationOutcome` values: `"ok"` | `"rejected"` | `"upstream_error"`

---

## Logging

`shared/logging.py` exposes `get_logger(name: str)` returning a `python-json-logger` logger emitting to stdout:

```json
{
  "timestamp": "2026-05-09T12:00:00.123Z",
  "level": "INFO",
  "logger": "proxy_api",
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "Inbound request"
}
```

---

## Testing Strategy

**FakeSportsProvider** — implements `AbstractSportsProvider`, returns hardcoded fixtures. Injected via `bootstrap.py` override. No HTTP calls leave the process.

### Unit Tests

| File | What it tests |
|------|--------------|
| `test_mapper.py` | Routes all 4 ops to correct command; 400 on unknown op; 400 on missing fields |
| `test_handlers.py` | Each handler with FakeSportsProvider; normalized response shape |
| `test_retry.py` | 429 → retry → 200 succeeds; 3× 5xx → raises; jitter > 0 on retry |

### E2E Tests

| Test | Scenario |
|------|---------|
| 4× happy-path | One per operation via TestClient + FakeAdapter |
| Unknown operationType | Verifies 400 response body |
| Upstream failure | FakeAdapter raises; verifies 502 + audit log `upstream_error` |

**Total: ~30–40 test cases.**

---

## Configuration (env vars)

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENLIGA_BASE_URL` | `https://api.openligadb.de` | Upstream base URL |
| `RATE_LIMIT_CALLS` | `10` | Max concurrent upstream calls in-flight |
| `RETRY_MAX_ATTEMPTS` | `3` | Max retry attempts |
| `RETRY_BASE_DELAY` | `0.5` | Base backoff delay (seconds) |
| `RETRY_MAX_DELAY` | `10.0` | Max backoff delay (seconds) |
| `LOG_BODY_MAX_BYTES` | `2048` | Max body size logged (bytes) |

---

## Dev Setup

```bash
make up          # docker-compose up — starts FastAPI on :8000
make test        # pytest in Docker
make pre-commit  # black + isort + flake8 + tests
```
